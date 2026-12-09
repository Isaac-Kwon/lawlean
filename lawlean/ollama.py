"""Ollama HTTP 클라이언트 (표준 라이브러리만 사용).

설정 (우선순위: 인자 > 환경변수 > 기본값)
  OLLAMA_HOST      예) http://ollama-box:11434  (Tailscale MagicDNS 이름이나 100.x IP)
  LAWLEAN_MODEL    기본 qwen4:latest (ollama list 에 보이는 이름 그대로)
  LAWLEAN_NUM_CTX  컨텍스트 길이 (기본 16384)
  LAWLEAN_TIMEOUT  요청 타임아웃 초 (기본 600)

/api/chat 의 format 에 JSON Schema 를 넘겨 구조화 출력을 강제한다 (Ollama 0.5+).
"""
from __future__ import annotations

import json
import os
import time
import urllib.error
import urllib.request
from typing import Any


class OllamaError(RuntimeError):
    pass


class Ollama:
    def __init__(self, host: str | None = None, model: str | None = None,
                 num_ctx: int | None = None, timeout: float | None = None) -> None:
        self.host = (host or os.environ.get("OLLAMA_HOST") or "http://localhost:11434").rstrip("/")
        if not self.host.startswith("http"):
            self.host = "http://" + self.host
        self.model = model or os.environ.get("LAWLEAN_MODEL") or "qwen4:latest"
        self.num_ctx = int(num_ctx or os.environ.get("LAWLEAN_NUM_CTX") or 16384)
        self.timeout = float(timeout or os.environ.get("LAWLEAN_TIMEOUT") or 600)

    def _post(self, path: str, payload: dict[str, Any]) -> dict[str, Any]:
        req = urllib.request.Request(
            self.host + path, data=json.dumps(payload).encode("utf-8"),
            headers={"Content-Type": "application/json"}, method="POST")
        with urllib.request.urlopen(req, timeout=self.timeout) as resp:
            return json.loads(resp.read().decode("utf-8"))

    def ping(self) -> list[str]:
        """서버 연결 확인 + 설치된 모델 목록."""
        req = urllib.request.Request(self.host + "/api/tags")
        with urllib.request.urlopen(req, timeout=10) as resp:
            data = json.loads(resp.read().decode("utf-8"))
        return [m["name"] for m in data.get("models", [])]

    def chat_json(self, system: str, user: str, schema: dict[str, Any] | None = None,
                  temperature: float = 0.0, retries: int = 3, think: bool | None = None) -> tuple[dict[str, Any], dict[str, Any]]:
        """JSON 응답을 dict 로. 반환 (parsed, meta). 파싱 실패 시 재시도."""
        payload: dict[str, Any] = {
            "model": self.model,
            "messages": [{"role": "system", "content": system}, {"role": "user", "content": user}],
            "stream": False,
            "format": schema if schema else "json",
            "options": {"temperature": temperature, "num_ctx": self.num_ctx},
        }
        if think is not None:
            payload["think"] = think  # 추론(thinking) 모델일 때만 의미 있음
        last: Exception | None = None
        for attempt in range(retries):
            try:
                t0 = time.time()
                data = self._post("/api/chat", payload)
                content = data.get("message", {}).get("content", "")
                parsed = json.loads(content)
                meta = {"model": data.get("model"), "elapsed": round(time.time() - t0, 2),
                        "prompt_tokens": data.get("prompt_eval_count"), "output_tokens": data.get("eval_count")}
                return parsed, meta
            except (urllib.error.URLError, TimeoutError, json.JSONDecodeError, ConnectionError) as e:
                last = e
                time.sleep(2 ** attempt)
        raise OllamaError(f"{self.host} {self.model}: {last!r}")
