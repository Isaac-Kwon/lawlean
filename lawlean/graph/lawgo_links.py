# SPDX-License-Identifier: Apache-2.0
"""law.go.kr's own delegation links, read from the cached answers of the collector (never the network), for stage 02.

The collector may still be writing into the cache, so a run first takes a snapshot: the files of the targets used
that are older than a settling time and parse as JSON. The snapshot (relative path, size, sha256) is written beside
the graph, and every later reader (02 itself, verify_refs) reads only the files it lists.

What 02 takes from it, each marked with where it came from:
  - subordinate statutes 01 could not link by title (a decree renamed with its act): `parent_by: "lawgo"`;
  - the target law of a delegation to a decree or rule that the text alone leaves open: `target_by: "lawgo"`;
  - the administrative rules (고시, 훈령 …) and ordinances law.go.kr lists for a delegating unit, resolved to the
    admrule-kr and ordinance-kr checkouts or, failing that, to the rule and ordinance bodies the collector fetched.
Rows of law.go.kr are links its editors made; they are evidence, not ground truth.
"""
from __future__ import annotations

import hashlib
import json

import time
from collections import Counter, defaultdict
from pathlib import Path

from lawlean.corpus.ids import normalize_title
from lawlean.extract import gosi
from lawlean.llmops import lawgo, lawgo_net
from lawlean.platform import parallel

SNAPSHOT_FILE = "lawgo_snapshot.jsonl"
ORDINANCE_FILE = "edges_lawgo_ordinance.jsonl"
# what 02 reads, and what verify_refs reads (lawgo.COLLECT and the ordinance link list)
GRAPH_TARGETS = ("lsDelegated", "admrul", "ordin")
VERIFY_TARGETS = ("lawList", "licbyl", "lsRlt", "lsStmd", "thdCmpCite", "thdCmpDeleg", "lnkLsOrdJo")
RULE = "lawgo_links/1"


# ── snapshot ─────────────────────────────────────────────────────────────────────────────────────────────

def take_snapshot(cache: Path, targets=GRAPH_TARGETS + VERIFY_TARGETS, settle: float = 120.0,
                  track=lambda xs, desc: xs) -> tuple[list[dict], Counter]:
    """([{path, size, sha256}], counts): complete files only, i.e. last written more than `settle` seconds ago and
    parsing as JSON. Paths are relative to the cache, with forward slashes."""
    cutoff = time.time() - settle
    rows, counts = [], Counter()
    for t in targets:
        files = sorted((Path(cache) / t).rglob("*.json")) if (Path(cache) / t).is_dir() else []
        for f in track(files, f"snapshot {t}"):
            st = f.stat()
            if st.st_mtime > cutoff:
                counts[f"{t}:too_recent"] += 1
                continue
            data = f.read_bytes()
            try:
                json.loads(data)
            except ValueError:
                counts[f"{t}:not_json"] += 1
                continue
            rows.append({"path": f.relative_to(cache).as_posix(), "size": st.st_size,
                         "sha256": hashlib.sha256(data).hexdigest()})
            counts[t] += 1
    return rows, counts


def write_snapshot(path: Path, rows: list[dict]) -> Path:
    path.write_text("".join(json.dumps(r, ensure_ascii=False) + "\n" for r in rows), encoding="utf-8", newline="\n")
    return path


def read_snapshot(path: Path) -> set[str]:
    return {json.loads(line)["path"] for line in Path(path).read_text(encoding="utf-8").splitlines() if line.strip()}


# ── instruments: admin rules and ordinances ─────────────────────────────────────────────────────────────

RULE_FIELDS = ("행정규칙ID", "행정규칙일련번호", "행정규칙명", "행정규칙종류")
ORDINANCE_FIELDS = ("자치법규ID", "자치법규일련번호", "자치법규명", "자치법규종류", "지자체기관명")


def head_fields(text: str, fields: tuple[str, ...]) -> dict:
    """Top-level `key: value` lines of a Markdown file's front matter."""
    out = {}
    for i, line in enumerate(text.splitlines()):
        if i and line.startswith("---"):
            break
        key, sep, value = line.partition(":")
        if sep and key in fields:
            out[key] = value.strip().strip("'\"")
    return out


def git_heads(repo: Path, fields: tuple[str, ...], name: str = "본문.md",
              track=lambda xs, desc: xs) -> tuple[str, list[dict]]:
    """(commit, [front matter fields of every `name` file]) read from the checkout's HEAD commit with git, which is
    far faster than opening a hundred thousand files and reads exactly the pinned commit."""
    import subprocess
    import threading
    repo = Path(repo)
    commit = subprocess.run(["git", "-C", str(repo), "rev-parse", "HEAD"], capture_output=True, text=True,
                            check=True).stdout.strip()
    listing = subprocess.run(["git", "-C", str(repo), "-c", "core.quotepath=off", "ls-tree", "-r", "-z", commit],
                             capture_output=True, check=True).stdout.decode("utf-8")
    blobs = [e.split("\t", 1)[0].split()[2] for e in listing.split("\0")
             if e and e.split("\t", 1)[-1].endswith("/" + name)]
    proc = subprocess.Popen(["git", "-C", str(repo), "cat-file", "--batch"], stdin=subprocess.PIPE,
                            stdout=subprocess.PIPE)

    def feed():
        for sha in blobs:
            proc.stdin.write(sha.encode() + b"\n")
        proc.stdin.close()

    threading.Thread(target=feed, daemon=True).start()
    out = []
    for _ in track(blobs, f"{repo.name} heads"):
        size = int(proc.stdout.readline().split()[2])
        body = proc.stdout.read(size)
        proc.stdout.read(1)
        out.append(head_fields(body[:20000].decode("utf-8", "replace"), fields))
    proc.wait()
    return commit, out


class Instruments:
    """Admin rules and ordinances by serial number (일련번호) and normalised name, with the body each came from."""

    def __init__(self) -> None:
        self.rule_heads: list[dict] = []
        self.ordinances: dict[str, dict] = {}        # serial -> head
        self.ordinance_names: dict[str, dict] = defaultdict(dict)
        self.source: dict[str, str] = {}             # uid -> "admrule-kr" | "ordinance-kr" | "lawgo"
        self.rules: dict = {}
        self.commits: dict[str, str] = {}             # checkout -> commit read

    def add_rule(self, head: dict, source: str) -> None:
        if head.get("행정규칙일련번호") or head.get("행정규칙명"):
            self.rule_heads.append(head)
            uid = "R" + (head.get("행정규칙ID") or ("S" + head.get("행정규칙일련번호", "")))
            self.source.setdefault(uid, source)

    def add_ordinance(self, head: dict, source: str) -> None:
        serial = head.get("자치법규일련번호", "")
        oid = head.get("자치법규ID") or ("S" + serial)
        h = {**head, "uid": f"O{oid}"}
        if serial and serial not in self.ordinances:
            self.ordinances[serial] = h
        if head.get("자치법규명"):
            self.ordinance_names[normalize_title(head["자치법규명"])].setdefault(h["uid"], h)
        self.source.setdefault(h["uid"], source)

    def done(self) -> None:
        self.rules = gosi.admrule_index(self.rule_heads)

    def ordinance(self, serial: str, title: str) -> dict:
        hit = self.ordinances.get(serial)
        if hit:
            return {"dst": hit["uid"], "resolved_by": "serial", "status": "decided", "why": None}
        same = self.ordinance_names.get(normalize_title(title)) or {}
        if len(same) == 1:
            return {"dst": next(iter(same)), "resolved_by": "name", "status": "decided", "why": None}
        return {"dst": None, "resolved_by": None, "status": "undecided", "candidates": sorted(same) or None,
                "why": "several_ordinances_of_that_name" if same else "not_in_ordinance_corpus"}


_CACHE: Path | None = None


def _init(cache: Path) -> None:
    global _CACHE
    _CACHE = cache


def _read_head(job: tuple[str, str, tuple[str, ...]]) -> dict | None:
    """The head fields of one cached rule / ordinance body (None: no such block), read in a worker."""
    rel, block, fields = job
    info = next((d[block] for d in lawgo.dicts(lawgo_net.read(_CACHE / rel)) if isinstance(d.get(block), dict)), None)
    return {k: str(info.get(k) or "") for k in fields} if info else None


def load_instruments(cache: Path, files: set[str], admrule: Path | None, ordinance: Path | None,
                     track=lambda xs, desc: xs, workers: int = 0) -> Instruments:
    ins = Instruments()
    if admrule:
        ins.commits["admrule-kr"], heads = git_heads(admrule, RULE_FIELDS, track=track)
        for h in heads:
            ins.add_rule(h, "admrule-kr")
    if ordinance:
        ins.commits["ordinance-kr"], heads = git_heads(ordinance, ORDINANCE_FIELDS, track=track)
        for h in heads:
            ins.add_ordinance(h, "ordinance-kr")
    have = {h.get("행정규칙일련번호") for h in ins.rule_heads}    # a rule the checkout holds is taken from there
    rel_rules = [rel for rel in sorted(f for f in files if f.startswith("admrul/")) if Path(rel).stem not in have]
    for info in parallel.pmap(_read_head, [(rel, "행정규칙기본정보", RULE_FIELDS) for rel in rel_rules], workers,
                              initializer=_init, initargs=(Path(cache),), desc="law.go.kr rule bodies", unit="건"):
        if info:
            ins.add_rule(info, "lawgo")
    # a body whose serial an earlier ordinance already holds is skipped; the check is repeated when the results
    # are added, in sorted order, so the result is that of the serial loop
    rel_ords = [rel for rel in sorted(f for f in files if f.startswith("ordin/")) if Path(rel).stem not in ins.ordinances]
    for rel, info in zip(rel_ords, parallel.pmap(_read_head, [(rel, "자치법규기본정보", ORDINANCE_FIELDS) for rel in rel_ords],
                                                  workers, initializer=_init, initargs=(Path(cache),),
                                                  desc="law.go.kr ordinance bodies", unit="건")):
        if info and Path(rel).stem not in ins.ordinances:
            ins.add_ordinance(info, "lawgo")
    ins.done()
    return ins


# ── delegation rows per law ───────────────────────────────────────────────────────────────────────────────

def delegated_files(files: set[str], msts: dict[str, int]) -> dict[str, str]:
    """law uid -> the lsDelegated file of the corpus version (MST), else of the newest version cached."""
    found: dict[str, dict[int, str]] = defaultdict(dict)
    for rel in files:
        if rel.startswith("lsDelegated/"):
            m = lawgo_net.RE_FILE.fullmatch(rel.split("/", 1)[1])
            if m and not m[3]:
                found[m[1]][int(m[2])] = rel
    return {uid: v.get(msts.get(uid, -1)) or v[max(v)] for uid, v in found.items()}


def _delegated_rows(rel: str) -> list[dict]:
    """The delegation rows of one cached lsDelegated answer, read in a worker."""
    return lawgo.delegated_links(lawgo_net.read(_CACHE / rel))


class Links:
    """The delegation rows law.go.kr gives for the corpus's laws, placed at units, with law targets resolved."""

    def __init__(self, cache: Path, files: set[str], laws: list[dict], name_index: dict[str, str],
                 workers: int = 1) -> None:
        self.cache = Path(cache)
        self.by_uid = {l["uid"]: l for l in laws}
        by_mst = {str(l.get("mst")): l["uid"] for l in laws if l.get("mst")}
        self.files = delegated_files(files, {l["uid"]: int(l["mst"]) for l in laws if str(l.get("mst", "")).isdigit()})
        self.rows: dict[str, list[dict]] = {}
        self.stats = Counter()
        items = sorted(self.files.items())
        # parsing a cached answer into rows is the slow part and needs no shared state: workers do it, the rest
        # (placing rows at units, resolving law targets) runs here in file order
        parsed = parallel.pmap(_delegated_rows, [rel for _, rel in items], workers, initializer=_init,
                               initargs=(self.cache,), desc="law.go.kr delegation links", unit="건")
        for (uid, rel), rows in zip(items, parsed):
            out = []
            for r in rows:
                if r["kind"] == "law" and "인용" in r["type"]:
                    continue                                   # a citation, not a delegation
                unit = lawgo_net.unit_id(uid, r["position"])
                r = {**r, "unit": unit if lawgo_net.article_of(unit) == r["article"] else ""}
                if r["kind"] == "law":
                    hit = by_mst.get(r["serial"]) or name_index.get(normalize_title(r["title"]))
                    r["law"] = ("L" + hit if hit and not hit.startswith("L") else hit) or None
                    self.stats["law_rows_resolved" if r["law"] else "law_rows_unresolved"] += 1
                out.append(r)
                self.stats[f"rows_{r['kind']}"] += 1
            self.rows[uid] = out

    def at(self, law: str, unit: str, kind: str) -> tuple[list[dict], str]:
        """(rows of that kind, "unit" | "article"): from the unit itself, else from its article."""
        rows = [r for r in self.rows.get(law, ()) if r["kind"] == kind]
        here = [r for r in rows if r["unit"] and (r["unit"] == unit or unit.startswith(r["unit"] + ".")
                                                  or r["unit"].startswith(unit + "."))]
        if here:
            return here, "unit"
        article = lawgo_net.article_of(unit)
        same = [r for r in rows if f"{law}.A{r['article']}" == article]
        return same, "article"

    def law_targets(self, law: str) -> set[str]:
        return {r["law"] for r in self.rows.get(law, ()) if r["kind"] == "law" and r.get("law")}

    def parents(self, laws: list[dict]) -> dict[str, str]:
        """Subordinate statute -> the one law whose delegations law.go.kr points at it, for statutes 01 left
        without a parent."""
        by_target: dict[str, set] = defaultdict(set)
        for src in self.rows:
            for dst in self.law_targets(src):
                if dst != src:
                    by_target[dst].add(src)
        out = {}
        for l in laws:
            if l.get("parent_uid") or not l["title"].endswith(("시행령", "시행규칙")):
                continue
            ups = by_target.get(l["uid"], set())
            # a rule is pointed at by its act and its decree: the decree is the parent
            if len(ups) > 1:
                ups = {u for u in ups if self.by_uid.get(u, {}).get("kind") == "대통령령"} or ups
            if len(ups) == 1:
                out[l["uid"]] = next(iter(ups))
        return out


def kind_fits(who: str, kind: str) -> bool:
    """A delegation to `who` (대통령령, ○○부령, 대법원규칙 …) can be filled by a statute of `kind`."""
    if who == "대통령령":
        return kind == "대통령령"
    if who.endswith(("부령", "총리령")):
        return kind.endswith(("부령", "총리령"))
    return kind == who


_INDEX: dict = {}


def _init_edges(cache: Path, index: dict) -> None:
    global _CACHE
    _CACHE = cache
    _INDEX["rules"] = index


def _rule_edges(job: tuple[str, dict]) -> list[dict]:
    """The admin-rule edges of one cached answer; `texts` holds only the articles of that law."""
    rel, texts = job
    return gosi.edges(_CACHE / rel, _INDEX["rules"], texts)


def instrument_edges(links: Links, ins: Instruments, arts: dict[str, dict[str, str]],
                     workers: int = 1) -> tuple[list, list]:
    """(admin-rule edges, ordinance edges) law.go.kr lists, with the source unit placed in the corpus text."""
    rules, ordinances = [], []
    items = sorted(links.files.items())
    by_law: dict[str, dict] = defaultdict(dict)
    for a, texts in arts.items():
        by_law[a.split(".", 1)[0]][a] = texts
    # each job carries only its law's article texts (the whole corpus text is too large to hand every worker)
    found = parallel.pmap(_rule_edges, [(rel, by_law.get(uid, {})) for uid, rel in items], workers,
                          initializer=_init_edges, initargs=(links.cache, ins.rules), desc="admin-rule edges", unit="건")
    for (uid, rel), edges in zip(items, found):
        for e in edges:
            e["body"] = ins.source.get(e["dst_law"] or "")
            rules.append(e)
        seen = set()
        for r in links.rows.get(uid, ()):
            if r["kind"] != "ordinance":
                continue
            a = f"{uid}.A{r['article']}"
            texts = arts.get(a) or {}
            src = r["unit"] if r["unit"] in texts else a
            src, found = gosi.place(src, r["link"], texts) if r["link"] else (src, True)
            key = (src, r["serial"], r["title"])
            if key in seen:
                continue
            seen.add(key)
            res = ins.ordinance(r["serial"], r["title"])
            if a not in texts:
                res.update(status="undecided", why="source_article_not_in_corpus")
            elif not found:
                res.update(status="undecided", why="link_wording_not_in_article")
            ordinances.append({"type": "ordinance_delegation", "by": "rule", "rule": RULE, "source": gosi.SOURCE,
                               "kind": "delegation", "via": gosi.SOURCE, "src": src, "law": uid,
                               "src_level": "article" if src == a else "unit", "title": r["title"],
                               "serial": r["serial"], "link": r["link"], **res,
                               "body": ins.source.get(res["dst"] or "")})
    return rules, ordinances
