#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""F7.1 / F7.2: the text in force on a reference date for the laws whose pinned text is not.

  python scripts/02e_inforce.py list                 # F7.1: versions in force on 2026-12-09 -> out/runs/<id>-inforce-list-xxxx
  python scripts/02e_inforce.py fetch --dry-run      # F7.2: the requests, no network (also the default without LAWGO_OC)
  python scripts/02e_inforce.py fetch                # F7.2: needs LAWGO_OC; fills <overlay>/lawgo-api/eflaw/
  python scripts/02e_inforce.py convert              # F7.2: eflaw JSON -> <overlay>/kr/<dir>/<kind>.md + manifest.json
  python scripts/02e_inforce.py selftest FILE.json   # convert a cached eflaw file to stdout

Requests, refusal checks and the cache layout (eflaw/<MST>-<efYd>.json) are those of scripts/collect_lawgo_all.py
(`request`, `body_job`); the key is LAWGO_OC (environment or ~/.lawlean/secrets.json) and is never printed or written.
Cached answers of data/collection/lawgo-api/eflaw are read first (read-only); new answers go to the overlay.
`fetch` draws a dashboard (lawlean.platform.dashkit, q stops after the current request) on a terminal and writes
status lines otherwise or with --plain. `list` and `convert` show progress bars (lawlean.platform.log).
As `lawlean-cli collection inforce-list|inforce-fetch|inforce-convert` the stages pass the workspace paths, --dest and
--summary; run by hand the defaults below apply.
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

from lawlean.corpus import inforce, unitdates  # noqa: E402
from lawlean.platform import config, dashkit, log, progress  # noqa: E402
from lawlean.quality.runio import Run, git, pins, workspace  # noqa: E402

WS = workspace()
LAWS = WS / "out/runs/20261213-005300-analyses-s6a1/laws.jsonl"
CACHE = WS / "data/collection/lawgo-api"
OVERLAY = WS / "data/collection/inforce-20261209"
LICENSE = "law.go.kr Open API terms of use"
SOURCE = "https://open.law.go.kr (www.law.go.kr/DRF)"
MAX_FAILURES = 10                # fetch stops after this many failed versions in a row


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


def latest_list_run(runs_dir: Path) -> Path:
    """The newest finished list, whether made by this script (inforce-list) or by the stage (inforce_list)."""
    runs = sorted((p for pat in ("*-inforce-list-*", "*-inforce_list-*") for p in Path(runs_dir).glob(pat)
                   if (p / "inforce.jsonl").is_file()), key=lambda p: p.name)
    if not runs:
        sys.exit("no inforce list yet: run `02e_inforce.py list` or `lawlean-cli collection inforce-list` first")
    return runs[-1]


# ── list (F7.1) ────────────────────────────────────────────────────────────────────────────────────

def cmd_list(a) -> None:
    laws = read_jsonl(Path(a.laws))
    versions = inforce.read_list(Path(a.cache))

    def read_text(law: dict) -> str:
        return (Path(a.repo) / str(law["file"]).replace("\\", "/")).read_text(encoding="utf-8")

    params = {"date": a.date, "laws": str(a.laws), "cache": "data/collection/lawgo-api/eflawList",
              "made_by": "rule (lawlean.corpus.inforce.plan), no model", "rule": "latest 시행일자 <= date among the versions of the law (법령ID); ties: later 공포일자, then larger MST"}
    def write(out: Path) -> Counter:
        rows = inforce.plan(laws, versions, a.date, read_text)
        if getattr(a, "unit_dates", None):      # XK1: same-MST laws with staged articles (official_article_dates)
            staged: dict[str, list[str]] = {}
            for r in unitdates.staged_articles(read_jsonl(Path(a.unit_dates)), a.date):
                staged.setdefault(r["law"], []).append(r["uid"])
            rows = inforce.merge_plans(rows, inforce.plan_staged(laws, versions, staged, a.date))
        with (out / "inforce.jsonl").open("w", encoding="utf-8", newline="\n") as fh:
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
        (out / "summary.md").write_text(summary(rows, c, a.date), encoding="utf-8", newline="\n")
        return c

    if a.dest:                   # the stage's own run directory: it has the manifest
        out = Path(a.dest)
        out.mkdir(parents=True, exist_ok=True)
        stats = dict(sorted(write(out).items()))
    else:
        state = pins(WS / "data", ("legalize-kr",))
        with Run("inforce-list", params=params, inputs=[Path(a.laws)], corpora=state) as run:
            out = run.dir
            stats = run.stats = dict(sorted(write(out).items()))
    print(json.dumps({"run": str(out), **stats}, ensure_ascii=False, indent=1))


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


def list_run(a) -> Path:
    return Path(a.list_run) if a.list_run else latest_list_run(Path(a.runs))


def targets(run: Path) -> list[dict]:
    return [r for r in read_jsonl(run / "inforce.jsonl") if r["need_overlay"]]


def cached_path(r: dict, overlay: Path, cache: Path) -> Path | None:
    for base in (overlay / "lawgo-api" / "eflaw", cache / "eflaw"):
        p = base / (stem(r) + ".json")
        if p.is_file():
            return p
    return None


def request_job(r: dict):
    from collect_lawgo_all import body_job
    from lawgo_catalog import specs
    spec = {s.name: s for s in specs()}["eflawHist"]
    return body_job(spec, (r["mst"], r["ef"]))


def write_summary(path: str | None, doc: dict) -> None:
    if path:
        Path(path).parent.mkdir(parents=True, exist_ok=True)
        Path(path).write_text(json.dumps(doc, ensure_ascii=False, indent=1) + "\n", encoding="utf-8", newline="\n")


class View:
    """Dashboard on a terminal, status lines otherwise."""

    def __init__(self, total: int, plain: bool) -> None:
        self.total, self.t0 = total, time.monotonic()
        self.board = dashkit.Dashboard() if dashkit.use_tui(plain) else None
        self.ticker = dashkit.Ticker(10.0)
        self.recent: list[str] = []

    def __enter__(self) -> "View":
        if self.board:
            self.board.enter()
        return self

    def __exit__(self, *exc) -> None:
        if self.board:
            self.board.leave()

    def stop_asked(self) -> bool:
        return bool(self.board) and "q" in self.board.keys()

    def update(self, saved: int, failed: int, last: str = "") -> None:
        done = saved + failed
        progress.step("eflaw", done, self.total or None)
        if last:
            self.recent = [*self.recent, last][-200:]
        spent = time.monotonic() - self.t0
        text = f"{done:,}/{self.total:,}  saved {saved:,}  failed {failed:,}"
        if done:
            text += f"  ETA {dashkit.dur(spent / done * (self.total - done))}"
        if self.board is None:
            if done and (self.ticker.due() or done == self.total):
                print(f"[{int(spent):4d}s] eflaw: {text}", file=sys.stderr, flush=True)
            return
        th, size = self.board.theme(), self.board.size()
        head = [dashkit.progress_line(done, max(self.total, 1), size[0] - 5, th, text)]
        self.board.draw(dashkit.batch_screen(size, th, dashkit.Line(("In-force texts (F7.2)", "title")), head,
                                             log=self.recent, rtitle=dashkit.Line((f"{int(spent)} s", "dim")),
                                             keys=[("q", "stop")]))


def cmd_fetch(a) -> None:
    from lawlean.llmops import lawgo
    run, overlay, cache = list_run(a), Path(a.overlay), Path(a.cache)
    rows = targets(run)
    todo = [r for r in rows if cached_path(r, overlay, cache) is None]
    overlay.mkdir(parents=True, exist_ok=True)
    reqs = []
    for r in rows:
        j = request_job(r)
        reqs.append({"uid": r["uid"], "service": j.service, "parameters": j.params, "cache_file": f"eflaw/{stem(r)}.json",
                     "cached": cached_path(r, overlay, cache) is not None})
    (overlay / "requests.jsonl").write_text("".join(json.dumps(x, ensure_ascii=False) + "\n" for x in reqs),
                                            encoding="utf-8", newline="\n")
    print(f"{len(rows)} versions to convert, {len(rows) - len(todo)} already cached, {len(todo)} to request "
          f"(list: {overlay / 'requests.jsonl'})")
    doc = {"version_list_run": run.name, "versions": len(rows), "cached": len(rows) - len(todo), "to_request": len(todo)}
    key = "" if a.dry_run else config.get_secret(lawgo.KEY_NAME)
    if not key:
        print("no requests sent (dry run)" if a.dry_run else
              f"no requests sent ({lawgo.KEY_NAME} is not set). Needs user: {lawgo.KEY_NAME}")
        write_summary(a.summary, {**doc, "saved": 0, "failed": 0})
        return
    from collect_lawgo_all import Fail, http_get, request, write_bytes
    done = failed = streak = 0
    errors = []
    stopped = ""
    with View(len(todo), a.plain) as view:
        view.update(0, 0)
        for r in todo:
            if view.stop_asked():
                stopped = "stopped by the user"
                break
            job = request_job(r)
            for attempt in range(4):
                try:
                    body, ext = request(job, key, http_get)
                    write_bytes(overlay / "lawgo-api" / "eflaw" / (stem(r) + ext), body)
                    done += 1
                    streak = 0
                    last = f"saved {stem(r)} {r['uid']}"
                    break
                except Fail as e:
                    if not e.transient or attempt == 3:
                        failed += 1
                        streak += 1
                        message = lawgo.scrub(str(e), key)[:200]
                        errors.append({"uid": r["uid"], "file": stem(r), "cause": getattr(e, "cause", ""), "message": message})
                        last = f"failed {stem(r)} {r['uid']}: {message}"
                        break
                    time.sleep((3, 15, 45)[attempt])
            view.update(done, failed, last)
            if streak >= MAX_FAILURES:
                stopped = f"{MAX_FAILURES} failures in a row"
                break
            time.sleep(a.gap)
    log_doc = {"finished": now(), "saved": done, "failed": failed, "stopped": stopped, "errors": errors}
    write_summary(str(overlay / "fetch-log.json"), log_doc)
    write_summary(a.summary, {**doc, **log_doc})
    print(f"saved {done}, failed {failed}" + (f", {stopped}" if stopped else ""))
    if failed or stopped:
        sys.exit(1)


# ── convert (F7.2) ─────────────────────────────────────────────────────────────────────────────────

def cmd_convert(a) -> None:
    run_dir, overlay, cache = list_run(a), Path(a.overlay), Path(a.cache)
    rows = targets(run_dir)
    only = {x.strip() for x in (getattr(a, "only", None) or "").split(",") if x.strip()}
    if only:                                  # partial conversion: keep the items of earlier conversions
        rows = [r for r in rows if r["law_id"] in only]
    items, missing, stats = [], [], Counter()
    for r in log.track(rows, desc="convert", unit="laws"):
        src = cached_path(r, overlay, cache)
        if src is None:
            missing.append(stem(r))
            continue
        text = inforce.convert(json.loads(src.read_text(encoding="utf-8")), r["mst"])
        rel = r["file"]
        dst = overlay / rel
        dst.parent.mkdir(parents=True, exist_ok=True)
        dst.write_text(text, encoding="utf-8", newline="\n")
        stats["converted"] += 1
        stats["from_" + ("lawgo-api cache" if cache in src.parents else "overlay fetch")] += 1
        items.append({"path": rel, "kind": "markdown", "sha256": sha256(dst), "uid": r["uid"], "title": r["title"],
                      "law_id": r["law_id"], "mst": r["mst"], "effective": r["ef"], "pinned_mst": r["pinned_mst"],
                      "pinned_effective": r["pinned_effective"], "multi_ef": r.get("multi_ef") or [],
                      "api_response": f"eflaw/{stem(r)}.json", "api_sha256": sha256(src),
                      "made_by": "rule: lawlean.corpus.inforce.convert (no model)"})
    stats["missing_response"] = len(missing)
    old = overlay / "manifest.json"
    if only and old.is_file():
        prev = json.loads(old.read_text(encoding="utf-8"))
        done = {i["path"] for i in items}
        kept = [i for i in prev.get("items", []) if i["path"] not in done]
        items = kept + items
        stats["kept_from_earlier"] = len(kept)
    manifest = {
        "schema": "lawlean.collection/v1", "name": "inforce-20261209", "version": "0.1.0",
        "description": "Texts in force on 2026-12-09 for the laws whose pinned legalize-kr text takes effect later or "
                       "has zero articles, converted from law.go.kr eflaw answers to the legalize-kr markdown layout. "
                       "Use as an overlay: a file here replaces the pinned file of the same path.",
        "source": SOURCE, "api_target": "eflaw", "api_service": "lawService.do",
        "api_parameters": {"target": "eflaw", "type": "JSON", "MST": "<법령일련번호>", "efYd": "<시행일자 YYYYMMDD>"},
        "api_key": "removed (environment variable LAWGO_OC, never written)",
        "status": "partial" if only else "complete" if not missing else ("empty: nothing fetched yet (needs LAWGO_OC)" if not items else "partial"),
        "reference_date": "2026-12-09", "converted": now(), "license": LICENSE, "visibility": "private",
        "code_commit": code_commit(), "version_list_run": run_dir.name,
        "corpus_pin": {"legalize-kr": "430ea6e88c58155121b8e0ea48b900a0a425aac3"},
        "conversion": "lawlean/corpus/inforce.py convert; checked against pinned files whose MST and 시행일자 match "
                      "the cached response (tests/corpus/test_inforce.py)",
        "stats": dict(stats), "missing": missing, "items": items,
    }
    overlay.mkdir(parents=True, exist_ok=True)
    (overlay / "manifest.json").write_text(json.dumps(manifest, ensure_ascii=False, indent=1) + "\n", encoding="utf-8", newline="\n")
    write_summary(a.summary, {"version_list_run": run_dir.name, "status": manifest["status"], "stats": dict(stats),
                              "missing": missing})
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
    s.add_argument("--unit-dates", help="unit_dates.jsonl of official_article_dates: also list same-MST laws with staged articles (XK1)")
    s.add_argument("--cache", default=str(CACHE))
    s.add_argument("--repo", default=str(WS / "data/legalize-kr"), help="pinned legalize-kr checkout")
    s.add_argument("--dest", help="write the outputs here (platform adapter) instead of a new run")
    s.set_defaults(fn=cmd_list)
    for name, fn in (("fetch", cmd_fetch), ("convert", cmd_convert)):
        s = sub.add_parser(name)
        s.add_argument("--list-run", help="inforce-list run directory (default: the latest)")
        s.add_argument("--runs", default=str(WS / "out/runs"), help="run store searched for the latest list")
        s.add_argument("--cache", default=str(CACHE), help="law.go.kr response cache (read only)")
        s.add_argument("--overlay", default=str(OVERLAY), help="overlay directory to fill")
        s.add_argument("--summary", help="write the counts of this invocation to this file")
        if name == "convert":
            s.add_argument("--only", help="comma-separated law ids (법령ID): convert these laws only, keep the other manifest items")
        if name == "fetch":
            s.add_argument("--dry-run", action="store_true")
            s.add_argument("--gap", type=float, default=0.2, help="seconds between requests")
            s.add_argument("--plain", "--no-tui", action="store_true", help="status lines instead of the screen")
        s.set_defaults(fn=fn)
    s = sub.add_parser("selftest")
    s.add_argument("file")
    s.set_defaults(fn=cmd_selftest)
    a = ap.parse_args(argv)
    a.fn(a)


if __name__ == "__main__":
    main()
