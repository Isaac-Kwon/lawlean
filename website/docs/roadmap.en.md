# Roadmap

## Goal: Lean analysis of every law

v0.1 completed enumeration, the reference graph and rule-based analyses for all 5,786 laws; the LLM and Lean stages have their tools ready. The scope widens in this order:

1. Confirm `Core.lean` compiles
2. Run stages 4a–5 end to end on 3–5 pilot laws → freeze IR schema v1
3. `classify` every article → narrow the formalization targets
4. IR → Lean, starting with the vocabulary layer of the most-cited laws (Civil Act, Criminal Act, Capital Markets Act, …)
5. Norm layer → analysis layer (`Conflict` etc.)

## Known limitations

- **Addenda** (effective dates, transitional provisions) are not handled. Effective-date branching will be designed together with time in `World`.
- **Annexes** (tables, forms) are only links in legalize-kr; their content has to be fetched separately from law.go.kr.
- **`term_uses` false matches**: longest string match also hits compounds (the defined term "처리" (processing) also matches inside "처리자" (controller) and "처리방침" (processing policy)). A morphological analyzer (kiwi etc.) is under consideration.
- **Preceding article (前條)** resolution approximates branch articles (the article before Art. 5-2, etc.) and marks the result `ambiguous`.
- Automatic validation of LLM output (IDs exist, formula atoms defined, references agree) is planned.

## Extension: administrative rules, local ordinances, case law (draft)

A plan to add three sibling repositories from the same maintainer. Nothing is implemented yet; *[assumption]* marks guesses based on a few samples.

| Repository | Files | Key | Body format |
|---|---:|---|---|
| admrule-kr (administrative rules) | 22,744 | `행정규칙ID` | same article/paragraph/subparagraph/item Markdown as legalize-kr |
| ordinance-kr (local ordinances & rules) | 165,722 (297 bodies) | `자치법규ID` | same articles, but paragraphs are not bold; has an `원문오류` (source error) warning field |
| precedent-kr (court decisions) | 125,420 (Supreme Court ~68k, lower courts ~57k) | `판례일련번호` | sections: 판시사항 (issues) / 판결요지 (summary) / 참조조문 (cited provisions) / 참조판례 (cited cases) / 판례내용 (full text) |

### New edges

| Edge | Method |
|---|---|
| admin rules & ordinances → statutes | existing 「」 extractor + scoped name index |
| statute → ordinance delegation (`조례로 정한다`, "as prescribed by ordinance") | **1:N**: every local ordinance citing that statute is a candidate |
| statute → admin rule delegation (`고시로 정한다`, "by public notice") | delegation wording + competent ministry = issuing body + back-references |
| decision → statute (with edition) | parser for `## 참조조문`. `구 X법(… 개정되기 전의 것)` ("former X Act, before amendment by …") → law + point in time |
| decision → decision | `## 참조판례` → keyed by (court, date, case number) |

Local ordinances repeat the same titles across local governments, so the name index is split by **(local government, title)**, and a 「」 title is looked up in the same local government → its province → national statutes.

Many citations in decisions are to former versions of laws *[assumption]*. Article numbers do not match the current text, so editions are generated lazily from legalize-kr's git history, **only for the (law, date) pairs decisions actually cite**, as `L{id}@{MST}` units.

### New analyses

- Completeness of delegation chains: Act → Decree → Rule → notice/ordinance
- Map of ordinance delegation gaps: for each `조례로 정한다`, how many of the 297 bodies actually enacted an ordinance
- Unreflected amendments: ordinances or admin rules citing statute articles that were deleted or renumbered
- Case-law citation map: decisions per article (articles with many disputes = risky to formalize)

### Lean layer

- Add `Tier`: Constitution > Acts > Presidential Decrees > Prime Minister's / Ministerial Ordinances > administrative rules / ordinances > local rules. Add `issuer`, `tier`, `jurisdiction` fields to `Norm`.
- **Hierarchy conflict check**: a lower norm in `Conflict` with a higher one is a candidate for illegality → `Checks/Hierarchy.lean`.
- **Decisions are interpretation, not norms.** Two uses:
    1. *Interpretive axioms*: when a holding gives sufficient or necessary conditions for an open-textured concept, record it as an axiom with its source (human approval required).
       `axiom J219891.H1 : ∀ w x, factCondition w x → «정당한사유» w x`
    2. *Regression tests*: write the facts and outcome as an `example`, and Lean checks whether the formalized law reaches the court's conclusion. This is the most direct measure of formalization quality.

### Open decisions

- Include lower-court decisions, or the Supreme Court only
- Local ordinance scope: all 297 bodies, or pilot local governments first
- Whether to cover former editions (needs a full-history clone of legalize-kr)
