# SPDX-License-Identifier: Apache-2.0
"""Usage log for LLM runs: every request the client makes is recorded, and each run writes machine-readable
stats (JSON) plus a short markdown summary, with cumulative totals over all runs of the same name (resumes).

  from lawlean.llm import runlog
  rl = runlog.start(out_dir / "runlog", "sym_run6h", client, args)    # once, after the client exists
  runlog.call_with({"law": law, "task": "sym"}, client.chat_json, ...)  # or runlog.set_context(law=…) per thread
  (written every 100 requests, at rl.finish(), and at exit — Ctrl-C included)

Files in <dir>/: <name>_<stamp>.json (one run), <name>_summary.json and <name>_summary.md (all runs of <name>).
Recorded per request by lawlean/llm/ollama.py: ok/failed, attempt, prompt/output tokens, cached prompt tokens
(OpenAI-compatible servers that report them; Ollama does not), thinking characters (≈ tokens / 1.5 for Korean
is not exact, so characters are kept), latency, decode seconds. Breakdown by the context keys (law, task …).
LLM 실행 사용량 기록: 요청마다 토큰·지연을 모으고, 실행마다 JSON + 요약 md, 같은 이름 실행들의 누적 합계.
"""
from __future__ import annotations

import atexit
import datetime as dt
import hashlib
import json
import os
import socket
import subprocess
import threading
import time
from collections import defaultdict
from pathlib import Path
from typing import Any

_local = threading.local()
_current: "RunLog | None" = None
ROOT = Path(__file__).resolve().parents[2]


def set_context(**kw: Any) -> None:
    _local.ctx = {k: v for k, v in kw.items() if v is not None}


def call_with(ctx: dict, fn, *args, **kwargs):
    """Run fn in this thread with the given context (for executor jobs)."""
    old = getattr(_local, "ctx", None)
    _local.ctx = ctx
    try:
        return fn(*args, **kwargs)
    finally:
        _local.ctx = old


def record(meta: dict | None, ok: bool, attempt: int = 1, error: str = "") -> None:
    from lawlean.platform import watchdog
    watchdog.kick()                        # a request finished: the process is alive
    if _current is not None:
        ctx = dict(getattr(_local, "ctx", None) or {})
        if meta and meta.get("endpoint"):      # multi-endpoint pools: usage/cost per endpoint and model
            ctx["endpoint"] = meta["endpoint"]
            ctx["model"] = meta.get("model") or ""
        _current.add(meta or {}, ok, attempt, error, ctx)


def _git() -> dict:
    def run(*a):
        try:
            return subprocess.run(["git", "-C", str(ROOT), *a], capture_output=True, text=True, timeout=5).stdout.strip()
        except Exception:  # noqa: BLE001
            return ""
    return {"commit": run("rev-parse", "--short", "HEAD"), "dirty": bool(run("status", "--porcelain", "--untracked-files=no"))}


def _pct(xs: list[float], p: float) -> float:
    if not xs:
        return 0.0
    xs = sorted(xs)
    return round(xs[min(len(xs) - 1, int(p * (len(xs) - 1) + 0.5))], 2)


class RunLog:
    def __init__(self, d: Path, name: str, client: Any, args: Any = None):
        self.d, self.name = d, name
        self.d.mkdir(parents=True, exist_ok=True)
        self.stamp = dt.datetime.now().strftime("%Y%m%d_%H%M%S")
        self.t0 = time.time()
        self.lock = threading.Lock()
        self.reqs: list[dict] = []
        a = {k: (str(v) if isinstance(v, Path) else v) for k, v in (vars(args).items() if args is not None else [])
             if isinstance(v, (str, int, float, bool, Path, type(None), list))}
        self.info = {"name": name, "stamp": self.stamp, "start": dt.datetime.now().astimezone().isoformat(timespec="seconds"),
                     "model": getattr(client, "model", ""), "backend": getattr(client, "backend", ""),
                     "server": getattr(client, "host", ""), "machine": socket.gethostname(), "git": _git(),
                     "args": a, "env": {k: os.environ[k] for k in os.environ if k.startswith("LAWLEAN_")}}
        self.finished = False

    def record_prompts(self, paths: list[Path], root: Path | None = None) -> dict:
        """Record the sha256 of the prompt files this run sends (info["prompts"], info["prompt_hash"] = their
        combined hash), so a rerun manifest can say which wording produced its answers. Missing files are skipped.
        이 실행이 보내는 프롬프트 파일의 해시를 실행 기록에 남긴다."""
        files = {}
        for p in paths:
            p = Path(p)
            if p.is_file():
                key = p.relative_to(root).as_posix() if root and p.is_relative_to(root) else p.name
                files[key] = hashlib.sha256(p.read_bytes()).hexdigest()
        self.info["prompts"] = files
        self.info["prompt_hash"] = hashlib.sha256("".join(f"{k}:{v}\n" for k, v in files.items()).encode()).hexdigest() \
            if files else None
        return files

    def add(self, meta: dict, ok: bool, attempt: int, error: str, ctx: dict) -> None:
        r = {"ok": ok, "attempt": attempt, "t": round(time.time() - self.t0, 2), "ctx": ctx, "error": error[:200],
             "prompt": meta.get("prompt_tokens") or 0, "output": meta.get("output_tokens") or 0,
             "cached": meta.get("cached_tokens") or 0, "think_chars": meta.get("thinking_chars") or 0,
             "latency": meta.get("elapsed") or 0, "decode_sec": meta.get("eval_sec") or 0,
             "prompt_sec": meta.get("prompt_sec") or 0, "lang_retry": bool(meta.get("lang_retry")),
             "reasoning": meta.get("reasoning_tokens") or 0, "cost": meta.get("cost") or 0.0}
        with self.lock:
            self.reqs.append(r)
            n = len(self.reqs)
        if n % 100 == 0:
            self.write()

    def stats(self) -> dict:
        with self.lock:
            rs = list(self.reqs)
        ok = [r for r in rs if r["ok"]]
        wall = time.time() - self.t0
        out = sum(r["output"] for r in ok)
        dec = sum(r["decode_sec"] for r in ok)
        s = {"wall_sec": round(wall, 1), "requests": len(rs), "ok": len(ok), "failed": len(rs) - len(ok),
             "retried": sum(1 for r in rs if r["attempt"] > 1), "lang_retries": sum(r["lang_retry"] for r in rs),
             "prompt_tokens": sum(r["prompt"] for r in ok), "cached_prompt_tokens": sum(r["cached"] for r in ok),
             "output_tokens": out, "thinking_chars": sum(r["think_chars"] for r in ok),
             "reasoning_tokens": sum(r.get("reasoning", 0) for r in ok), "cost_usd": round(sum(r.get("cost", 0) for r in rs), 6),
             "tok_per_sec_wall": round(out / wall, 1) if wall else 0,
             "tok_per_sec_decode_per_stream": round(out / dec, 1) if dec else None,
             "latency_p50": _pct([r["latency"] for r in ok], .5), "latency_p90": _pct([r["latency"] for r in ok], .9),
             "req_per_min": round(len(ok) / wall * 60, 2) if wall else 0}
        by: dict[str, dict] = defaultdict(lambda: defaultdict(lambda: {"requests": 0, "ok": 0, "prompt_tokens": 0, "output_tokens": 0, "cost_usd": 0.0}))
        for r in rs:
            for k, v in r["ctx"].items():
                b = by[k][str(v)]
                b["requests"] += 1
                b["ok"] += int(r["ok"])
                b["prompt_tokens"] += r["prompt"] if r["ok"] else 0
                b["output_tokens"] += r["output"] if r["ok"] else 0
                b["cost_usd"] += r.get("cost", 0)
        s["by"] = {k: dict(sorted(v.items(), key=lambda kv: -kv[1]["output_tokens"])) for k, v in by.items()}
        return s

    def write(self, final: bool = False) -> None:
        st = self.stats()
        info = dict(self.info, end=dt.datetime.now().astimezone().isoformat(timespec="seconds"), finished=final)
        (self.d / f"{self.name}_{self.stamp}.json").write_text(json.dumps({**info, "stats": st}, ensure_ascii=False, indent=1),
                                                              encoding="utf-8")
        self._summary()

    def _summary(self) -> None:
        runs = []
        for p in sorted(self.d.glob(f"{self.name}_2*.json")):
            try:
                runs.append(json.loads(p.read_text(encoding="utf-8")))
            except (OSError, json.JSONDecodeError):
                pass
        keys = ("wall_sec", "requests", "ok", "failed", "retried", "prompt_tokens", "cached_prompt_tokens",
                "output_tokens", "thinking_chars", "reasoning_tokens", "cost_usd")
        tot = {k: sum(r["stats"].get(k) or 0 for r in runs) for k in keys}
        tot["runs"] = len(runs)
        tot["models"] = sorted({r.get("model", "") for r in runs})
        by: dict[str, dict] = defaultdict(lambda: defaultdict(lambda: {"requests": 0, "ok": 0, "prompt_tokens": 0, "output_tokens": 0, "cost_usd": 0.0}))
        for r in runs:
            for k, v in (r["stats"].get("by") or {}).items():
                for kk, b in v.items():
                    for f in b:
                        by[k][kk][f] = by[k][kk].get(f, 0) + b[f]
        (self.d / f"{self.name}_summary.json").write_text(json.dumps({"name": self.name, "total": tot, "by": by,
                                                                     "runs": [{**{k: r.get(k) for k in ("stamp", "start", "end", "model", "backend", "server", "git", "prompts", "prompt_hash")},
                                                                               "stats": {k: v for k, v in r["stats"].items() if k != "by"}} for r in runs]},
                                                                    ensure_ascii=False, indent=1), encoding="utf-8")
        h = lambda n: f"{n:,}"  # noqa: E731
        md = [f"# LLM 사용량 — {self.name}", "",
              f"- 실행 {tot['runs']}회, 모델 {', '.join(tot['models'])}, 총 {tot['wall_sec'] / 3600:.2f}시간",
              f"- 요청 {h(tot['requests'])} (성공 {h(tot['ok'])}, 실패 {h(tot['failed'])}, 재시도 {h(tot['retried'])})",
              f"- 입력 토큰 {h(tot['prompt_tokens'])} (캐시 보고분 {h(tot['cached_prompt_tokens'])}), 출력 토큰 {h(tot['output_tokens'])}, "
              f"thinking 문자 {h(tot['thinking_chars'])}, reasoning 토큰 {h(tot['reasoning_tokens'])}, 비용 ${tot['cost_usd']:.4f} (보고된 것만)", "",
              "| 실행 | 모델 | 커밋 | 시간 | 요청(성공/실패) | 입력 토큰 | 출력 토큰 | tok/s | 지연 p50/p90 |", "|---|---|---|---|---|---|---|---|---|"]
        for r in runs:
            s = r["stats"]
            md.append(f"| {r['stamp']} | {r.get('model')} | {r.get('git', {}).get('commit', '')} | {s['wall_sec'] / 3600:.2f}h | "
                      f"{s['ok']}/{s['failed']} | {h(s['prompt_tokens'])} | {h(s['output_tokens'])} | {s['tok_per_sec_wall']} | "
                      f"{s['latency_p50']}/{s['latency_p90']}s |")
        for k, v in by.items():
            md += ["", f"## {k} 별 (출력 토큰 상위 30)", "", f"| {k} | 요청(성공) | 입력 토큰 | 출력 토큰 | 비용 $ |", "|---|---|---|---|---|"]
            for kk, b in sorted(v.items(), key=lambda kv: -kv[1]["output_tokens"])[:30]:
                md.append(f"| {kk} | {b['requests']} ({b.get('ok', 0)}) | {h(b['prompt_tokens'])} | {h(b['output_tokens'])} | {b.get('cost_usd', 0):.4f} |")
        (self.d / f"{self.name}_summary.md").write_text("\n".join(md) + "\n", encoding="utf-8")

    def finish(self) -> None:
        global _current
        if self.finished:
            return
        self.finished = True
        self.write(final=True)
        if _current is self:
            _current = None


def finish_current() -> None:
    if _current is not None:
        _current.finish()


def start(d: Path, name: str, client: Any, args: Any = None) -> RunLog:
    global _current
    rl = RunLog(Path(d), name, client, args)
    _current = rl
    atexit.register(rl.finish)
    return rl


def sym_run_dir(out: Path, name: str | None, new: bool = False) -> Path:
    """out/sym_run/<dir>: `name` as given (an alias such as run6h), "latest" (or None when not new) = the most
    recently active run, None with new=True = a fresh timestamp directory. 기본 이름은 시각, 별칭 가능."""
    root = Path(out) / "sym_run"
    if name and name != "latest":
        return root / name
    if new and not name:
        return root / dt.datetime.now().strftime("%Y%m%d_%H%M%S")
    runs = [p for p in root.glob("*") if p.is_dir() and (p / "plan.tsv").exists()
            and not p.name.endswith("__cmp")] if root.exists() else []      # 16_sym_compare's scratch copies
    if not runs:
        raise SystemExit(f"{root} 에 실행 기록이 없음 (13_sym_run 먼저)")
    def last(p: Path) -> float:
        f = p / "answers.jsonl"
        return (f if f.exists() else p / "plan.tsv").stat().st_mtime
    return max(runs, key=last)
