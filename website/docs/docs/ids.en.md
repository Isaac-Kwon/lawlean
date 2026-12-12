# ID scheme

Every statutory unit has a stable ASCII ID. The same ID serves as the Lean name, file name and DB key; the Korean label is kept separately in `label_ko`.

## Rules

```
L{law ID}                    law            L001706 = Civil Act
  .A{article}[_{branch}]     article (조)   L001706.A14_2 = Civil Act Art. 14-2
  .P{paragraph}              paragraph (항)
  .I{subpara}[_{branch}]     subparagraph (호)  L011357.A2.I1_2 = PIPA Art. 2 subpara. 1-2
  .S{item}[_{branch}]        item (목, 가=1)    L011357.A2.I1.S3 = Art. 2 subpara. 1 item (c)
```

| Part | Unit | Korean form | Example |
|---|---|---|---|
| `L` | law | title | `L011357` Personal Information Protection Act (PIPA) |
| `A` | article (조) | 제N조, 제N조의M | `A15`, `A14_2` |
| `P` | paragraph (항) | ①, ② … | `P1` |
| `I` | subparagraph (호) | 1., 1의2. | `I2`, `I1_2` |
| `S` | item (목) | 가., 나., 다. → 1, 2, 3 | `S3` |

E.g. `L011357.A15.P1.I2` = PIPA Article 15(1) subparagraph 2 (개인정보 보호법 제15조제1항제2호).

## Why the law ID

legalize-kr frontmatter carries both `법령ID` (law ID) and `법령MST` (master serial).

- The **law ID** survives amendments → used as the key.
- The **MST** changes with every amendment → used only to mark the edition (version).

!!! warning "Full revisions"
    A full revision (전부개정) that renumbers articles can make the same ID point at different content. Every formalization therefore records the `법령MST` too.

## Prefixes for other corpora

Administrative rules, local ordinances and case law keep `L…` as is and add prefixes. → [Other corpora](https://lawlean.isaack.dev/docs/pipeline/corpora/)

| Prefix | Corpus | Example |
|---|---|---|
| `L{law ID}` | statutes (current) | `L011357.A15.P1` |
| `R{admin rule ID}` | administrative rules (행정규칙) | `R2040328.A2.I2.S1` |
| `O{ordinance ID}` | local ordinances and rules (자치법규) | `O2172307.A4.P1` |
| `J{precedent serial}` | court decisions (판례) | `J219891.H1` (holding issue 1), `J219891.Y1` (summary of judgment 1) |
| `L{law ID}@{MST}` | a specific edition of a law | `L001706@284415.A5` |

Article-structured documents (R, O) use the same `.A/.P/.I/.S` rules. Administrative notices without articles put their whole body in `A0`.

## Names in Lean

The law part of the ID becomes the namespace; the rest becomes the declaration name.

```lean
namespace Lawlean.L011357
def A15.P1 : Norm := { src := "L011357.A15.P1", ... }
```

Defined terms and primitives keep their Korean wording, wrapped in `«»` (`«개인정보처리자»`, "personal information controller"), because Lean 4 does not accept Hangul as identifier characters.

## Order

Unit ids sort by document id, then segment by segment (`A P I S H Y`), number, branch number: `A2 < A2_1 < A3 < A10`. A unit comes before its descendants ([export format](protocols/export.md)).
