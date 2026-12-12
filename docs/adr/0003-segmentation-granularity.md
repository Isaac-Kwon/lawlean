# 0003. Segmentation granularity: particles only, or down to stems

Status: proposed (2026-12-12)

## Question
Should candidate phrases be cut only at particles, or further into Kiwi stems (content morphemes)?

## Measurement
Run `20261212-144502-q3_adr_measure-b31b`: 4,000 statute units drawn with seed 20261212, clause analysis of
`lawlean/nlp/clauses.py`, 11,183 role candidates.

| unit of vocabulary | tokens | types | seen once |
|---|---|---|---|
| phrase (particle removed) | 11,183 | 6,741 | 5,764 (86% of types) |
| head of the phrase | 11,183 | 5,199 | 4,056 (78%) |
| stems of the head | 22,901 | 3,001 | 1,219 (41%) |

Stemming splits 3,890 of the 5,199 head types (75%), among them single legal names such as 지방자치단체 and
the titles of ministers.

## Decision
- Cut role candidates at particles only. The phrase, with its source offsets, is what a later step chooses.
- Use stems only as a search and grouping index (word flow, near-duplicates, glossary candidates), never to
  name a symbol or to decide that two phrases mean the same.

## Consequences
- The symbol vocabulary stays large and sparse; reduction has to come from definitions and reviewed synonym
  groups, not from splitting words.
- A compound-noun list (defined terms, institution names) could be given to Kiwi as user words to reduce
  over-splitting in the index. Not measured here.
