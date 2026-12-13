# SPDX-License-Identifier: Apache-2.0
"""Quick choice questions to a decision model (PLAN B3.1; default perplexity/pplx-decider-v1.3 on OpenRouter).

  python -m lawlean.llmops.decider --units PIPELINE_OUT --lean-run RUN [--sym-run RUN] --dry-run
  python -m lawlean.llmops.decider --units PIPELINE_OUT --lean-run RUN --limit 5     # needs OPENROUTER_API_KEY

Two questions:
  faithful   does the Lean declaration (pure.lean, no comments) say what the source paragraph says?  (--lean-run)
  norm_kind  which kind of norm is the text?  (--lean-run: per source unit; --sym-run: per article)
The answer is compared with what the formalization says. A difference is a review candidate, not an error: the
decider is a second opinion, and a unit may carry several norms.

Output: <workspace>/out/runs/<id>-decider-xxxx/ with requests.jsonl, results.jsonl, report.md, manifest.json.
--dry-run writes requests.jsonl only (no key, no network). --run-dir RUN resumes: answered requests are skipped.
The endpoint is OpenRouter's alpha decisions API; its shape may change.
"""
from __future__ import annotations

import argparse
import json
import re
import sys
import time
import urllib.error
import urllib.request
from collections import defaultdict
from pathlib import Path

from lawlean.llmops import runs
from lawlean.platform import config

STAGE = "decider"
MODEL = "perplexity/pplx-decider-v1.3:free"
URL = "https://openrouter.ai/api/alpha/decisions"
KEY_NAME = "OPENROUTER_API_KEY"

NORM_KINDS = {
    "duty": "누군가에게 어떤 행위를 해야 할 의무를 지운다 (예: '~하여야 한다')",
    "prohibition": "어떤 행위를 못 하게 한다 (예: '~하여서는 아니 된다', '~할 수 없다')",
    "permission": "어떤 행위를 해도 된다고 하거나 권리·면제·예외를 준다 (예: '~할 수 있다')",
    "power": "행정기관·위원회·법원에 처분·명령·과징금 부과 같은 공권력 행사 권한을 준다",
    "definition": "말의 뜻을 정하거나 어떤 것을 다른 것으로 본다 (예: '~을 말한다', '~으로 본다')",
    "penalty": "위반에 대한 형벌 또는 과태료를 정한다",
    "procedure": "신청·신고·통지의 방법이나 기한 같은 절차를 정한다",
    "other": "목적, 적용 범위, 준용, 삭제처럼 위 어느 것도 아니다",
}
FAITHFUL = {
    "equivalent": "주체·요건·단서·부정·논리 결합·규범 종류가 원문과 같다",
    "missing_condition_or_proviso": "원문의 요건이나 단서가 Lean 코드에 없다",
    "wrong_logic_or_negation": "부정이 빠지거나 뒤집혔거나, 그리고/또는 결합이 원문과 다르다",
    "wrong_modality": "의무·금지·허용·권한의 구분이 원문과 다르다",
    "wrong_subject_or_effect": "수범자 또는 행위·효과가 원문과 다르다",
    "hallucinated_or_unrelated": "원문에 없는 내용을 더했거나 원문과 상관없는 코드다",
}
QUESTIONS = {
    "norm_kind": {"type": "choice", "instructions": "주어진 한국 법령 조문의 주된 규범 종류를 하나 고르라.",
                  "criteria": NORM_KINDS},
    "faithful": {"type": "choice", "criteria": FAITHFUL, "instructions":
                 "[원문]과 [Lean 4]의 법적 의미가 같은지 대조하라. 표기와 변수 이름의 차이는 무시한다. "
                 "Lean 이 원문의 일부 규범 하나만 옮긴 경우, 그 규범 안에서 빠지거나 틀린 것만 고른다."},
}
# Lean declaration → decider kinds that agree with it
LEAN_KINDS = {"obligation": {"duty"}, "prohibition": {"prohibition"}, "permission": {"permission"}}
SYM_KINDS = {**LEAN_KINDS, "sanction": {"penalty", "power"}, "deeming": {"definition"}}
RE_KIND = re.compile(r"\bkind\s*:=\s*\.(\w+)")
RE_SRC = re.compile(r'\bsrc\s*:=\s*"([^"]+)"')


def jsonl(path: Path) -> list[dict]:
    with Path(path).open(encoding="utf-8") as fh:
        return [json.loads(x) for x in fh if x.strip()]


class Units:
    """Unit texts of a 01_enumerate output."""

    def __init__(self, out: Path):
        self.rows = [r for r in jsonl(Path(out) / "units.jsonl") if not r.get("deleted")]

    def text(self, uid: str) -> str:
        """The unit and everything below it, one line per unit; "" when unknown."""
        return "\n".join(r["text"] for r in self.rows
                         if (r["uid"] == uid or r["uid"].startswith(uid + ".")) and r.get("text"))


def lean_decls(run: Path):
    """(norm_id, source uid, pure Lean block, expected decider kinds) from a lean_emit run."""
    for index in sorted(Path(run).glob("laws/*/lean/index.json")):
        lines = (index.parent / "pure.lean").read_text(encoding="utf-8").splitlines()
        for d in json.loads(index.read_text(encoding="utf-8"))["decls"]:
            if "norm_id" not in d:          # vocabulary definitions have no single source unit
                continue
            block = "\n".join(lines[d["pure"]["start"] - 1:d["pure"]["end"]])
            src = RE_SRC.search(block)
            head = block.split("\n", 1)[0]
            if ": SanctionB" in head:
                want = SYM_KINDS["sanction"]
            elif ": Deeming" in head:
                want = SYM_KINDS["deeming"]
            else:
                k = RE_KIND.search(block)
                want = LEAN_KINDS.get(k.group(1) if k else "", set())
            yield d["norm_id"], src.group(1) if src else d["article"], block, want


def sym_kinds(run: Path) -> dict[str, set]:
    """Article uid → decider kinds of its accepted norms (13_sym_run answers.jsonl; the last accepted try)."""
    last = {r["key"]: r for r in jsonl(Path(run) / "answers.jsonl") if r.get("ok")}
    out: dict[str, set] = defaultdict(set)
    for key, row in last.items():
        for n in (row.get("answer") or {}).get("norms") or []:
            if isinstance(n, dict) and not n.get("skip"):
                out[key] |= SYM_KINDS.get(n.get("kind"), set())
    return dict(out)


def request(qname: str, state: str, key: str, uid: str, expected: set, model: str) -> dict:
    return {"key": key, "uid": uid, "question": qname, "expected": sorted(expected),
            "body": {"model": model, "state": state, "questions": {qname: QUESTIONS[qname]}}}


def build(units: Units, lean_run: Path | None, sym_run: Path | None, questions: list[str], model: str) -> tuple:
    """(requests, skipped uids without text). One faithful request per declaration, one norm_kind per unit."""
    reqs, missing = [], []
    kinds: dict[str, set] = defaultdict(set)
    if lean_run:
        for norm_id, src, block, want in lean_decls(lean_run):
            text = units.text(src)
            if not text:
                missing.append(src)
                continue
            kinds[src] |= want
            if "faithful" in questions:
                state = f"[원문]\n{text}\n\n[Lean 4]\n{block}"
                reqs.append(request("faithful", state, f"faithful:{src}:{norm_id}", src, {"equivalent"}, model))
    if sym_run:
        for uid, want in sym_kinds(sym_run).items():
            kinds[uid] |= want
    if "norm_kind" in questions:
        for uid, want in sorted(kinds.items()):
            text = units.text(uid)
            if not text:
                missing.append(uid)
            elif want:
                reqs.append(request("norm_kind", text, f"norm_kind:{uid}", uid, want, model))
    return reqs, sorted(set(missing))


class Fatal(RuntimeError):
    """Stop the whole run (key, credit or repeated rate limit)."""


def http_post(url: str, body: dict, key: str, timeout: float = 60) -> dict:
    req = urllib.request.Request(url, data=json.dumps(body).encode("utf-8"), method="POST",
                                 headers={"Content-Type": "application/json", "Authorization": f"Bearer {key}"})
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        return json.loads(resp.read().decode("utf-8"))


class Decider:
    def __init__(self, key: str, url: str = URL, rpm: int = 20, retries: int = 3, post=http_post,
                 sleep=time.sleep, clock=time.monotonic):
        self.key, self.url, self.retries = key, url, retries
        self.gap = 60 / rpm if rpm else 0
        self.post, self.sleep, self.clock = post, sleep, clock
        self.last = None

    def ask(self, body: dict) -> dict:
        """{choice, confidence, probabilities} of the single question in body."""
        name = next(iter(body["questions"]))
        for attempt in range(self.retries):
            if self.gap and self.last is not None:
                wait = self.last + self.gap - self.clock()
                if wait > 0:
                    self.sleep(wait)
            self.last = self.clock()
            try:
                data = self.post(self.url, body, self.key)
                a = data["answers"][name]
                return {"choice": a["choice"], "confidence": a.get("confidence"),
                        "probabilities": a.get("probabilities")}
            except urllib.error.HTTPError as e:
                if e.code in (401, 402, 403):
                    raise Fatal(f"HTTP {e.code}: check {KEY_NAME} and the account limit") from None
                if e.code != 429 and e.code < 500:
                    raise RuntimeError(f"HTTP {e.code}") from None
                if attempt == self.retries - 1:
                    if e.code == 429:
                        raise Fatal("HTTP 429: rate limit; resume later with --run-dir") from None
                    raise RuntimeError(f"HTTP {e.code}") from None
                self.sleep(2 ** attempt * 5)
            except (urllib.error.URLError, TimeoutError, ConnectionError, json.JSONDecodeError, KeyError) as e:
                if attempt == self.retries - 1:
                    raise RuntimeError(f"{type(e).__name__}: {e}") from None
                self.sleep(2 ** attempt)
        raise RuntimeError("retries must be at least 1")


def answer_all(client: Decider, reqs: list[dict], results: Path, limit: int = 0) -> dict:
    """Ask every unanswered request and append to results.jsonl. Returns counts."""
    done = {r["key"] for r in jsonl(results) if r.get("ok")} if results.exists() else set()
    todo = [r for r in reqs if r["key"] not in done]
    todo = todo[:limit] if limit else todo
    st = {"skipped": len(done), "ok": 0, "failed": 0}
    with results.open("a", encoding="utf-8") as fh:
        for r in todo:
            row = {k: r[k] for k in ("key", "uid", "question", "expected")}
            row["model"] = r["body"]["model"]
            try:
                row.update(ok=True, **client.ask(r["body"]))
                st["ok"] += 1
            except Fatal as e:
                st["stopped"] = str(e)
                break
            except RuntimeError as e:
                row.update(ok=False, error=str(e)[:200])
                st["failed"] += 1
            fh.write(json.dumps(row, ensure_ascii=False) + "\n")
            fh.flush()
    return st


def report(results: list[dict]) -> str:
    rows = list({r["key"]: r for r in results if r.get("ok")}.values())
    out = ["# Decider second opinion", "",
           "Differences are review candidates, not errors.", ""]
    for q in QUESTIONS:
        mine = [r for r in rows if r["question"] == q]
        if not mine:
            continue
        diff = [r for r in mine if r["choice"] not in r["expected"]]
        out += [f"## {q}: {len(mine) - len(diff)}/{len(mine)} agree", ""]
        if diff:
            out += ["| key | formalized | decider | confidence |", "|---|---|---|---|"]
            for r in sorted(diff, key=lambda r: -(r.get("confidence") or 0)):
                out.append(f"| {r['key']} | {', '.join(r['expected'])} | {r['choice']} | "
                           f"{r['confidence'] if r.get('confidence') is None else round(r['confidence'], 3)} |")
            out.append("")
    return "\n".join(out) + "\n"


def parser() -> argparse.ArgumentParser:
    ws = runs.workspace()
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--units", type=Path, required=True, help="01_enumerate output (units.jsonl)")
    ap.add_argument("--lean-run", type=Path, help="lean_emit run (laws/*/lean/pure.lean, index.json)")
    ap.add_argument("--sym-run", type=Path, help="13_sym_run directory (answers.jsonl)")
    ap.add_argument("--questions", default="faithful,norm_kind")
    ap.add_argument("--model", default=MODEL)
    ap.add_argument("--url", default=URL)
    ap.add_argument("--rpm", type=int, default=20)
    ap.add_argument("--limit", type=int, default=0, help="ask at most N new requests")
    ap.add_argument("--dry-run", action="store_true")
    ap.add_argument("--runs", type=Path, default=ws / "out" / "runs")
    ap.add_argument("--run-dir", type=Path, help="resume this run")
    return ap


def main(argv: list[str] | None = None, client: Decider | None = None) -> int:
    a = parser().parse_args(argv)
    questions = [q.strip() for q in a.questions.split(",") if q.strip()]
    if set(questions) - set(QUESTIONS):
        sys.exit(f"--questions: choose from {', '.join(QUESTIONS)}")
    if not (a.lean_run or a.sym_run):
        sys.exit("give --lean-run and/or --sym-run")
    reqs, missing = build(Units(a.units), a.lean_run, a.sym_run, questions, a.model)
    if not a.dry_run and client is None:
        key = config.get_secret(KEY_NAME)
        if not key:
            sys.exit(f"{KEY_NAME} is not set (environment or ~/.lawlean/secrets.json); use --dry-run")
        client = Decider(key, a.url, a.rpm)
    rd = a.run_dir or runs.new_run_dir(a.runs, STAGE)
    rd.mkdir(parents=True, exist_ok=True)
    (rd / "requests.jsonl").write_text("".join(json.dumps(r, ensure_ascii=False) + "\n" for r in reqs),
                                       encoding="utf-8")
    outputs = [rd / "requests.jsonl"]
    st: dict = {"requests": len(reqs), "units_without_text": len(missing), "dry_run": a.dry_run}
    if not a.dry_run:
        results = rd / "results.jsonl"
        st.update(answer_all(client, reqs, results, a.limit))
        (rd / "report.md").write_text(report(jsonl(results)), encoding="utf-8")
        outputs += [results, rd / "report.md"]
    inputs = [Path(a.units) / "units.jsonl"]
    if a.sym_run:
        inputs.append(a.sym_run / "answers.jsonl")
    if a.lean_run:
        inputs += sorted(a.lean_run.glob("laws/*/lean/pure.lean"))
    runs.write_manifest(rd, STAGE, params={"questions": questions, "limit": a.limit, "stats": st}, outputs=outputs,
                        inputs=[{"file": p.as_posix(), "sha256": runs.sha256(p)} for p in inputs], model=a.model,
                        status="failed" if st.get("failed") or st.get("stopped") else "ok")
    print(json.dumps({"run": str(rd), **st}, ensure_ascii=False))
    return 1 if st.get("stopped") else 0


if __name__ == "__main__":
    sys.exit(main())
