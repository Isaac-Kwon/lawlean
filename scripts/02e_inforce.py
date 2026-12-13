#!/usr/bin/env python3
"""F7.1 / F7.2: the text in force on a reference date for the laws whose pinned text is not.

  python scripts/02e_inforce.py list                 # F7.1: versions in force on 2026-12-09 -> out/runs/<id>-inforce-list-xxxx
  python scripts/02e_inforce.py fetch --dry-run      # F7.2: the requests, no network (also the default without LAWGO_OC)
  python scripts/02e_inforce.py fetch                # F7.2: needs LAWGO_OC; fills <overlay>/lawgo-api/eflaw/
  python scripts/02e_inforce.py convert              # F7.2: eflaw JSON -> <overlay>/kr/<dir>/<kind>.md + manifest.json
  python scripts/02e_inforce.py selftest FILE.json   # convert a cached eflaw file to stdout

Requests, refusal checks and the cache layout (eflaw/<MST>-<efYd>.json) are those of scripts/collect_lawgo_all.py
(`request`, `body_job`); the key is read from the environment variable LAWGO_OC and is never printed or written.
Cached answers of data/collection/lawgo-api/eflaw are read first (read-only); new answers go to the overlay.
Progress bars (lawlean.platform.log) show on a terminal and fall back to plain lines otherwise.
"""
from __future__ import annotations

import argparse
import datetime as dt
import hashlib
import json
import os
import subprocess
import sys
import time
from collections import Counter
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
sys.path[:0] = [str(ROOT), str(HERE)]

from lawlean.corpus import inforce  # noqa: E402
from lawlean.platform import log  # noqa: E402
from lawlean.quality.runio import Run, git, pins, workspace  # noqa: E402

WS = workspace()
LAWS = WS / "out/runs/20261213-005300-analyses-s6a1/laws.jsonl"
CACHE = WS / "data/collection/lawgo-api"
OVERLAY = WS / "data/collection/inforce-20261209"
LICENSE = "law.go.kr Open API terms of use"
SOURCE = "https://open.law.go.kr (www.law.go.kr/DRF)"


def now() -> str:
    return dt.datetime.now().astimezone().isoformat(timespec="seconds")


def code_commit() -> str:
    try:
        return git(ROOT, "rev-parse", "HEAD")
    except (RuntimeError, OSError):
        return ""


def sha256(p: Path) -> str:
    return hashlib.sha256(p.read_bytes()).hexdigest()


def read_jsonl(p: Path) -> list[dict]:
    return [json.loads(x) for x in p.read_text(encoding="utf-8").splitlines() if x.strip()]


def latest_list_run() -> Path:
    runs = sorted((WS / "out/runs").glob("*-inforce-list-*"))
    if not runs:
        sys.exit("no inforce-list run yet: run `02e_inforce.py list` first")
    return runs[-1]


# ── list (F7.1) ────────────────────────────────────────────────────────────────────────────────────

def cmd_list(a) -> None:
    laws = read_jsonl(Path(a.laws))
    versions = inforce.read_list(Path(a.cache))

    def read_text(law: dict) -> str:
        return (WS / "data/legalize-kr" / str(law["file"]).replace("\\", "/")).read_text(encoding="utf-8")

    params = {"date": a.date, "laws": str(a.laws), "cache": "data/collection/lawgo-api/eflawList",
              "made_by": "rule (lawlean.corpus.inforce.plan), no model", "rule": "latest 시행일자 <= date among the versions of the law (법령ID); ties: later 공포일자, then larger MST"}
    state = pins(WS / "data", ("legalize-kr",))
    with Run("inforce-list", params=params, inputs=[Path(a.laws)], corpora=state) as run:
        rows = inforce.plan(laws, versions, a.date, read_text)
        with (run.dir / "inforce.jsonl").open("w", encoding="utf-8", newline="\n") as fh:
            for r in log.track(rows, desc="laws", unit="laws"):
                fh.write(json.dumps(r, ensure_ascii=False) + "\n")
        c = Counter()
        for r in rows:
            c["laws_listed"] += 1
            for k in ("late", "stale_pin"):
                c[k] += k in r["reason"]
            c["reason_" + "+".join(r["reason"])] += 1
            c["found_in_eflawList"] += r["found"]
            c["status_" + r["status"]] += 1
            c["need_overlay"] += r["need_overlay"]
            c["pinned_is_in_force"] += r["pinned_is_in_force"]
            c["multi_ef"] += bool(r.get("multi_ef"))
            c["same_day_msts"] += bool(r.get("same_day_msts"))
            if r["zero_class"]:
                c["zero_" + r["zero_class"] + ("_" + r["zero_detail"] if r["zero_class"] == "other" else "")] += 1
                c["zero_articles"] += 1
        run.stats = dict(sorted(c.items()))
        (run.dir / "summary.md").write_text(summary(rows, c, a.date), encoding="utf-8", newline="\n")
    print(json.dumps({"run": str(run.dir), **run.stats}, ensure_ascii=False, indent=1))


def summary(rows: list[dict], c: Counter, date: str) -> str:
    d = f"{date[:4]}-{date[4:6]}-{date[6:]}"
    out = [f"# In-force versions on {d}", "",
           "Every law is judged. It is listed when its pinned text takes effect after the date, has zero articles, or is stale (the version in force has another MST). The version in force "
           "is the one with the latest 시행일자 on or before the date among the versions in the cached `eflawList`.", "",
           "| count | what |", "|---|---|"]
    for k, label in (("laws_listed", "laws listed"), ("late", "pinned text takes effect after the date (later pin)"),
                     ("stale_pin", "pinned text is older than the version in force (stale pin)"),
                     ("found_in_eflawList", "found in eflawList (any version)"),
                     ("status_in_force", "a version in force on the date exists"),
                     ("status_not_yet", "every version takes effect after the date (not yet in force)"),
                     ("status_no_versions", "not in eflawList"), ("need_overlay", "in-force text differs from the pinned text (to fetch)"),
                     ("pinned_is_in_force", "pinned text is itself the one in force"),
                     ("multi_ef", "chosen version has several 시행일자"), ("same_day_msts", "several versions on the chosen day"),
                     ("zero_articles", "zero articles"), ("zero_repeal_stub", "  repeal stub"),
                     ("zero_table_only", "  table only"), ("zero_other_plain_text", "  other: plain text, no 제N조"),
                     ("zero_other_buchik_only", "  other: only 부칙"), ("zero_other_empty", "  other: empty")):
        out.append(f"| {c.get(k, 0)} | {label} |")
    odd = [r for r in rows if r["status"] != "in_force"]
    if odd:
        out += ["", "## Not in force on the date, or without versions", ""]
        out += [f"- {r['uid']} {r['title']}: {r['status']}" + (f", first 시행일자 {r['first_ef']}" if r.get("first_ef") else "")
                for r in odd]
    return "\n".join(out) + "\n"


# ── fetch (F7.2) ───────────────────────────────────────────────────────────────────────────────────

def stem(r: dict) -> str:
    return f"{r['mst']}-{r['ef']}"


def targets(a) -> list[dict]:
    run = Path(a.list_run) if a.list_run else latest_list_run()
    return [r for r in read_jsonl(run / "inforce.jsonl") if r["need_overlay"]]


def cached_path(r: dict) -> Path | None:
    for base in (OVERLAY / "lawgo-api" / "eflaw", CACHE / "eflaw"):
        p = base / (stem(r) + ".json")
        if p.is_file():
            return p
    return None


def request_job(r: dict):
    from collect_lawgo_all import body_job
    from lawgo_catalog import specs
    spec = {s.name: s for s in specs()}["eflawHist"]
    return body_job(spec, (r["mst"], r["ef"]))


def cmd_fetch(a) -> None:
    from lawlean.llmops import lawgo
    rows = targets(a)
    key = os.environ.get(lawgo.KEY_NAME, "")
    todo = [r for r in rows if cached_path(r) is None]
    OVERLAY.mkdir(parents=True, exist_ok=True)
    reqs = []
    for r in rows:
        j = request_job(r)
        reqs.append({"uid": r["uid"], "service": j.service, "parameters": j.params, "cache_file": f"eflaw/{stem(r)}.json",
                     "cached": cached_path(r) is not None})
    (OVERLAY / "requests.jsonl").write_text("".join(json.dumps(x, ensure_ascii=False) + "\n" for x in reqs),
                                            encoding="utf-8", newline="\n")
    print(f"{len(rows)} versions to convert, {len(rows) - len(todo)} already cached, {len(todo)} to request "
          f"(list: {OVERLAY / 'requests.jsonl'})")
    if a.dry_run or not key:
        why = "dry run" if a.dry_run else f"{lawgo.KEY_NAME} is not set"
        print(f"no requests sent ({why}). Needs user: {lawgo.KEY_NAME}" if not key else "no requests sent (dry run)")
        return
    from collect_lawgo_all import Fail, http_get, request, write_bytes
    done = failed = 0
    errors = []
    for r in log.track(todo, desc="eflaw", unit="versions"):
        job = request_job(r)
        for attempt in range(4):
            try:
                body, ext = request(job, key, http_get)
                write_bytes(OVERLAY / "lawgo-api" / "eflaw" / (stem(r) + ext), body)
                done += 1
                break
            except Fail as e:
                if not e.transient or attempt == 3:
                    failed += 1
                    errors.append({"uid": r["uid"], "file": stem(r), "cause": getattr(e, "cause", ""), "message": str(e)[:200]})
                    break
                time.sleep((3, 15, 45)[attempt])
        time.sleep(a.gap)
    (OVERLAY / "fetch-log.json").write_text(json.dumps({"finished": now(), "saved": done, "failed": failed, "errors": errors},
                                                       ensure_ascii=False, indent=1) + "\n", encoding="utf-8", newline="\n")
    print(f"saved {done}, failed {failed}")


# ── convert (F7.2) ─────────────────────────────────────────────────────────────────────────────────

def cmd_convert(a) -> None:
    run_dir = Path(a.list_run) if a.list_run else latest_list_run()
    rows = targets(a)
    items, missing, stats = [], [], Counter()
    for r in log.track(rows, desc="convert", unit="laws"):
        src = cached_path(r)
        if src is None:
            missing.append(stem(r))
            continue
        text = inforce.convert(json.loads(src.read_text(encoding="utf-8")), r["mst"])
        rel = r["file"]
        dst = OVERLAY / rel
        dst.parent.mkdir(parents=True, exist_ok=True)
        dst.write_text(text, encoding="utf-8", newline="\n")
        stats["converted"] += 1
        stats["from_" + ("lawgo-api cache" if CACHE in src.parents else "overlay fetch")] += 1
        items.append({"path": rel, "kind": "markdown", "sha256": sha256(dst), "uid": r["uid"], "title": r["title"],
                      "law_id": r["law_id"], "mst": r["mst"], "effective": r["ef"], "pinned_mst": r["pinned_mst"],
                      "pinned_effective": r["pinned_effective"], "multi_ef": r.get("multi_ef") or [],
                      "api_response": f"eflaw/{stem(r)}.json", "api_sha256": sha256(src),
                      "made_by": "rule: lawlean.corpus.inforce.convert (no model)"})
    stats["missing_response"] = len(missing)
    manifest = {
        "schema": "lawlean.collection/v1", "name": "inforce-20261209", "version": "0.1.0",
        "description": "Texts in force on 2026-12-09 for the laws whose pinned legalize-kr text takes effect later or "
                       "has zero articles, converted from law.go.kr eflaw answers to the legalize-kr markdown layout. "
                       "Use as an overlay: a file here replaces the pinned file of the same path.",
        "source": SOURCE, "api_target": "eflaw", "api_service": "lawService.do",
        "api_parameters": {"target": "eflaw", "type": "JSON", "MST": "<법령일련번호>", "efYd": "<시행일자 YYYYMMDD>"},
        "api_key": "removed (environment variable LAWGO_OC, never written)",
        "status": "complete" if not missing else ("empty: nothing fetched yet (needs LAWGO_OC)" if not items else "partial"),
        "reference_date": "2026-12-09", "converted": now(), "license": LICENSE, "visibility": "private",
        "code_commit": code_commit(), "version_list_run": run_dir.name,
        "corpus_pin": {"legalize-kr": "430ea6e88c58155121b8e0ea48b900a0a425aac3"},
        "conversion": "lawlean/corpus/inforce.py convert; checked against pinned files whose MST and 시행일자 match "
                      "the cached response (tests/corpus/test_inforce.py)",
        "stats": dict(stats), "missing": missing, "items": items,
    }
    (OVERLAY / "manifest.json").write_text(json.dumps(manifest, ensure_ascii=False, indent=1) + "\n", encoding="utf-8", newline="\n")
    print(json.dumps(dict(stats), ensure_ascii=False))


def cmd_selftest(a) -> None:
    sys.stdout.reconfigure(encoding="utf-8")
    print(inforce.convert(json.loads(Path(a.file).read_text(encoding="utf-8"))), end="")


def main(argv=None) -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    s = sub.add_parser("list")
    s.add_argument("--date", default=inforce.DATE)
    s.add_argument("--laws", default=str(LAWS))
    s.add_argument("--cache", default=str(CACHE))
    s.set_defaults(fn=cmd_list)
    for name, fn in (("fetch", cmd_fetch), ("convert", cmd_convert)):
        s = sub.add_parser(name)
        s.add_argument("--list-run", help="inforce-list run directory (default: the latest)")
        if name == "fetch":
            s.add_argument("--dry-run", action="store_true")
            s.add_argument("--gap", type=float, default=0.2, help="seconds between requests")
        s.set_defaults(fn=fn)
    s = sub.add_parser("selftest")
    s.add_argument("file")
    s.set_defaults(fn=cmd_selftest)
    a = ap.parse_args(argv)
    a.fn(a)


if __name__ == "__main__":
    main()
