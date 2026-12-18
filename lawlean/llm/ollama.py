# SPDX-License-Identifier: Apache-2.0
"""LLM HTTP 클라이언트 (표준 라이브러리만 사용). Ollama 또는 OpenAI 호환 서버(vLLM/SGLang/llama.cpp).

설정 (우선순위: 인자 > 환경변수 > 기본값)
  LAWLEAN_BACKEND  ollama (기본) | openai   — openai = vLLM / SGLang / llama-server 의 /v1/chat/completions
  OLLAMA_HOST      예) http://ollama-box:11434  (Tailscale MagicDNS 이름이나 100.x IP)
                   openai 백엔드면 예) http://<llm-host>:8000  (/v1 은 붙이지 않음)
  LAWLEAN_MODEL    기본 qwen4:latest (ollama list / GET /v1/models 에 보이는 이름 그대로)
  LAWLEAN_NUM_CTX  컨텍스트 길이 (기본 16384, ollama 만)
  LAWLEAN_MAX_TOKENS 응답 최대 토큰 (기본 0 = 제한 없음). thinking 이 끝없이 길어지는 것 방지용
  LAWLEAN_TIMEOUT  요청 타임아웃 초 (기본 600)
  LAWLEAN_SEED     sampling seed (default 42). Note: with several requests batched together the server's
                   floating-point order changes, so outputs can still differ between worker counts.
  LAWLEAN_LANG_RETRY  retries when the output mixes in foreign script (default 1, 0 = off)
  OPENAI_API_KEY   openai 백엔드에서 서버가 키를 요구할 때만

구조화 출력
  ollama : /api/chat 의 format 에 JSON Schema (Ollama 0.5+)
  openai : response_format={"type":"json_schema",...} (vLLM structured outputs)
thinking 토글
  ollama : "think": true/false
  openai : chat_template_kwargs={"enable_thinking": …} (Qwen 계열 chat template)
"""
from __future__ import annotations

import json
import os
import time
import urllib.error
import urllib.request
import re
from lawlean.llm import runlog
from typing import Any


class OllamaError(RuntimeError):
    pass


class AnswerError(OllamaError):
    """The model answered and the answer is unusable (refusal, cut off, not JSON): a failed try, not an outage."""


_HANGUL = re.compile(r"[\uac00-\ud7a3\u3130-\u318f\u4e00-\u9fff]")


def label_logprobs(lps: list, key: str) -> list:
    """Top alternatives (token, probability) at the first token of the JSON value after `key`
    (e.g. the category label), from Ollama's per-token logprobs. [] if not found."""
    import math
    text, pos = "", None
    for i, t in enumerate(lps):
        tok = t.get("token", "")
        if pos is None:
            j = (text + tok).find(key)
            if j >= 0:
                pos = j + len(key)
        text += tok
        if pos is not None and len(text) > pos:
            rest = text[pos:].lstrip(' "')
            if rest:  # this token carries the first characters of the value
                return [[a.get("token", ""), round(math.exp(a.get("logprob", -99)), 3)]
                        for a in (t.get("top_logprobs") or [])][:5]
    return []


def est_tokens(text: str) -> int:
    """Conservative token estimate without a tokenizer: ~1 token per Hangul/Han character, ~3.5 chars
    per token otherwise. Real Qwen counts for Korean are usually a bit lower, so this errs on the safe side.
    토크나이저 없이 보수적으로 추정 (한글 1자 ≈ 1토큰, 그 밖 3.5자 ≈ 1토큰)."""
    h = len(_HANGUL.findall(text))
    return h + (len(text) - h + 3) // 4 + 8


def output_reserve(think: bool | None) -> int:
    """Tokens kept free for the answer (+ thinking). LAWLEAN_OUT_RESERVE overrides.
    출력(+thinking) 몫으로 비워 둘 토큰."""
    env = os.environ.get("LAWLEAN_OUT_RESERVE")
    if env:
        return int(env)
    return 8192 if think else 3072


def ctx_bucket(need: int) -> int:
    """Round a needed context up to a fixed bucket (LAWLEAN_NUM_CTX_MIN, doubling) so that consecutive laws
    usually share one value: Ollama reloads the model whenever num_ctx changes.
    num_ctx 가 바뀌면 Ollama 가 모델을 다시 올리므로 몇 개 고정 값으로 올림."""
    b = int(os.environ.get("LAWLEAN_NUM_CTX_MIN", "16384"))
    while b < need:
        b *= 2
    return b


class Ollama:
    def __init__(self, host: str | None = None, model: str | None = None,
                 num_ctx: int | None = None, timeout: float | None = None,
                 backend: str | None = None, max_tokens: int | None = None, api_key: str | None = None,
                 name: str | None = None, provider: dict | None = None, extra: dict | None = None,
                 think_param: bool = True) -> None:
        # name/provider/extra/think_param are set per endpoint by lawlean/llm/pool.py (multi-endpoint configs)
        self.backend = (backend or os.environ.get("LAWLEAN_BACKEND") or "ollama").lower()
        if self.backend not in ("ollama", "openai", "openrouter"):
            raise ValueError(f"LAWLEAN_BACKEND={self.backend!r}: ollama, openai 또는 openrouter")
        default_host = {"ollama": "http://localhost:11434", "openai": "http://localhost:8000",
                        "openrouter": "https://openrouter.ai/api"}[self.backend]
        env_host = os.environ.get("OPENROUTER_HOST") if self.backend == "openrouter" else os.environ.get("OLLAMA_HOST")
        self.host = (host or env_host or default_host).rstrip("/")
        if not self.host.startswith("http"):
            self.host = "http://" + self.host
        if self.host.endswith("/v1"):
            self.host = self.host[:-3]
        self.model = model or os.environ.get("LAWLEAN_MODEL") or "qwen4:latest"
        self.num_ctx = int(num_ctx or os.environ.get("LAWLEAN_NUM_CTX") or 16384)
        self.max_tokens = int(max_tokens or os.environ.get("LAWLEAN_MAX_TOKENS") or 0)
        self.timeout = float(timeout or os.environ.get("LAWLEAN_TIMEOUT") or 600)
        self.api_key = api_key or os.environ.get("OPENROUTER_API_KEY" if self.backend == "openrouter" else "OPENAI_API_KEY", "")
        if not self.api_key and self.backend == "openai" and "api.nvidia.com" in self.host:
            self.api_key = os.environ.get("NVIDIA_API_KEY", "")     # the NVIDIA API is OpenAI-compatible; own key name
        # OpenRouter provider routing, JSON (e.g. '{"order":["anthropic"],"allow_fallbacks":false}'); with a schema
        # require_parameters=true is added so requests only go to providers that support structured outputs.
        self.or_provider = provider if provider is not None else json.loads(os.environ.get("LAWLEAN_OPENROUTER_PROVIDER") or "{}")
        self.name = name or self.backend
        self.extra = extra or {}            # merged into every request payload (e.g. {"top_p": 0.95})
        self.think_param = think_param      # openai backend: send chat_template_kwargs.enable_thinking (vLLM/SGLang)
        if self.backend == "openrouter" and not self.api_key:
            raise ValueError("OPENROUTER_API_KEY 가 없음")
        self.seed = int(os.environ.get("LAWLEAN_SEED", "42"))
        self.inflight = 0                   # for the live dashboard (lawlean/platform/tui.py)
        self.last_error = ""
        self.lang_retry = int(os.environ.get("LAWLEAN_LANG_RETRY", "1"))

    def _req(self, path: str, payload: dict[str, Any] | None = None, timeout: float | None = None) -> dict[str, Any]:
        headers = {"Content-Type": "application/json"}
        if self.api_key and self.backend in ("openai", "openrouter"):
            headers["Authorization"] = f"Bearer {self.api_key}"
        req = urllib.request.Request(
            self.host + path, data=None if payload is None else json.dumps(payload).encode("utf-8"),
            headers=headers, method="GET" if payload is None else "POST")
        with urllib.request.urlopen(req, timeout=timeout or self.timeout) as resp:
            return json.loads(resp.read().decode("utf-8"))

    def _post(self, path: str, payload: dict[str, Any]) -> dict[str, Any]:
        return self._req(path, payload)

    def ping(self) -> list[str]:
        """서버 연결 확인 + 설치된 모델 목록."""
        if self.backend == "openrouter":
            self._req("/v1/key", timeout=20)          # checks the key; the model list is very long
            return [self.model]
        if self.backend == "openai":
            data = self._req("/v1/models", timeout=10)
            return [m["id"] for m in data.get("data", [])]
        data = self._req("/api/tags", timeout=10)
        return [m["name"] for m in data.get("models", [])]

    def _payload(self, system: str, user: str, schema: dict[str, Any] | None,
                 temperature: float, think: bool | None, num_ctx: int | None = None) -> tuple[str, dict[str, Any]]:
        messages = [{"role": "system", "content": system}, {"role": "user", "content": user}]
        if self.backend == "openrouter":
            p = {"model": self.model, "messages": messages, "temperature": temperature, "seed": self.seed}
            if schema:
                p["response_format"] = {"type": "json_schema",
                                        "json_schema": {"name": "lawlean", "schema": schema, "strict": True}}
                p["provider"] = {"require_parameters": True, **self.or_provider}
            else:
                p["response_format"] = {"type": "json_object"}
                if self.or_provider:
                    p["provider"] = dict(self.or_provider)
            if think is not None:
                p["reasoning"] = {"enabled": bool(think)}
            if self.max_tokens:
                p["max_tokens"] = self.max_tokens
            return "/v1/chat/completions", p
        if self.backend == "openai":
            p: dict[str, Any] = {"model": self.model, "messages": messages, "temperature": temperature, "seed": self.seed}
            if schema:
                p["response_format"] = {"type": "json_schema",
                                        "json_schema": {"name": "lawlean", "schema": schema, "strict": True}}
            else:
                p["response_format"] = {"type": "json_object"}
            if think is not None and self.think_param:
                p["chat_template_kwargs"] = {"enable_thinking": think}
            if self.max_tokens:
                p["max_tokens"] = self.max_tokens
            return "/v1/chat/completions", p
        ctx = num_ctx or self.num_ctx
        p = {"model": self.model, "messages": messages, "stream": False,
             "format": schema if schema else "json",
             "keep_alive": os.environ.get("LAWLEAN_KEEP_ALIVE", "30m"),
             "options": {"temperature": temperature, "num_ctx": ctx, "seed": self.seed}}
        # Cap the answer so prompt + answer never exceeds num_ctx. Otherwise Ollama "context-shifts":
        # it silently drops early tokens (the system prompt) mid-answer, which derails the output.
        # 프롬프트+출력이 num_ctx 를 넘으면 Ollama 가 앞부분(시스템 프롬프트)을 버리고 이어 쓰므로 상한을 둔다.
        room = max(256, ctx - est_tokens(system + user) - 64)
        p["options"]["num_predict"] = min(self.max_tokens, room) if self.max_tokens else room
        if think is not None:
            p["think"] = think  # 추론(thinking) 모델일 때만 의미 있음
        if os.environ.get("LAWLEAN_LOGPROBS") == "1":  # cross-check for label confidence (Ollama with logprobs support)
            p["logprobs"] = True
            p["top_logprobs"] = 5
        return "/api/chat", p

    def _parse(self, data: dict[str, Any]) -> tuple[str, dict[str, Any]]:
        if self.backend in ("openai", "openrouter"):
            ch = (data.get("choices") or [{}])[0]
            msg = ch.get("message") or {}
            u = data.get("usage") or {}
            content = (msg.get("content") or "").strip()
            if content.startswith("```"):          # some hosted models fence JSON despite response_format
                content = re.sub(r"^```(?:json)?\s*|\s*```$", "", content)
            return content, {
                "cost": u.get("cost"), "provider": data.get("provider"),
                "reasoning_tokens": (u.get("completion_tokens_details") or {}).get("reasoning_tokens"),
                "cached_tokens": (u.get("prompt_tokens_details") or {}).get("cached_tokens"),
                "model": data.get("model"), "prompt_tokens": u.get("prompt_tokens"),
                "output_tokens": u.get("completion_tokens"), "finish": ch.get("finish_reason"),
                "thinking_chars": len(msg.get("reasoning_content") or msg.get("reasoning") or "")}
        msg = data.get("message", {})
        extra = {}
        if data.get("logprobs"):
            extra["category_logprobs"] = label_logprobs(data["logprobs"], '"category":')
        return msg.get("content", ""), {**extra,
            "model": data.get("model"), "prompt_tokens": data.get("prompt_eval_count"),
            "output_tokens": data.get("eval_count"), "finish": data.get("done_reason"),
            "thinking_chars": len(msg.get("thinking") or ""),
            "eval_sec": round((data.get("eval_duration") or 0) / 1e9, 2),
            "prompt_sec": round((data.get("prompt_eval_duration") or 0) / 1e9, 2)}

    def chat_json(self, system: str, user: str, schema: dict[str, Any] | None = None,
                  temperature: float = 0.0, retries: int = 3, think: bool | None = None,
                  num_ctx: int | None = None) -> tuple[dict[str, Any], dict[str, Any]]:
        """JSON result as a dict, returns (parsed, meta). If the output mixes in foreign script (Chinese, kana,
        Cyrillic … not present in the input), re-ask once with a corrective note (LAWLEAN_LANG_RETRY).
        외국 문자가 섞이면 교정 지시를 붙여 한 번 더 묻는다."""
        from lawlean.quality.evalmetrics import lang_mix
        parsed, meta = self._chat_json(system, user, schema, temperature, retries, think, num_ctx)
        bad = lang_mix(parsed, user + system)
        tries = 0
        while bad and tries < self.lang_retry:
            tries += 1
            note = ("\n\n[출력 언어 교정] 직전 답에 한국어·영문 외 문자가 섞였다: " + "".join(sorted(set(bad)))[:40] +
                    "\n모든 문자열 값은 한국어(원문 표현 그대로 인용 우선)와 스키마의 영문 enum 만 쓴다. 중국어·일본어 표기 금지.")
            p2, m2 = self._chat_json(system, user + note, schema, temperature, retries, think, num_ctx)
            bad2 = lang_mix(p2, user + system)
            m2["lang_retry"] = tries
            m2["lang_mix_before"] = "".join(sorted(set(bad)))[:40]
            if len(bad2) <= len(bad):
                parsed, meta, bad = p2, m2, bad2
            else:
                break
        if bad:
            meta["lang_mix_after"] = "".join(sorted(set(bad)))[:40]
        return parsed, meta

    def _chat_json(self, system: str, user: str, schema: dict[str, Any] | None = None,
                   temperature: float = 0.0, retries: int = 3, think: bool | None = None,
                   num_ctx: int | None = None) -> tuple[dict[str, Any], dict[str, Any]]:
        """JSON 응답을 dict 로. 반환 (parsed, meta). 파싱 실패 시 재시도."""
        path, payload = self._payload(system, user, schema, temperature, think, num_ctx)
        if self.extra:
            payload = {**payload, **self.extra}
        last: Exception | None = None
        unusable = False                     # the last failure is the model's text, not the connection
        for attempt in range(retries):
            unusable = False
            try:
                t0 = time.time()
                self.inflight += 1
                try:
                    data = self._post(path, payload)
                finally:
                    self.inflight -= 1
                content, meta = self._parse(data)
                meta["elapsed"] = round(time.time() - t0, 2)
                meta["endpoint"] = self.name
                try:
                    parsed = json.loads(content)
                except json.JSONDecodeError:
                    unusable = True
                    runlog.record(meta, False, attempt + 1, "json")
                    raise
                if self.backend == "ollama":
                    meta["num_ctx"] = payload["options"]["num_ctx"]
                    meta["est_prompt_tokens"] = est_tokens(system + user)
                runlog.record(meta, True, attempt + 1)
                return parsed, meta
            except (urllib.error.URLError, TimeoutError, json.JSONDecodeError, ConnectionError) as e:
                if isinstance(e, urllib.error.HTTPError):   # keep the server's error body (OpenRouter explains 400/402/429)
                    try:
                        e = ConnectionError(f"HTTP {e.code}: {e.read().decode('utf-8', 'replace')[:500]}")
                    except Exception:
                        pass
                if not isinstance(e, json.JSONDecodeError):
                    runlog.record({"elapsed": round(time.time() - t0, 2), "endpoint": self.name, "model": self.model},
                                  False, attempt + 1, repr(e))
                last = e
                self.last_error = f"{time.strftime('%H:%M')} {str(e)[:120]}"
                time.sleep(2 ** attempt)
        raise (AnswerError if unusable else OllamaError)(f"{self.host} {self.backend} {self.model}: {last!r}")
