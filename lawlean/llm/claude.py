# SPDX-License-Identifier: Apache-2.0
"""Anthropic (Claude) backend: LAWLEAN_BACKEND=anthropic, default model claude-haiku-5-5, official `anthropic` SDK.
Auth: `ant auth login` (Claude Console sign-in) or ANTHROPIC_API_KEY.

Two ways to run:
  - synchronous, same interface as lawlean.llm.ollama.Ollama (chat_json/ping/model/...) — for smoke tests
  - Message Batches (50 % price, results within 24 h): build_params() gives the request body, submit()/poll()/
    results() wrap the batch calls; 13_sym_run.py --batch drives rounds (the default for this backend).

Prompt caching: the system block (stable across every request of a task) carries cache_control, so after the
first request its tokens are read from cache (0.1×). JSON comes from the prompt (no forced tool, no
output_config.format: our schemas are not all strict-compatible); ``` fences are stripped. stop_reason
refusal / max_tokens are reported as errors. Haiku 5.5 rejects non-default temperature, so none is sent;
thinking: off → {"type": "disabled"} (allowed at effort ≤ high), on → adaptive, None → no setting is sent (the model's
default). LAWLEAN_EFFORT sets effort.
Cost per request is computed from usage (prices below; batch = half) and goes to runlog.
"""
from __future__ import annotations

import json
from pathlib import Path
import os
import re
import sys
import time
from typing import Any

from lawlean.llm import runlog
from lawlean.llm.ollama import AnswerError, OllamaError

# $ per million tokens (input, output) — Claude Haiku 5.5, prompts ≤ 100K tokens (×5 above: $0.50 / $2.50)
PRICES = {"claude-haiku-5-5": (0.10, 0.50), "claude-sonnet-5-5": (2.0, 10.0), "claude-opus-5-5": (4.0, 20.0)}
_unpriced: set = set()     # unlisted models already warned about
CACHE_READ, CACHE_WRITE = 0.1, 1.25    # 5-minute writes; 1-hour writes cost 2× (usage splits them, see cost())


class ClaudeError(AnswerError):
    def __init__(self, msg: str, meta: dict | None = None) -> None:
        super().__init__(msg)
        self.meta = meta or {}


def cache_writes(u: dict) -> tuple[int, int]:
    """(5-minute, 1-hour) cache write tokens. The total cache_creation_input_tokens wins when the per-TTL
    breakdown is missing or smaller (the remainder is counted as 1-hour, the TTL 13_sym_run uses)."""
    cc = u.get("cache_creation") or {}
    w5 = cc.get("ephemeral_5m_input_tokens") or 0
    w1 = cc.get("ephemeral_1h_input_tokens") or 0
    tot = u.get("cache_creation_input_tokens") or 0
    if tot > w5 + w1:
        if cc:
            w1 += tot - w5 - w1
        else:
            w5 = tot
    return w5, w1


def cost(model: str, u: dict, batch: bool = False) -> float:
    if model not in PRICES and model not in _unpriced:
        _unpriced.add(model)
        print(f"warning: no price for model {model!r}: costs and budgets use the claude-haiku-5-5 price, "
              f"which may be far too low", file=sys.stderr)
    pin, pout = PRICES.get(model, PRICES["claude-haiku-5-5"])
    inp = (u.get("input_tokens") or 0) + (u.get("cache_read_input_tokens") or 0) + \
        (u.get("cache_creation_input_tokens") or sum((u.get("cache_creation") or {}).values()))
    if model == "claude-haiku-5-5" and inp > 100_000:
        pin, pout = 0.50, 2.50
    w5, w1 = cache_writes(u)     # split by TTL: 5-minute writes 1.25×, 1-hour writes 2×
    write = CACHE_WRITE * w5 + 2.0 * w1
    c = ((u.get("input_tokens") or 0) + CACHE_READ * (u.get("cache_read_input_tokens") or 0) + write) * pin / 1e6 \
        + (u.get("output_tokens") or 0) * pout / 1e6
    return c * (0.5 if batch else 1.0)


def parse_message(msg: Any, model: str, batch: bool = False) -> tuple[dict, dict]:
    """Message (SDK object or dict) → (parsed JSON, meta). Raises OllamaError on refusal / truncation / bad JSON."""
    m = msg if isinstance(msg, dict) else msg.to_dict()
    u = m.get("usage") or {}
    meta = {"model": m.get("model") or model, "prompt_tokens": (u.get("input_tokens") or 0) + (u.get("cache_read_input_tokens") or 0)
            + (u.get("cache_creation_input_tokens") or 0), "output_tokens": u.get("output_tokens"),
            "cached_tokens": u.get("cache_read_input_tokens") or 0, "cache_write_tokens": u.get("cache_creation_input_tokens") or 0,
            "finish": m.get("stop_reason"), "cost": round(cost(model, u, batch), 8), "endpoint": "anthropic" + ("-batch" if batch else "")}
    if m.get("stop_reason") == "refusal":
        d = m.get("stop_details") or {}
        raise ClaudeError(f"refusal: {d.get('category')} {d.get('explanation') or ''}".strip(), meta)
    if m.get("stop_reason") == "schema_enforcement_failed":        # the text may be cut short: never an answer
        raise ClaudeError("schema_enforcement_failed: 답이 형식에 맞지 않음", meta)
    text = "".join(b.get("text", "") for b in m.get("content") or [] if b.get("type") == "text").strip()
    if m.get("stop_reason") == "max_tokens":
        raise ClaudeError(f"max_tokens: 답이 잘림 ({meta['output_tokens']} 토큰)", meta)
    if text.startswith("```"):
        text = re.sub(r"^```(?:json)?\s*|\s*```$", "", text)
    try:
        return json.loads(text), meta
    except json.JSONDecodeError as e:
        raise ClaudeError(f"JSONDecodeError: {e}: {text[:200]!r}", meta) from None


def parse_result(r: dict, model: str) -> tuple[str, dict | None, dict, str]:
    """One raw batch result line {custom_id, result: {type, message | error}} → (custom_id, parsed, meta, error)."""
    res = r.get("result") or {}
    t = res.get("type")
    if t == "succeeded":
        try:
            parsed, meta = parse_message(res["message"], model, batch=True)
            return r["custom_id"], parsed, meta, ""
        except ClaudeError as e:
            return r["custom_id"], None, e.meta, str(e)
    if t == "errored":
        err = (res.get("error") or {}).get("error") or res.get("error") or {}
        return r["custom_id"], None, {}, f"errored {err.get('type')}: {err.get('message', '')}"
    return r["custom_id"], None, {}, str(t)          # canceled / expired → resubmit


def results_from_file(path, model: str):
    """Yield parse_result() for every line of a saved raw batch result file."""
    with Path(path).open(encoding="utf-8") as fh:
        for ln in fh:
            if ln.strip():
                yield parse_result(json.loads(ln), model)


class Claude:
    backend = "anthropic"

    def __init__(self, model: str | None = None, max_tokens: int | None = None, timeout: float | None = None,
                 name: str | None = None) -> None:
        try:
            import anthropic
        except ImportError:
            raise SystemExit("anthropic 패키지가 없음: pip install anthropic") from None
        self.model = model or os.environ.get("LAWLEAN_MODEL") or "claude-haiku-5-5"
        if ":" in self.model:          # an Ollama tag left in LAWLEAN_MODEL
            self.model = "claude-haiku-5-5"
        self.max_tokens = int(max_tokens or os.environ.get("LAWLEAN_MAX_TOKENS") or 16000)
        self.effort = os.environ.get("LAWLEAN_EFFORT") or None
        self.client = anthropic.Anthropic(timeout=float(timeout or os.environ.get("LAWLEAN_TIMEOUT") or 600), max_retries=3)
        self.name = name or "anthropic"
        self.host = "api.anthropic.com"
        self.seed = 0
        self.num_ctx = 0
        self.inflight = 0
        self.last_error = ""

    def ping(self) -> list[str]:
        self.client.models.retrieve(self.model)
        return [self.model]

    def build_params(self, system, user, think: bool | None = None, ttl: str | None = None) -> dict[str, Any]:
        """system: a string, or a sequence of blocks (e.g. task instructions, law glossary), each with its own
        cache breakpoint. user: a string, or (prefix, rest) — the prefix (e.g. a law's whole lexicon, identical for all its
        articles) gets a second cache breakpoint after the system block."""
        cc: dict[str, Any] = {"type": "ephemeral", **({"ttl": ttl} if ttl else {})}
        if isinstance(user, (tuple, list)):
            content: Any = [{"type": "text", "text": user[0], "cache_control": cc}, {"type": "text", "text": user[1]}]
        else:
            content = user
        p: dict[str, Any] = {
            "model": self.model, "max_tokens": self.max_tokens,
            "system": [{"type": "text", "text": s, "cache_control": cc}
                       for s in ([system] if isinstance(system, str) else system) if s],
            "messages": [{"role": "user", "content": content}]}
        if think is not None:
            p["thinking"] = {"type": "adaptive"} if think else {"type": "disabled"}
        if self.effort:
            p["output_config"] = {"effort": self.effort}
        return p

    def chat_json(self, system: str, user: str, schema: dict[str, Any] | None = None, temperature: float = 0.0,
                  retries: int = 3, think: bool | None = None, num_ctx: int | None = None) -> tuple[dict, dict]:
        import anthropic
        if schema:   # JSON from the prompt; show the schema so the model follows it
            sch = "\n\n[출력 JSON 스키마]\n" + json.dumps(schema, ensure_ascii=False)
            user = (user[0], user[1] + sch) if isinstance(user, (tuple, list)) else user + sch
        params = self.build_params(system, user, think)
        last: Exception | None = None
        for attempt in range(max(1, retries)):
            t0 = time.time()
            self.inflight += 1
            try:
                msg = self.client.messages.create(**params)
                parsed, meta = parse_message(msg, self.model)
                meta["elapsed"] = round(time.time() - t0, 2)
                runlog.record(meta, True, attempt + 1)
                return parsed, meta
            except ClaudeError as e:
                meta = dict(e.meta, elapsed=round(time.time() - t0, 2))
                runlog.record(meta, False, attempt + 1, str(e)[:200])
                last = e
                if str(e).startswith("refusal"):
                    break
            except (anthropic.APIConnectionError, anthropic.RateLimitError, anthropic.InternalServerError) as e:
                runlog.record({"elapsed": round(time.time() - t0, 2), "endpoint": self.name}, False, attempt + 1, repr(e))
                last = e
                time.sleep(2 ** attempt)
            except anthropic.APIStatusError as e:   # 400/401/403/404: retrying does not help
                runlog.record({"elapsed": round(time.time() - t0, 2), "endpoint": self.name}, False, attempt + 1, repr(e))
                raise OllamaError(f"anthropic {e.status_code}: {e.message}") from None
            finally:
                self.inflight -= 1
        self.last_error = f"{time.strftime('%H:%M')} {str(last)[:120]}"
        if isinstance(last, ClaudeError):    # the answer itself: the caller counts it as a try
            raise last
        raise OllamaError(f"anthropic {self.model}: {last}")

    # ------------------------------------------------------------ batches
    def submit(self, requests: list[tuple[str, dict]]) -> str:
        """requests = [(custom_id, params)] → batch id."""
        from anthropic.types.message_create_params import MessageCreateParamsNonStreaming
        from anthropic.types.messages.batch_create_params import Request
        b = self.client.messages.batches.create(requests=[
            Request(custom_id=cid, params=MessageCreateParamsNonStreaming(**p)) for cid, p in requests])
        return b.id

    def status(self, batch_id: str) -> dict:
        b = self.client.messages.batches.retrieve(batch_id)
        c = b.request_counts
        return {"id": b.id, "status": b.processing_status, "processing": c.processing, "succeeded": c.succeeded,
                "errored": c.errored, "canceled": c.canceled, "expired": c.expired}

    def download(self, batch_id: str, path, tick=None) -> Path:
        """Save the raw result lines of a batch (the API's JSONL, one {custom_id, result} per line, usage
        included) to path. Written to a .part file and renamed when complete; an existing complete file is
        never overwritten. Results stay downloadable for 29 days after the batch was created. tick() is called
        after each result line (progress; raising from it aborts and removes the .part file)."""
        path = Path(path)
        if path.exists():
            return path
        path.parent.mkdir(parents=True, exist_ok=True)
        part = path.with_name(path.name + ".part")
        try:
            with part.open("w", encoding="utf-8") as fh:
                for r in self.client.messages.batches.results(batch_id):
                    fh.write(json.dumps(r.to_dict(), ensure_ascii=False) + "\n")
                    if tick:
                        tick()
            part.replace(path)
        except BaseException:
            part.unlink(missing_ok=True)
            raise
        return path

    def results(self, batch_id: str, raw_dir=None):
        """Yield (custom_id, parsed | None, meta, error) in any order. With raw_dir the raw results are saved
        first to raw_dir/<batch_id>.jsonl (kept for good) and parsed from that file."""
        if raw_dir is not None:
            yield from results_from_file(self.download(batch_id, Path(raw_dir) / f"{batch_id}.jsonl"), self.model)
            return
        for r in self.client.messages.batches.results(batch_id):
            yield parse_result(r.to_dict(), self.model)
