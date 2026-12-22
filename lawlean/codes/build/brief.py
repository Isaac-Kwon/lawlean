# SPDX-License-Identifier: Apache-2.0
"""Chunk brief for the interpreting model (F6.4): system prompt + task prompt with the units of the chunk and the
vocabulary registry injected, and the prompt hash (sha256 of the rendered system prompt, a newline, the rendered task prompt).
"""
from __future__ import annotations

import hashlib
import re
from pathlib import Path

from . import vocab
from .unitlist import CODES, CodeUnits

PLACEHOLDERS = ("{{CODE}}", "{{LAW_ID}}", "{{CHUNK_ID}}", "{{ARTICLE_RANGE}}", "{{IR_PATH}}", "{{REGISTRY}}", "{{UNITS}}",
                "{{FORMS}}", "{{HOLDERS}}", "{{CHECK_CMD}}", "{{FUTURE_NOTE}}", "{{DELETED_NOTE}}", "{{EXISTING_NOTE}}")


def expand_range(cu: CodeUnits, spec: str) -> list[str]:
    """`A1..A9` / `A1-A9` / `A1,A3` / `A5` into article ids in listing order (deleted articles included)."""
    ids = [r["unit_id"] for r in cu.articles]
    pos = {u: i for i, u in enumerate(ids)}
    out: list[str] = []
    for part in spec.split(","):
        part = part.strip()
        m = re.match(r"^(\S+?)(?:\.\.|-)(\S+)$", part)
        if m:
            a, b = cu.full(m.group(1)), cu.full(m.group(2))
            if a not in pos or b not in pos or pos[a] > pos[b]:
                raise ValueError(f"bad article range {part}")
            out += ids[pos[a]:pos[b] + 1]
        else:
            a = cu.full(part)
            if a not in pos:
                raise ValueError(f"{part} is not an article of {cu.code}")
            out.append(a)
    return list(dict.fromkeys(out))


def render_units(cu: CodeUnits, articles: list[str]) -> str:
    """The units of the chunk as the model reads them: id, label, text, flags. Deleted units are marked, not hidden."""
    lines: list[str] = []
    for a in articles:
        for r in cu.subtree(a):
            sid = cu.short(r["unit_id"])
            depth = {"article": 0, "paragraph": 1, "item": 2, "subitem": 3}.get(r["kind"], 0)
            flags = []
            if r["deleted"]:
                flags.append("DELETED")
            if r.get("future_tag"):
                flags.append(r["future_tag"])
            if r["kind"] == "article":
                path = " / ".join(r.get("path") or [])
                lines.append(f"\n## {sid}  {r['label_ko']} {r.get('title') or ''}  [{path}]" + (f"  <{' '.join(flags)}>" if flags else ""))
                if r["text"].strip():
                    lines.append(f"{sid} | {r['text']}")
            else:
                lines.append("  " * depth + f"{sid} | {r['text'] or '(no text of its own)'}" + (f"  <{' '.join(flags)}>" if flags else ""))
    return "\n".join(lines).lstrip("\n")


def render(template: str, values: dict[str, str]) -> str:
    out = template
    for k, v in values.items():
        out = out.replace("{{" + k + "}}", v)
    left = re.findall(r"\{\{[A-Z_]+\}\}", out)
    if left:
        raise ValueError(f"unfilled placeholders: {sorted(set(left))}")
    return out


def compose(prompts_dir: Path, cu: CodeUnits, code: str, chunk_id: str, articles: list[str], ir_path: str, codes_root: Path,
            classes: list[str], forms: list[str], existing: dict, check_cmd: str) -> dict:
    sysm = (prompts_dir / "system.md").read_text(encoding="utf-8")
    task = (prompts_dir / "task.md").read_text(encoding="utf-8")
    live = [a for a in articles if not cu.by_id[a]["deleted"]]
    dead = [cu.short(a) for a in articles if cu.by_id[a]["deleted"]]
    fut = [f"{cu.short(a)} {cu.by_id[a]['future_tag']}" for a in live if cu.by_id[a].get("future_tag")]
    ex = sorted(u for u in existing if any(u == a or u.startswith(a + ".") for a in articles))
    vals = {
        "CODE": code, "LAW_ID": cu.law, "CHUNK_ID": chunk_id,
        "ARTICLE_RANGE": f"{cu.short(articles[0])}..{cu.short(articles[-1])} ({len(live)} live articles)",
        "IR_PATH": ir_path, "REGISTRY": vocab.render_for_brief(codes_root, code),
        "UNITS": render_units(cu, articles), "FORMS": ", ".join(forms), "CHECK_CMD": check_cmd, "HOLDERS": ", ".join(classes),
        "FUTURE_NOTE": ("Articles whose text starts later (interpret them, the tag is recorded by the build): " + "; ".join(fut)) if fut else "No article of this chunk starts later than the pin.",
        "DELETED_NOTE": ("Deleted articles (삭제), leave them out of the IR: " + ", ".join(dead)) if dead else "No article of this chunk is deleted.",
        "EXISTING_NOTE": (f"Hand-written Lean already holds the source text of {len(ex)} units of this chunk (the build reuses them; write your `unit:` lines as usual)."
                          if ex else "No hand-written Lean exists for this chunk."),
    }
    sys_r, task_r = render(sysm, vals), render(task, vals)
    h = hashlib.sha256((sys_r + "\n" + task_r).encode("utf-8")).hexdigest()
    return {"system": sys_r, "task": task_r, "prompt_hash": h, "values": vals,
            "prompt_files": [{"path": "prompts/f6/system.md", "sha256": hashlib.sha256(sysm.encode("utf-8")).hexdigest()},
                             {"path": "prompts/f6/task.md", "sha256": hashlib.sha256(task.encode("utf-8")).hexdigest()}]}
