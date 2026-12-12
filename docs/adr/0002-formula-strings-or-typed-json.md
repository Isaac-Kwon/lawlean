# 0002. Formulas in JSONL: `∧` strings or typed JSON

Status: proposed (2026-12-12)

## Question
Should the sym IR keep formulas as strings (`"A(x) ∧ B(x)"`) or as typed JSON trees?

## Measurement
Run `20261212-144502-q3_adr_measure-b31b`: every formula of `sym/examples/L011357.sym.json`, parsed with
`lawlean/lean/symir.py` and written back as a JSON tree. This is one hand-written file; no model answers were
available, so error rates of the two forms were not measured.

| 29 formulas, 109 atoms | string | typed JSON |
|---|---|---|
| characters (compact, JSON-encoded) | 1,432 | 5,219 (3.6x) |
| lines when pretty-printed | 29 | 1,079 |

19 of the 29 formulas contain `∧`.

## Decision
- Keep strings as the stored and model-facing form. The parser already rejects undeclared symbols, wrong
  arity, free variables and shadowing, and it is the only validator needed.
- Do not store a second tree copy in JSONL. Tools that need the structure (queries, viewer, statistics) parse
  on load; a derived table may be built in the catalog, where it can always be rebuilt.

## Consequences
- A one-atom change shows as a changed formula line, not a changed node; a viewer diff has to parse both sides.
- Revisit if model answers show many syntax errors that a schema-constrained tree would prevent. That needs a
  comparison on the same articles (validation rate and output tokens).
