# SPDX-License-Identifier: Apache-2.0
"""Load balancing over several LLM endpoints from one JSON file (local Ollama, vLLM/NVIDIA-style OpenAI APIs,
OpenRouter). The pool has the same interface as lawlean.llm.ollama.Ollama (chat_json, ping, model, backend, host),
so every script takes it via make_client(); select it with --backends FILE or LAWLEAN_BACKENDS=FILE, or put the same
object under "pool" in ~/.lawlean/settings.json (--backends, --backend, LAWLEAN_BACKENDS and LAWLEAN_BACKEND win over it).

Scheduling: each request goes to the endpoint with the most free capacity (weight × free share of
max_concurrency) that is under its requests-per-minute and daily limits and not cooling down. On failure the
request moves to another endpoint: HTTP 429 → that endpoint cools down (60 s, doubling, ≤ 15 min); timeouts and
connection errors → 30 s doubling; daily quota messages (HTTP 402, "per-day") → endpoint off until tomorrow;
broken JSON → no penalty, just another try. Daily counts persist in ~/.cache/lawlean/pool_usage.json, so a
resumed run does not reset a free tier's daily cap. Every answer's meta carries endpoint + model and runlog
breaks usage and cost down by both (mixing models changes results; record which model made which answer).

여러 LLM 엔드포인트에 요청을 나눠 보낸다. 여유 용량·분당/일일 한도·429 쿨다운을 보고 고르고, 실패하면 다른 곳으로.

Config (see server/backends.example.json):
{"endpoints": [
  {"name": "local", "backend": "ollama", "base_url": "http://localhost:11434", "model": "qwen4:35b-a3b",
   "max_concurrency": 8, "weight": 1},
  {"name": "nvidia", "backend": "openai", "base_url": "https://integrate.api.nvidia.com/v1",
   "api_key_env": "NVIDIA_API_KEY", "model": "...", "max_concurrency": 4, "rpm": 40, "think_param": false},
  {"name": "or-free", "backend": "openrouter", "api_key_env": "OPENROUTER_API_KEY", "model": "...:free",
   "max_concurrency": 2, "rpm": 20, "daily": 1000}]}
Top-level "workers": default thread count for the scripts (omitted → sum of max_concurrency of the
endpoints in use); a --workers on the command line overrides it.
Optional per endpoint: enabled (false skips), timeout, max_tokens, num_ctx, provider (OpenRouter routing),
extra (merged into each payload), think_param. Top-level "defaults" fills missing keys of every endpoint.
"""
from __future__ import annotations

import collections
import datetime as dt
import json
import os
import sys
import threading
import time
from pathlib import Path
from typing import Any

from lawlean.llm.ollama import AnswerError, Ollama, OllamaError
from lawlean.platform import config

USAGE = Path(os.environ.get("LAWLEAN_POOL_USAGE") or Path.home() / ".cache" / "lawlean" / "pool_usage.json")


class Endpoint:
    def __init__(self, cfg: dict[str, Any]):
        self.cfg = cfg
        self.name = cfg["name"]
        # environment first, then ~/.lawlean/secrets.json (lawlean.platform.config.get_secret)
        key = (config.get_secret(cfg["api_key_env"]) or "") if cfg.get("api_key_env") else cfg.get("api_key")
        if cfg.get("api_key_env") and not key:
            raise ValueError(f"{self.name}: {cfg['api_key_env']} is not set (environment or ~/.lawlean/secrets.json)")
        if cfg.get("backend") == "anthropic":
            from lawlean.llm.claude import Claude
            self.client = Claude(cfg.get("model"), cfg.get("max_tokens"), cfg.get("timeout"), name=self.name)
        else:
            self.client = Ollama(cfg.get("base_url"), cfg.get("model"), cfg.get("num_ctx"), cfg.get("timeout"),
                                 backend=cfg.get("backend", "ollama"), max_tokens=cfg.get("max_tokens"), api_key=key,
                                 name=self.name, provider=cfg.get("provider"), extra=cfg.get("extra"),
                                 think_param=cfg.get("think_param", True))
        local_guess = cfg.get("backend", "ollama") == "ollama"
        # a missing max_concurrency used to mean 1 → one request at a time (2026-12-10); local servers default to 8
        self.max_conc = max(1, int(cfg.get("max_concurrency") or (8 if local_guess else 4)))
        self.rpm = int(cfg.get("rpm") or 0)
        self.daily = int(cfg.get("daily") or 0)
        self.weight = float(cfg.get("weight", 1.0))
        self.inflight = 0
        self.starts: collections.deque[float] = collections.deque()
        self.cool_until = 0.0
        self.fails = 0
        self.off_day = ""           # date string when the daily quota ran out
        self.used_today = 0
        self.ok = self.err = 0
        self.last_error = ""
        self.cool_started = 0.0
        # cooldown policy: a local server (ollama, or no rpm/daily limits) that is slow is alive, not down
        local = cfg.get("backend", "ollama") == "ollama" or not (self.rpm or self.daily or cfg.get("api_key_env"))
        self.local = bool(cfg.get("local", local))
        self.cool_base = float(cfg.get("cooldown", 5 if self.local else 30))
        self.cool_max = float(cfg.get("max_cooldown", 60 if self.local else 300))

    def available(self, now: float, today: str) -> bool:
        if self.off_day == today or now < self.cool_until or self.inflight >= self.max_conc:
            return False
        if self.daily and self.used_today >= self.daily:
            return False
        while self.starts and now - self.starts[0] > 60:
            self.starts.popleft()
        return not (self.rpm and len(self.starts) >= self.rpm)

    def score(self) -> float:
        return self.weight * (1 - self.inflight / self.max_conc)

    def penalize(self, msg: str, today: str, started: float) -> str:
        low = msg.lower()
        if "jsondecodeerror" in low:
            return "json (쿨다운 없음)"
        if "http 402" in low or "per-day" in low or "per day" in low or "free-models-per-day" in low:
            self.off_day = today
            return "일일 한도 소진"
        if self.local and ("timed out" in low or "timeout" in low):
            return "타임아웃 (로컬 서버는 느릴 뿐이라 쿨다운 없음)"
        if started < self.cool_started:
            # this request was already in flight when the endpoint went into cooldown: one outage is counted once,
            # not once per concurrent request (8 parallel failures used to mean a 15-minute pause)
            return f"쿨다운 중 ({int(max(0, self.cool_until - time.time()))}s)"
        self.fails += 1
        base = self.cool_base * (2 if "http 429" in low else 1)
        wait = min(self.cool_max, base * 2 ** min(self.fails - 1, 10))
        self.cool_started = time.time()
        self.cool_until = self.cool_started + wait
        return f"쿨다운 {wait:.0f}s"


class Pool:
    backend = "pool"

    def __init__(self, cfg: dict[str, Any], source: str = ""):
        d = cfg.get("defaults") or {}
        eps = [{**d, **e} for e in cfg.get("endpoints") or [] if e.get("enabled", True)]
        if not eps:
            raise ValueError(f"{source}: endpoints 가 비어 있음")
        names = [e["name"] for e in eps]
        if len(set(names)) != len(names):
            raise ValueError(f"{source}: name 중복 {names}")
        self.eps = [Endpoint(e) for e in eps]
        self.workers_cfg = int(cfg.get("workers") or 0)   # default worker count for scripts (--workers overrides)
        self.cv = threading.Condition()
        self._ulock = threading.Lock()
        self._usaved = 0.0
        self._waitlog = 0.0
        self.source = source
        self._load_usage()
        import atexit
        atexit.register(lambda: self._save_usage(force=True))
        self._sync()

    @classmethod
    def from_file(cls, path: str | Path) -> "Pool":
        return cls(json.loads(Path(path).read_text(encoding="utf-8")), str(path))

    # attributes the scripts read from a client
    def _sync(self) -> None:
        self.model = "+".join(dict.fromkeys(e.client.model for e in self.eps))
        self.host = "pool:" + ",".join(e.name for e in self.eps)
        self.seed = self.eps[0].client.seed
        self.num_ctx = self.eps[0].client.num_ctx
        self.capacity = sum(e.max_conc for e in self.eps)
        # --workers > pool "workers" > settings.json defaults.workers > sum of max_concurrency
        self.workers = self.workers_cfg or config.settings_workers() or self.capacity

    @staticmethod
    def _today() -> str:
        return dt.date.today().isoformat()

    def _load_usage(self) -> None:
        try:
            u = json.loads(USAGE.read_text(encoding="utf-8")).get(self._today(), {})
        except (OSError, json.JSONDecodeError):
            u = {}
        for e in self.eps:
            e.used_today = int(u.get(e.name, 0))

    def _save_usage(self, force: bool = False) -> None:
        if not any(e.daily for e in self.eps):
            return                                  # nothing to persist without daily caps
        if not force and time.time() - self._usaved < 10:
            return
        if not self._ulock.acquire(blocking=False):
            return
        self._usaved = time.time()
        try:
            USAGE.parent.mkdir(parents=True, exist_ok=True)
            try:
                allu = json.loads(USAGE.read_text(encoding="utf-8"))
            except (OSError, json.JSONDecodeError):
                allu = {}
            today = self._today()
            allu = {k: v for k, v in allu.items() if k >= (dt.date.today() - dt.timedelta(days=7)).isoformat()}
            allu.setdefault(today, {}).update({e.name: e.used_today for e in self.eps})
            USAGE.write_text(json.dumps(allu, indent=1), encoding="utf-8")
        except OSError:
            pass
        finally:
            self._ulock.release()

    def ping(self) -> list[str]:
        """Check every endpoint; drop the ones that do not answer. 응답 없는 엔드포인트는 뺀다."""
        alive, out = [], []
        for e in self.eps:
            try:
                models = e.client.ping()
                if e.client.backend == "ollama" and e.client.model not in models:
                    print(f"[pool] 경고: {e.name} 에 모델 {e.client.model} 없음 ({models[:6]})", file=sys.stderr)
                alive.append(e)
                out.append(f"{e.name}:{e.client.model}")
                print(f"[pool] OK {e.name} ({e.client.backend} {e.client.host}) {e.client.model} "
                      f"동시 {e.max_conc}" + (f", 분당 {e.rpm}" if e.rpm else "") +
                      (f", 일일 {e.daily} (오늘 {e.used_today} 사용)" if e.daily else ""), file=sys.stderr)
            except Exception as ex:  # noqa: BLE001
                print(f"[pool] 제외 {e.name} ({e.client.host}): {ex!r}", file=sys.stderr)
        if not alive:
            raise OllamaError(f"{self.source}: 응답하는 엔드포인트 없음")
        self.eps = alive
        self._sync()
        return out + [self.model]

    def _acquire(self, avoid: set[str]) -> Endpoint:
        t_wait = time.time()
        with self.cv:
            while True:
                now, today = time.time(), self._today()
                live = [e for e in self.eps if e.off_day != today and not (e.daily and e.used_today >= e.daily)]
                if not live:
                    raise OllamaError("모든 엔드포인트가 일일 한도 소진")
                ok = [e for e in live if e.available(now, today)]
                pref = [e for e in ok if e.name not in avoid]
                if not pref and (now - t_wait > 5 or all(e.name in avoid or now < e.cool_until for e in live)):
                    pref = ok           # an already-tried endpoint is fine after a short wait
                if pref:
                    e = max(pref, key=lambda x: (x.score(), -x.inflight))
                    e.inflight += 1
                    e.starts.append(now)
                    e.used_today += 1
                    return e
                if all(now < e.cool_until for e in live) and now - self._waitlog > 30:
                    self._waitlog = now
                    print("[pool] 모든 엔드포인트 쿨다운 중: " + ", ".join(
                        f"{e.name} {int(e.cool_until - now)}s" for e in live) + " — 끝나면 자동으로 이어감", file=sys.stderr)
                self.cv.wait(timeout=1.0)

    def _release(self, e: Endpoint) -> None:
        with self.cv:
            e.inflight -= 1
            self.cv.notify_all()

    def chat_json(self, system: str, user: str, schema: dict[str, Any] | None = None,
                  temperature: float = 0.0, retries: int = 3, think: bool | None = None,
                  num_ctx: int | None = None) -> tuple[dict[str, Any], dict[str, Any]]:
        tried: set[str] = set()
        last, failure = "", OllamaError
        for _ in range(max(1, retries) * max(2, len(self.eps))):
            e = self._acquire(tried)
            t_req = time.time()
            try:
                parsed, meta = e.client.chat_json(system, user, schema, temperature, 1, think, num_ctx)
                with self.cv:
                    e.fails, e.ok = 0, e.ok + 1
                meta["endpoint"], meta["model"] = e.name, meta.get("model") or e.client.model
                return parsed, meta
            except OllamaError as ex:
                with self.cv:
                    e.err += 1
                    what = e.penalize(str(ex), self._today(), t_req)
                    e.last_error = f"{time.strftime('%H:%M')} {what}: {str(ex)[:100]}"
                print(f"[pool] {e.name} 실패 → {what}: {str(ex)[:160]}", file=sys.stderr)
                tried.add(e.name)
                last = f"{e.name}: {ex}"
                failure = AnswerError if isinstance(ex, AnswerError) else OllamaError
            finally:
                self._release(e)
                self._save_usage()
        raise failure(f"pool: 모든 시도 실패 (마지막 {last[:300]})")

    def snapshot(self) -> list[dict]:
        """Per-endpoint state for the live dashboard (lawlean/platform/tui.py)."""
        now, today = time.time(), self._today()
        out = []
        with self.cv:
            for e in self.eps:
                if e.off_day == today or (e.daily and e.used_today >= e.daily):
                    st = "일일 한도 소진"
                elif now < e.cool_until:
                    st = f"쿨다운 {int(e.cool_until - now)}s"
                elif e.inflight >= e.max_conc:
                    st = "작동 (가득)"
                elif e.rpm and len([t for t in e.starts if now - t <= 60]) >= e.rpm:
                    st = "대기 (분당 한도)"
                else:
                    st = "작동"
                out.append({"name": e.name, "model": e.client.model, "state": st,
                            "inflight": f"{e.inflight}/{e.max_conc}", "daily": f"{e.used_today}/{e.daily}" if e.daily else "-",
                            "last_error": e.last_error})
        return out

    def status(self) -> str:
        return ", ".join(f"{e.name} 성공 {e.ok}/실패 {e.err}" for e in self.eps)


def make_client(host: str | None = None, model: str | None = None, num_ctx: int | None = None,
                backend: str | None = None, max_tokens: int | None = None, backends: str | None = None):
    """--backends FILE (or LAWLEAN_BACKENDS) → Pool, otherwise a single Ollama/openai/openrouter client."""
    # an explicit --backend beats a LAWLEAN_BACKENDS left in the environment (only --backends FILE beats it)
    path = backends or (None if backend else os.environ.get("LAWLEAN_BACKENDS"))
    if path:
        return Pool.from_file(path)
    # order: --backends > --backend > LAWLEAN_BACKENDS > LAWLEAN_BACKEND > settings.json pool > single-backend defaults
    if not backend and not os.environ.get("LAWLEAN_BACKEND"):
        setting = config.pool_setting()
        if setting:
            return Pool(setting[0], setting[1])
    if (backend or os.environ.get("LAWLEAN_BACKEND") or "").lower() == "anthropic":
        from lawlean.llm.claude import Claude
        return Claude(model, max_tokens)
    return Ollama(host, model, num_ctx, backend=backend, max_tokens=max_tokens)
