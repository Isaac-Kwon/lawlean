# 0004. Using the hand-written foundation in the conversion pipeline

Status: proposed (2026-12-12)

## Question
The hand-written layers `lean/Lawlean/Base` (679 terms of the six basic codes), `Foundation` (subject classes,
effect kinds, period modes, scope filters), `Constitution` and `CivilAct` are not used by the sym → Lean
pipeline. How should the pipeline use them, what does each way cost, and what can go wrong?

## What the pipeline does today (checked in code, `lane/A` at `b28a36e`)
- **Prompt.** `scripts/13_sym_run.py` (`lexicon_for`) shows the model the law's own symbols plus up to 60 base
  terms whose surface string occurs in the article text. Matching is by substring, so one-character surfaces
  match inside other words (`소` "lawsuit" inside `소속`). Foundation, Constitution and CivilAct names are never
  shown.
- **Validation.** `scripts/sym_trial.py` `check()` calls `to_lean(..., autofix=True)`. An undeclared symbol is
  declared on the fly and a wrong arity becomes a separate opaque `name/k`, so neither is rejected, although
  `prompts/task_sym.md` says both are. The batch run's recheck repaired 64,592 undeclared symbols and 117,875
  arity variants this way. The lawlean-ml `bridge.validate` goes through the same function.
- **Lean.** `lawlean/lean/symir.py` writes every symbol as a local `opaque` in `Lawlean.SymRun.L<law>`, with only
  `Lawlean.Sym` imported. A base word such as `국가` therefore becomes a new constant in every law. None of the
  1,741 generated Lean files of the batch run, and none in the newest compile run, imports `Lawlean.Base` or
  `Lawlean.Foundation`. The newest compile run
  (`20261212-192957-sym_lean_compile-e03c`) passes 1,741 of 1,741 law groups.
- **Checks and closure.** `lawlean/graph/closure.py` links `sym:` to `base:` by identical name only
  (`same_as`). Defects N4/N5 match subject and act heads by name inside one law group, then test a
  propositional skeleton (at most 16 atoms, wider = undecided). They never cross law groups.
- **Existing bridge pattern.** `scripts/12_base_vocab.py link` already proposes overrides, genus links and suffix
  subconcepts, and `Base/Refine.lean` plus `Examples/BaseLinks_L001872.lean` show the Lean form: a law-scoped
  `Refinement` (narrows / widens / deems / same / replaces) or an `isa` proposition. Both are hypotheses, never
  axioms. ADR 0001 already decided that a definition from outside a statute is never attached by name, only
  through an explicit bridge statement that can be reviewed.

Claims in the scratchpad notes, checked against the code: name-only `same_as`, head-only N4/N5 matching and the
16-atom limit are correct. These claims are out of date: `Period` now has six modes, `EffectKind` exists (L3.1)
but is not wired into N1, and the latest compile has no law/decree ID collisions. One claim does not fit:
signatures cannot be enforced through `prompts/schemas/ir.json`. That file is the v3 IR schema; sym answers are
checked by the parser.

## Measurement
`scripts/foundation_measure.py`, run `20261212-205602-foundation_measure-9e11`. The input is the 155,669
answers that carry content among the 155,828 mapped answers of `20261212-172223-batch-recover-45d7`
(1,743 laws). It makes no LLM calls. Atoms come from every formula (norms, sanctions, deemings, `def` bodies).
The 130,442 formulas the strict parser rejects are read with a regex instead. Retried articles appear once per
attempt. The hand sample is scored with `scripts/foundation_measure.py score --sample docs/adr/0004-hand-sample.tsv`.

### How predicates are named
| Count | Value |
|---|---:|
| predicate occurrences (core roles 행위자/상대방/대상/내용 excluded: 761,280) | 2,679,976 |
| distinct names | 352,874 |
| distinct (law, name) = Lean constants today | 780,462 |
| distinct (law, name, arity) | 863,328 |
| names used once | 150,830 (43%) |
| names used in one law only | 289,855 (82%) |
| names used in 2+ laws (same word, one constant per law) | 63,019; 73.7% of occurrences |
| names used with 2+ arities | 49,563; 57% of occurrences |
| base words re-declared in `vocab` although the lexicon had them | 25,266 entries (top: 신청, 대통령령, 법인, 지방자치단체, 검사) |

### Same meaning under different names
Two signals for candidates: names equal after folding middle dots, spaces and light suffixes (등, 함, 됨,
행위, 여부, 하는것), and declarations whose glosses are identical with the variables removed.

| Signal | Clusters | Names | Hand sample (n=20): same / related / different |
|---|---:|---:|---|
| name variants | 4,680 | 10,065 | 11 / 6 / 3 |
| identical gloss | 30,411 | 41,540 | 13 / 4 / 3 |

The largest gloss cluster is one open-texture phrase ("필요하다고 인정하는 경우") invented under 67 names. "Related"
is mostly `X` against `X등`: a wider class, not a synonym.

### Binding to the foundation
The inventory is 704 names: 679 base terms plus 25 opaque words of Foundation, CivilAct and Constitution.
20 of them are `SubjectClass` meanings. Tiers are candidates. The seeded hand sample (seed 20261212) is in
`docs/adr/0004-hand-sample.tsv`; judgments are y = same concept, i = related (isa, wider, other arity),
n = wrong.

| Tier | Rule | Occurrences | Share | Names | Hand sample y / i / n (n=40) |
|---|---|---:|---:|---:|---|
| exact | name = foundation name | 181,156 | 6.8% | 607 | 33 / 1 / 6 (82% / 3% / 15%) |
| norm | equal after folding (names and search surfaces) | 8,429 | 0.3% | 366 | 6 / 21 / 13 |
| def_isa | `def` body starts with a foundation predicate on its first parameter | 11,927 | 0.4% | 1,812 | 29 / 3 / 8 |
| head | name ends with a foundation name (isa candidate) | 236,166 | 8.8% | 38,889 | 24 / 5 / 11 |
| none | — | 2,242,298 | 83.7% | 312,614 | — |

With n=40 a share is known to about ±12 points (95%). Further facts:
- **Arity.** 31,464 exact occurrences (17%) use another arity than the foundation symbol (`감사(x)` against
  `감사 x y`). Identity binding would not type-check there.
- **The law defines the word itself.** 12,106 exact occurrences (6.7%) name a word the same law defines
  (stage-02 `terms.jsonl`). Their meaning is the law's own definition, not the foundation word. The words most
  often redefined are 토지 (87 laws), 조합 (35), 피해자 (33), 소유자 (26), 국가 and 외국인 (23 each).
- **Where the wrong exact bindings come from.** Every wrong exact binding in the sample is an
  administrative-law use of a word whose base sense comes from a civil or criminal code. Examples: 취소
  (revocation, not rescission), 관할 (administrative competence, not court jurisdiction), 이송 (transfer of a
  complaint), 결정 (a committee decision), 재정신청 (a dispute-committee ruling) and 위임 (entrusting, not the
  mandate contract). The six homonym-prone words among the top exact names (신청, 검사, 결정, 명령, 취소, 감사)
  account for at least 14,460 exact occurrences (8%).
- **Weak rules.** In the `norm` tier the search surfaces of base terms cause most errors (재산 → 재산범죄,
  인지 → 친생자인지). `12_base_vocab.py` already notes that surfaces are search strings, not names. In `def_isa`,
  half of the errors (4 of 8) come from taking the first disjunct of an `∨` definition. The `head` tier lacks the
  `NO_SUFFIX` homonym list of `12_base_vocab.py` (시설검사 → 검사, the prosecutor).
- **Subject classes** (`SubjectClass` words, exact or norm tier): 63,700 occurrences, led by 국가 16,120,
  사람 15,278, 지방자치단체 13,577, 공무원 5,073, 기관 5,072, 법인 3,044, 근로자 1,143, 국민 1,087.
- **Effect words** inside predicate names (not structured today): 취소 17,138, 과징금/영업정지 9,722,
  형벌 words 7,395, 과태료 7,201, 손해배상 1,843, 무효 1,255, 각하 842. 취소 is ambiguous between civil
  rescission and administrative revocation. Period words (기간, 기한, 이내, 만료, 경과): 48,685 occurrences.

Estimate: about 5–6% of occurrences can be identified with a foundation symbol (exact tier × 82%), and
another 5–6% can be linked by isa (head and def_isa tiers × 60–72%). **About 84% of occurrences have no
foundation concept to bind to.**

### Missing foundation concepts that would bind most
Among unbound names, each was assigned to its longest suffix that is itself a name used in 30 or more laws. The
top 50 such heads cover 16.6% of all occurrences, the top 100 cover 22.9% and the top 300 cover 31.7%
(the sum of `head_occurrences` over the top rows of `missing.tsv` sorted by that column). They fall into four
groups:
1. **Administrative acts (events):** 지정, 신고, 요청, 제출, 지원, 통지, 통보, 조치, 승인, 변경, 협의, 허가,
   요구, 수립, 제공, 조사, 등록, 설치, 보고, 지급, 작성, 심의, 고시, 처분. Most are used in 600–1,100 laws.
2. **Bodies and offices:** 위원, 위원장, 의장, 기관장, 국토교통부장관, 해양수산부장관, 시장·군수·구청장. These
   should become role predicates with a body argument, not one name per minister.
3. **Recurring evaluative, timing and delegation phrases:** 지체없이 (1,018 laws), 필요/필요인정,
   정당한사유, 특별한사유, 대통령령정함, 예산범위. These are `ot`/`timely`/`delegated` symbols re-invented
   per law; they need a shared phrase library more than a definition.
4. **General nouns:** 사항, 계획, 사업, 업무, 시설, 정보, 목적, 사유. These are low value as concepts and should
   mostly stay local.

The current foundation reflects the private and criminal codes. The missing mass is administrative law: the
general acts of administration (행정기본법, 행정절차법) and the common verbs of 6,000 administrative statutes.

## Options

### A. Post-hoc binding of existing answers by code (data only)
A deterministic pass writes a binding table (`sym:<law>:<name>` → foundation name, relation same / isa /
narrows / widens / replaces, tier, status `candidate`). It feeds the closure graph and a review queue.
- *Cost:* small, one script plus the export of the foundation vocabulary. No LLM.
- *155,828 answers:* kept as they are.
- *sym/v1 ML freeze:* unaffected.
- *Checker / Lean:* unaffected; only closure gains candidate edges.
- *Wrong bindings:* candidates only, so meaning does not change. The precision above (15–32% wrong outside
  `exact`) makes auto-acceptance unsafe except for a reviewed allow-list. Ambiguous words need the sense
  stored with the binding.

### B. Binding at Lean generation only
The emitter imports `Lawlean.Base` and the Foundation modules and writes, for each accepted binding of option A:
- **B1, bridges (recommended form):** a named proposition next to the local symbol, for example
  `def «국가».bind : Prop := ∀ w x, «국가» w x ↔ Lawlean.Base.«국가» w x`, or `→` for isa, or a `Refinement` with
  its mode as in `BaseLinks_L001872`. Formulas keep their local constants; a proof that needs the link takes the
  bridge as a hypothesis, so a wrong binding shows in the signature of every theorem that uses it.
- **B2, identity:** the formula uses `Lawlean.Base.«국가»` directly. Cross-law reasoning then needs no
  hypothesis, but a wrong binding silently changes the meaning of the norm.

Effects of B:
- *Cost:* moderate; emitter changes and a rebuild of 1,741 groups (7,108 s summed Lean time today).
- *155,828 answers:* kept.
- *ML freeze:* unaffected (Lean is derived).
- *Lean compile:* bindings whose arity differs (17% of exact occurrences) must be skipped. Names must be
  written fully qualified, because opening `Lawlean.Base` next to same-named local constants makes them
  ambiguous.
- *Checker:* B1 changes no finding. Under B2, only bindings that merge two different local names change
  results: N4/N5 heads meet more often and N3/N6/N7 skeletons share more atoms. Exact-name identity changes no
  in-group result, since the same name in one group is already one constant.
- *Wrong bindings:* B1 keeps them visible and reversible. B2 at the measured 15% error of the exact tier is not
  acceptable without review.

### C. Foundation vocabulary in the prompt (sym/v2) and a rerun
- The model sees the foundation entries relevant to the article, with sense, arity and argument roles.
- When a word is a foundation concept, the model must use the foundation symbol.
- When the law defines the word itself, the model declares a local symbol with an explicit
  `"base": <name>, "rel": same|narrows|widens|deems|replaces` (the `RefineMode` of `Base/Refine.lean`).
- The validator is strict for foundation symbols: no autofix of their arity, and no reuse where the law
  defines the word (checked against `terms.jsonl`).
- Homonym words have separate entries per sense (for example 취소 as civil rescission and as administrative
  revocation), and the model must pick one.

Effects of C:
- *Cost:* the v1 run cost $110.30 at batch prices for 156,837 requests over six rounds; 64% of the spend went
  to attempts that were later discarded. A larger lexicon block is mostly cached per law. The rerun cost is the
  same order (roughly $100–200), plus several days of batch rounds, recheck and a Lean rebuild. The 112,591
  articles never run (`haiku_rest`) would start directly on v2.
- *155,828 answers:* superseded. They stay as the v1 baseline and as rejected samples.
- *ML:* PLAN_ML G1 moves from `sym/v1` to `sym/v2`. M5.2–M5.4 results on v1 become history; nothing trained
  on v1 is mixed with v2 (PLAN_ML §7.1). The option-A table is the mechanical v1→v2 conversion where binding is
  certain.
- *Checker:* every count must be re-baselined. T6 and the arity variants should fall for foundation words.
  N1 can start using `EffectKind` if v2 records the effect family of a consequence.
- *Lean compile:* foundation symbols are written as `Lawlean.Base.…` / `Lawlean.Foundation.…` from the start.
- *Wrong bindings:* the model sees the article, which should beat string matching. Its errors are still
  silent unless the binding is an explicit field and is checked. Mitigations:
  - deterministic checks (arity, law-defined words, sense required for homonyms);
  - a disagreement queue between the model's binding and the option-A candidate;
  - a seeded hand sample per release.

### D. Do nothing
- *Cost:* none.
- *Effect:* every law keeps its own 국가. Cross-law statements need hand-written bridges. The Foundation
  modules stay reference material.

## Decision (proposed)
1. **Never bind by string matching alone into Lean identity.** The exact tier is 15% wrong and the other tiers
   are worse. Identity (B2) is allowed only for a reviewed allow-list of unambiguous words with matching arity
   (국가, 지방자치단체, 사람, 법인, 공무원, 정부, 국회, 법원 …) in laws that do not define the word.
2. **F1 now: one machine-readable foundation vocabulary.** It is generated from the Lean sources and checked by
   a test against them; it is never written by hand a second time. It gives name, Lean constant, arity,
   argument roles, gloss, source unit, layer, sense and domain, a homonym flag, `SubjectClass`, and the effect
   and period words.
3. **F2 now, on v1: options A + B1.** Candidate binding of the 155,828 answers, with bridges as named
   hypotheses in the generated Lean. This links v1 to the foundation without changing any formula, gives a
   baseline, and becomes the v1→v2 conversion table.
4. **F3 before any rerun: extend the foundation where the mass is.** Add administrative-act events and
   bodies/offices (groups 1–2 above), a shared phrase library for evaluative, timing and delegation phrases
   (group 3), and split senses of the homonym words. Writing these by hand is foundation design (PROTOCOL §5).
5. **F4: sym/v2 with a rerun (option C).** The owner allows a new sym version, and binding with the article in
   view is the better long-term source of meaning. The version bump should include the structural gaps the
   reference-answer drafting found, all confirmed in code:
   - `deemings` fit only a status of a person (`as` + `who(x)`), not events, amounts or periods;
   - 준용 slots are skipped with no structure for the referenced provisions or the substitutions;
   - `overrides` is asked for by `system_base.md` but missing from `task_sym.md` (2 of 229,296 answer rows use
     it, while 5,735 mention 불구하고);
   - sanction `sort` (과징금/과태료/형벌) and `cap` (won or ratio) cannot express 영업정지, 면허취소 or prison
     terms;
   - quantities, quorums and time extensions cannot be expressed in formulas;
   - validation runs with autofix.

   The reported slot-splitter issues were not checked here. One bump avoids a second rerun.

## Staged plan and acceptance criteria
| Stage | Content | Done when |
|---|---|---|
| F1 | foundation vocabulary export from Lean + test | the export lists every `opaque`/term of Base, Foundation, CivilAct, Constitution with arity identical to Lean; the test fails on a planted mismatch; homonym and sense fields filled for the six homonym-prone words |
| F2a | candidate binding table over v1 | the tiers fixed above (exact minus homonyms, law-defined words and arity mismatches; def_isa on conjunctive bodies only; head with `NO_SUFFIX`); a fresh seeded sample of 100 per tier shows ≥95% correct for auto-proposed `same`, ≥85% for `isa`; the rest only in the review queue |
| F2b | Lean bridges (B1) | all 1,741 law groups still compile; no finding count of `17_check.py` changes; one cross-law example theorem (for example 국가 in two laws) proved using only bridges |
| F3 | foundation extension | modules for administrative acts, bodies/offices and the phrase library, `lake build` green; F2a rerun shows the bindable share up from ~11% toward ≥30% of occurrences at the same precision |
| F4a | sym/v2 spec + prompt + strict validator | prompt and validator changes in one version (`sym/v2` hash); v1 answers converted where the table is certain; validator rejects wrong foundation arity and the reuse of a law-defined word |
| F4b | pilot | gold laws + a stratified 2,000-article sample: validation rate and gold scores not below v1; the share of occurrences on foundation symbols measured; a 100-binding hand sample ≥95% correct; disagreement with F2a reviewed |
| F4c | full rerun | all statute articles (and the unrun 112,591 by decision) on v2; Lean compile 100%; checker re-baselined with a v1/v2 diff report |

## Owner decisions
1. Binding semantics in Lean: bridges as hypotheses (B1, proposed), or identity (B2) for a reviewed allow-list,
   and who signs the list.
2. Scope of the foundation: extend it to administrative law (행정기본법/행정절차법 general acts, act verbs,
   offices) before the rerun (proposed), or rerun with the current foundation.
3. Timing of sym/v2: one bump after F3 that includes the structural fixes (proposed), or an earlier,
   binding-only bump.
4. The rerun budget (same order as v1, about $100–200 at batch prices) and whether the 112,591 unrun articles
   go straight to v2.
5. ML: move PLAN_ML G1 to `sym/v2` and treat M5.2–M5.4 on v1 as baseline only.
6. Confirm that the foundation layer is a reviewed exception to ADR 0001: it is linked only by explicit
   bridges or explicit model bindings, never by bare name.
7. Validation: turn autofix off for foundation symbols in v2, or for all symbols. Turning it off for all
   symbols raises rejections and retries.

## Consequences
- Generated Lean will import the foundation, and cross-law statements become possible without re-declaring
  words per law.
- A wrong binding stays visible as a hypothesis or an explicit field, never as a silent rename.
- The foundation's next growth is driven by measured coverage (`missing.tsv`), not by the list of codes.
