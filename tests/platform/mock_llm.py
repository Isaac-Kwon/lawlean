# SPDX-License-Identifier: Apache-2.0
"""A stand-in for an Ollama server: the real client code talks to it over HTTP, no model is involved."""
import json
import re
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

SLOT = re.compile(r"\[(N\d+)\]")


def answer(prompt: str) -> dict:
    if "tgt·obj" in prompt:                    # 14_sym_axes
        return {"norms": [{"slot": s, "tgt": "사실", "tgt_class": "record", "obj": "신고", "obj_class": "proceeding"}
                          for s in dict.fromkeys(SLOT.findall(prompt.split("### 규범")[-1]))]}
    if "slot" not in prompt:                   # 04 classify
        return {"category": "obligation", "lean_ready": True}
    slots = list(dict.fromkeys(SLOT.findall(prompt))) or ["N1"]
    return {"vocab": [], "norms": [{"slot": s, "skip": "definition"} for s in slots]}


class MockLLM:
    def __init__(self):
        self.requests: list[str] = []          # user prompts, in order
        self.reply = answer
        mock = self

        class Handler(BaseHTTPRequestHandler):
            def log_message(self, *args):
                pass

            def send(self, doc):
                body = json.dumps(doc).encode()
                self.send_response(200)
                self.send_header("Content-Type", "application/json")
                self.send_header("Content-Length", str(len(body)))
                self.end_headers()
                self.wfile.write(body)

            def do_GET(self):
                self.send({"models": [{"name": "mock"}]})

            def do_POST(self):
                req = json.loads(self.rfile.read(int(self.headers["Content-Length"])))
                user = req["messages"][-1]["content"]
                mock.requests.append(user)
                self.send({"model": "mock", "message": {"content": json.dumps(mock.reply(user), ensure_ascii=False)},
                           "prompt_eval_count": 10, "eval_count": 5, "done_reason": "stop"})

        self.server = ThreadingHTTPServer(("127.0.0.1", 0), Handler)
        self.url = f"http://127.0.0.1:{self.server.server_address[1]}"
        threading.Thread(target=self.server.serve_forever, daemon=True).start()

    def close(self):
        self.server.shutdown()
        self.server.server_close()

    def asked_articles(self, law: str) -> list[str]:
        """Article ids named in the prompts so far (the last one each prompt is about)."""
        found = []
        for p in self.requests:
            ids = re.findall(rf"{law}\.A\d+", p)
            if ids:
                found.append(ids[-1])
        return found
