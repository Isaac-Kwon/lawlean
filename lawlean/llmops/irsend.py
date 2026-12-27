# SPDX-License-Identifier: Apache-2.0
"""Send the frozen request bodies of a check run, and at most one repair each, through the ordinary Messages API.

    python -m lawlean.llmops.irsend <run dir>            send (from the pinned worktree the run was frozen in)
    python -m lawlean.llmops.irsend --arm T1 <run dir>   send one arm of a run with requests.<arm>.jsonl files
    python -m lawlean.llmops.irsend --verify <run dir>   check the frozen files and code, send nothing
    python -m lawlean.llmops.irsend --freeze <run dir>   write FROZEN.tsv (once; clean tree only; sends nothing)

The run directory holds requests.jsonl ({key, body}), or one requests.<arm>.jsonl per arm over the same articles,
built.jsonl and build/ (the frozen configuration). An arm is sent alone and writes under arms/<arm>/; a repair keeps the
thinking setting of its first body. FROZEN.tsv names
the commit and the hashes of those files and of the code that judges an answer; anything that differs stops the run before
a request is made. An answer that fails the check, a refusal, a stop at max_tokens and schema_enforcement_failed are
rejected answers: each gets one repair request. A response that is stored is never asked for again. Retries only on
transport errors, 429 and 5xx. Sending costs money and needs the owner's approval; this module does not ask for it.
"""
from __future__ import annotations

import hashlib
import importlib.util
import json
import subprocess
import sys
import threading
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from lawlean.llm.claude import ClaudeError, cost, parse_message
from lawlean.llmops import irbatch as IB
from lawlean.platform import config, runs

ROOT = Path(__file__).resolve().parents[2]
FILES = ("built.jsonl", "README.md", "build/config.json", "build/system.txt", "sample/articles.jsonl")
CODE = ("lawlean/llmops/irsend.py", "lawlean/llmops/irbatch.py", "lawlean/llmops/penalty_read.py",
        "lawlean/llmops/prompt_trial.py", "lawlean/llmops/certainty.py", "lawlean/llmops/answer_schema.py",
        "lawlean/llm/claude.py", "lawlean/lean/symir.py", "lawlean/corpus/slots.py", "lawlean/annot/irscore.py",
        "lawlean/extract/money.py", "scripts/sym_trial.py", "scripts/13_sym_run.py")


def code_sha(root: Path, name: str) -> str:
    return hashlib.sha256((root / name).read_bytes().replace(b"\r\n", b"\n")).hexdigest()


def git_state(root: Path) -> tuple[str, bool]:
    git = lambda *a: subprocess.run(["git", "-C", str(root), *a], capture_output=True, text=True, check=True).stdout.strip()
    return git("rev-parse", "HEAD"), bool(git("status", "--porcelain"))


def request_files(d: Path) -> list[str]:
    return sorted(p.name for p in d.glob("requests*.jsonl"))


def freeze(d: Path, root: Path = ROOT, state=git_state) -> str:
    commit, dirty = state(root)
    if dirty:
        raise IB.Stop("not frozen: the tree has uncommitted changes")
    if (d / "FROZEN.tsv").exists():
        raise IB.Stop("frozen already")
    if not request_files(d):
        raise IB.Stop("not frozen: no request file")
    rows = [("commit", commit)] + [(f, runs.sha256_file(d / f)) for f in (*request_files(d), *FILES)] + [(f"code:{f}", code_sha(root, f)) for f in CODE]
    (d / "FROZEN.tsv").write_text("".join(f"{a}\t{b}\n" for a, b in rows), encoding="utf-8", newline="\n")
    return runs.sha256_file(d / "FROZEN.tsv")


def verify(d: Path, root: Path = ROOT, state=git_state) -> None:
    if not (d / "FROZEN.tsv").is_file():
        raise IB.Stop("not frozen; nothing sent")
    rows = dict(line.split("\t") for line in (d / "FROZEN.tsv").read_text(encoding="utf-8").splitlines())
    commit, dirty = state(root)
    if commit != rows.get("commit") or dirty:
        raise IB.Stop(f"frozen at commit {str(rows.get('commit'))[:8]} with a clean tree; here {commit[:8]}"
                      f"{' with changes' if dirty else ''}; nothing sent")
    frozen = sorted(f for f in rows if f.startswith("requests"))
    if not frozen or frozen != request_files(d):
        raise IB.Stop("the request files are not those that were frozen; nothing sent")
    changed = [f for f in (*frozen, *FILES) if runs.sha256_file(d / f) != rows.get(f)]
    changed += [f for f in CODE if code_sha(root, f) != rows.get(f"code:{f}")]
    if changed:
        raise IB.Stop(f"differs from the frozen hashes: {', '.join(changed)}; nothing sent")


def jsonl(p: Path) -> list[dict]:
    return [json.loads(x) for x in p.read_text(encoding="utf-8").splitlines() if x]


def load_trial(root: Path):
    spec = importlib.util.spec_from_file_location("sym_trial", root / "scripts" / "sym_trial.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def send_run(d: Path, client=None, root: Path = ROOT, state=git_state, trial=None, workers: int = 4, say=print,
             arm: str | None = None) -> int:
    verify(d, root, state)
    name = f"requests.{arm}.jsonl" if arm else "requests.jsonl"
    if name not in request_files(d):
        raise IB.Stop(f"name one arm with --arm; request files here: {', '.join(request_files(d))}; nothing sent")
    out_dir = d / "arms" / arm if arm else d
    reqs = jsonl(d / name)
    built = {x["key"]: x for x in jsonl(d / "built.jsonl")}
    if len({r["key"] for r in reqs}) != len(reqs) or {r["key"] for r in reqs} != set(built):
        raise IB.Stop("requests.jsonl and built.jsonl do not name the same articles once each; nothing sent")
    R = IB.Run(d / "build", root / "prompts")
    version = R.cfg.get("prompt_version")
    trial = trial or load_trial(root)
    retry: tuple = ()
    if client is None:
        import anthropic
        key = config.get_secret("ANTHROPIC_API_KEY")        # environment or the project's secrets file; never printed
        client = anthropic.Anthropic(api_key=key) if key else anthropic.Anthropic()
        if client.api_key is None and client.auth_token is None and getattr(client, "credentials", None) is None:
            say("no credential: neither the environment, the project's secrets file nor a sign-in; nothing sent")
            return 3
        client = client.with_options(max_retries=0, timeout=1800)
        retry = (anthropic.APIConnectionError, anthropic.RateLimitError, anthropic.InternalServerError)
    (out_dir / "responses").mkdir(parents=True, exist_ok=True)
    lock = threading.Lock()
    final: dict[str, dict] = {}

    def append(name: str, row: dict) -> None:
        with lock, (out_dir / name).open("a", encoding="utf-8", newline="\n") as fh:
            fh.write(json.dumps(row, ensure_ascii=False) + "\n")

    def log(**row) -> None:
        append("log.jsonl", dict(row, at=time.strftime("%Y-%m-%dT%H:%M:%S")))

    def send(key: str, phase: str, body: dict) -> dict:
        out = out_dir / "responses" / f"{key}.{phase}.json"
        if out.is_file():                                   # never sent twice
            return json.loads(out.read_text(encoding="utf-8"))
        for attempt in range(1, 7):
            try:
                log(key=key, phase=phase, attempt=attempt, event="send")
                msg = client.messages.create(**body)
                doc = msg if isinstance(msg, dict) else msg.to_dict()
                out.write_text(json.dumps(doc, ensure_ascii=False), encoding="utf-8")
                log(key=key, phase=phase, attempt=attempt, event="answer", stop_reason=doc.get("stop_reason"),
                    request_id=getattr(msg, "_request_id", None))
                return doc
            except retry as e:
                log(key=key, phase=phase, attempt=attempt, event="retry", error=type(e).__name__,
                    status=getattr(e, "status_code", None))
                if attempt == 6:
                    raise
                time.sleep(min(60, 2 ** attempt))

    def check(key: str, doc: dict, repeat: bool) -> tuple[dict | None, list[str], list[str]]:
        try:
            ans, _ = parse_message(doc, R.cfg["model"])     # refusal, max_tokens, schema_enforcement_failed raise
            if not isinstance(ans, dict):
                raise ClaudeError("answer is not a JSON object")
        except ClaudeError as e:
            return None, [str(e)[:300]], []
        req = R.request(key, built[key], "")
        errors, still, _ = IB.judge(trial, ans, req, version, repeat)
        return ans, errors, still

    def one(r: dict) -> None:
        key = r["key"]
        ans, errors, still = check(key, send(key, "first", r["body"]), False)
        first, phase = errors, "first"
        if errors:
            note = "\n\n[이전 답의 오류 — 고쳐서 전체를 다시 답할 것]\n- " + "\n- ".join(errors[:12]) + \
                ("\n[이전 답]\n" + json.dumps(ans, ensure_ascii=False)[:6000] if ans is not None else "")
            body = R.params(R.request(key, built[key], note))
            if "thinking" in r["body"]:
                body["thinking"] = r["body"]["thinking"]
            append("repair_requests.jsonl", {"key": key, "errors": errors, "body": body})
            ans, errors, still = check(key, send(key, "repair", body), True)
            phase = "repair"
        final[key] = {"key": key, "phase": phase, "status": "rejected" if errors else "accepted", "first_errors": first,
                      "errors": errors, "penalty_open": still, "answer": ans}

    one(reqs[0])                                            # the first alone, so the system block is cached
    with ThreadPoolExecutor(max_workers=workers) as ex:
        list(ex.map(one, reqs[1:]))
    (out_dir / "answers.jsonl").write_text("".join(json.dumps(final[k], ensure_ascii=False) + "\n" for k in sorted(final)),
                                     encoding="utf-8", newline="\n")
    total = dict.fromkeys(("input_tokens", "output_tokens", "thinking_tokens", "cache_read_input_tokens",
                           "cache_creation_input_tokens"), 0)
    usd, rows = 0.0, []
    for f in sorted((out_dir / "responses").glob("*.json")):
        doc = json.loads(f.read_text(encoding="utf-8"))
        u = doc.get("usage") or {}
        c = cost(R.cfg["model"], u)
        usd += c
        for k in total:
            total[k] += u.get(k) or 0
        total["thinking_tokens"] += (u.get("output_tokens_details") or {}).get("thinking_tokens") or 0
        rows.append({"response": f.stem, "stop_reason": doc.get("stop_reason"), "model": doc.get("model"), "usage": u, "usd": c})
    (out_dir / "usage.json").write_text(json.dumps({"total": total, "usd": usd, "requests": len(rows), "rows": rows},
                                             ensure_ascii=False, indent=1), encoding="utf-8")
    say(json.dumps({"arm": arm, "requests": len(rows), "usd": round(usd, 4),
                    "rejected_first": sum(bool(v["first_errors"]) for v in final.values()),
                    "rejected_final": sum(v["status"] == "rejected" for v in final.values()), **total}))
    return 0


def main(argv: list[str]) -> int:
    argv, arm = list(argv), None
    if "--arm" in argv and argv.index("--arm") + 1 < len(argv):
        i = argv.index("--arm")
        arm = argv[i + 1]
        del argv[i:i + 2]
    mode = argv[0] if argv and argv[0].startswith("--") else ""
    rest = argv[1:] if mode else argv
    if len(rest) != 1 or mode not in ("", "--verify", "--freeze"):
        print(__doc__)
        return 2
    d = Path(rest[0]).resolve()
    try:
        if mode == "--freeze":
            print("FROZEN", freeze(d))
        elif mode == "--verify":
            verify(d)
            print("frozen files and code match; nothing sent")
        else:
            return send_run(d, arm=arm)
    except IB.Stop as e:
        print(e)
        return e.code
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
