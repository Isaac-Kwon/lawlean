## NOTES format (include this block in a no-harness prompt)

Write the review record of your formalisation to `NOTES.md` (a Lake project: one `NOTES_<Module>.md` per module)
in exactly this layout, so that readers who do not read Lean can see how each provision was read and what is
uncertain. Write in English; quote Korean wording exactly as in the statute.

One section per article of your range, in statute order: `## 제12조`, `## 제12조의2`; for supplementary
provisions `## 부칙 제4조`. Every section has these six subsections, with these names, in this order:

```
## 제12조

### Reading
- ①: <the reading you chose, in plain words>. Lean: `Polity.art12_1`, `Art12Strict`
- <note on the article as a whole>. Lean: `Polity.art12_2`

### Assumptions
- <what you took for granted that the text does not say>

### Alternatives
- <a reading you did not choose, in plain words>. Lean: `Reading.Art12_3Strict`. Theorem: `Reading.art12_3_strict_implies_chosen`.
- <another one with no Lean definition>. Theorem: none.

### Open questions
- <what the text leaves open and a reader or court would have to decide>

### Precedent hooks
- <case number or decision you recall that bears on the article> - unverified
- <case you actually read> - source: <where you read it>

### Review candidates
- <a tension with another provision, a gap, a redundancy, a point a reviewer should look at again>
```

Rules.
- Each subsection has at least one line. If there is nothing to say, write `- none`. Never omit a subsection or
  change its name or order.
- A note about one paragraph (항) starts with its circled number: `- ②: ...`, `- ②③: ...`.
- `Lean:` lists the Lean names that carry the reading: structure fields, definitions, `Reading.*` definitions.
  Write names as they are in the Lean files, in backticks, qualified enough to be unique (`Polity.holds`, not `P.holds`).
- Every entry of Alternatives that has a Lean definition gives the theorem relating it to the chosen reading after
  `Theorem:` (for example "implies the chosen reading", "follows from the chosen reading", "equivalent"); if there is
  none, write `Theorem: none`. Names after `Lean:` and `Theorem:` must exist in your Lean files; a checker looks them up.
- Mark every case number `unverified` unless you read it in a source available to you this session, then give
  `source:`. Do not invent case numbers.
- Report findings as review candidates, not as errors in the statute: interpretation may make them valid.
- General remarks about the whole file (status, modelling choices, counts) go before the first article section.
