# SPDX-License-Identifier: Apache-2.0
"""A row moved one grade by a sentence of the annex ("개방성 골절은 해당 등급보다 한 등급 높은 금액으로 배상한다").

The query names the grade the case falls under and quotes the sentence that moves it, `facts.grade_shift`:
{"sentence": the whole sentence, "other": "8급"}. That the sentence's case holds is the query's statement, as a
quoted condition of `compute` is. What is checked here: the sentence is one of the annex, it orders a move of one
grade and leaves nothing to discretion, the named grade is one it covers, and where it limits how far below a second
injury may stand, `other` is within that limit."""
from __future__ import annotations

import re

from .calc import Refuse, resolve, sq

RE_MOVE = re.compile(r"(?:한|1) ?(?:개 )?(?:등급|급) ?(?P<way>높은|낮은|위의?|아래)")
RE_COVERS = re.compile(r"(\d{1,2}) ?급부터 (\d{1,2}) ?급까지의")
RE_WITHIN = re.compile(r"하위 (\d) ?등급")
RE_GRADE = re.compile(r"^제? ?(\d{1,2}) ?(?:급|등급)(?![가-힣\d])")
RE_HEAD = re.compile(r"^\s*(?:비 ?고 ?:? ?)?(?:\d{1,2}\. |[가-하]\. )?")


def sentences(record: dict, rule_record: dict | None) -> set:
    """The whole sentences of the annex outside its tables, without spaces, their item numbers and last stop."""
    texts = [s.get("text", "") for s in (rule_record or {}).get("segments", [])]
    texts += [str(e.get("text", "") if isinstance(e, dict) else e)
              for key in ("general_rules", "notes", "other_text") for e in record.get(key) or []]
    return {sq(RE_HEAD.sub("", s)).rstrip(".") for t in texts for s in re.split(r"(?<=다\.)\s+|\n", t)} - {""}


def shift(record: dict, rule_record: dict | None, query: dict, said) -> tuple[dict, str]:
    """(the lookup of the grade the case is moved to, the sentence that moves it); raises Refuse."""
    if not isinstance(said, dict) or not isinstance(said.get("sentence"), str):
        raise Refuse('facts.grade_shift is {"sentence": the sentence of the annex that moves the grade, "other": the '
                     "grade of the second injury where the sentence limits it}")
    text = " ".join(said["sentence"].split())
    if sq(RE_HEAD.sub("", text)).rstrip(".") not in sentences(record, rule_record):
        raise Refuse(f"facts.grade_shift: \"{text[:120]}\" is not a whole sentence of the annex")
    moves = list(RE_MOVE.finditer(text))
    if len(moves) != 1 or re.search(r"수 ?있|제외|다만|아니한다|않는다", text):
        raise Refuse("facts.grade_shift: the sentence does not simply order a move of one grade (a discretion, an "
                     f"exception or more than one move is not applied): \"{text[:160]}\"")
    if query.get("unit") == "action":
        raise Refuse("facts.grade_shift moves an amount of a grade: ask for the amount")
    got = resolve(record, query)
    found = {(i, int(m[1])) for labels in got["labels"] for i, x in enumerate(labels)
             if (m := RE_GRADE.match(str(x).strip()))}
    if len(found) != 1 or len(got["labels"]) != 1:
        raise Refuse("facts.grade_shift: the query does not fix one grade row")
    at, grade = found.pop()
    if (covers := RE_COVERS.search(text)) and not int(covers[1]) <= grade <= int(covers[2]):
        raise Refuse(f"facts.grade_shift: the sentence covers grades {covers[1]} to {covers[2]}, not {grade}")
    if within := RE_WITHIN.search(text):
        other = RE_GRADE.match(str(said.get("other", "")).strip())
        if not other:
            raise Refuse("facts.grade_shift: the sentence holds only for a second injury near enough in grade: give "
                         "its grade in \"other\", the row named being the higher one")
        if not grade <= int(other[1]) <= grade + int(within[1]):
            raise Refuse(f"facts.grade_shift: grade {other[1]} is not within {within[1]} grades below grade {grade}")
    up = moves[0]["way"] in ("높은", "위", "위의")
    to = grade - 1 if up else grade + 1
    if to < 1:
        raise Refuse("facts.grade_shift: there is no grade above the first")
    labels = [str(x) for x in got["labels"][0]]
    labels[at] = re.sub(r"\d{1,2}", str(to), labels[at], count=1)
    moved = {**query, "row": labels}
    new = resolve(record, moved)
    if [list(map(str, x)) for x in new["labels"]] != [labels] or isinstance(new["value"], str) \
            or isinstance(got["value"], str) or (new["value"][0] < got["value"][0]) is up \
            and new["value"] != got["value"]:
        raise Refuse(f"facts.grade_shift: grade {to} is not a row of the table with an amount on the side the sentence "
                     "says")
    return moved, text
