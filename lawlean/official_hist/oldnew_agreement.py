# SPDX-License-Identifier: Apache-2.0
"""B7: our history diff against the official old/new tables (wave 17).

`oldAndNew/<MST>.json` is law.go.kr's 신구조문 대비표 of the latest amendment of a law: old and new article lists, with the
serials of both versions. Our side is the legalize-kr git history (lawlean.corpus.history): one commit per amendment, the commit
date is the 공포일, the file's frontmatter has the 법령MST. For each law:

  1. find the commit of the new version (same date, same 법령MST) and the commit before it,
  2. the articles whose text differs between the two commits (ours) against the articles the official table shows as changed
     (pairs that are not unchanged, spacing or punctuation only; lawlean.official_net.amend_content),
  3. compare the two sets: agree, ours has more, the table has more, or both differ.

Laws that cannot be compared are classed by why: not in the pin, the amendment is newer than the pin, the commit with that MST is
not there, no earlier commit. Rows are review candidates, not errors: the official table lists what the drafters chose to show.
"""
from __future__ import annotations

import re
import subprocess
from collections import Counter, defaultdict
from pathlib import Path

from lawlean.corpus.history import History
from lawlean.corpus.ids import normalize_title
from lawlean.official_net.amend_content import RE_HEAD, RE_PUNCT, RE_TAG, classify, clean, excerpts, pair_lists
from lawlean.quality import dates

from . import common
from .common import Stats, C, Board, Cache, MissingData, Reader, Result, bar, digits, emit

CLASSES = {
    "agree": ("the same articles changed in our diff and in the table", "우리 차이와 대비표가 같은 조문을 바꿈"),
    "ours_more": ("our diff changes articles the table does not show", "우리 차이에만 있는 조문이 있음"),
    "official_more": ("the table shows articles our diff does not change", "대비표에만 있는 조문이 있음"),
    "differ": ("each side has articles the other lacks", "서로 다른 조문이 양쪽에 있음"),
    "not_in_pin": ("the law is not in the pinned legalize-kr history", "고정 말뭉치 이력에 법령이 없음"),
    "version_not_in_pin": ("no commit on the promulgation date: the amendment is newer than the pin or missing", "공포일의 커밋이 없음"),
    "version_mismatch": ("a commit on that date has another 법령MST", "그 날짜 커밋의 법령MST가 다름"),
    "no_previous_version": ("the commit is the first of the file: nothing to diff against", "첫 커밋이라 비교할 이전 판본이 없음"),
    "no_comparison": ("the answer has no old/new article lists", "신구조문 목록이 없음"),
}
COMPARED = ("agree", "ours_more", "official_more", "differ")
MAX_DISAGREEMENTS = 25                        # article rows kept per law
RE_LABEL = re.compile(r"제(\d+)조(?:의(\d+))?")
RE_SAME = re.compile(r"\(\s*현행과\s*같음\s*\)")           # the new side says "unchanged", also after an article heading
RE_SKIP = re.compile(r"\(\s*생\s*략\s*\)")


def label_key(label: str) -> str:
    m = RE_LABEL.fullmatch(label or "")
    return (f"{m[1]}_{m[2]}" if m[2] else m[1]) if m else ""


def official_changes(old: list[str], new: list[str]) -> tuple[dict[str, tuple[str, str]], int, int]:
    """({article key: (old excerpt, new excerpt)} of the changed pairs, unlabelled changed pairs, pairs)."""
    out: dict[str, tuple[str, str]] = {}
    label, unlabelled, pairs = "", 0, 0
    for k in range(max(len(old), len(new))):
        o, n = (old[k] if k < len(old) else ""), (new[k] if k < len(new) else "")
        pairs += 1
        m = RE_HEAD.match(n) or RE_HEAD.match(o)
        label = m[1] if m else label
        if classify(o, n) in ("unchanged", "wording_format") or RE_SAME.search(n) or (RE_SKIP.search(o) and RE_SKIP.search(n)):
            continue
        key = label_key(label)
        if not key:
            unlabelled += 1
            continue
        old_ex, new_ex = excerpts(o, n)
        prev = out.get(key)
        out[key] = (prev[0] or old_ex, prev[1] or new_ex) if prev else (old_ex, new_ex)
    return out, unlabelled, pairs


def own_articles(doc: dict) -> dict[str, str]:
    """{article key: normalised text of the article and everything below it} of a parsed legalize-kr file."""
    out: dict[str, list[str]] = {}

    def walk(node: dict, key: str) -> None:
        if not node.get("deleted") and node.get("text"):
            out[key].append(node["text"])
        for c in node.get("children") or ():
            walk(c, key)
    for a in doc.get("articles") or ():
        if a.get("kind") != "article":
            continue
        key = f"{a['num']}_{a['branch']}" if a.get("branch") else str(a["num"])
        out.setdefault(key, [])
        walk(a, key)
    return {k: RE_PUNCT.sub("", RE_TAG.sub("", common.RE_NOTE.sub("", "".join(v)))) for k, v in out.items()}


_HIST: dict = {}


def history() -> History:
    st = common.state()
    key = (st["git_dir"], st["log_cache"])
    if key not in _HIST:
        _HIST.clear()
        _HIST[key] = History(Path(st["git_dir"]), Path(st["log_cache"]))
    return _HIST[key]


def dash(d: str) -> str:
    d = digits(d)
    return f"{d[:4]}-{d[4:6]}-{d[6:8]}" if len(d) == 8 else ""


def compare_one(rel: str) -> tuple:
    """Worker: one old/new answer against the git history."""
    rd = Reader()
    doc = rd.load(rel)
    st = common.state()
    scope = common.Scope(st["laws"])
    old, new, oi, ni = pair_lists(doc) if doc else ([], [], {}, {})
    law_id = str(ni.get("법령ID") or oi.get("법령ID") or "")
    title = str(ni.get("법령명") or oi.get("법령명") or "")
    row = {"uid": "L" + law_id.zfill(6) if law_id else "", "title": title, "kind": str(ni.get("법종구분") or ""),
           "amendment": str(ni.get("제개정구분명", "")), "promulgated": digits(ni.get("공포일자")),
           "effective": digits(ni.get("시행일자")), "new_mst": str(ni.get("법령일련번호") or rel.split("/")[-1][:-5]),
           "old_mst": str(oi.get("법령일련번호") or ""), "pairs": 0, "official_changed": None, "ours_changed": None,
           "both": None, "jaccard": None, "old_mst_match": None, "unlabelled_changed_pairs": 0, "path": "", "class": ""}
    if doc is not None and law_id and not scope.has(row["uid"], law_id, title):
        return rd.done(None)
    if doc is None or (not old and not new) or not law_id:
        row["class"] = "no_comparison"
        return rd.done({"row": row, "disagreements": []})
    official, unlabelled, pairs = official_changes(old, new)
    row.update({"pairs": pairs, "official_changed": len(official), "unlabelled_changed_pairs": unlabelled})
    h = history()
    paths = sorted(h.find_paths(title))
    if not paths:
        row["class"] = "not_in_pin"
        return rd.done({"row": row, "disagreements": []})
    day, found, same_day = dash(row["promulgated"]), None, False
    for path in paths:
        chain = h.by_path[path]
        for i, (d, commit, _) in enumerate(chain):
            if d != day:
                continue
            same_day = True
            meta = (h.materialize(commit, path) or {}).get("meta", {})
            if str(meta.get("법령MST", "")) == row["new_mst"]:
                found = (path, i)
                break
        if found:
            break
    if not found:
        row["class"] = "version_mismatch" if same_day else "version_not_in_pin"
        return rd.done({"row": row, "disagreements": []})
    path, i = found
    row["path"] = path
    if i == 0:
        row["class"] = "no_previous_version"
        return rd.done({"row": row, "disagreements": []})
    chain = h.by_path[path]
    new_doc, old_doc = h.materialize(chain[i][1], path), h.materialize(chain[i - 1][1], path)
    if not new_doc or not old_doc:
        row["class"] = "no_previous_version"
        return rd.done({"row": row, "disagreements": []})
    row["old_mst_match"] = str(old_doc["meta"].get("법령MST", "")) == row["old_mst"]
    a_new, a_old = own_articles(new_doc), own_articles(old_doc)
    ours = {k for k in a_new.keys() | a_old.keys() if a_new.get(k, "") != a_old.get(k, "")}
    mine, theirs = ours, set(official)
    both = mine & theirs
    row.update({"ours_changed": len(mine), "both": len(both),
                "jaccard": round(len(both) / len(mine | theirs), 4) if mine | theirs else 1.0})
    row["class"] = ("agree" if mine == theirs else "differ" if mine - theirs and theirs - mine
                    else "ours_more" if mine - theirs else "official_more")
    dis = []
    for key in sorted(mine ^ theirs, key=lambda k: [int(x) for x in k.split("_")])[:MAX_DISAGREEMENTS]:
        o_old, o_new = official.get(key, ("", ""))
        dis.append({"uid": row["uid"], "title": title, "new_mst": row["new_mst"], "article": key,
                    "side": "ours_only" if key in mine else "official_only",
                    "ours_old": a_old.get(key, "")[:120], "ours_new": a_new.get(key, "")[:120],
                    "official_old": o_old, "official_new": o_new})
    return rd.done({"row": row, "disagreements": dis})


def oldnew_agreement(a, cache: Cache, board: Board, dest: Path) -> None:
    cfg_data = Path(a.legalize) if getattr(a, "legalize", None) else None
    if cfg_data is None:
        from lawlean.platform import config
        cfg_data = config.load().data / "legalize-kr"
    git = cfg_data / ".git" if (cfg_data / ".git").exists() else cfg_data
    dest = Path(dest)
    dest.mkdir(parents=True, exist_ok=True)
    log_cache = dest / "git_log.tmp"
    board.step("git history")
    hist, why = dates.open_history(git, log_cache)
    if hist is None:
        raise MissingData(why)
    pin = subprocess.run(["git", "--git-dir", str(hist.git_dir), "rev-parse", "HEAD"], capture_output=True, text=True).stdout.strip()
    hist.close()
    files = [f.relative_to(cache.root).as_posix() for f in cache.files("oldAndNew", "*.json")]
    if not files:
        raise MissingData(f"no cached oldAndNew answers in {cache.root}")
    scope = common.Scope(a.laws)
    board.step("oldAndNew", len(files))
    rows, dis, stats = [], [], Stats()
    for res in common.run_units(cache, board, files, compare_one, a.workers, "old/new",
                                {"git_dir": str(hist.git_dir), "log_cache": str(log_cache), "laws": scope.wanted}):
        if res is None:
            continue
        rows.append(res["row"])
        dis += res["disagreements"]
        board.peek(rows, dict(stats))
    try:
        log_cache.unlink()
    except OSError:
        pass
    order = {c: i for i, c in enumerate(CLASSES)}
    rows.sort(key=lambda r: (order[r["class"]], r["uid"], r["new_mst"]))
    cls = Counter(r["class"] for r in rows)
    compared = [r for r in rows if r["class"] in COMPARED]
    stats.update({"answers": len(files), "laws": len(rows), "compared": len(compared), "pin_commit": pin,
                  "agree_pct": round(100 * cls["agree"] / len(compared), 1) if compared else None,
                  "mean_jaccard": round(sum(r["jaccard"] for r in compared) / len(compared), 4) if compared else None,
                  "old_mst_match": sum(1 for r in compared if r["old_mst_match"]),
                  "old_mst_differs": sum(1 for r in compared if r["old_mst_match"] is False),
                  "unlabelled_changed_pairs": sum(r["unlabelled_changed_pairs"] for r in rows),
                  "article_disagreements": len(dis)})
    by_kind: dict[str, Counter] = defaultdict(Counter)
    for r in compared:
        by_kind[r["kind"] or "(none)"][r["class"]] += 1
    kinds = [{"kind": k, "compared": sum(c.values()), **{x: c[x] for x in COMPARED},
              "agree_pct": round(100 * c["agree"] / sum(c.values()), 1)} for k, c in sorted(by_kind.items())]
    buckets = Counter(("1.0" if r["jaccard"] == 1 else "0.75-1" if r["jaccard"] >= .75 else "0.5-0.75" if r["jaccard"] >= .5
                       else "0.25-0.5" if r["jaccard"] >= .25 else "under 0.25") for r in compared)
    order_b = ["1.0", "0.75-1", "0.5-0.75", "0.25-0.5", "under 0.25"]
    res_ = Result("official_oldnew_agreement", "Our history diff against the official old/new tables", "우리 이력 차이와 신구조문 대비표의 비교", CLASSES)
    res_.step("matching", "Why laws could or could not be compared", "비교 가능 여부", [{"class": c, "laws": cls[c]} for c in CLASSES])
    res_.step("per_kind", "Agreement per kind of instrument", "법령 종류별 일치도", kinds)
    res_.step("jaccard", "Distribution of the overlap of the two article sets", "두 조문 집합의 겹침 분포",
              [{"jaccard": b, "laws": buckets.get(b, 0)} for b in order_b])
    emit(res_, a, dest, cache, rows,
         [C("uid", "Law", "law_id", "법령"), C("title", "Title", "text", "법령명"), C("class", "Class", "text", "분류"),
          C("promulgated", "Promulgated", "date", "공포일"), C("ours_changed", "Ours", "int", "우리 변경 조문"),
          C("official_changed", "Table", "int", "대비표 변경 조문"), C("both", "Both", "int", "공통"), C("jaccard", "Jaccard", "number", "자카드"),
          C("old_mst_match", "Old version matches", "bool", "이전 버전 일치")],
         dict(sorted(stats.items())),
         [f"Pin: legalize-kr commit {pin[:8]}. Reads the cached oldAndNew answers (latest amendment per law) and the git history of legalize-kr.",
          "The new version's commit is the one on the 공포일 whose frontmatter 법령MST equals the answer's new serial; the old version is the",
          "  commit before it in the file's history (`old_mst_match` says whether its 법령MST is the table's old serial).",
          "Ours: articles (제N조, 제N조의M) whose text, with everything below, differs between the two commits, after removing amendment notes",
          "  and punctuation. Table: pairs that lawlean.official_net.amend_content does not call unchanged or spacing-only, carried to the last article",
          "  heading seen (`unlabelled_changed_pairs` have none and are not in the set).",
          "Classes compare the two sets; the other classes say why a law was not compared. The table shows what the drafters chose to list, and",
          "  a 전부개정 or an article moved by renumbering differs on both sides, so a difference is a place to look, not an error of either.",
          "article_disagreements.jsonl lists up to 25 articles per law with excerpts of both sides."],
         {"pin_commit": pin, "legalize": "legalize-kr"},
         chart={"title": "Laws per class", "title_ko": "분류별 법령 수", "points": [[c, cls[c]] for c in CLASSES]},
         extra={"per_kind": kinds, "jaccard": [{"jaccard": b, "laws": buckets.get(b, 0)} for b in order_b],
                "article_disagreements": dis},
         charts=[bar("jaccard", "Overlap of the two article sets", "두 조문 집합의 겹침", [[b, buckets.get(b, 0)] for b in order_b], "bar")],
         scope=scope)
