# SPDX-License-Identifier: Apache-2.0
"""Recover Anthropic Message Batches that 13_sym_run submitted, without their batch_state.json.

  list_batches / fetch_all   what the API still holds → raw result files (one per batch)
  recover                    custom_id "r<round>_<i>" → article, rebuilt answers.jsonl + batch_state.json

custom_id i is the position in the list that round submitted: the plan (round 0) or the articles that failed the
round before, in plan order (later rounds). The plan is rebuilt with 13_sym_run.make_plan and need not equal the
submitted one (an article more or less shifts every later index), so the list of a round is aligned to the plan:
it is a subsequence of it, hence plan position - index never decreases. The article ids inside the answers
(vocab/sanctions/deemings "src" and "id") give the anchors: the longest non-decreasing chain of offsets. An id of
a cited article does not fit the chain. The rebuilt plan can also differ by local reordering, so the article found by
position is checked against the answer's norm slots (13's validator requires them to be exactly the article's).
"""
from __future__ import annotations

import bisect
import copy
import csv
import datetime as dt
import importlib.util
import json
import re
import shutil
import threading
from collections import Counter, defaultdict
from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass, field
from pathlib import Path

from lawlean.llm.claude import results_from_file
from lawlean.llmops.runs import ROOT
from lawlean.platform import interrupt, log, progress

RESULT_DAYS = 29        # results stay downloadable this long after a batch was created
CID = re.compile(r"^r(\d+)_(\d+)$")
UID = re.compile(r"\b([A-Z]\d+)\.(A\d+(?:_\d+)?)")
SHORT = re.compile(r"^(A\d+(?:_\d+)?)")
REPLAY_MAX = 5000       # replay (re-validation, to predict retry lists) only for runs with at most this many answers:
                        # its prediction must match every anchor, which a large run does not
RETRIES = 2             # 13_sym_run --retries default; a run with later rounds used at least that many (assign)
REQUEST_ERRORS = ("errored", "expired", "canceled")


# ---------------------------------------------------------------- list / fetch
def _time(s) -> dt.datetime | None:
    if not s:
        return None
    t = s if isinstance(s, dt.datetime) else dt.datetime.fromisoformat(str(s).replace("Z", "+00:00"))
    return t if t.tzinfo else t.replace(tzinfo=dt.timezone.utc)


def describe(batch: dict) -> dict:
    """API batch object (dict) → the fields we report."""
    created = _time(batch.get("created_at"))
    ended = _time(batch.get("ended_at"))
    exp = created + dt.timedelta(days=RESULT_DAYS) if created else None
    return {"id": batch["id"], "created_at": created.isoformat() if created else "",
            "status": batch.get("processing_status", ""), "request_counts": batch.get("request_counts") or {},
            "ended_at": ended.isoformat() if ended else "",
            "results_expire_at": exp.isoformat() if exp else "",
            "archived": bool(batch.get("archived_at"))}


def list_batches(client, since: str = "", tick=None) -> list[dict]:
    """client: an anthropic.Anthropic (iterating the page object follows all pages). since: ISO date/time."""
    lo = _time(since) if since else None
    out = []
    for b in client.messages.batches.list(limit=100):
        if tick:
            tick()
        d = describe(b if isinstance(b, dict) else b.to_dict(mode="json"))
        if lo and _time(d["created_at"]) < lo:
            continue
        out.append(d)
    return sorted(out, key=lambda d: d["created_at"])


class _Cancelled(Exception):
    pass


def _permanent(e: Exception) -> bool:
    """A client error that another try will not fix (408/409/429 are transient)."""
    code = getattr(e, "status_code", None)
    return isinstance(code, int) and 400 <= code < 500 and code not in (408, 409, 429)


def _write_atomic(p: Path, text: str) -> None:
    tmp = p.with_name(p.name + ".part")
    tmp.write_text(text, encoding="utf-8")
    tmp.replace(p)


def fetch_all(client, download, rd: Path, since: str = "", say=print, workers: int = 4, intr=None,
              retries: int = 3, backoff: float = 2.0, on_start=None) -> dict:
    """download(batch_id, path, tick) writes the raw result lines, atomically, calling tick() per result.
    Existing files are kept. Downloads run in `workers` threads. intr (platform.interrupt.Interrupt): after the
    1st Ctrl-C no new download starts, after the 2nd the running ones are aborted."""
    intr = intr or interrupt.Interrupt()
    stats = {"downloaded": 0, "present": 0, "not_ended": 0, "gone": 0, "failed": 0, "cancelled": 0}
    listing = log.Bar(None, "listing batches", "batch")
    try:
        batches = list_batches(client, since, tick=lambda: listing.update(1))
    finally:
        listing.close()
    rd.mkdir(parents=True, exist_ok=True)
    _write_atomic(rd / "batches.json", json.dumps(batches, ensure_ascii=False, indent=1))
    todo = []
    for d in batches:
        p = rd / "batches" / f"{d['id']}.jsonl"
        if p.exists():
            stats["present"] += 1
        elif d["status"] != "ended":
            stats["not_ended"] += 1
            say(f"{d['id']}: {d['status']}, skipped")
        elif d["archived"]:
            stats["gone"] += 1
            say(f"{d['id']}: results expired")
        else:
            todo.append((d, p))
    if not todo:
        return stats
    if on_start:
        on_start()

    total = sum(sum(v or 0 for v in d["request_counts"].values()) for d, _ in todo)
    done_bar = log.Bar(len(todo), "batches", "batch")
    results_bar = log.Bar(total or None, "results", "res")
    lock = threading.Lock()

    def one(bid: str, p: Path) -> None:
        for attempt in range(retries + 1):
            got = 0

            def tick() -> None:
                nonlocal got
                if intr.abandon.is_set():
                    raise _Cancelled
                got += 1
                with lock:
                    results_bar.update(1)

            if intr.stop.is_set():
                raise _Cancelled
            try:
                download(bid, p, tick)
                return
            except _Cancelled:
                raise
            except Exception as e:  # noqa: BLE001
                with lock:
                    results_bar.update(-got)
                if attempt == retries or _permanent(e):
                    raise
                say(f"{bid}: {e} — retry {attempt + 1}/{retries}")
                if intr.stop.wait(backoff * 2 ** attempt):
                    raise _Cancelled from None

    ex = ThreadPoolExecutor(max_workers=max(1, workers))
    finished = 0
    try:
        futs = {ex.submit(one, d["id"], p): (d["id"], p) for d, p in todo}
        for f in interrupt.completed(futs, intr):
            bid, p = futs[f]
            try:
                f.result()
                stats["downloaded"] += 1
                say(f"{bid}: → {p}")
            except _Cancelled:
                continue
            except Exception as e:  # noqa: BLE001 — one batch never stops the others
                stats["failed"] += 1
                say(f"{bid}: failed {e}")
            finished += 1
            done_bar.update(1)
    finally:
        interrupt.shutdown(ex, intr)
        results_bar.close()
        done_bar.close()
    stats["cancelled"] = len(todo) - finished
    return stats


# ---------------------------------------------------------------- plan
def sym_run_module():
    spec = importlib.util.spec_from_file_location("sym_run", ROOT / "scripts" / "13_sym_run.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)  # type: ignore[union-attr]
    return mod


@dataclass
class Config:
    """One original 13_sym_run run whose plan is regenerated."""
    name: str
    kinds: str = ""
    exclude_kinds: str = ""
    scope: str = "all"
    max_articles: int = 0
    per_base: int = 60
    per_hub: int = 8
    seed_from: str = ""

    def flags(self) -> list[str]:
        f = ["--scope", self.scope, "--per-base", str(self.per_base), "--per-hub", str(self.per_hub)]
        for opt, v in (("--kinds", self.kinds), ("--exclude-kinds", self.exclude_kinds),
                       ("--max-articles", self.max_articles)):
            if v:
                f += [opt, str(v)]
        return f


DEFAULT_CONFIGS = [Config("haiku_laws", kinds="법률,헌법"),
                   Config("haiku_rest", exclude_kinds="법률,헌법", seed_from="haiku_laws")]


def make_plan(sym, store, out: Path, c: Config) -> list[tuple[str, str, str]]:
    n = c.max_articles or (10 ** 7 if c.scope == "all" else 20000)

    def split(s):
        return {k.strip() for k in s.split(",") if k.strip()} or None
    return sym.make_plan(store, out, n, c.per_base, c.per_hub, split(c.kinds), c.scope, split(c.exclude_kinds))


def plan_text(plan: list) -> str:
    return "article\tlaw\tgroup\n" + "".join("\t".join(r) + "\n" for r in plan)


# ---------------------------------------------------------------- evidence
def evidence(answer: dict | None) -> tuple[Counter, set]:
    """(full article uids, short article ids) named by the answer itself."""
    full, short = Counter(), set()
    if not isinstance(answer, dict):
        return full, short
    for coll in ("vocab", "sanctions", "deemings"):
        rows = answer.get(coll)
        for v in rows if isinstance(rows, list) else []:
            if not isinstance(v, dict):
                continue
            m = UID.search(str(v.get("src") or ""))
            if m:
                full[f"{m.group(1)}.{m.group(2)}"] += 1
            if coll != "vocab":
                m = SHORT.match(str(v.get("id") or ""))
                if m:
                    short.add(m.group(1))
    return full, short


def check_evidence(key: str, answer: dict | None) -> str:
    """confirmed (article named) / conflict (only other articles named) / none."""
    full, short = evidence(answer)
    if full:
        return "confirmed" if key in full else "conflict"
    if short:
        return "confirmed" if key.split(".", 1)[1] in short else "conflict"
    return "none"


@dataclass
class Item:
    batch: str
    cid: str
    rnd: int
    index: int
    parsed: dict | None
    meta: dict
    error: str
    key: str = ""
    how: str = "unmapped"       # confirmed | index | evidence | unmapped
    mismatch: str = ""          # what disagreed with the index mapping
    run: str = ""


def load_batches(d: Path) -> tuple[dict[str, list[Item]], dict[str, int]]:
    """{batch id: items} for 13_sym_run batches; {batch id: rows} for batches with other custom_ids."""
    mine, other = {}, {}
    for p in sorted(Path(d).glob("*.jsonl")):
        items, foreign = [], 0
        for cid, parsed, meta, err in results_from_file(p, "claude-haiku-5-5"):
            m = CID.match(cid)
            if m:
                if parsed is not None and not isinstance(parsed, dict):
                    parsed, err = None, "answer is not a JSON object"
                items.append(Item(p.stem, cid, int(m.group(1)), int(m.group(2)), parsed, meta, err))
            else:
                foreign += 1
        if foreign:
            other[p.stem] = foreign
        if items:
            mine[p.stem] = items
    return mine, other


def score(items: list[Item], cand: list) -> float:
    """Share of checkable answers that agree with cand[index] (0 when none is checkable)."""
    ok = n = 0
    for it in items:
        full, short = evidence(it.parsed)
        if full or short:
            n += 1
            ok += it.index < len(cand) and check_evidence(cand[it.index], it.parsed) == "confirmed"
    return ok / n if n else 0.0


def plan_share(items: list[Item], keys) -> float:
    """Share of answers with a full article id whose id is in keys."""
    hit = n = 0
    for it in items:
        full = evidence(it.parsed)[0]
        if full:
            n += 1
            hit += any(k in keys for k in full)
    return hit / n if n else 0.0


def anchors(items: list[Item], pos: dict) -> dict[int, int]:
    """{index: plan position - index} on the longest chain of answer ids whose offsets never decrease.
    items: one submitted list (distinct indexes)."""
    seq = []
    for it in sorted(items, key=lambda i: i.index):
        named = {pos[k] - it.index for k in evidence(it.parsed)[0] if k in pos and pos[k] >= it.index}
        seq += [(it.index, off) for off in sorted(named, reverse=True)]   # descending: one per item in a chain
    tails, ends, prev = [], [], []
    for n, (_, off) in enumerate(seq):
        j = bisect.bisect_right(tails, off)
        prev.append(ends[j - 1] if j else -1)
        if j == len(tails):
            tails.append(off)
            ends.append(n)
        else:
            tails[j], ends[j] = off, n
    out, n = {}, ends[-1] if ends else -1
    while n >= 0:
        out[seq[n][0]] = seq[n][1]
        n = prev[n]
    return out


def align(items: list[Item], cand: list, run: str, slots_of, split_slots_of=None) -> None:
    """Assign an article to every item of one submitted list (all its batches). cand = the plan keys; custom_id
    indexes point into a subsequence of them. An item between anchors with different offsets stays unmapped
    unless exactly one article it names lies in between. Then the slots: if the article at the position does not
    have the answer's norm slots and exactly one named article does, that one is taken; if both have them and the
    answer does not name the position's article, the item stays unmapped. slots_of(key) → the article's slot ids;
    split_slots_of(key) → the same with the lettered slots, used for an answer that has such an id."""
    pos = {k: i for i, k in enumerate(cand)}
    anc = anchors(items, pos)
    at = sorted(anc)
    top = len(cand) - 1 - max((i.index for i in items), default=0)      # largest possible offset
    for it in items:
        it.run = run
        full, short = evidence(it.parsed)
        j = bisect.bisect_left(at, it.index)
        if it.index in anc:
            it.key, it.how = cand[it.index + anc[it.index]], "confirmed"
        else:
            lo = anc[at[j - 1]] if j else 0
            hi = anc[at[j]] if j < len(at) else max(lo, top)
            if lo == hi and 0 <= it.index + lo < len(cand):
                it.key = cand[it.index + lo]
                it.how = "confirmed" if check_evidence(it.key, it.parsed) == "confirmed" else "index"
            else:
                named = [k for k in cand[it.index + lo:it.index + hi + 1]
                         if check_evidence(k, it.parsed) == "confirmed"] if full or short else []
                if len(named) == 1:
                    it.key, it.how = named[0], "evidence"
        if not it.key:
            continue
        norms = it.parsed.get("norms") if it.parsed is not None else None
        got = [n.get("slot") for n in norms if isinstance(n, dict)] if isinstance(norms, list) else []
        want = split_slots_of if split_slots_of and any(str(i)[-1:].isalpha() for i in got if i) else slots_of
        if it.parsed is not None:
            fits = [k for k in full if k in pos and k != it.key and want(k) == got]
            if want(it.key) != got:
                if len(fits) == 1:
                    it.key, it.how = fits[0], "evidence"
            elif fits and check_evidence(it.key, it.parsed) == "conflict":
                it.mismatch = f"index says {it.key}, answer names {', '.join(full)}; both have these slots"
                it.key, it.how = "", "unmapped"
                continue
        if check_evidence(it.key, it.parsed) == "conflict":
            it.mismatch = f"index says {it.key}, answer names {', '.join(full) or ', '.join(sorted(short))}"
        elif it.how == "index" and it.parsed is not None and want(it.key) != got:
            it.mismatch = f"slots: answer {len(got)}, article {len(want(it.key))}"


def submitted_lists(batches: list[list[Item]]) -> list[list[Item]]:
    """Batches (in creation order) → the lists they were cut from: same round and disjoint indexes. A directory
    started again (a smoke test, then the full run) numbers its rounds from 0 again."""
    lists: list[tuple[int, set, list]] = []
    for items in batches:
        idx = {i.index for i in items}
        for rnd, seen, out in reversed(lists):
            if rnd == items[0].rnd and not seen & idx:
                seen |= idx
                out += items
                break
        else:
            lists.append((items[0].rnd, idx, list(items)))
    return [out for _, _, out in lists]


# ---------------------------------------------------------------- replay (which articles each retry round held)
@dataclass
class Replay:
    """Re-run the validation of 13_sym_run's judge in order, to predict the next round's submit list."""
    sym: object
    store: object
    group_of: object
    base_vocab: list
    state: dict = field(default_factory=lambda: defaultdict(
        lambda: {"vocab": [], "norms": [], "sanctions": [], "deemings": []}))
    arts: dict = field(default_factory=dict)
    carries: dict = field(default_factory=dict)
    retries: int = RETRIES

    def article(self, key: str):
        law = key.split(".")[0]
        if law not in self.arts:
            self.arts[law] = dict(self.store.articles(law))
        return law, self.arts[law][key]

    def slots(self, key: str, got=(), answer: dict | None = None) -> list:
        """The slots of one article; `got` = the slot ids of the answer at hand, which say how it was split."""
        law, art = self.article(key)
        mod = self.sym.slots_mod
        kw = mod.segmentation(answer if answer is not None else {"norms": [{"slot": i} for i in got]})
        return mod.article_slots(self.store.base(law), art, **kw)

    def round(self, items: list[Item], order: dict) -> list[str]:
        """Validate one round's mapped answers in plan order; return the keys 13 would submit next."""
        snap = {g: list(s["vocab"]) for g, s in self.state.items()}      # requests are built before validation
        nxt = set()
        for it in sorted((i for i in items if i.key), key=lambda i: order[i.key]):
            if it.parsed is None:
                if it.error.startswith(REQUEST_ERRORS):
                    self.carries[it.key] = self.carries.get(it.key, 0) + 1
                    if self.carries[it.key] <= 2:
                        nxt.add(it.key)
                elif it.rnd < self.retries and not it.error.startswith("refusal"):
                    nxt.add(it.key)
                continue
            if not self._judge(it, snap) and it.rnd < self.retries:
                nxt.add(it.key)
        return sorted(nxt, key=order.__getitem__)

    def _judge(self, it: Item, snap: dict) -> bool:
        law, art = self.article(it.key)
        g = self.group_of(law)
        st = self.state[g]
        text = art.get("text", "") + json.dumps(art.get("children", []), ensure_ascii=False)
        own = snap.get(g, [])[-600:]
        names = {v["name"] for v in own}
        flat = re.sub(r"\s", "", text)
        lex = own + [b for b in self.base_vocab if b["_surface"] in flat and b["name"] not in names][:60]
        ans = copy.deepcopy(it.parsed)
        known = {v["name"] for v in st["vocab"]} | {b["name"] for b in lex}
        have = {v["name"] for v in st["vocab"]}
        used = [b for b in lex if b.get("_base") and b["name"] not in have]
        plain = [{k: v for k, v in b.items() if not k.startswith("_")} for b in used]
        try:
            ans["vocab"] = [v for v in ans.get("vocab") or [] if not (isinstance(v, dict) and v.get("name") in known)]
            got = [n.get("slot") for n in ans.get("norms") or [] if isinstance(n, dict)]
            doc, errs = self.sym.trial.check(ans, it.key, self.slots(it.key, got, ans), st["vocab"] + plain, law,
                                             {k: st[k] for k in ("norms", "sanctions", "deemings")})
        except Exception:  # noqa: BLE001 — a malformed answer is a failed try
            return False
        if errs:
            return False
        dumped = json.dumps(ans, ensure_ascii=False)
        ns, nd = len(st["sanctions"]), len(st["deemings"])
        st["vocab"] += [b for b in plain if b["name"] in dumped] + doc["_new_vocab"]
        st["norms"] += doc["_norms"]
        st["sanctions"] += doc["sanctions"][ns:]
        st["deemings"] += doc["deemings"][nd:]
        return True


# ---------------------------------------------------------------- recover
def assign(batches: dict[str, list[Item]], configs: list[Config], plans: dict, make_replay,
           created: dict | None = None) -> None:
    """Map every batch to a run and every item to an article (in place). created: {batch id: creation time}."""
    orders = {c.name: {k: i for i, (k, _, _) in enumerate(plans[c.name])} for c in configs}
    lists = {c.name: [k for k, _, _ in plans[c.name]] for c in configs}
    mine: dict[str, list] = defaultdict(list)
    for bid in sorted(batches, key=lambda b: ((created or {}).get(b, ""), b)):
        items = batches[bid]
        s, share, name = max((score(items, lists[n]), plan_share(items, orders[n]), n) for n in lists)
        if s >= 0.5 or share >= 0.5:
            mine[name].append(items)

    for c in configs:       # config order: a seeded run needs the earlier run replayed first
        r = make_replay(c.name)
        groups = submitted_lists(mine.get(c.name, []))
        for g in groups:
            align(g, lists[c.name], c.name, lambda k: [s["slot"] for s in r.slots(k)],
                  lambda k: [s["slot"] for s in r.slots(k, ["N1b"])])
        done = [it for g in groups for it in g]
        last = max((it.rnd for it in done if not it.key), default=0)
        if not last or len(done) > REPLAY_MAX:
            continue
        r.retries = max(RETRIES, max(it.rnd for it in done))
        for rnd in range(1, last + 1):
            nxt = r.round([it for it in done if it.rnd == rnd - 1], orders[c.name])
            for g in groups:
                open_ = [it for it in g if not it.key] if g[0].rnd == rnd else []
                held = [it for it in g if it.how == "confirmed"]
                if open_ and held and max(it.index for it in g) < len(nxt) and all(nxt[i.index] == i.key for i in held):
                    for it in open_:                    # the predicted list is the submitted one
                        it.key, it.how = nxt[it.index], "index"


# ---------------------------------------------------------------- answers.jsonl / batch_state.json
def rows_for(items: list[Item], plan: list) -> list[dict]:
    """answers.jsonl rows (the --recheck input). Keys are ordered by (round of their last answer, plan position),
    which is the order the original run validated them in."""
    info = {k: (law, g) for k, law, g in plan}
    pos = {k: i for i, (k, _, _) in enumerate(plan)}
    by_key: dict[str, list[Item]] = defaultdict(list)
    for it in items:
        if it.key:
            by_key[it.key].append(it)
    rows = []
    for key in sorted(by_key, key=lambda k: (max(i.rnd for i in by_key[k]), pos[k])):
        tries = sorted(by_key[key], key=lambda i: (i.rnd, i.batch, i.index))
        law, g = info[key]
        for n, it in enumerate(tries):
            failed_request = it.parsed is None and it.error.startswith(REQUEST_ERRORS)
            row = {"key": key, "law": law, "group": g, "try": it.rnd + 1, "ok": False,
                   "errors": [it.error] if it.error else [], "final": n == len(tries) - 1 and not failed_request,
                   "bcid": f"{it.rnd}:{it.cid}", "model": it.meta.get("model"), "out_tok": it.meta.get("output_tokens"),
                   "endpoint": it.meta.get("endpoint"), "recovered": it.how}
            if it.parsed is not None:
                row["answer"] = it.parsed
            rows.append(row)
    return rows


def state_for(items: list[Item], created: dict) -> dict:
    """batch_state.json as 13_sym_run would have left it (read by 17 and 18)."""
    rounds: dict[int, dict] = {}
    for it in sorted(items, key=lambda i: (i.rnd, i.batch, i.index)):
        r = rounds.setdefault(it.rnd, {"round": it.rnd, "ids": [], "items": {}, "collected": True, "est_usd": 0.0,
                                       "spent_usd": 0.0, "submitted": created.get(it.batch, "")})
        if it.batch not in r["ids"]:
            r["ids"].append(it.batch)
        r["spent_usd"] += it.meta.get("cost") or 0.0
        if it.key:
            r["items"][it.cid] = {"key": it.key, "attempt": it.rnd, "carries": 0}
    out = [rounds[k] for k in sorted(rounds)]
    for r in out:
        r["spent_usd"] = round(r["spent_usd"], 4)
    return {"rounds": out, "spent_usd": round(sum(r["spent_usd"] for r in out), 4)}


def report(batches: dict, other: dict, configs: list[Config], plans: dict) -> str:
    items = [it for v in batches.values() for it in v]
    how = Counter(it.how for it in items)
    mapped = len(items) - how["unmapped"]
    conflicts = [it for it in items if it.mismatch.startswith("index says")]
    slotm = [it for it in items if it.mismatch.startswith("slots")]
    dup = [k for k, n in Counter((it.run, it.rnd, it.key) for it in items if it.key).items() if n > 1]
    md = ["# Batch recovery report", "",
          f"- batches: {len(batches)}, answers: {len(items)}",
          f"- mapping rate: **{mapped}/{len(items)} ({mapped / max(1, len(items)):.1%})**",
          f"- confirmed by ids in the answer: {how['confirmed']}, by index only: {how['index']}, "
          f"by ids inside an index gap: {how['evidence']}, unmapped: {how['unmapped']}",
          f"- mismatch count (answer names another article than the index): **{len(conflicts)}**",
          f"- index-only answers whose norm count differs from the article's slots: {len(slotm)}",
          f"- same article twice in one round: {len(dup)}",
          f"- batches with other custom_ids (not 13_sym_run): {len(other)}", "",
          "## Runs", "", "| run | plan articles | batches | answers | mapped |", "|---|---:|---:|---:|---:|"]
    for c in configs:
        mine = [it for it in items if it.run == c.name]
        md.append(f"| {c.name} | {len(plans[c.name])} | {len({it.batch for it in mine})} | {len(mine)} | "
                  f"{sum(1 for it in mine if it.key)} |")
    loose = sorted({it.batch for it in items if not it.run})
    if loose:
        md += ["", "Batches not assigned to any run: " + ", ".join(loose)]
    md += ["", "## Mismatches (up to 200; all in mismatches.tsv)", ""]
    md += [f"- {it.batch} {it.cid}: {it.mismatch} → used {it.key or 'nothing'}" for it in conflicts[:200]]
    return "\n".join(md) + "\n"


def recover(batch_dir: Path, rd: Path, out: Path, configs: list[Config] | None = None, say=print) -> dict:
    """Write rd/sym_run/<run>/{plan.tsv, answers.jsonl, batch_state.json, batches/}, rd/recover_report.md and
    rd/mismatches.tsv. → {run name: directory}."""
    configs = configs or DEFAULT_CONFIGS
    progress.phase("reading batches", unit="batch")
    batches, other = load_batches(batch_dir)
    if not batches:
        raise SystemExit(f"no 13_sym_run results in {batch_dir}")
    sym = sym_run_module()
    store = sym.Store(out)
    say("building plans …")
    progress.phase("building plans", total=len(configs), unit="run")
    plans = {}
    for c in configs:
        plans[c.name] = make_plan(sym, store, out, c)
        progress.update(done=len(plans), force=True)
    with (out / "law_nodes.csv").open(encoding="utf-8") as fh:
        parent = {r["id"]: r.get("parent") or "" for r in csv.DictReader(fh)}

    def group_of(law):
        return parent.get(law) or law
    base_vocab = sym.load_base_vocab()
    pipa = json.loads(sym.PIPA_LEX.read_text(encoding="utf-8")) if sym.PIPA_LEX.exists() else {"vocab": []}
    replays: dict[str, Replay] = {}

    def make_replay(name: str) -> Replay:
        r = Replay(sym, store, group_of, base_vocab)
        r.state["L011357"]["vocab"] = list(pipa["vocab"])
        for seed in next(c for c in configs if c.name == name).seed_from.split(","):
            if seed in replays:
                for g, s in replays[seed].state.items():
                    have = {v["name"] for v in r.state[g]["vocab"]}
                    r.state[g]["vocab"] += [v for v in s["vocab"] if v["name"] not in have]
        replays[name] = r
        return r

    created = {}
    meta_p = batch_dir.parent / "batches.json"
    if meta_p.exists():
        created = {b["id"]: b["created_at"] for b in json.loads(meta_p.read_text(encoding="utf-8"))}
    say("mapping …")
    progress.phase("mapping", unit="batch", total=len(batches))
    assign(batches, configs, plans, make_replay, created)
    runs = {}
    for c in configs:
        mine = [it for v in batches.values() for it in v if it.run == c.name]
        if not mine:
            continue
        od = rd / "sym_run" / c.name
        (od / "batches").mkdir(parents=True, exist_ok=True)
        for b in sorted({it.batch for it in mine}):
            shutil.copyfile(batch_dir / f"{b}.jsonl", od / "batches" / f"{b}.jsonl")
        (od / "plan.tsv").write_text(plan_text(plans[c.name]), encoding="utf-8", newline="\n")
        with (od / "answers.jsonl").open("w", encoding="utf-8") as fh:
            for row in rows_for(mine, plans[c.name]):
                fh.write(json.dumps(row, ensure_ascii=False) + "\n")
        (od / "batch_state.json").write_text(json.dumps(state_for(mine, created), ensure_ascii=False), encoding="utf-8")
        runs[c.name] = od
    rd.mkdir(parents=True, exist_ok=True)
    (rd / "recover_report.md").write_text(report(batches, other, configs, plans), encoding="utf-8")
    with (rd / "mismatches.tsv").open("w", encoding="utf-8") as fh:
        fh.write("batch\tcustom_id\trun\tused\thow\tmismatch\n")
        for v in batches.values():
            for it in v:
                if it.mismatch or it.how == "unmapped":
                    fh.write("\t".join((it.batch, it.cid, it.run, it.key, it.how, it.mismatch)) + "\n")
    return runs
