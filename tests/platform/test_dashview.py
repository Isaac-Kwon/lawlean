# SPDX-License-Identifier: Apache-2.0
"""The shared job dashboard (lawlean/platform/dashview.py): panels at three sizes, the same drawing for a script run alone
and for the terminal client, publishing through the progress file, `lawlean --job` / `--attach`, and the worker cap."""
import asyncio
import json
import re
import threading
import time

import pytest

from daemon_util import settle
from lawlean.daemon.manager import ApiError, Manager
from lawlean.platform import config, dashkit, dashview, progress, runs, tui, workercap
from lawlean.tui import attach, jobscreen
from lawlean.tui.app import JOBS_HINT, JobView, Lawlean

ANSI = re.compile(r"\x1b\[[0-9;]*m")
NOW = 1_800_000_000.0
SIZES = [(160, 45), (120, 40), (80, 24)]
EPS = [{"name": "local", "model": "qwen3-32b", "state": "작동", "inflight": "6/8", "ok": 812, "fail": 9, "rpm": 31, "tps": 48.2,
        "p50": 14.2, "p95": 38.0, "daily": "-", "last_error": ""},
       {"name": "remote-a", "model": "deepseek-chat", "state": "쿨다운 42s", "inflight": "0/4", "ok": 240, "fail": 31, "rpm": 0,
        "tps": 0.0, "p50": 9.8, "p95": 27.5, "daily": "180/1000", "last_error": "HTTP 429 rate limit"}]
THREADS = [{"name": "w0", "phase": "req", "sec": 34, "key": "L001200.A3", "attempt": 0, "info": "~5,200 tokens", "last": "L001199.A9 ok"},
           {"name": "w1", "phase": "idle", "sec": 0, "key": "L001201.A4", "attempt": 0, "info": "", "last": "L001198.A2 fail"}]
DASH = {"endpoints": EPS, "threads": THREADS, "series": [[18, 1], [22, 0], [25, 2], [27, 1], [30, 0], [28, 3], [33, 1], [35, 0], [31, 2], [12, 0]],
        "tokens": {"in": 4_210_000, "out": 612_000, "tps": 69.6, "cost": None}, "retried": 47,
        "errors": [{"kind": "HTTP 429", "n": 31, "last": "remote-a: HTTP 429"}, {"kind": "timeout", "n": 2, "last": "read timed out"}],
        "load": {"cpu": 38, "ram": [12 * 2**30, 32 * 2**30], "gpu": [{"name": "GPU", "util": 86, "mem": 21 * 2**30, "mem_total": 32 * 2**30}]},
        "identity": {"model": "qwen3-32b", "backend": "pool", "profile": "remote", "corpus": {"legalize-kr": "430ea6e8"},
                     "prompt": "9f3c21ab", "out_bytes": 183_000_000}}


CODE = {"repo": "lawlean", "commit": "a" * 40, "dirty": False}
CORPUS = {"lock_sha256": "0" * 64, "pins": []}


def iso(t: float) -> str:
    import datetime as dt
    return dt.datetime.fromtimestamp(t, dt.timezone.utc).isoformat()


def llm_job(status="running", **p) -> dict:
    progress_ = {"phase": "13 sym_run", "unit": "article", "done": 1840, "total": 5200, "ok": 1790, "failed": 50, "note": "L001199.A9 ok",
                 "rate": 59.4, "eta_sec": 3400, "controls": {"paused": False, "workers": 8, "workers_max": 24, "gap": 0.5},
                 "dash": DASH, "errors": [], "workers": [], **p}
    return {"job_id": "j1", "run_id": "r1", "stage": "13_sym_run", "status": status, "started_at": iso(NOW - 1860),
            "ended_at": None if status == "running" else iso(NOW - 60), "params": {}, "progress": progress_}


def plain(lines) -> str:
    return ANSI.sub("", "\n".join(lines))


def test_endpoint_and_worker_panels_of_a_fake_llm_job_are_in_the_job_view():
    text = plain(jobscreen.job_lines(llm_job(), ["log line"], (120, 40), color=False, now=NOW))
    for want in ("endpoint", "local", "remote-a", "p95", "38.0s", "worker", "L001200.A3", "L001199.A9 ok",
                 "accepted 1,790", "retried 47", "ETA", "workers 8 / max 24", "tokens in 4.2M", "cost n/a", "HTTP 429",
                 "cpu 38%", "gpu0 86%", "model qwen3-32b", "backend pool", "profile remote", "RUNNING"):
        assert want in text, want


def test_a_script_alone_and_the_job_view_draw_the_same_panels(monkeypatch, tmp_path):
    class Client:
        model, backend = "qwen3-32b", "pool"

        def snapshot(self):
            return [dict(e) for e in EPS]

    monkeypatch.delenv(progress.ENV, raising=False)
    dash = tui.Dash("13 sym_run", 100, Client(), draw=False)
    dash.workers = lambda: THREADS
    dash.update(40, ok=36, fail=4, note="L1 ok")
    job = dash.job()
    dash.stop()
    now = time.time()
    alone = plain(dashview.screen(job, [], (120, 40), dashkit.Theme("unicode", False), now))
    in_tui = plain(jobscreen.job_lines(job, [], (120, 40), color=False, now=now))
    ko = plain(dashview.screen(job, [], (120, 40), dashkit.Theme("unicode", False), now, lang="ko"))
    assert "엔드포인트" in ko and "endpoint" not in ko.split("\n")[4]                 # the script's own screen speaks Korean
    c = dashview.Ctx(job, dashkit.Theme("unicode", False), "en", now)
    for panel, _prio, _side in dashview.build_panels(c, {"L": 112, "R": 112}, ("endpoints", "workers")):
        for ln in panel.lines:
            cell = ln.plain().split()[0] if ln.plain().split() else ""
            assert cell in in_tui and cell in alone                  # the same rows in both


def test_the_script_dashboard_is_published_through_the_progress_file(monkeypatch, tmp_path):
    channel = tmp_path / "progress"
    monkeypatch.setenv(progress.ENV, str(channel))
    monkeypatch.delenv(progress.PHASE_ENV, raising=False)

    class Client:
        model, backend = "m", "ollama"

        def snapshot(self):
            return [dict(EPS[0])]

    dash = tui.start("14 sym_axes", 10, Client(), sub=str(tmp_path))      # no terminal: only publishes
    assert isinstance(dash, tui.Dash) and not dash.active
    dash.workers = lambda: THREADS
    dash.update(3, ok=3, fail=0, note="L1")
    dash.stop()
    got = progress.read(channel)
    assert (got["phase"], got["done"], got["total"]) == ("14 sym_axes", 3, 10)
    assert got["dash"]["endpoints"][0]["name"] == "local" and got["dash"]["threads"][0]["key"] == "L001200.A3"
    assert len(json.dumps(got["dash"])) < 12_000
    monkeypatch.delenv(progress.ENV)
    assert isinstance(tui.start("x", 1, Client()), tui.Null)               # neither a terminal nor a job: nothing


@pytest.mark.parametrize("size", SIZES)
@pytest.mark.parametrize("job", [llm_job(), llm_job("succeeded"), {**llm_job(), "progress": {"phase": "survey", "done": 5, "total": 10,
                                  "ok": 5, "failed": 0, "workers": [{"name": "w1", "item": "L9", "done": 1, "total": 2, "ok": 1,
                                  "failed": 0}], "errors": ["boom"], "groups": [{"name": "a", "done": 1, "total": 2, "ok": 1, "failed": 0}]}}])
def test_every_size_fits_the_terminal(size, job):
    lines = jobscreen.job_lines(job, ["x"] * 30, size, color=False, now=NOW)
    assert len(lines) <= size[1]
    assert all(dashkit.dw(x) <= size[0] for x in plain(lines).split("\n")), size
    text = plain(lines)
    assert "5,200" in text or "5/10" in text or "5 " in text
    if size[0] < 100 and job["progress"].get("dash"):
        assert "summary" in text                                  # the least important panels shrink to one line each
    if size[0] >= dashview.WIDE and job["progress"].get("dash"):
        assert "throughput" in text and re.search(r"│ ── throughput", text)            # two columns


def test_summary_lines_hold_whole_items_only():
    items = [("alpha beta", ""), ("gamma", ""), ("delta epsilon zeta", "")]
    assert dashview.items_line(items, 30).plain() == "alpha beta  gamma"
    assert dashview.items_line(items, 80).plain() == "alpha beta  gamma  delta epsilon zeta"
    assert dashview.items_line(items, 4).plain().endswith(dashkit.GLYPHS["unicode"]["ell"])      # the only cut: one item too wide
    small = plain(jobscreen.job_lines(llm_job(), ["x"] * 30, (80, 24), color=False, now=NOW)).split("\n")
    summary = small[next(i for i, x in enumerate(small) if "summary" in x) + 1:next(i for i, x in enumerate(small) if "─ log" in x)]
    assert len(summary) >= 4
    for line in summary:
        assert "…" not in line, line                             # a summary line drops whole items, it never cuts a word


def test_no_colour_means_no_escape_codes_and_a_bracketed_badge():
    lines = jobscreen.job_lines(llm_job(), ["x"], (120, 40), color=False, now=NOW)
    assert not any("\x1b" in x for x in lines) and "[RUNNING]" in "\n".join(lines)
    coloured = jobscreen.job_lines(llm_job(), ["x"], (120, 40), color=True, now=NOW)
    assert any("\x1b[" in x for x in coloured) and " RUNNING " in plain(coloured)


def test_roles_are_theme_roles_not_literal_colours():
    src = open(dashview.__file__, encoding="utf-8").read()
    assert not re.search(r"\\x1b|\"\d{2}(;\d+)?\"", src)             # no escape code or SGR number in the module
    for role in ("ok", "warn", "bad", "dim", "acc", "err", "muted", "accent"):
        assert role in dashkit.ROLES


def test_eta_range_series_errors_and_pct():
    lo, hi = dashview.eta_range(600, [10 / 60, 20 / 60, 0])
    assert (lo, hi) == (1800.0, 3600.0)
    assert dashview.eta_range(0, [1.0]) is None and dashview.eta_range(10, [0]) is None
    assert dashview.eta_text(100, 105) == dashview.hms(100) and "-" in dashview.eta_text(100, 400)
    cells = dashview.series_from([(NOW - 5, 2, 0), (NOW - 65, 3, 1), (NOW - 700, 9, 9)], NOW)
    assert cells[-1] == [2, 0] and cells[-2] == [3, 1] and sum(sum(c) for c in cells) == 6      # older than 10 min: dropped
    kinds = dashview.group_errors(["HTTP 429 slow down", "read timed out", "HTTP 429 again", "status=503 busy"])
    assert [(k["kind"], k["n"]) for k in kinds][0] == ("HTTP 429", 2) and kinds[0]["last"] == "HTTP 429 again"
    assert {k["kind"] for k in kinds} == {"HTTP 429", "timeout", "HTTP 503"}
    assert dashview.pct([3, 1, 2], .5) == 2 and dashview.pct([], .5) is None


def test_machine_load_is_cached_and_survives_a_missing_gpu_tool(monkeypatch):
    calls = []
    monkeypatch.setattr(dashview, "_gpus", lambda: calls.append(1))
    monkeypatch.setattr(dashview, "_load", {"t": 0.0, "v": None, "cpu_prev": None})
    monkeypatch.setattr(dashview, "_gpu", {"t": 0.0, "v": None})
    first = dashview.machine(ttl=60)
    assert dashview.machine(ttl=60) is first and len(calls) == 1 and first["gpu"] is None


# ---------------------------------------------------------------- the screens

class FakeClient:
    port = 0
    http = None

    def __init__(self, jobs):
        self.jobs = jobs

    def get(self, path):
        if path.startswith("/v1/jobs"):
            return {"items": self.jobs}
        return {"items": []}


def make(client, **kw):
    app = Lawlean(client, refresh=3600, **kw)
    app.clock = lambda: NOW
    return app


def test_job_option_opens_the_job_view_and_the_jobs_tab_says_how():
    async def run():
        app = make(FakeClient([llm_job()]), job_id="j1")
        async with app.run_test(size=(120, 40)) as pilot:
            await settle(pilot, lambda: isinstance(app.screen, JobView))
            assert app.screen.job_id == "j1"
            text = str(app.screen.query_one("#jv-screen").render())
            assert "endpoint" in text and "remote-a" in text
        app = make(FakeClient([llm_job()]))
        async with app.run_test(size=(120, 40)) as pilot:
            await pilot.pause()
            hint = app.query_one("#jobs-hint")
            assert "enter: dashboard" in JOBS_HINT and "enter: dashboard" in str(hint.render())
        app = make(FakeClient([llm_job()]), job_id="nope")
        async with app.run_test(size=(120, 40)) as pilot:
            await pilot.pause()
            assert not isinstance(app.screen, JobView)

    asyncio.run(run())


def write_run(out, status, stage="13_sym_run", with_progress=True):
    run = runs.create(out, stage, code=CODE, corpus=CORPUS, status=status, params={"workers": 2}, started_at=iso(NOW - 600),
                      **({"ended_at": iso(NOW - 10)} if status != "running" else {}))
    if with_progress:
        (run.dir / "progress").mkdir()
        doc = {"phase": "13 sym_run", "unit": "article", "total": 50, "done": 50 if status == "succeeded" else 20, "ok": 48 if status == "succeeded" else 20,
               "failed": 2 if status == "succeeded" else 0, "note": "L1", "t0": NOW - 600, "dash": DASH, "errors": []}
        (run.dir / "progress" / "main.json").write_text(json.dumps(doc), encoding="utf-8")
    (run.dir / "logs" / "stage.log").write_text("first line\nlast log line\n", encoding="utf-8")
    return run


def test_attach_shows_a_running_run_read_only(isolated):
    cfg = config.load()
    run = write_run(cfg.out, "running")

    async def go():
        app = attach.AttachApp(attach.run_dir(cfg, run.id))
        app.clock = lambda: NOW
        async with app.run_test(size=(120, 40)) as pilot:
            await settle(pilot, lambda: isinstance(app.screen, attach.AttachView))
            await pilot.pause()
            text = str(app.screen.query_one("#jv-screen").render())
            assert "read-only" in text and "remote-a" in text and "last log line" in text and "RUNNING" in text
            assert "c cancel" not in text and "workers +" not in text            # no controls
    asyncio.run(go())


def test_attach_to_a_finished_run_shows_the_final_state(isolated):
    cfg = config.load()
    run = write_run(cfg.out, "succeeded")
    job = attach.job_of(run.dir)
    assert job["status"] == "succeeded" and job["progress"]["done"] == 50

    async def go():
        app = attach.AttachApp(run.dir)
        app.clock = lambda: NOW
        async with app.run_test(size=(120, 40)) as pilot:
            await settle(pilot, lambda: isinstance(app.screen, attach.AttachView))
            await pilot.pause()
            text = str(app.screen.query_one("#jv-screen").render())
            assert "SUCCEEDED" in text and "50/50" in text and "finished in" in text and "ETA" not in text
    asyncio.run(go())


def test_attach_without_progress_files_falls_back_to_the_manifest_counts(isolated):
    cfg = config.load()
    run = write_run(cfg.out, "succeeded", with_progress=False)
    assert attach.job_of(run.dir)["status"] == "succeeded"
    assert attach.job_of(cfg.out / "runs" / "missing") is None
    from lawlean.tui.app import main
    assert main(["--attach", "no-such-run"]) in (1, 2)


def test_a_run_directory_gets_the_progress_channel_when_a_script_runs_alone(isolated, monkeypatch):
    cfg = config.load()
    run = write_run(cfg.out, "running", with_progress=False)
    monkeypatch.delenv(progress.ENV, raising=False)

    class Client:
        model = backend = "x"
    dash = tui.start("13 sym_run", 5, Client(), sub=str(run.dir))
    try:
        assert isinstance(dash, tui.Dash)
        dash.update(2, ok=2, fail=0)
    finally:
        dash.stop()
        monkeypatch.delenv(progress.ENV, raising=False)
    assert attach.job_of(run.dir)["progress"]["done"] == 2


# ---------------------------------------------------------------- the worker cap

def test_cap_from_the_pool_the_env_var_and_the_running_count(monkeypatch, tmp_path):
    monkeypatch.delenv(workercap.ENV, raising=False)
    monkeypatch.delenv("LAWLEAN_BACKENDS", raising=False)
    assert workercap.cap(8, llm=True) == 16 and workercap.cap(20, llm=False) == 20
    pool = tmp_path / "pool.json"
    pool.write_text(json.dumps({"defaults": {"max_concurrency": 10}, "endpoints": [{"name": "a"}, {"name": "b", "max_concurrency": 30},
                                                                                  {"name": "c", "enabled": False}]}), encoding="utf-8")
    monkeypatch.setenv("LAWLEAN_BACKENDS", str(pool))
    assert workercap.pool_capacity() == 40
    assert workercap.cap(8, llm=True) == 40 and workercap.cap(8, llm=False) == 16       # a model job only
    monkeypatch.setenv(workercap.ENV, "6")
    assert workercap.cap(8, llm=True) == 6
    monkeypatch.setenv(workercap.ENV, "junk")
    assert workercap.cap(8, llm=True) == 40


def test_cap_order_env_then_settings_then_computed(monkeypatch, tmp_path):
    monkeypatch.delenv(workercap.ENV, raising=False)
    monkeypatch.delenv("LAWLEAN_BACKENDS", raising=False)
    settings = tmp_path / "settings.json"
    settings.write_text(json.dumps({"defaults": {"workers_max": 24}}), encoding="utf-8")
    monkeypatch.setenv("LAWLEAN_SETTINGS_FILE", str(settings))
    assert workercap.cap(8, llm=True) == 24 and workercap.cap(40, llm=False) == 24   # settings beat the computed value
    monkeypatch.setenv(workercap.ENV, "6")
    assert workercap.cap(8, llm=True) == 6                                           # the environment beats settings
    monkeypatch.delenv(workercap.ENV)
    settings.write_text(json.dumps({"defaults": {}}), encoding="utf-8")
    assert workercap.cap(8, llm=True) == 16                                          # unset: computed


def test_config_show_names_the_env_var_as_the_source(monkeypatch):
    from lawlean.cli import configcmd
    monkeypatch.setenv(workercap.ENV, "9")
    row = next(r for r in configcmd.rows(config.load()) if r["key"] == "defaults.workers_max")
    assert row["value"] == 9 and row["source"] == "env LAWLEAN_WORKERS_MAX"


def test_the_daemon_reports_the_cap_and_refuses_above_it(isolated, monkeypatch, tmp_path):
    monkeypatch.delenv(workercap.ENV, raising=False)
    monkeypatch.delenv("LAWLEAN_BACKENDS", raising=False)
    cfg = config.load()
    run = runs.create(cfg.out, "13_sym_run", code=CODE, corpus=CORPUS, status="running")
    monkeypatch.setenv(progress.ENV, str(run.dir / "progress"))
    progress.phase("p", total=10)
    progress.update(controls={"paused": False, "workers": 4, "gap": 1.0}, force=True)
    monkeypatch.delenv(progress.ENV)
    got = []
    mgr = Manager.__new__(Manager)
    mgr.cfg, mgr.lock = cfg, threading.RLock()
    mgr.job = lambda job_id: {"job_id": job_id, "stage": "13_sym_run", "status": "running", "run_id": run.id}
    mgr.view = lambda job: got.append(job) or job
    reported = Manager._with_cap({"stage": "13_sym_run"}, progress.read(run.dir / "progress"))
    assert reported["controls"]["workers_max"] == 16
    monkeypatch.setenv(workercap.ENV, "20")
    mgr.control("j", {"workers": 20})                            # at the cap: accepted
    with pytest.raises(ApiError) as e:
        mgr.control("j", {"workers": 21})
    assert "1-20" in e.value.message and e.value.code == "invalid_params"
    assert progress.read(run.dir / "progress")["controls"]["workers"] == 4          # the file the job reads, not the report
    assert json.loads((run.dir / "progress" / "control.json").read_text(encoding="utf-8")) == {"workers": 20}


# ---------------------------------------------------------------- the stage panel and the Live I/O tab

PANEL = {"title": "sym-run", "t": NOW, "counts": {"ok": 1790, "fail": 50, "too_long": 3, "lexicon lock waiting": 2},
         "lines": ["now: L001199.A9  last result: ok"], "columns": ["article", "law", "result"],
         "rows": [["L001198.A2", "L001198", "fail"], ["L001199.A9", "L001199", "ok"]]}
SAMPLES = {"t": NOW, "items": [
    {"item": "L001199.A9", "worker": "w2", "t": NOW - 3, "input": "제1조(목적) 이 법은 시험을 하는 사람의 의무를 정하여 시험의 신뢰를 높이는 것을 목적으로 한다. " * 25,
     "output": '{"norms": [{"kind": "obligation", "tgt": "시험자", "obj": "신고"}]}', "note": "try 1"},
    {"item": "L001198.A2", "worker": "w1", "t": NOW - 9, "input": "english words that wrap across several lines of the terminal " * 4, "output": "x" * 500}]}


def test_the_stage_region_shows_the_declaration_and_nothing_without_one():
    text = plain(jobscreen.job_lines(llm_job(panel=PANEL), ["x"], (160, 45), color=False, now=NOW))
    for want in ("sym-run", "ok 1,790", "too_long 3", "lexicon lock waiting 2", "now: L001199.A9", "article", "L001198.A2"):
        assert want in text, want
    assert "sym-run" not in plain(jobscreen.job_lines(llm_job(), ["x"], (160, 45), color=False, now=NOW))   # no placeholder box
    small = plain(jobscreen.job_lines(llm_job(panel=PANEL), ["x"] * 20, (80, 24), color=False, now=NOW))
    assert "sym-run" in small                                   # a small window keeps it, as a summary line at least


@pytest.mark.parametrize("size", [(120, 40), (80, 24)])
def test_live_io_wraps_text_by_display_width(size):
    lines = jobscreen.job_lines(llm_job(), [], size, color=False, now=NOW, tab="io", samples=SAMPLES)
    assert len(lines) <= size[1] and all(dashkit.dw(x) <= size[0] for x in plain(lines).split("\n"))
    text = plain(lines)
    assert "Live I/O" in text and "L001199.A9" in text and "w2" in text and "3 s ago" in text and "try 1" in text
    assert re.search(r"\bin \s+제1조\(목적\)", text) and "out" in text and "norms" in text           # Korean input and the JSON answer
    assert "…" in text                                                                            # the long input is cut, not overflowed
    ko = plain(jobscreen.job_lines(llm_job(), [], size, color=False, now=NOW, tab="io", samples=SAMPLES, lang="ko"))
    assert "실시간 입출력" in ko and "대시보드" in ko
    assert "No samples yet" in plain(jobscreen.job_lines(llm_job(), [], size, color=False, now=NOW, tab="io", samples=None))


def test_wrap_counts_korean_as_two_columns_and_keeps_words():
    parts = jobscreen.wrap("시험자는 제1조에 따라 신고하여야 한다 " * 3, 20, 10)
    assert all(dashkit.dw(x) <= 20 for x in parts) and len(parts) >= 4
    assert jobscreen.wrap("alpha beta gamma delta", 11, 5) == ["alpha beta", "gamma delta"]
    cut = jobscreen.wrap("word " * 50, 20, 2)
    assert len(cut) == 2 and cut[-1].endswith("…") and all(dashkit.dw(x) <= 20 for x in cut)
    assert all(dashkit.dw(x) <= 8 for x in jobscreen.wrap("abcdefghijklmnopqrstuvwxyz", 8, 9))       # a word longer than the line


def test_sample_ring_buffer_caps_throttle_and_secrets(monkeypatch, tmp_path):
    channel = tmp_path / "progress"
    monkeypatch.setenv(progress.ENV, str(channel))
    now = [1000.0]
    monkeypatch.setattr(progress, "_now", lambda: now[0])
    progress.phase("p", total=100)
    for i in range(40):
        now[0] += 0.1                                           # ten items a second: the file is written once a second
        progress.sample(f"L{i}", "시" * 5000, "y" * 9000, worker="w1", note="n")
    written = list(channel.glob("samples-*.json"))
    assert len(written) == 1
    doc = json.loads(written[0].read_text(encoding="utf-8"))
    assert len(doc["items"]) <= progress.SAMPLE_KEEP
    assert len(written[0].read_bytes()) <= progress.SAMPLE_BYTES
    for it in doc["items"]:
        assert set(it) == {"item", "worker", "t", "input", "output", "note"}                      # no free-form keys
        assert len(it["input"].encode("utf-8")) <= progress.SAMPLE_FIELD and len(it["output"].encode("utf-8")) <= progress.SAMPLE_FIELD
    assert 3 <= doc["items"][-1]["t"] and len(doc["items"]) < 40
    progress._flush_samples(True)                                # the last items are not lost
    got = progress.read_samples(channel, 5)
    assert [i["item"] for i in got["items"]] == ["L39", "L38", "L37", "L36", "L35"]               # newest first
    assert len(progress.read_samples(channel, 99)["items"]) <= progress.SAMPLE_KEEP
    progress.phase("next", total=1)                              # a new phase clears them
    assert progress.read_samples(channel)["items"] == []


def test_samples_never_carry_secrets_or_headers(monkeypatch, tmp_path):
    channel = tmp_path / "progress"
    monkeypatch.setenv(progress.ENV, str(channel))
    progress.phase("p", total=1)
    progress.sample("L1", "GET /x?OC=myuserid&target=law\nAuthorization: Bearer abcdefghij0123456789\nX-Api-Key: zzzz1234",
                    'api_key="sk-abcdefghijklmnopqrstuvwx" password: hunter2 token Bearer abcdefghijklmnop', note="OC=abc", force=True)
    blob = json.dumps(progress.read_samples(channel), ensure_ascii=False)
    for secret in ("myuserid", "abcdefghij0123456789", "zzzz1234", "sk-abcdefghijklmnopqrstuvwx", "hunter2", "abcdefghijklmnop", "OC=abc"):
        assert secret not in blob, secret
    assert "[removed]" in blob and "target=law" in blob                         # the rest of the text stays
    progress.panel("t", {"OC=secret": 1}, ["password: hunter2"], force=True)
    assert "hunter2" not in json.dumps(progress.read(channel)["panel"])
    assert not re.search(r"(?i)api.?key|secret|password|token|authorization", " ".join(progress.read_samples(channel)["items"][0]))   # keys only


def test_panel_caps_and_throttle(monkeypatch, tmp_path):
    channel = tmp_path / "progress"
    monkeypatch.setenv(progress.ENV, str(channel))
    now = [1000.0]
    monkeypatch.setattr(progress, "_now", lambda: now[0])
    progress.phase("p", total=1)
    assert progress.panel("t", {f"c{i}": i for i in range(40)}, ["a" * 500] * 9, ["x"] * 9, [[1] * 9] * 30)
    assert not progress.panel("t", {"a": 1})                    # within PANEL_EVERY
    doc = progress.read(channel)["panel"]
    assert len(doc["counts"]) == progress.PANEL_COUNTS and len(doc["lines"]) == progress.PANEL_LINES
    assert len(doc["rows"]) == progress.PANEL_ROWS and len(doc["columns"]) == progress.PANEL_COLS and len(doc["rows"][0]) == progress.PANEL_COLS
    now[0] += progress.PANEL_EVERY + 0.1
    assert progress.panel("t2", {"a": 1}) and progress.read(channel)["panel"]["title"] == "t2"


def test_the_daemon_serves_samples_of_a_job(isolated):
    from daemon_util import Daemon, make_corpus
    make_corpus(isolated)
    daemon = Daemon()
    client = daemon.start()
    try:
        job = client.post("/v1/jobs", {"stage": "01_enumerate", "params": {}})
        daemon.wait_jobs([job["job_id"]])
        run = client.get(f"/v1/jobs/{job['job_id']}")["run_id"]
        assert client.get(f"/v1/jobs/{job['job_id']}/samples")["items"] == []             # a job that sends none
        old = progress.os.environ.get(progress.ENV)
        progress.os.environ[progress.ENV] = str(config.load().out / "runs" / run / "progress")
        try:
            progress.phase("x", total=1)
            for i in range(4):
                progress.sample(f"L{i}", "input " + str(i), "output " + str(i), worker="w1", force=True)
        finally:
            progress.os.environ.pop(progress.ENV, None)
            if old:
                progress.os.environ[progress.ENV] = old
        got = client.get(f"/v1/jobs/{job['job_id']}/samples?limit=3")
        assert [i["item"] for i in got["items"]] == ["L3", "L2", "L1"] and got["items"][0]["output"] == "output 3" and got["t"] > 0
        assert set(got["items"][0]) == {"item", "worker", "t", "input", "output", "note"}
        from lawlean.daemon import client as daemon_client
        with pytest.raises(daemon_client.DaemonError):
            client.get("/v1/jobs/nope0000/samples")
    finally:
        daemon.stop()


class SamplesClient(FakeClient):
    def __init__(self, jobs):
        super().__init__(jobs)
        self.asked = []

    def get(self, path):
        if "/samples" in path:
            self.asked.append(path)
            return SAMPLES
        return super().get(path)


def test_the_live_io_tab_polls_only_while_it_is_visible():
    async def go():
        client = SamplesClient([llm_job()])
        app = make(client, job_id="j1")
        async with app.run_test(size=(120, 40)) as pilot:
            await settle(pilot, lambda: isinstance(app.screen, JobView))
            view = app.screen
            await pilot.pause()
            assert client.asked == [] and view.io_timer is None                    # the dashboard tab does not poll
            await pilot.press("2")
            await settle(pilot, lambda: bool(client.asked))
            assert view.io_timer is not None and "limit=5" in client.asked[0]
            await settle(pilot, lambda: "L001199.A9" in str(view.query_one("#jv-screen").render()))
            assert view.interval == 1.5
            await pilot.press("full_stop")
            assert view.interval == 2.0
            await pilot.press("comma", "comma")
            assert view.interval == 1.0
            await pilot.press("1")
            assert view.io_timer is None                                            # left the tab: no more polling
            await pilot.press("tab")
            assert view.tab == "io" and view.io_timer is not None
            await pilot.press("3")
            assert view.io_timer is None and view.tab == "progress"
    asyncio.run(go())


def test_attach_live_io_reads_the_run_directory(isolated, monkeypatch):
    cfg = config.load()
    run = write_run(cfg.out, "running")
    monkeypatch.setenv(progress.ENV, str(run.dir / "progress"))
    progress.sample("L7", "in text 가나다", "out text", worker="w3", force=True)
    monkeypatch.delenv(progress.ENV)

    async def go():
        app = attach.AttachApp(run.dir)
        app.clock = lambda: time.time()
        async with app.run_test(size=(120, 40)) as pilot:
            await settle(pilot, lambda: isinstance(app.screen, attach.AttachView))
            await pilot.press("2")
            await settle(pilot, lambda: "L7" in str(app.screen.query_one("#jv-screen").render()))
            text = str(app.screen.query_one("#jv-screen").render())
            assert "in text 가나다" in text and "out text" in text and "w3" in text
    asyncio.run(go())


def test_endpoint_states_are_english_in_english_and_wide_screens_do_not_cut_the_last_error():
    job = llm_job()
    th = dashkit.Theme("unicode", False)
    en = plain(dashview.screen(job, [], (160, 45), th, NOW, lang="en"))
    assert "작동" not in en and "쿨다운" not in en and "cooldown" in en
    assert "last error: HTTP 429 rate limit" in en and "…" not in en.split("endpoints")[1].split("workers")[0]
    ko = plain(dashview.screen(job, [], (160, 45), th, NOW, lang="ko"))
    assert "작동" in ko and "쿨다운" in ko
    assert dashview.state_text("작동 (가득)", "en") == "working (full)"


def test_a_dashboard_that_was_never_stopped_does_not_write_into_another_jobs_progress(monkeypatch, tmp_path):
    """Regression: a leaked Dash thread overwrote done/total of the next job in the process (done 23 of 10)."""
    class Client:
        model = backend = "x"
    first, second = tmp_path / "a", tmp_path / "b"
    monkeypatch.setenv(progress.ENV, str(first))
    monkeypatch.delenv(progress.PHASE_ENV, raising=False)
    leaked = tui.Dash("old", 50, Client(), draw=False, refresh=0.05)
    leaked.update(23, total=50, ok=23)
    monkeypatch.setenv(progress.ENV, str(second))
    progress.phase("collecting", total=10, unit="job")
    progress.update(done=7, force=True)
    leaked._publish(True)
    leaked._publish()
    got = progress.read(second)
    leaked.stop()
    assert (got["done"], got["total"], got["phase"]) == (7, 10, "collecting")


# ---- TU2: UI language, key bar at narrow widths, hints

def test_ui_lang_prefers_lawlean_lang_then_the_locale():
    assert jobscreen.ui_lang({"LAWLEAN_LANG": "ko", "LANG": "en_US.UTF-8"}) == "ko"
    assert jobscreen.ui_lang({"LAWLEAN_LANG": "EN", "LANG": "ko_KR.UTF-8"}) == "en"
    assert jobscreen.ui_lang({"LANG": "ko_KR.UTF-8"}) == "ko"
    assert jobscreen.ui_lang({"LC_ALL": "en_US.UTF-8", "LANG": "ko_KR.UTF-8"}) == "en"


def test_job_view_in_korean_uses_the_dashview_strings():
    text = plain(jobscreen.job_lines(llm_job(), [], (120, 40), color=False, now=NOW, lang="ko"))
    assert "엔드포인트" in text and "작업자" in text and "대시보드" in text
    assert "endpoints" not in text


@pytest.mark.parametrize("width", [60, 80, 100, 140])
def test_key_bar_never_cuts_a_hint(width):
    lines = jobscreen.job_lines(llm_job(), [], (width, 24), color=False, now=NOW)
    bar = plain(lines[-1:])
    assert len(bar.rstrip()) <= width - 1
    assert "q detach" in bar
    rest = bar
    for k, lb in jobscreen.KEYS:
        rest = rest.replace(f" {k} {lb} ", " ")
    assert not rest.strip(), f"a hint is cut or unknown: {rest!r}"      # only whole hints are in the bar


def test_key_bar_lists_v_and_the_tabs_of_the_app_have_hints():
    from lawlean.tui import app as tuiapp
    from lawlean.tui.viewscreen import KEYS_STEPS
    assert ("v", "steps") in jobscreen.KEYS
    assert "a:" in tuiapp.RUNS_HINT and "d:" in tuiapp.PRESETS_HINT
    assert any(b.key == "t" for b in tuiapp.RunView.BINDINGS) and ("t", "job") in KEYS_STEPS
