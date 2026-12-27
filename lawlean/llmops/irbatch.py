# SPDX-License-Identifier: Apache-2.0
"""The sym rerun (kinds and effects in one prompt) as Message Batches.

One run directory holds both tranches and one frozen configuration:

  config.json            model, max_tokens, prices, prompt hashes, inputs (written once)
  system.txt             the system block, byte for byte as sent
  articles.tsv           key, law, tranche
  state.json             the parts (one batch each) and their state
  requests/part-N.jsonl.gz   custom_id, article, user message and what the check needs; with system.txt and
                             config.json this is the exact request
  results/<batch>.jsonl  raw result lines of the API
  answers/part-N.jsonl   one checked answer per request

One part is in flight at a time. No thinking or effort field is sent (the model's default); max_tokens is the
model's largest output, so that thinking and answer are not cut. Real usage is recorded per part. --max-usd is
optional: when given, the running cost is compared with it after each part and before the next. Nothing is submitted without the explicit approval flag. A part whose submission was interrupted is never sent
again on its own: `resolve` says whether it reached the server.

An answer that fails the check (symir, effects, not JSON) is asked once more with the errors. A refusal is
rejected and not asked again. A response stopped at max_tokens is an error, not an answer: the same request is
sent again. So is a request the server did not answer (errored, expired, canceled; not billed). Both at most
`resubmits` times. This module has no network code: the client is passed in.
"""
from __future__ import annotations

import gzip
import hashlib
import io
import json
import os
import random
import time
from collections import Counter, defaultdict
from pathlib import Path

from lawlean.llm.claude import ClaudeError, parse_message
from lawlean.llm.ollama import est_tokens
from lawlean.llmops import prompt_trial as PT
from lawlean.llmops import answer_schema, carried, penalty_read, phrases, ranges as ranges_mod, second_ask
from lawlean.corpus import slots as slots_mod

OPEN_STATES = ("submitting", "submitted")
EXIT_CAP, EXIT_UNRESOLVED = 3, 4


class Stop(Exception):
    def __init__(self, msg: str, code: int = 1) -> None:
        super().__init__(msg)
        self.code = code


def sha_text(s: str) -> str:
    return hashlib.sha256(s.encode("utf-8")).hexdigest()


def write_atomic(p: Path, data: bytes | str) -> None:
    p.parent.mkdir(parents=True, exist_ok=True)
    tmp = p.with_name(p.name + ".part")
    tmp.write_bytes(data.encode("utf-8") if isinstance(data, str) else data)
    tmp.replace(p)


def dumps_lines(rows) -> str:
    return "".join(json.dumps(r, ensure_ascii=False) + "\n" for r in rows)


def read_lines(p: Path) -> list[dict]:
    op = gzip.open if p.suffix == ".gz" else open
    with op(p, "rt", encoding="utf-8") as fh:
        return [json.loads(ln) for ln in fh if ln.strip()]


def system_and_tail(prompts_dir: Path, cfg: dict) -> tuple[str, str]:
    """(system block, per-article user template) of the configured prompts."""
    names = cfg["prompts"]
    base = (prompts_dir / names[0]).read_text(encoding="utf-8")
    parts = names[2:] + ([cfg["alts_prompt"]] if cfg.get("alts") else [])
    fragment = "\n\n".join((prompts_dir / n).read_text(encoding="utf-8").rstrip() for n in parts)
    head, tail = PT.split_template((prompts_dir / names[1]).read_text(encoding="utf-8"), fragment)
    return base.rstrip() + "\n\n" + head.rstrip() + "\n", tail


PROVISO_VERSIONS = slots_mod.PROVISO_VERSIONS      # whose slots include penalty provisos (slots.article_slots)
P9_VERSIONS = slots_mod.OWN_PROVISO_VERSIONS       # ranges, deeming `when`/`to`, certain slot notes
P10_VERSIONS = ("sym/p10",)                         # quoted qualifiers, places in the recheck, both versions read by one
P11_VERSIONS = ("sym/p11",)                         # every phrase states where it went (lawlean/llmops/phrases.py)
BUILT_KEYS = ("marked", "cannot", "penalties", "ranges", "named", "set_up", "effort", "phrases")    # what a request keeps to check


# ── which prompt version with which code ──────────────────────────────────────────────────────────────
def version_problems(cfg: dict, root: Path, checked: dict) -> list[str]:
    """Why this configuration may not run with the code at `root`: the configuration names `prompt_version` and
    `code_commit`, the pair has to be in `configs/ir_batch_checked.json` with the run id of the check it passed, and the settings, the reader and the files that
    decide what is asked and accepted have to be those of that commit."""
    want = checked.get(cfg.get("prompt_version"))
    if isinstance(want, dict) and not str(want.get("passed_check") or "").strip():
        return [f"prompt_version {cfg.get('prompt_version')} names no passed check (passed_check in configs/ir_batch_checked.json)"]
    return _pin_problems(cfg, root, checked)


def _pin_problems(cfg: dict, root: Path, checked: dict) -> list[str]:
    """Whether the code, the reader and the settings are those of the entry of this version."""
    name, commit = cfg.get("prompt_version"), cfg.get("code_commit")
    if not name or not commit:
        return ["the configuration names no prompt_version and code_commit"]
    want = checked.get(name)
    if not isinstance(want, dict):
        return [f"prompt_version {name} has not been checked (configs/ir_batch_checked.json)"]
    out = []
    if commit != want["code_commit"]:
        out.append(f"{name} was checked with code_commit {want['code_commit'][:8]}, not {str(commit)[:8]}")
    out += [f"{name} needs {k} = {json.dumps(want[k])}" for k in ("prompts", "alts", "effect_marks", "penalty_read")
            if cfg.get(k) != want[k]]
    reader = getattr(penalty_read, "VERSION", "penalty/1")
    if reader != want["reader"]:
        out.append(f"{name} was checked with the reader {want['reader']}, the code has {reader}")
    changed = [f for f, h in want["sha256"].items() if not (root / f).is_file()
               or hashlib.sha256((root / f).read_bytes().replace(b"\r\n", b"\n")).hexdigest() != h]
    if changed:
        out.append(f"files differ from {want['code_commit'][:8]}: {', '.join(changed)}")
    return out


def articles_sha256(keys) -> str:
    return sha_text("".join(k + "\n" for k in sorted(keys)))


def body_sha256(params: dict) -> str:
    """The hash of one request body as it is sent."""
    return sha_text(json.dumps(params, ensure_ascii=False, sort_keys=True))


def bodies_sha256(bodies: dict) -> str:
    return sha_text("".join(f"{k}\t{bodies[k]}\n" for k in sorted(bodies)))


# what a review tranche's entry fixes besides the files: none of these may be changed in the configuration of a run
REVIEW_SETTINGS = ("model", "max_tokens", "cache_ttl", "canary_requests", "part_requests", "resubmits", "margin",
                   "price_tier_tokens", "prices_usd_per_mtok", "answer_schema")


def review_problems(cfg: dict, root: Path, entries: dict, keys) -> list[str]:
    """Why this review tranche may not run. A review tranche is a version that has not passed its check: it runs only when
    its entry in `configs/ir_batch_review.json` is enabled, with the code the entry names and exactly its article list."""
    name = cfg.get("review_tranche")
    want = entries.get(name)
    if not isinstance(want, dict) or want.get("enabled") is not True:
        return [f"review tranche {name} is not enabled (configs/ir_batch_review.json)"]
    out = _pin_problems(cfg, root, {cfg.get("prompt_version"): want})      # no passed check: that is why it is here
    keys = list(keys)
    if len(keys) > want.get("max_articles", 0) or articles_sha256(keys) != want.get("articles_sha256"):
        out.append(f"the {len(keys)} articles are not the fixed list of {name}")
    other = [k for k, v in (want.get("settings") or {}).items() if cfg.get(k) != v]
    if other or set(want.get("settings") or {}) != set(REVIEW_SETTINGS):
        out.append(f"the settings are not those of {name}: {', '.join(other) or 'the entry does not fix them all'}")
    cap = cfg.get("max_usd")
    if not isinstance(cap, (int, float)) or not 0 < cap <= want.get("max_usd", 0):
        out.append(f"max_usd of the configuration must be over 0 and at most that of {name}")
    bodies = cfg.get("body_sha256") or {}
    if set(bodies) != set(keys) or bodies_sha256(bodies) != want.get("bodies_sha256"):
        out.append(f"the frozen request hashes are not those of {name}")
    other = [k for k in ("recheck_of", "joint_runs", "recheck_prompt", "stage", "after") if cfg.get(k) != want.get(k)]
    if other:
        out.append(f"{', '.join(other)}: not as {name} names it")
    return out


def require_version(cfg: dict, root: Path, keys=()) -> None:
    """A checked version, or an enabled review tranche over `keys` (the run's articles)."""
    if cfg.get("review_tranche"):
        entries = json.loads((root / "configs" / "ir_batch_review.json").read_text(encoding="utf-8"))
        problems = review_problems(cfg, root, entries, keys)
        if problems:
            raise Stop("not run: " + "; ".join(problems))
        return
    checked = json.loads((root / "configs" / "ir_batch_checked.json").read_text(encoding="utf-8"))
    problems = version_problems(cfg, root, checked)
    if problems:
        raise Stop("not run: " + "; ".join(problems))


def pass_until(ans: dict, req: dict) -> int:
    """Give the items of a list the end date their lead states ("…까지 감면한다. 다음 각 호…"): where the lead's norm has
    one `until` quoted from its sentence, an exclude or change effect of a slot among the lead's items that has none takes
    it. Returns the number of entries set."""
    norms = {x.get("slot"): x for x in ans.get("norms") or [] if isinstance(x, dict)}

    def effects(s: dict) -> list[dict]:
        got = (norms.get(s["slot"]) or {}).get("effect")
        return [e for e in got if isinstance(e, dict)] if isinstance(got, list) else []

    n = 0
    for lead in req.get("slots") or []:
        ends = {str(e["until"]) for e in effects(lead) if e.get("until") and str(e["until"]) in lead.get("tail", "")}
        if len(ends) != 1:
            continue
        for s in req["slots"]:
            if s["unit"].startswith(lead["unit"] + ".I"):
                for e in effects(s):
                    if e.get("kind") in ("exclude", "change") and not e.get("until"):
                        e["until"] = next(iter(ends))
                        n += 1
    return n


def replay(ans: dict, req: dict) -> None:
    """What code sets on an answer, from its request: multiples written as 배, 병과 stated apart from the entry, a list
    lead's end date. Safe to apply again."""
    penalty_read.multiples(ans, req)
    penalty_read.apply_joint(ans, req)
    pass_until(ans, req)
    ranges_mod.expand(ans, req.get("ranges"))
    PT.set_kinds(ans, req.get("set_up"))


def judge(trial, ans: dict, req: dict, version: str | None, repeat: bool) -> tuple[list[str], list[str], dict]:
    """(errors to ask about, penalty differences left open, result of the check) of one parsed answer. The answer is
    marked for review where it says less than the text, and a sym/p7 answer records its prompt version, which says how
    its slots were cut (`slots.segmentation`)."""
    shape = PT.shape_problems(ans)                       # a value of the wrong type: said, and nothing else is read
    if shape:
        return ["wrong type: " + e for e in shape[:12]], [], {"ok": False, "strict": False}
    if version in P10_VERSIONS:
        carried.strip(ans)                               # set by code only, after the check below
    if version in P11_VERSIONS:
        carried.strip(ans)
        phrases.take_map(ans)                            # checked apart: a bad entry is asked for alone, later
    # sym/p9: a proviso's own slot is asked for once; one still unanswered then does not lose the article, it is
    # recorded and counted as a faulty row. Every other slot stays required.
    unanswered: list[str] = []
    if version in P9_VERSIONS and repeat:
        have = {n.get("slot") for n in ans.get("norms") or []}
        unanswered = [s["slot"] for s in req["slots"] if s.get("own_proviso") and s["slot"] not in have]
        if unanswered:
            req = dict(req, slots=[s for s in req["slots"] if s["slot"] not in unanswered])
    # sym/p6: asked once, never a reason to lose an answer; what is still open after that is marked for review
    replay(ans, req)                                     # before anything is asked
    read = penalty_read.problems(ans, req)
    penalty_read.mark_review(ans, req, asked=repeat)     # before the caps are made from the answer
    v = PT.validate(trial, ans, req)
    if unanswered:
        v = dict(v, unanswered=unanswered)
    errors = ([] if v["ok"] else v["errors"]) + PT.effect_problems(ans, req["text"]) + PT.sanction_problems(ans, req)
    if req.get("marked") is not None:                    # packets of sym/p5
        errors += PT.mark_problems(ans, req["marked"]) + PT.negation_problems(ans, req["cannot"])
    if version in P9_VERSIONS:
        errors += PT.quote_problems(ans, req["text"])
        read = read + PT.soft_problems(ans, req)
    if read and not repeat:
        errors, read = errors + read, []
    if version in P10_VERSIONS:
        carried.attach(ans, req)                         # quotes beside the formula, never part of it
    if version in P11_VERSIONS:
        ans["phrase_check"] = phrases.attach(ans, req)   # open phrases as quotes; the check is kept with the answer
    if version in PROVISO_VERSIONS:
        ans["prompt_version"], ans["replay"] = version, slots_mod.REPLAY
    return errors, read, v


# ── configuration and state ──────────────────────────────────────────────────────────────────────────
def init(rd: Path, cfg: dict, prompts_dir: Path, articles: list[tuple[str, str, int]], inputs: list[dict]) -> None:
    """Freeze the configuration of a new run. articles = (key, law, tranche)."""
    if (rd / "config.json").exists():
        raise Stop(f"{rd} is initialised already")
    system, tail = system_and_tail(prompts_dir, cfg)
    names = cfg["prompts"] + ([cfg["alts_prompt"]] if cfg.get("alts") else []) \
        + ([cfg["recheck_prompt"]] if cfg.get("recheck_prompt") else [])
    if cfg.get("joint_runs") and rd.name not in cfg["joint_runs"]:     # the joint cap counts these directories
        raise Stop(f"{rd.name}: the run directory has to be one of {cfg['joint_runs']}")
    frozen = dict(cfg, prompt_sha256={n: hashlib.sha256((prompts_dir / n).read_bytes()).hexdigest() for n in names},
                  system_sha256=sha_text(system), tail_sha256=sha_text(tail), inputs=inputs)
    write_atomic(rd / "system.txt", system)
    write_atomic(rd / "articles.tsv", "key\tlaw\ttranche\n" + "".join(f"{k}\t{law}\t{t}\n" for k, law, t in articles))
    write_atomic(rd / "state.json", json.dumps({"parts": [], "empty": []}))
    write_atomic(rd / "config.json", json.dumps(frozen, ensure_ascii=False, indent=1))


class Run:
    def __init__(self, rd: Path, prompts_dir: Path) -> None:
        self.rd = rd
        if not (rd / "config.json").is_file():
            raise Stop(f"{rd}: not initialised (ir_batch.py init)")
        self.cfg = json.loads((rd / "config.json").read_text(encoding="utf-8"))
        self.system = (rd / "system.txt").read_text(encoding="utf-8")
        system, self.tail = system_and_tail(prompts_dir, self.cfg)
        if sha_text(system) != self.cfg["system_sha256"] or sha_text(self.tail) != self.cfg["tail_sha256"] \
                or sha_text(self.system) != self.cfg["system_sha256"]:
            raise Stop("the prompts differ from the ones this run was initialised with")
        rows = (rd / "articles.tsv").read_text(encoding="utf-8").splitlines()[1:]
        self.articles = {k: (law, int(t)) for k, law, t in (r.split("\t") for r in rows)}
        self.state = json.loads((rd / "state.json").read_text(encoding="utf-8"))

    def save(self) -> None:
        write_atomic(self.rd / "state.json", json.dumps(self.state, ensure_ascii=False, indent=1))

    # -- what has been answered
    def answers(self) -> list[dict]:
        out = []
        for part in self.state["parts"]:
            p = self.rd / "answers" / f"{part['id']}.jsonl"
            if part["status"] == "collected" and p.is_file():
                out += self._replayed(part["id"], read_lines(p))
        return out

    def _replayed(self, part_id: str, rows: list[dict]) -> list[dict]:
        """Rows stored before the current replay get it here, from the part's requests."""
        def old(r: dict) -> bool:
            a = r.get("answer")
            return isinstance(a, dict) and a.get("prompt_version") in PROVISO_VERSIONS and a.get("replay") != slots_mod.REPLAY
        if any(map(old, rows)):
            reqs = {q["custom_id"]: q for q in read_lines(self.rd / "requests" / f"{part_id}.jsonl.gz")}
            for r in filter(old, rows):
                replay(r["answer"], reqs[r["custom_id"]])
                r["answer"]["replay"] = slots_mod.REPLAY
        return rows

    def progress(self) -> dict[str, dict]:
        """key -> {"final": bool, "next": "repair"|"resubmit"|None, "note": str, "tries": [...]}"""
        out: dict[str, dict] = {}
        for r in self.answers():
            s = out.setdefault(r["key"], {"final": False, "next": None, "note": "", "rows": [], "lost": 0, "repaired": False})
            s["rows"].append(r)
            s["repaired"] |= r["phase"] == "repair"
            s["fresh"] = s.get("fresh", 0) + (r["phase"] == "fresh" and r["status"] not in ("unanswered", "truncated"))
            if r["status"] in ("unanswered", "truncated"):
                s["lost"] += 1
                s["note"] = r["note"] or s["note"]
                s["final"], s["next"] = s["lost"] > self.cfg["resubmits"], "resubmit"
            elif r["status"] == "rejected" and not s["repaired"]:
                s["final"], s["next"], s["note"] = False, "repair", r["note"]
            elif r["status"] == "rejected" and s["fresh"] < self.cfg.get("fresh_resends", 0):
                s["final"], s["next"], s["note"] = False, "fresh", ""
            else:
                s["final"], s["next"] = True, None
        for k in self.state["empty"]:
            out[k] = {"final": True, "next": None, "note": "", "rows": [], "lost": 0, "repaired": False}
        return out

    # -- money
    def spent(self) -> float:
        return sum(p.get("spent_usd", 0.0) for p in self.state["parts"])

    def pending(self) -> float:
        return sum(p["est_usd"] for p in self.state["parts"] if p["status"] in OPEN_STATES)

    def price(self) -> dict:
        t = self.cfg["prices_usd_per_mtok"]
        return dict(t[self.cfg["model"]], **{k: t[k] for k in ("batch_factor", "cache_read", "cache_write_5m", "cache_write_1h")})

    def cost(self, u: dict) -> tuple[float, float]:
        """(input, output) dollars of one batch result, from the dated table of the configuration."""
        p = self.price()
        read = u.get("cache_read_input_tokens") or 0
        cc = u.get("cache_creation") or {}
        w1 = cc.get("ephemeral_1h_input_tokens") or 0
        w5 = cc.get("ephemeral_5m_input_tokens") or 0
        total_w = u.get("cache_creation_input_tokens") or 0
        if total_w > w1 + w5:
            w1 += total_w - w1 - w5              # an unsplit write is priced as the dearer one
        fresh = u.get("input_tokens") or 0
        long = fresh + read + w1 + w5 > self.cfg["price_tier_tokens"]
        pin, pout = (p["long_input"], p["long_output"]) if long else (p["input"], p["output"])
        inp = (fresh + p["cache_read"] * read + p["cache_write_5m"] * w5 + p["cache_write_1h"] * w1) * pin
        f = p["batch_factor"] / 1e6
        return inp * f, (u.get("output_tokens") or 0) * pout * f          # thinking tokens are output tokens

    def measured(self) -> dict | None:
        done = [p for p in self.state["parts"] if p["status"] == "collected" and p.get("billed_est_in")]
        if not done:
            return None
        return {"input_usd_per_est": sum(p["input_usd"] for p in done) / sum(p["billed_est_in"] for p in done),
                "out_per_slot": sum(p["usage"]["output"] for p in done) / max(1, sum(p["billed_slots"] for p in done))}

    def estimate(self, reqs: list[dict], max_tokens: int) -> float:
        """Dollars of a part, for --max-usd. Before any measurement: the worst case (every answer at max_tokens,
        every cached token written). Afterwards: the measured cost per estimated input token and per slot, times margin."""
        p, f = self.price(), self.price()["batch_factor"] / 1e6
        m = self.measured()
        est_in = sum(r["est_in"] for r in reqs)
        if m is None:
            return (est_in * p["input"] * p["cache_write_1h"] + len(reqs) * max_tokens * p["output"]) * f
        slots = sum(len(r["slots"]) for r in reqs)
        return (m["input_usd_per_est"] * est_in + m["out_per_slot"] * slots * p["output"] * f) * self.cfg["margin"]

    # -- requests
    def params(self, req: dict) -> dict:
        cfg = self.cfg
        cc = {"type": "ephemeral", **({"ttl": cfg["cache_ttl"]} if cfg.get("cache_ttl") else {})}
        schema = {"output_config": {"format": {"type": "json_schema", "schema": answer_schema.schema()}}} \
            if cfg.get("answer_schema") else {}
        return {**schema, "model": cfg["model"], "max_tokens": cfg["max_tokens"],
                "system": [{"type": "text", "text": self.system, "cache_control": cc}],
                "messages": [{"role": "user", "content": req["user"]}]}

    def request(self, key: str, built: dict, note: str) -> dict:
        user = built["user"] + note if "user" in built else \
            self.tail.replace("{lexicon}", built["lexicon"]).replace("{packet}", built["packet"]) + note
        return {**({"first": built["first"]} if "first" in built else {}),"key": key, "law": built["law"], "user": user, "slots": built["slots"], "lex": built["lex"],
                "text": built["text"], "est_in": est_tokens(self.system) + est_tokens(user),
                **{k: built[k] for k in BUILT_KEYS if k in built}}

    # -- planning the next part
    def queue(self, tranche: int) -> tuple[str, list[str]]:
        """(phase, keys) still to send in this tranche: unanswered and truncated ones again, then new articles, then repairs
        (repairs go earlier once they fill a part)."""
        prog = self.progress()
        mine = [k for k, (_, t) in self.articles.items() if t == tranche]
        lost = [k for k in mine if k in prog and not prog[k]["final"] and prog[k]["next"] == "resubmit"]
        bad = [k for k in mine if k in prog and not prog[k]["final"] and prog[k]["next"] == "repair"]
        new = [k for k in mine if k not in prog]
        again = [k for k in mine if k in prog and not prog[k]["final"] and prog[k]["next"] == "fresh"]
        size = self.cfg["part_requests"]
        if lost:
            return "resubmit", lost
        if bad and (len(bad) >= size or not new):
            return "repair", bad
        if new:
            return "first", new
        return ("fresh", again) if again else ("done", [])

    def tranche_done(self, tranche: int) -> bool:
        return self.queue(tranche)[0] == "done" and not any(p["status"] != "collected" and p["tranche"] == tranche
                                                            for p in self.state["parts"])

    def next_part(self, tranche: int, build) -> tuple[dict, list[dict]] | None:
        """Write the request file of the next part and return (part, requests); None when nothing is left.
        build(keys) -> {key: {law, packet, lexicon, lex, slots, text} or None (an article without slots)}."""
        prog = self.progress()
        while True:
            phase, keys = self.queue(tranche)
            if phase == "done":
                return None
            first_ever = self.measured() is None
            keys = keys[:self.cfg["canary_requests"] if first_ever else self.cfg["part_requests"]]
            built = build(keys)
            empty = [k for k in keys if not built.get(k)]
            if empty:
                self.state["empty"] += empty
                prog.update({k: {} for k in empty})
                self.save()
            keys = [k for k in keys if built.get(k)]
            if keys:
                break
        n = len(self.state["parts"]) + 1
        pid = f"part-{n:04d}"
        notes = {k: (prog[k]["note"] if phase == "repair" else "") for k in keys}
        # a resend of a rejected article, or of a lost one of that kind: the first request again, without the note
        fresh = {k for k in keys if phase == "fresh" or prog.get(k, {}).get("rows") and
                 (prog[k]["rows"][-1]["phase"] == "fresh")}
        if phase == "resubmit":          # an unanswered repair is sent again as the repair it was
            for k in keys:
                if prog[k]["repaired"] and k not in fresh:
                    notes[k] = prog[k]["note"]
        for k in fresh:
            notes[k] = ""
        reqs = [dict(self.request(k, built[k], notes[k]), custom_id=f"p{n:04d}_{i:06d}", **({"fresh": True} if k in fresh else {}))
                for i, k in enumerate(keys)]
        # a first request is sent only as it was frozen; a recheck request holds an answer, so the builder compares
        if self.cfg.get("review_tranche") and not self.cfg.get("recheck_of"):   # the first request under it instead
            other = [r["key"] for r in reqs if not notes[r["key"]]
                     and body_sha256(self.params(r)) != self.cfg["body_sha256"].get(r["key"])]
            if other:
                raise Stop(f"{len(other)} requests differ from the frozen ones, e.g. {other[:3]}; nothing sent")
        part = {"id": pid, "tranche": tranche, "phase": phase, "status": "built", "batch_id": "", "n": len(reqs),
                "est_usd": round(self.estimate(reqs, self.cfg["max_tokens"]), 6),
                "over_price_tier": sum(r["est_in"] > self.cfg["price_tier_tokens"] for r in reqs)}
        buf = io.BytesIO()
        with gzip.GzipFile(fileobj=buf, mode="wb", mtime=0) as gz:
            gz.write(dumps_lines(reqs).encode("utf-8"))
        write_atomic(self.rd / "requests" / f"{pid}.jsonl.gz", buf.getvalue())
        return part, reqs

    # -- one part through the API
    def submit(self, client, part: dict, reqs: list[dict]) -> None:
        part["status"] = "submitting"
        self.state["parts"].append(part)
        self.save()                               # from here a crash leaves a part that is never resent unasked
        part["batch_id"] = client.submit([(r["custom_id"], self.params(r)) for r in reqs])
        part["status"], part["submitted"] = "submitted", time.strftime("%Y-%m-%dT%H:%M:%S")
        self.save()

    def resolve(self, part_id: str, batch_id: str | None) -> None:
        part = next((p for p in self.state["parts"] if p["id"] == part_id), None)
        if not part or part["status"] != "submitting":
            raise Stop(f"{part_id}: no interrupted submission of that name")
        if batch_id:
            part["batch_id"], part["status"] = batch_id, "submitted"
        else:
            self.state["parts"].remove(part)
        self.save()

    def open_part(self) -> dict | None:
        part = next((p for p in self.state["parts"] if p["status"] in OPEN_STATES), None)
        if part and part["status"] == "submitting":
            raise Stop(f"{part['id']}: the submission was interrupted and it is not known whether the batch exists. "
                       "Look in the batch list, then run resolve --part with --batch-id ID or --not-sent.", EXIT_UNRESOLVED)
        return part

    def collect(self, client, part: dict, trial) -> None:
        """Download the results of an ended batch (once), check them and write the part's answers."""
        raw = client.download(part["batch_id"], self.rd / "results" / f"{part['batch_id']}.jsonl")
        reqs = {r["custom_id"]: r for r in read_lines(self.rd / "requests" / f"{part['id']}.jsonl.gz")}
        got = {r["custom_id"]: r for r in read_lines(Path(raw))}
        rows, usage, input_usd, output_usd, billed_in, billed_slots = [], Counter(), 0.0, 0.0, 0, 0
        for cid, req in reqs.items():
            res = (got.get(cid) or {}).get("result") or {}
            row = {"key": req["key"], "custom_id": cid, "phase": part["phase"], "note": ""}
            if part["phase"] == "resubmit" and "[이전 답의 오류" in req["user"]:
                row["phase"] = "repair"
            if req.get("fresh"):
                row["phase"] = "fresh"
            if res.get("type") != "succeeded":
                rows.append(dict(row, status="unanswered", errors=[res.get("type") or "no result line"]))
                continue
            msg = res["message"]
            u = msg.get("usage") or {}
            ci, co = self.cost(u)
            input_usd, output_usd = input_usd + ci, output_usd + co
            billed_in += req["est_in"]
            billed_slots += len(req["slots"])
            usage.update({"input": u.get("input_tokens") or 0, "cache_read": u.get("cache_read_input_tokens") or 0,
                          "cache_write": u.get("cache_creation_input_tokens") or 0, "output": u.get("output_tokens") or 0,
                          "thinking": (u.get("output_tokens_details") or {}).get("thinking_tokens") or 0})
            row.update(stop_reason=msg.get("stop_reason"), usage=u, model=msg.get("model"))
            if msg.get("stop_reason") == "max_tokens":          # never an answer: the same request goes again
                rows.append(dict(row, status="truncated", errors=["stopped at max_tokens"],
                                 note=req["user"][req["user"].index("\n\n[이전 답의 오류"):]
                                 if "[이전 답의 오류" in req["user"] else ""))
                continue
            try:
                ans, _ = parse_message(msg, self.cfg["model"], batch=True)      # a refusal raises
                if not isinstance(ans, dict):
                    raise ClaudeError("answer is not a JSON object")
            except ClaudeError as e:
                status = "refused" if str(e).startswith("refusal") else "rejected"
                rows.append(dict(row, status=status, errors=[str(e)[:300]],
                                 note=f"\n\n[이전 답의 오류 — JSON 하나만, 끝까지 답할 것]\n- {str(e)[:300]}"))
                continue
            repeat = "[이전 답의 오류" in req["user"] or bool(req.get("fresh"))
            if self.cfg.get("recheck_of"):
                rows.append(self._recheck_row(trial, ans, req, row, repeat))
                continue
            try:
                errors, read, v = judge(trial, ans, req, self.cfg.get("prompt_version"), repeat)
            except (TypeError, ValueError, AttributeError, KeyError) as e:    # a shape no check foresaw; the raw result is kept
                text = f"check failed on the answer: {type(e).__name__}: {str(e)[:200]}"
                rows.append(dict(row, status="rejected", errors=[text], note=f"\n\n[이전 답의 오류 — JSON 하나만]\n- {text}"))
                continue
            if read:
                row["penalty_open"] = read
            if v.get("unanswered"):
                row["unanswered"] = v["unanswered"]
            own = {s["slot"] for s in req["slots"] if s.get("own_proviso")}
            skipped = [n["slot"] for n in (ans.get("norms") or [] if own else []) if n.get("slot") in own and n.get("skip")]
            if skipped:                                         # answered, but not as a norm: counted apart
                row["proviso_skipped"] = skipped
            note = ""
            if errors:
                note = ("\n\n[이전 답의 오류 — 고쳐서 전체를 다시 답할 것]\n- " + "\n- ".join(errors[:12]) +
                        "\n[이전 답]\n" + json.dumps(ans, ensure_ascii=False)[:6000])
            if self.cfg.get("review_tranche"):                  # nobody has read it, whatever the code accepts
                ans["review_candidate"] = row["review_candidate"] = "unread"
            rows.append(dict(row, status="rejected" if errors else "accepted", kinds_ok=v["ok"], strict=v["strict"],
                             errors=errors, note=note, answer=ans, slots=[s["slot"] for s in req["slots"]]))
        write_atomic(self.rd / "answers" / f"{part['id']}.jsonl", dumps_lines(rows))
        part.update(status="collected", usage=dict(usage), input_usd=input_usd, output_usd=output_usd,
                    spent_usd=input_usd + output_usd, billed_est_in=billed_in, billed_slots=billed_slots,
                    counts=dict(Counter(r["status"] for r in rows)))
        self.save()

    def _recheck_row(self, trial, raw: dict, req: dict, row: dict, repeat: bool) -> dict:
        def validate(merged: dict) -> list[str]:
            return judge(trial, merged, req, self.cfg.get("prompt_version"), True)[0]
        try:
            if self.cfg.get("prompt_version") in P11_VERSIONS:
                errors, kept = phrases.judge(validate, raw, req, repeat, self.cfg["stage"])
            else:
                errors, kept = second_ask.judge(validate, raw, req, repeat)
        except (TypeError, ValueError, AttributeError, KeyError) as e:
            errors, kept = [f"check failed on the answer: {type(e).__name__}: {str(e)[:200]}"], {"raw": raw}
        note = ""
        if errors:
            note = ("\n\n[이전 답의 오류 — 고쳐서 전체를 다시 답할 것]\n- " + "\n- ".join(errors[:12]) +
                    "\n[이전 답]\n" + json.dumps(raw, ensure_ascii=False)[:6000])
        if self.cfg.get("review_tranche"):
            row["review_candidate"] = "unread"
            if "answer" in kept:
                kept["answer"]["review_candidate"] = "unread"
        return dict(row, status="rejected" if errors else "accepted", errors=errors, note=note,
                    slots=[s["slot"] for s in req["slots"]], **kept)

    def other_spent(self) -> float:
        """What the other run directories under the same joint cap have spent or have open."""
        total = 0.0
        for name in self.cfg.get("joint_runs") or []:
            p = self.rd.parent / name / "state.json"
            if name != self.rd.name and p.is_file():
                for part in json.loads(p.read_text(encoding="utf-8"))["parts"]:
                    total += part.get("spent_usd", 0.0) if part["status"] == "collected" else part.get("est_usd", 0.0)
        return total

    # -- the loop
    def check_cap(self, max_usd: float, extra: float = 0.0, what: str = "") -> None:
        others = self.other_spent()
        total = self.spent() + self.pending() + extra + others
        if max_usd is not None and total > max_usd:
            raise Stop(f"cost cap: spent ${self.spent():.2f} + open ${self.pending():.2f} + {what or 'next part'} "
                       f"${extra:.2f}" + (f" + the other run ${others:.2f}" if others else "") + f" = ${total:.2f} is over --max-usd {max_usd:.2f}; stopped", EXIT_CAP)

    def drive(self, tranche: int, build, trial, max_usd: float | None, client=None, approved: bool = False,
              poll: float = 60.0, wait=time.sleep, say=print, collected=None) -> str:
        """Send and collect the parts of a tranche until it is done. Without `approved` nothing is sent and no
        client is used: the next part is written and priced."""
        if max_usd is not None and max_usd <= 0:
            raise Stop("--max-usd must be positive (or left out)")
        cap = self.cfg.get("max_usd")                    # a cap of the configuration cannot be raised or left out
        if cap:
            max_usd = min(max_usd or cap, cap)
        if tranche != 1 and not self.tranche_done(1):
            raise Stop("tranche 1 is not complete")
        if tranche != 1 and max_usd is not None:
            total = self.extrapolate()
            if total and total["total_usd"] > max_usd:
                raise Stop(f"extrapolated total ${total['total_usd']:.2f} is over --max-usd {max_usd:.2f}; "
                           "ask the owner before the rest", EXIT_CAP)
        if not approved:
            made = self.next_part(tranche, build)
            if made is None:
                return "done"
            part, _ = made
            say(f"not submitted (no approval flag): {part['id']} has {part['n']} requests, written to requests/")
            return "built"
        if client is None:
            raise Stop("no client")
        while True:
            part = self.open_part()
            if part:
                while client.status(part["batch_id"])["status"] != "ended":
                    say(f"{part['id']}: {part['batch_id']} still processing")
                    wait(poll)
                self.collect(client, part, trial)
                say(f"{part['id']}: {part['counts']}, ${part['spent_usd']:.4f}, total ${self.spent():.4f}")
                self.write_report(max_usd)
                if collected:
                    collected(self)
                self.check_cap(max_usd, what="nothing further")
                continue
            made = self.next_part(tranche, build)
            if made is None:
                self.write_report(max_usd)
                return "done"
            part, reqs = made
            self.check_cap(max_usd, part["est_usd"])
            self.submit(client, part, reqs)
            say(f"{part['id']}: submitted {part['n']} requests as {part['batch_id']}")

    # -- report
    def extrapolate(self) -> dict | None:
        """The whole run from the collected parts: cost per article sent, repairs included, scaled by articles."""
        answered = {r["key"] for r in self.answers()}
        if not answered:
            return None
        left = sum(1 for k in self.articles if k not in answered and k not in self.state["empty"])
        per = self.spent() / len(answered)
        return {"articles_answered": len(answered), "articles_left": left, "usd_per_article": per,
                "total_usd": self.spent() + per * left}

    def summary(self, max_usd: float | None = None) -> dict:
        phases: dict[str, Counter] = defaultdict(Counter)
        for p in self.state["parts"]:
            if p["status"] == "collected":
                c = phases[f"tranche{p['tranche']} {p['phase']}"]
                c.update(p["usage"])
                c.update({"requests": p["n"], "usd": p["spent_usd"]})
        prog = self.progress()
        read = sum(c.get("cache_read", 0) for c in phases.values())
        sent = read + sum(c.get("input", 0) + c.get("cache_write", 0) for c in phases.values())
        final = Counter()
        for s in prog.values():
            if s.get("rows"):
                r = s["rows"][-1]
                final[r["status"] if s["final"] else "pending"] += 1
        return {"spent_usd": self.spent(), "open_usd": self.pending(), "max_usd": max_usd,
                "phases": {k: dict(v) for k, v in sorted(phases.items())}, "articles": dict(final),
                "empty": len(self.state["empty"]), "extrapolation": self.extrapolate(),
                "over_price_tier": sum(p.get("over_price_tier", 0) for p in self.state["parts"]),
                "quality": self.quality(), "cache_read_share_of_input": round(read / sent, 4) if sent else None,
                "unread_review_candidates": sum(r.get("review_candidate") == "unread" for r in final_rows(self).values()),
                "tranche_done": {t: self.tranche_done(t) for t in sorted({t for _, t in self.articles.values()})}}

    def usage_by_part(self) -> list[dict]:
        return [{"part": p["id"], "tranche": p["tranche"], "phase": p["phase"], "batch_id": p["batch_id"], "requests": p["n"],
                 **p["usage"], "usd": round(p["spent_usd"], 6)} for p in self.state["parts"] if p["status"] == "collected"]

    def quality(self) -> dict:
        """Per tranche, what to look at before the next one: how responses ended, and how articles ended."""
        out: dict[str, Counter] = {}
        rows = self.answers()
        for r in rows:
            c = out.setdefault(f"tranche{self.articles[r['key']][1]}", Counter())
            first = r["phase"] == "first"
            c["responses"] += r["status"] != "unanswered"
            c["format_errors"] += r["status"] == "rejected"
            c["truncated"] += r["status"] == "truncated"
            c["refused"] += r["status"] == "refused"
            c["unanswered"] += r["status"] == "unanswered"
            c["first_requests"] += first
            c["first_accepted"] += first and r["status"] == "accepted"
            if r["phase"] == "fresh":                        # the one resend of a final rejection
                c["fresh_resends"] += 1
                c["fresh_accepted"] += r["status"] == "accepted"
            if r["status"] == "accepted":
                for name, field in (("proviso_unanswered", "unanswered"), ("proviso_skipped", "proviso_skipped"),
                                    ("findings", "findings"), ("findings_dropped", "dropped"),
                                    ("changes_ignored", "ignored_changes"), ("slots_changed", "changed"),
                                    ("slots_guarded", "guarded")):
                    if r.get(field):
                        c[name] += len(r[field])
        for k, s in self.progress().items():
            if s["final"] and s["rows"]:
                c = out[f"tranche{self.articles[k][1]}"]
                last = s["rows"][-1]
                c[f"articles_{last['status']}"] += 1
                if self.cfg.get("recheck_of"):
                    if last["status"] != "accepted":
                        c["recheck_failed_first_answer_stands"] += 1
                    else:
                        c["recheck_changed_articles" if last.get("changed") else "recheck_unchanged_articles"] += 1
                        for f in last.get("findings") or []:
                            c[f"finding_{f['type']}"] += 1
        return {k: dict(v) for k, v in sorted(out.items())}

    def write_report(self, max_usd: float | None = None) -> None:
        s = self.summary(max_usd)
        md = ["# sym rerun by Message Batches", "",
              f"model {self.cfg['model']}, default thinking and effort (no field sent), max_tokens "
              f"{self.cfg['max_tokens']}, prices of {self.cfg['prices_usd_per_mtok']['as_of']}", "",
              f"spent ${s['spent_usd']:.4f}, open ${s['open_usd']:.4f}, cap {max_usd}", "",
              "| tranche and phase | requests | input | cache read | cache write | output | of it thinking | USD |",
              "|---|---:|---:|---:|---:|---:|---:|---:|"]
        for k, v in s["phases"].items():
            md.append(f"| {k} | " + " | ".join(f"{v.get(x, 0):,}" for x in
                      ("requests", "input", "cache_read", "cache_write", "output", "thinking")) + f" | {v.get('usd', 0):.4f} |")
        md += ["", f"articles by final state: {s['articles']}; without slots (not sent): {s['empty']}; "
                   f"requests over the {self.cfg['price_tier_tokens']:,}-token price tier: {s['over_price_tier']}"]
        if self.cfg.get("review_tranche"):
            md += ["", f"review tranche {self.cfg['review_tranche']}: the prompt version has not passed its check; "
                       f"{s['unread_review_candidates']:,} answers are review candidates nobody has read"]
        if s["cache_read_share_of_input"] is not None:
            md += ["", f"input tokens read from the cache: {s['cache_read_share_of_input']:.1%}"]
        for t, q in s["quality"].items():
            md += ["", f"{t}: " + ", ".join(f"{k} {v:,}" for k, v in q.items())]
        e = s["extrapolation"]
        if e:
            md += ["", f"extrapolation: {e['articles_answered']:,} articles answered at ${e['usd_per_article']:.6f} each, "
                       f"{e['articles_left']:,} left, total about ${e['total_usd']:.2f}"]
        write_atomic(self.rd / "report.md", "\n".join(md) + "\n")
        write_atomic(self.rd / "report.json", json.dumps(s, ensure_ascii=False, indent=1))


# ── old answers against new ──────────────────────────────────────────────────────────────────────────
def final_rows(run: Run) -> dict[str, dict]:
    return {k: s["rows"][-1] for k, s in run.progress().items() if s.get("rows") and s["final"]}


def compare(run: Run, stored: dict[str, dict], seed: str = "irt-20261227", n: int = 100) -> tuple[dict, list[dict]]:
    """Stored accepted answers against the accepted new ones of the same articles, slot by slot. Slot ids without a
    letter are the same slot in both; lettered ones exist only in the new segmentation."""
    new = final_rows(run)
    per_class: dict[str, Counter] = defaultdict(Counter)
    changed, parse, effects, skipped = [], Counter(), Counter(), Counter()
    for key, row in sorted(new.items()):
        old = stored.get(key)
        parse["articles"] += 1
        parse["new_accepted"] += row["status"] == "accepted"
        parse["old_accepted"] += old is not None
        if row["status"] != "accepted":
            continue
        for slot in row["slots"]:
            got = PT.outcome(row["answer"], slot)
            skipped["new"] += got.startswith("skip:")
            skipped["new_slots"] += 1
            norm = next((x for x in row["answer"].get("norms") or [] if x.get("slot") == slot), {})
            if not norm.get("skip"):
                effects["norms"] += 1
                effects["with_effect"] += bool(norm.get("effect"))
            if PT.is_added(slot):
                per_class["(added slot)"][got] += 1
                continue
            if old is None:
                continue
            was = PT.outcome(old, slot)
            skipped["old"] += was.startswith("skip:")
            skipped["old_slots"] += 1
            per_class[was][got] += 1
            if was != got:
                changed.append({"key": key, "slot": slot, "old": was, "new": got})
    sample = random.Random(seed).sample(changed, min(n, len(changed)))
    report = {"parse": dict(parse), "skipped": dict(skipped), "effects": dict(effects), "changed_slots": len(changed),
              "by_old_class": {k: {"slots": sum(v.values()), "changed": sum(c for g, c in v.items() if g != k),
                                   "new": dict(v.most_common())} for k, v in sorted(per_class.items())}}
    return report, sorted(sample, key=lambda r: (r["key"], r["slot"]))
