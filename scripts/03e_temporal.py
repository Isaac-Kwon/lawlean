# SPDX-License-Identifier: Apache-2.0
"""Stage 3e: time axis over the version chain (legalize-kr git history). Output: out/temporal/
  drift     references broken by a later amendment: which amendment removed the target, and whether the
            citing law was amended afterwards (drift.csv, drift_summary.md)
  snapshot  --at DATE: versions in force on a date (in_force_<date>.jsonl)
  diff      --at A --at2 B [--law X]: laws (or units of one law) that changed between two dates
Usage: python scripts/03e_temporal.py drift|snapshot|diff --out out --history-git data/legalize-kr.git …  (INSTRUCTIONS §12.2)

[한국어]
3e단계: 시간 축 분석 (legalize-kr git 이력 = 판본 체인). 결과: OUT/temporal/

하위 명령
  drift     개정으로 깨진 참조: 지금 없는 조문을 가리키는 참조(edges 의 dst_missing)마다
            대상 법령의 판본 체인을 거슬러 "그 조문이 마지막으로 있던 판본"과 "없어진 개정"을 찾는다.
            참조하는 쪽 법령이 그 개정 이후 한 번도 개정되지 않았으면 → 개정 누락(drift)
            → temporal/drift.csv, drift_summary.md
  snapshot  --at 2015-07-01: 그 날 유효했던(공포 기준) 법령 판본 목록 → temporal/in_force_<날짜>.jsonl
            (05 Lean 에서 ConsistentAt 를 그 시점 판본들로 검사할 때 입력)
  diff      --at A --at2 B [--law 법령명]: 두 시점 사이 바뀐 법령 목록, --law 면 조문 단위 추가/삭제/변경
            → temporal/diff_<A>_<B>.csv

판본 날짜는 git 커밋 날짜(공포일)다. 시행일이 공포일과 다른 법령은 frontmatter 의 시행일자를 함께 적는다.
1970-01-01 이전 날짜는 git 에서 구분되지 않으므로 그 시기 결과는 ambiguous 로 표시.

사용
  python scripts/03e_temporal.py drift    --out out --history-git data/legalize-kr.git
  python scripts/03e_temporal.py snapshot --out out --history-git data/legalize-kr.git --at 2015-07-01
  python scripts/03e_temporal.py diff     --out out --history-git data/legalize-kr.git --at 2011-03-29 --at2 2023-03-14 --law 개인정보 보호법
"""
from __future__ import annotations

import argparse
import csv
import json
import sys
from collections import Counter, defaultdict
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from lawlean.platform import log, parallel  # noqa: E402
from lawlean.corpus.history import History  # noqa: E402
from lawlean.corpus.ids import make_uid, normalize_title  # noqa: E402
from lawlean.quality import dates  # noqa: E402


def walk(doc_uid: str, node: dict, parts=None):
    p = (parts or []) + [(node["kind"], node["num"], node["branch"])]
    yield make_uid(doc_uid, p), node
    for c in node["children"]:
        yield from walk(doc_uid, c, p)


class Versions:
    """(path, commit) → {상대 uid: 본문}. 상대 uid 는 'A15.P1' 처럼 법령 접두 없이."""

    def __init__(self, hist: History) -> None:
        self.hist, self.cache = hist, {}

    def units(self, path: str, commit: str) -> dict[str, str] | None:
        k = (path, commit)
        if k not in self.cache:
            doc = self.hist.materialize(commit, path)
            if not doc:
                self.cache[k] = None
            else:
                self.cache[k] = {uid[2:]: (n["text"] or "") for a in doc["articles"] for uid, n in walk("X", a)
                                 if not n.get("deleted")}
                self.cache[k]["_meta"] = json.dumps({"시행일자": str(doc["meta"].get("시행일자", "")),
                                                     "법령MST": str(doc["meta"].get("법령MST", ""))})
            if len(self.cache) > 400:
                self.cache.pop(next(iter(self.cache)))
        return self.cache[k]


_H: History | None = None


def _init(git_dir: str, cache: str) -> None:
    global _H
    _H = History(Path(git_dir), Path(cache))


def _scan(job: tuple[str, list[str], int]) -> dict[str, tuple]:
    """One target law: walk its version chain newest → oldest once, parsing each version once,
    until every wanted unit is found. Returns rel → (last_has, removed) (each a chain entry or None)."""
    path, rels, max_versions = job
    chain = _H.by_path[path]
    V = Versions(_H)
    want, found = set(rels), {}
    for i in range(len(chain) - 1, max(-1, len(chain) - 1 - max_versions), -1):
        us = V.units(path, chain[i][1])
        if not us:
            continue
        for r in [r for r in want if r in us]:
            found[r] = (chain[i], chain[i + 1] if i + 1 < len(chain) else None)
            want.discard(r)
        if not want:
            break
        V.cache.clear()
    return found


def drift(args, laws, hist: History) -> None:
    import os
    from concurrent.futures import ProcessPoolExecutor
    miss: dict[str, list[dict]] = defaultdict(list)  # 대상 법령 → 깨진 참조들
    for line in log.lines(args.out / "edges.jsonl", "깨진 참조 모으기"):
        if '"dst_missing"' not in line:
            continue
        e = json.loads(line)
        if e.get("dst_missing"):
            miss[e["dst_missing"].split(".")[0]].append(e)
    rows, stats = [], Counter()
    jobs, order = [], []
    for tlaw, es in sorted(miss.items(), key=lambda kv: -len(kv[1])):
        L = laws.get(tlaw)
        if not L or not hist.by_path.get(L["file"]):
            stats["no_history"] += len(es)
            continue
        rels = sorted({e["dst_missing"].split(".", 1)[1] for e in es if "." in e["dst_missing"]})
        jobs.append((L["file"], rels, args.max_versions))
        order.append((tlaw, es))
    workers = parallel.default_workers(args.workers)
    with ProcessPoolExecutor(workers, initializer=_init,
                             initargs=(str(args.history_git), str(args.out / "history_log.txt"))) as ex:
        results = list(log.track(ex.map(_scan, jobs, chunksize=4), total=len(jobs),
                                 desc=f"판본 체인 거슬러 보기 ({workers} proc)", unit="법령"))
    for (tlaw, es), found in zip(order, results):
        L = laws[tlaw]
        for e in es:
            rel = e["dst_missing"].split(".", 1)[1] if "." in e["dst_missing"] else ""
            last_has, removed = found.get(rel, (None, None))
            S = laws.get(e["src"].split(".")[0], {})
            row = {"src": e["src"], "src_law": S.get("title"), "src_promulgated": S.get("promulgated"),
                   "surface": e.get("surface"), "target_missing": e["dst_missing"], "target_law": L["title"],
                   "last_version_with_target": last_has[0] if last_has else "", "removed_by_date": removed[0] if removed else "",
                   "removed_by": removed[2] if removed else "", "removed_commit": removed[1][:10] if removed else ""}
            if not last_has:
                row["verdict"] = "never_existed_in_chain"  # 처음부터 없던 조문 → 참조 오기 또는 추출 오류
            elif removed and S.get("promulgated") and S["promulgated"] < removed[0]:
                row["verdict"] = "drift_src_not_updated"   # 대상이 바뀐 뒤 참조하는 법령이 안 고쳐짐
            elif removed:
                row["verdict"] = "dangling_after_src_amend"  # 참조하는 법령이 나중에 개정됐는데도 깨짐
            else:
                row["verdict"] = "unknown"
            if removed and removed[0] <= "1970-01-01":
                row["verdict"] += "|ambiguous_pre1970"
            stats[row["verdict"]] += 1
            log.say(3, f"  {e['src']} → {e['dst_missing']}: {row['verdict']} ({row['removed_by_date']} {row['removed_by'][:40]})")
            rows.append(row)
    od = args.out / "temporal"
    od.mkdir(exist_ok=True)
    with (od / "drift.csv").open("w", encoding="utf-8", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=list(rows[0]) if rows else ["src"])
        w.writeheader(); w.writerows(rows)
    by_amend = Counter((r["target_law"], r["removed_by_date"], r["removed_by"]) for r in rows if r["verdict"].startswith("drift"))
    md = ["# 개정으로 깨진 참조 (03e drift)", "", "| 판정 | 건수 |", "|---|---|"] + [f"| {k} | {v:,} |" for k, v in stats.most_common()]
    md += ["", "- drift_src_not_updated: 대상 조문이 개정으로 없어진 뒤, 참조하는 법령이 한 번도 개정되지 않음 (정비 누락 후보)",
           "- dangling_after_src_amend: 참조하는 법령이 그 뒤 개정됐는데도 여전히 옛 번호를 가리킴",
           "- never_existed_in_chain: 최근 판본들에 한 번도 없던 조문 (오기·추출 오류)", "",
           "## 가장 많은 참조를 깨뜨린 개정", ""]
    md += [f"- {d} {law} — {t[:60]}: {n}건" for (law, d, t), n in by_amend.most_common(25)]
    (od / "drift_summary.md").write_text("\n".join(md) + "\n", encoding="utf-8")
    print(json.dumps(stats, ensure_ascii=False), file=sys.stderr)


def snapshot(args, laws, hist: History) -> None:
    od = args.out / "temporal"
    od.mkdir(exist_ok=True)
    n = 0
    with (od / f"in_force_{args.at}.jsonl").open("w", encoding="utf-8") as fh:
        for path in log.track(sorted(hist.by_path), desc=f"{args.at} 판본"):
            c = hist.version_at(path, args.at, "at")
            if not c:
                continue
            ch = hist.by_path[path]
            ent = next(x for x in ch if x[1] == c)
            nxt = [x for x in ch if x[0] > ent[0]]
            fh.write(json.dumps({"path": path, "commit": c, "promulgated": ent[0], "title": ent[2],
                                 "until": nxt[0][0] if nxt else None, "is_head": hist.is_head(path, c),
                                 "ambiguous": ent[0] <= "1970-01-01"}, ensure_ascii=False) + "\n")
            n += 1
    print(f"{args.at}: 판본 {n}개 → {od}/in_force_{args.at}.jsonl", file=sys.stderr)


def diff(args, laws, hist: History) -> None:
    od = args.out / "temporal"
    od.mkdir(exist_ok=True)
    rows = []
    paths = sorted(hist.by_path)
    if args.law:
        want = {normalize_title(x) for x in args.law}
        paths = [l["file"] for l in laws.values() if l["title_norm"] in want or l["uid"] in args.law]
        paths += [p for x in args.law for p in hist.find_paths(x) if p not in paths]
    V = Versions(hist)
    for path in log.track(paths, desc="두 시점 비교"):
        a, b = hist.version_at(path, args.at, "at"), hist.version_at(path, args.at2, "at")
        if a == b:
            continue
        if not args.law:
            rows.append({"path": path, "change": "added" if not a else "removed" if not b else "amended",
                         "from": a[:10] if a else "", "to": b[:10] if b else ""})
            continue
        ua, ub = (V.units(path, a) or {}) if a else {}, (V.units(path, b) or {}) if b else {}
        for k in sorted(set(ua) | set(ub)):
            if k == "_meta":
                continue
            if k not in ua:
                ch = "added"
            elif k not in ub:
                ch = "removed"
            elif ua[k].replace(" ", "") != ub[k].replace(" ", ""):
                ch = "changed"
            else:
                continue
            rows.append({"path": path, "unit": k, "change": ch, "before": ua.get(k, "")[:300], "after": ub.get(k, "")[:300]})
    f = od / f"diff_{args.at}_{args.at2}.csv"
    with f.open("w", encoding="utf-8", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=sorted({k for r in rows for k in r}) or ["path"])
        w.writeheader(); w.writerows(rows)
    print(f"{len(rows)}건 → {f} ({Counter(r['change'] for r in rows)})", file=sys.stderr)


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("cmd", choices=["drift", "snapshot", "diff"])
    ap.add_argument("--out", required=True, type=Path)
    ap.add_argument("--history-git", required=True, type=Path)
    ap.add_argument("--at"); ap.add_argument("--at2")
    ap.add_argument("--law", action="append", default=[])
    ap.add_argument("--max-versions", type=int, default=30, help="drift: how many versions to walk back (거슬러 볼 판본 수)")
    ap.add_argument("--workers", type=int, default=0, help="drift: processes (default min(8, CPUs))")
    log.add_args(ap)
    args = ap.parse_args()
    log.setup(args)
    laws = {l["uid"]: l for l in map(json.loads, (args.out / "laws.jsonl").open(encoding="utf-8"))}
    log.say(1, "git 이력 색인 …")
    hist, note = dates.open_history(args.history_git, args.out / "history_log.txt")
    if hist is None:
        od = args.out / "temporal"
        od.mkdir(exist_ok=True)
        (od / "history_unavailable.txt").write_text(note + "\n", encoding="utf-8")
        print(f"{note} — {args.cmd} not run", file=sys.stderr)
        return
    try:
        {"drift": drift, "snapshot": snapshot, "diff": diff}[args.cmd](args, laws, hist)
    finally:
        hist.close()


if __name__ == "__main__":
    main()
