# Task: interpret {{CODE}} ({{LAW_ID}}), chunk {{CHUNK_ID}}, articles {{ARTICLE_RANGE}}

Write the interpretation IR to `{{IR_PATH}}` (create the file, UTF-8, LF line ends). It starts with
```
code {{CODE}}
chunk {{CHUNK_ID}}
```
{{DELETED_NOTE}}
{{FUTURE_NOTE}}
{{EXISTING_NOTE}}

## IR syntax
A statement starts at column 0. Its attributes follow on lines indented by exactly two spaces, as `  key: value`. A line indented
deeper continues the previous value. `#` at the start of a line (after indentation) is a comment. Fields of one attribute
are separated by ` | `.

```
word <Korean term> <EnglishName> "short gloss"            # a vocabulary entry the registry lacks
word <Korean term> reuse <Lean.Name> "short gloss"         # only for a word that already exists in hand-written Lean

article <id> <EnglishDeclarationName>                      # one per live 조; id as in the unit list (A12, A12_2)
  unit: <unit id> | <form> [| holder=<class> reservation=<kind>]
  reading: <P1 | P1.I2 | -> | the chosen reading in one or two plain English sentences
  assumption: <Name> | <the claim, one sentence> | <its basis, plain words> [| <the alternative reading>]
  question: <a point the text leaves open>
  xref: <준용|예외|특칙|위임|대항> | <target unit id> [| note]
  candidate: <tension|gap|drafting|other> | <what you see and why it merits a second look> [| related unit ids]
  precedent: <open-texture word> | <what a court decision would settle>
  formal: <optional Lean lines, see below>
```

Rules the build checks:
1. Every unit with text (article, 항, 호, 목) of an article needs one `unit:` line (ids without the `L...` prefix: `A3`, `A3.P1`, `A3.P1.I2`, `A3.P1.I2.S1`). A unit without text of its own (a 조 heading above its 항) may be left out.
2. `form` is one of: {{FORMS}}. It is the surface form read off the wording (a 의무 "하여야 한다" is obligation or stateDuty; "…할 수 있다" is permission or power; "…란 …를 말한다" is definition). `holder` (the subject the text itself names, for rights, protections and personal duties) is one of: {{HOLDERS}}. `reservation` is `asStatuteProvides` ("법률이 정하는 바에 의하여"), `byStatute` ("법률로 정한다") or `none`.
3. Every article needs at least one `reading:`. The part is the 항/호/목 the reading is about (`P2`, `P1.I3`), or `-` for the whole 조. Write one reading per statement that carries meaning; do not summarise a 조 in one line when its 항 say different things.
4. `assumption:` names (UpperCamelCase English, one per contested point) become Lean names, so they must be unique inside the article.
5. `xref:` targets must exist. Use a full id (`L001706.A750`) for another code, a short id for this code. Targets in a later part of this code are allowed; the build marks them pending.
6. Article names after `article <id>` are UpperCamelCase English (for example `Sovereignty`, `PrivateAutonomy`), unique in the code, and are not romanisations.
7. `formal:` is optional. Use it only where the text supports a precise structure and where `Lawlean.Foundation` has the building block (`Period`, `Quorum`, `Effect`, `Scope`, `Anchor`, `Subject`; read `lean/Lawlean/Foundation/*.lean` first if you use it). It is plain Lean 4 inside `namespace Lawlean.Codes.<Code>`, opened with `Lawlean Lawlean.Foundation Lawlean.Codes`; it must not contain `sorry`, `axiom`, `import`, `namespace`, `end`, `set_option`, or Korean identifiers. Vocabulary words are opaque predicates `Pred`. If unsure, leave `formal:` out: the record and the readings are the result.

## Vocabulary registry (one meaning per word; use these identifiers, add only what is missing)
```
{{REGISTRY}}
```

## Check your file
After writing, run once (it reads only, writes nothing) and fix what it reports:
```
{{CHECK_CMD}}
```
Reported items are build rules, not legal findings. When the check is clean, stop.

## The units of this chunk
Format: `<unit id> | <text>`. Indentation shows 항, 호, 목. `<DELETED>` marks a deleted unit, `<future:...>` one whose text starts later.

```
{{UNITS}}
```
