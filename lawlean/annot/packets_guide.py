# SPDX-License-Identifier: Apache-2.0
"""The guide written beside each packet, so that a labeller with no other context can answer it.

The label definitions are the guide files of the first labelling (named and hashed in the records). Their parts about the
input lines, the answer format and the files of that study are cut and replaced by the text here.
"""
from __future__ import annotations

import hashlib
import json
import re
from pathlib import Path

from lawlean.annot import record

# sections of the first labelling's guides that describe its input, output and files (start of the lower-cased heading)
CUT_SECTIONS = ("output", "per group", "input", "1. the input line", "4. output", "5. what not to do", "changes",
                "fields for every line")

TASKS = {
    "hs2-cannot": "Each line is a sentence with a \"<verb> 수 없…\" form. Say what the marked phrase does in the rule.",
    "hs2c-other": "Each line is a sentence with a \"<verb> 수 없…\" form that was judged earlier not to state a prohibition, a "
                  "lack of power or a lack of right. Name the kind of the marked phrase. If it does state one of the three, "
                  "use the matching `not_other:` kind.",
}
DEFAULT_TASK = "Each line is a clause of the modality `{modality}`. Say which sense the marked words have."

INPUT = """## Input lines

One JSON object per line. `item` is the id you copy into your answer. `marked` is the sentence with the words to label
between ⟦ and ⟧: label those words. `law`, `kind` (법률, 시행령, 시행규칙, ...) and `article` say where it stands;
`sentence` is the whole sentence. The other fields (`clause`, `attached`, `object`, `subject`, `condition`, `proviso`,
`group`, `role`, `negated`, `joiner`, `modality`) were made by a script: they are hints, they can be wrong or empty, and
some packets leave some of them out.
"""


def read_sources(prompts: list[dict], roots: list[Path]) -> list[tuple[Path, str]]:
    """(path, text) of the guide files of a codebook, each checked against the hash the records name."""
    out = []
    for p in prompts:
        want = p.get("sha256") or p.get("sha256_prefix") or ""
        found = None
        for root in roots:
            path = Path(root) / p["file"]
            if path.is_file() and hashlib.sha256(path.read_bytes()).hexdigest().startswith(want):
                found = path
                break
        if found is None:
            raise SystemExit(f"labelling guide {p['file']} is missing or differs from the hash in the records")
        out.append((found.resolve(), found.read_text(encoding="utf-8")))
    return out


def clean(text: str) -> str:
    """The definitions of one guide file: title and input, output and file sections removed, `note`/`reason` turned into
    `cue`, headings one level down."""
    parts = re.split(r"(?m)^(?=## )", text.replace("\r\n", "\n"))
    keep = [p for p in re.split(r"\n{2,}", parts[0]) if p.strip() and not p.startswith(("# ", "You get ", "You label "))]
    for part in parts[1:]:
        head = part.split("\n", 1)[0][3:].strip().lower()
        if not head.startswith(CUT_SECTIONS):
            keep.append(re.sub(r"(?ms)^### `note`\n.*?(?=^### |\Z)", "", part))
    out = "\n\n".join(p.strip() for p in keep if p.strip())
    out = re.sub(r"\s*Read `common\.md` once before the first packet\.", "", out)
    out = re.sub(r",\s*h[0-9a-f]{10}\b|\bh[0-9a-f]{10}\b ?", "", out)             # line ids of the first study
    out = out.replace("; when unsure use `mixed` or `other`", "")                  # doubt goes into the probabilities
    out = out.replace("`note`", "`cue`").replace(" note \"", " cue \"").replace("in the reason", "in the `cue`")
    return re.sub(r"(?m)^(#+) ", r"#\1 ", out)


def _answer(book: str) -> str:
    cb = record.codebooks()[book]
    fields = cb.get("fields", {})
    example = {"item": "<item>", "candidates": "@@"}
    example.update({name: ["<value>"] if name == "script_error" else f"<{name}>" for name in fields})
    example["cue"] = "<what decides>"
    line = json.dumps(example, ensure_ascii=False).replace(
        '"@@"', '[{"label": "<first>", "p": <p1>}, {"label": "<second>", "p": <p2>}, {"label": "<third>", "p": <p3>}]')
    notes = [f"- `{n}`: " + ", ".join(f"`{v}`" if v else '""' for v in vals) for n, vals in fields.items()]
    if book == "hs2c-other":
        notes.append("Fill `actor` only when your first choice is `fallback_inability`, and `bound_on` only when it is "
                     "`numeric_ceiling`; otherwise give \"\".")
    if "script_error" in fields:
        notes.append("`script_error` is a list; `[\"none\"]` when nothing is wrong.")
    if fields:
        notes.insert(0, "The other fields belong to your first choice. Allowed values:")
    labels = ", ".join(f"`{v}`" for v in cb["values"])
    other = "".join(f"{n}\n" for n in notes) + ("\n" if notes else "")
    return f"""## Your answer

One JSON line per input line, in the same order, nothing else. Exactly these keys, no others:

```
{line}
```

- `candidates`: your first, second and third choice among the labels, best first. Each is a different label with a
  probability `p`.
- `p` is a number from 0 to 1. It answers: of 100 items like this one, in how many would this label be right?
- The figures must not rise from the first to the third, the first must be above 0, and their sum must be at most 1.
  What is left to 1 means "some other label".
- Leave out the third, or the second and third, when you give them no weight.
- A clear case should get a high figure; a real toss-up should get close figures. There is no target and no quota: do not
  spread weight to look careful and do not pile it up to look sure. A packet may be mostly clear or mostly close.
- `cue`: at most 25 words, not empty: the words or structure of the sentence that decide your first choice; when the
  choices are close, also what speaks for the second.

Labels (values of `label`): {labels}

{other}Names such as `other`, `mixed` or `unclear`, where this codebook has them, are labels like the rest, with the meaning the
definitions give them. Doubt between two labels is stated in the probabilities.

A line whose labels break these rules is rejected as a whole; figures that break them are discarded. Nothing is corrected
for you.
"""


def guide(name: str, book: str, sources: list[tuple[Path, str]]) -> str:
    """The guide of one labelling packet."""
    cb = record.codebooks()[book]
    body = "\n\n".join(clean(text) for _, text in sources)
    return f"""# Guide for packet `{name}` (codebook `{book}`)

This guide and the file `{name}.jsonl` are all you need. Open nothing else in the workspace and do not use the web.
Read every line and decide yourself: no script or keyword rule may choose a label (a script may show lines and write
your answers). Judge each line alone. Do not judge whether the rule is good or valid: a label is a reading for review.

## Task

{TASKS.get(book) or DEFAULT_TASK.format(modality=cb["modality"])}

{INPUT}
## Definitions

Where the definitions speak of the `{cb["label_field"]}` of a line, they mean the labels you rank in `candidates`. Where
they say which label wins when several fit, that rule decides your first choice.

{body}

{_answer(book)}
## Files

Write `{name}.labels.jsonl` and `{name}.meta.json` in the directory you are given. The meta file is one JSON object:
`{{"model": "<your exact model id>", "prompt_sha256": "<SHA-256 of this guide file>"}}`.
"""


def adjudication_guide(name: str, book: str, sources: list[tuple[Path, str]]) -> str:
    cb = record.codebooks()[book]
    body = "\n\n".join(clean(text) for _, text in sources)
    field = cb["label_field"]
    return f"""# Guide for adjudication packet `{name}` (codebook `{book}`)

This guide and the file `{name}.jsonl` are all you need. Judge each line alone; do not judge whether the rule is good.

## Task

{TASKS.get(book) or DEFAULT_TASK.format(modality=cb["modality"])}
Each line shows two differing readings with their reasons in `readings`. Name the label that holds, or "split" when both
readings stand, and the cue that decides.

{INPUT}
## Definitions

{body}

## Your answer

One JSON line per input line, in the same order, nothing else:
`{{"item": "<item>", "{field}": "<label or split>", "cue": "<what decides>"}}`

Labels: {", ".join(f"`{v}`" for v in cb["values"])}

## Files

Write `{name}.labels.jsonl` and `{name}.meta.json` (`{{"model": "...", "prompt_sha256": "<SHA-256 of this guide>"}}`) in
the directory you are given.
"""
