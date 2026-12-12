# Precedents (J4.1 pilot)

* `cases/<id>.txt` — the decision as published on law.go.kr (anonymisation as published), from the case header to
  the signature line. `cases/<id>.json` — metadata, verbatim quotes taken from that text, and this project's
  reading (labelled as such; not the court's words).
* Lean: `lean/Lawlean/Precedent/`. `python -m lawlean.precedent.export OUT.json` writes the viewer data.
* Only text actually fetched from an official public source is added. No reconstruction from memory.

## Draft data model for authoritative interpretation (유권해석)

`model.py`: `Reading` (question, answer, authority, date, source, law version, superseded_by) and `prevailing`.

Order: 헌법재판소 > 대법원 전원합의체 > 대법원 > 하급심 > 법제처 > 소관기관. So any court reading outranks any
유권해석. Equal rank with different answers is left to a person.

Open questions (not decided by this draft):
* 법원조직법 제8조 binds lower courts only in the same case, and 제7조제1항제3호 requires the full bench to change a
  Supreme Court view. The ranking is a working order for showing candidates, not a statement of binding force.
* Whether a lower-court reading should outrank a later, unchallenged 법제처 reading.
* The effect of each kind of Constitutional Court decision.
* Matching readings across amendments of the provision (`law_version_before`).
* No 유권해석 has been collected yet; the two agency ranks have no data.
