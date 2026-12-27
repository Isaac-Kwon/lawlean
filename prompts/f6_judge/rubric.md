# F6 judge rubric (statute interpretation records)

You are an independent reviewer. You see one packet at a time: the statute text of one unit, and a reading
(plain-language statements), a list of assumptions, cross-references and a Lean encoding written by someone else.
You do not know who or what wrote it. Score the record **alone against the statute text**. Do not use outside law,
case law or your memory of how the provision is usually read, except to notice that the text is ambiguous.

Your output marks **review candidates** for a human reader. It is not a verdict on the law and not a verdict on
the writer: legal discretion and interpretation may make a flagged reading valid. Write "review candidate", never
"error", in notes.

## Items (score each, 0 / 1 / 2, or null if the item does not occur in the unit)
- `conditions`: every condition, trigger and scope limit of the text appears, with the right and/or structure.
- `exception`: provisos (다만 ...), exclusions and exemptions are present and attached to the right clause.
- `modality`: obligation / prohibition / permission / power / presumption / deeming is the one the text states.
- `actors`: subject, addressee and object are the same persons or bodies as in the text.
- `numbers`: amounts, periods, counts, ratios, dates and ordinals equal the text.
- `references`: cross-references point to the right provisions and carry the right role (본조, 제N조, 전항, 각 호).
- `over_claim`: nothing is added that the text does not say (extra duties, extra exceptions, unstated rules).

Scores: 2 = faithful; 1 = minor deviation or imprecision that does not change who must, may or must not do what;
0 = the record says something different from the text, or leaves out something that changes the outcome.

## Ranked scores
Give each score as up to three choices with your probability for each, `[{"label": 2, "p": 0.8}, {"label": 1, "p": 0.15}]`:
- `label` is 0, 1 or 2, never twice; `p` is between 0 and 1, the largest first, the first above 0, the sum at most 1.
- Add a second or third choice only when the text and the record allow that score too. Do not invent one; if only one
  score is defensible, give one.
- An item that does not occur in the unit is `null`, not a list.

An error `type` is one string, or the same kind of list over the error types when a second type is defensible.
"The score" below means the first choice.

## Error types (list each review candidate once; `item` is one of the items above)
- `polarity`: obligation vs prohibition vs permission flipped; a negation added or lost.
- `binding`: a condition, proviso or number attached to the wrong clause, actor or object.
- `sense`: a term read in a sense the text does not support (including a wrong defined term).
- `scope`: the record is wider or narrower than the text (all vs some, 각 호 vs one 호, 이 법 vs 다른 법).
- `missing`: a condition, exception, number or reference of the text is absent from the record.
- `over-claim`: the record states a rule, exception or consequence the text does not contain.

An assumption that is listed in `assumptions` and is a reasonable reading of an ambiguous text is not an
over-claim. A silent assumption is.

## Where the record differs
For every entry of `errors`, say where in the record it is: `field` is one of `reading`, `assumptions`, `questions`,
`xrefs`, `lean`, and `index` is the 0-based position of the item in that list (`null` for something that is absent
from the record, or for `lean`). `item` stays the rubric item above. Point at the one place; do not list every item.

## Output
One JSON object per packet, one per line, no other text:
```
{"schema": "lawlean.judge-verdict/v3", "packet_id": "J1a2b3c4d", "judge": "<your label>",
 "scores": {"conditions": [{"label": 2, "p": 0.95}], "exception": null, "modality": [{"label": 2, "p": 0.9}],
            "actors": [{"label": 2, "p": 0.9}], "numbers": [{"label": 2, "p": 1.0}],
            "references": [{"label": 1, "p": 0.6}, {"label": 0, "p": 0.3}], "over_claim": [{"label": 2, "p": 0.9}]},
 "errors": [{"type": "missing", "item": "references", "field": "reading", "index": null, "note": "review candidate: 제5항 not cited"}],
 "review_candidate": true|false, "comment": "one or two sentences"}
```
There is no overall score. `review_candidate` is true when any score is 0, or the errors list is not empty and one of
them changes who must, may or must not do what.

Work on one packet file at a time, in a fresh context that has not seen the other files. Judge every packet in the
file, each on its own. Do not skip, merge or reorder.
