# Ranked choices

Where a language model picks from a fixed list of options, it gives its first, second and third choice with
probabilities instead of one label. Code: `lawlean/llm/ranked.py` (form, validator, reading),
`lawlean/llm/choices.py` (the fields of the per-article tasks). The annotation labellers use the same form
([annot.md](annot.md)).

**A stated probability of a model is an ordering, not a calibrated figure, until it is measured against labels.**

## Form

A list of 1 to 3 `{"label": option, "p": number}`:

- `label` is an option of the fixed list; none appears twice;
- `p` is in [0, 1], never rising down the list, the first above 0, and the sum is at most 1 (the rest stands for the other
  options);
- a second or third choice is given only when the text allows that reading. The prompts say so; a single entry is normal.

Nothing is repaired. An answer whose list breaks the form counts as failed (`ok: false`, `error: "ranked: ..."`, the
answer itself in `raw`), so a rerun asks again.

## Stored form

The field keeps the first choice, so everything downstream reads it as before; the list is stored beside it as
`<field>_ranked`. An older answer with a single label has no list and is read as one choice without p.

| Task | Fields |
|---|---|
| classify | `category`, `lean_readiness`, `unit_kinds[].kind` |
| refcheck | `decisions[].target` (a unit id of the input or of the same law, or null); `decisions[].broken_p`: the probability that the stated `broken` is right |
| conflict | `verdict`, `resolution`, `winner` (a unit id of the input, or null) |
| holding | `holdings[].rule_type`, `holdings[].threshold.bound` |
| sym axes (`14_sym_axes`) | `tgt_class`, `obj_class` (in `answers_axes.jsonl`) |
| basic-code judge | every score 0/1/2 (`lawlean.judge-verdict/v3`, lists in `scores_ranked`); `errors[].type` (`type_ranked`). v2 and v1 rows are still read |

## Review lists

The margin of an answer is p1 - p2 (p1 when there is no second choice). `--sort p` puts the highest p1 first, `--sort
margin` the smallest margin (the closest calls) first; answers without probabilities come last.

- Conflicts: `scripts/06_conflicts.py report --sort p|margin` sorts by the verdict. `report.csv` and `conflicts.json` get
  `verdict_p`, `verdict_margin`, `verdict_others` and the same for `resolution` when some answer has probabilities.
- References: `scripts/04_llm_batch.py --task refcheck --review-list [--sort p|margin]` writes
  `llm/refcheck/review_list.csv` from the stored answers, without calling a model.

The rows are review candidates, not errors.

## Not ranked yet

- the symbolic IR extraction (`prompts/task_sym*`) and the legacy `ir` task (`prompts/schemas/ir.json`);
- the record format of the basic-code interpreter (`prompts/f6/task.md`: `form`, `holder`, `reservation`);
- the finished one-off labelling prompt `prompts/cannot/label.md` (labelling now goes through `annot`);
- the decision model (`lawlean/llmops/decider.py`) already stores the service's probabilities of every option.
