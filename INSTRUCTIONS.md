# Lawlean instructions — a method for formalizing Korean statutes in Lean 4 / 한국 법령 Lean 4 형식화 지침

Written 2026-12-09. Input data: [legalize-kr/legalize-kr](https://github.com/legalize-kr/legalize-kr) (5,786 statute files, current versions) and its sibling repositories (§10).
Markers: **[assumption]** = not verified against data, **[decision needed]** = a person has to decide.
Korean statutory phrases are kept in Korean where the meaning depends on the wording (문체 → 양태 등).

---

## 0. Summary / 한 줄 요약

> statute text → (rules) enumeration and IDs → (rules) reference and defined-term graph → (rules) consistency analyses
> → (LLM) classification → (LLM) intermediate representation (IR) → (LLM) Lean declarations → (Lean) compile and conflict checks → human review

The LLM only gets **what rules cannot do**. IDs, structure, reference resolution and definition scope are produced first by deterministic (reproducible) scripts, and the LLM receives them as an input **packet**. That way, when a local qwen-family model is wrong, you can trace where it went wrong.
LLM 에는 규칙으로 풀 수 없는 부분만 맡긴다.

---

## 1. Pipeline / 단계별 파이프라인

| Stage | Script | LLM | Output | Note |
|---|---|---|---|---|
| 1 enumerate | `01_enumerate.py` | ✗ | `laws.jsonl`, `units.jsonl`, `parsed/` | ~1 min for all |
| 2 graph | `02_build_graph.py` | ✗ | `edges.jsonl`, `terms.jsonl`, `term_uses.jsonl`, `law_order.json`, `article_order/` | ~1 min |
| 3 analyses | `03_analyses.py` | ✗ | `analysis/*.csv`, `summary.md` | 20 s |
| 4a classify | `04_llm_batch.py --task classify` | ✓ | `llm/classify/` | once per article |
| 4b refcheck | `04_llm_batch.py --task refcheck` | ✓ | `llm/refcheck/` | only articles with ambiguous/broken refs |
| 4c IR | `04_llm_batch.py --task ir` | ✓ | `llm/ir/` | core stage |
| 4d Lean draft | `04_llm_batch.py --task lean` | ✓ | `llm/lean/` | input is the IR only |
| 5 compile | `05_lean_check.py` | ✗ | `lean/Lawlean/Gen/*.lean`, `llm/lean_errors/` | errors fed back to 4d |
| 1b extension corpora | `01b_enumerate_ext.py --corpus admrule/ordinance/precedent` | ✗ | `docs_*.jsonl`, `units_*.jsonl` | §10 |
| 1c Constitutional Court | `01c_ccourt.py` | ✗ | `ccourt.jsonl` | §12.3 |
| 2a alias table | `02a_alias_table.py` | ✗ | `aliases_global.json` | short names like "보조금법" |
| 2b extension graph | `02b_ext_graph.py` | ✗ | `edges_admrule/ordinance.jsonl` | jurisdiction-scoped names |
| 2c precedent graph | `02c_precedent_graph.py` | ✗ | `edges_precedent.jsonl`, `versions/` | old versions materialized lazily |
| 3b/3c extension analyses | `03b_ext_analyses.py`, `03c_open_texture.py` | ✗ | `analysis_ext/`, `open_texture/` | §6, §5.6 |
| 3d law-specific structure | `03d_legal_checks.py` | ✗ | `legal/` | §12.3 |
| 3e time | `03e_temporal.py` | ✗ | `temporal/` | §12.2 |
| 3f cycles | `03f_unit_cycles.py` | ✗ | `analysis/unit_cycles.*` | §12.4 |
| 3g implicit terms | `03g_implicit_terms.py` | ✗ | `implicit_terms.jsonl`, `implicit_terms_report.md` | §12.5 |
| 4e precedent holdings | `04_llm_batch.py --task holding --corpus precedent` | ✓ | `llm/holding/` | §5.7 |
| 4f conflict review | `04_llm_batch.py --task conflict` | ✓ | `llm/conflict/` | §12.1 |
| 6 conflicts | `06_conflicts.py collect/report` | ✗ | `conflicts/` | §12.1 |
| 7 visualization | `07_visualize.py` | ✗ | `viz/*.html` | README |
| review | (human) | | primitives, axioms, open-texture list | |

Before running 4a on every law, **run 4a–5 end to end on 3–5 pilot laws** to freeze the IR schema (§8).

---

## 2. Stage 1: enumeration and IDs / 열거와 ID

### 2.1 Source layout (legalize-kr, observed 2026-12)
- `kr/{법령명 without spaces}/{법률|시행령|시행규칙|대통령령|○○부령…}.md`, with YAML frontmatter `법령ID`, `법령MST`, `법령구분`, `시행일자`, `상태`.
- Divisions: `# 제1편`, `## 제1장`, `### 제1절`, `#### 제1관`. Detect them by keyword, not by the number of `#` (a law without 편 has 장 at `##`).
- Article (조): `##### 제14조의2 (제목)`. Paragraph (항): `**①**` (from 16 on, `**<16>**`). Item (호): two-space indent `1\.` / `1의2\.`. Sub-item (목): four spaces `가\.`. Lower levels `1)`, `(1)` stay in the sub-item text.
- After `## 부칙` come the addenda blocks, one per amendment (transitional rules are extracted in §12.2).
- One directory can hold files with different 법령ID (`법률(법률).md`). Example: `국회에서의증언ㆍ감정등에관한법률/` holds both a law repealed in 1973 and the current one → name resolution prefers the latest promulgation.

### 2.2 ID scheme (stable keys)
```
L{법령ID}                    law          L001706 = 민법
  .A{조}[_{가지}]            article      L001706.A14_2 = 민법 제14조의2
  .P{항}                     paragraph
  .I{호}[_{가지}]            item         L011357.A2.I1_2 = 개인정보 보호법 제2조제1호의2
  .S{목}[_{가지}]            sub-item(가=1) L011357.A2.I1.S3 = 제2조제1호다목
```
- The key is `법령ID`, which survives amendments. `법령MST` changes with every amendment and is used only to mark versions (`L{법령ID}@{MST}`).
- IDs are ASCII so they work as Lean names, file names and DB keys. The Korean label is kept separately in `label_ko`.
- A full revision that renumbers articles can make the same ID point to different text → always record `법령MST` (version) next to formalized results.

### 2.3 Current counts (2026-12-09 snapshot)
Laws 5,786 / articles 208,178 / paragraphs 422,063 / items 502,817 / sub-items 53,484. Parse errors 0, numbering reversals or duplicates 0, empty articles 258 (mostly deleted).

---

## 3. Stage 2: name and reference graph / 이름·참조 관계도

### 3.1 Edge kinds (`edges.jsonl`)
| kind | meaning | example |
|---|---|---|
| `ref` | unit → unit reference | `제15조제1항제2호`, `「형법」 제283조`, `같은 항 제1호` |
| `delegation` | delegation to a lower instrument | `대통령령으로 정하는` → uid of the 시행령 |
| `mutatis` | 준용 (applies another provision with changes) | `…를 준용한다` (targets are the refs in the same sentence) |
| `attachment` | appended tables and forms | `별표 1`, `별지 제2호서식` |

`via` records how a reference was resolved: `ext` (「」), `same_law` (같은 법), `parent` (법/영), `this` (이 법), `internal`, `same_article`, `same_paragraph`, `relative` (전조·전항), `…+list` (inherited inside a list). `ambiguous=true` and `dst_missing` are the input of 4b (refcheck).

### 3.2 Resolution rules (`lawlean/refs.py`)
1. 「법령명」 → normalize (drop spaces, `·`→`ㆍ`) and look up titles and former titles. With several matches, prefer in force and latest promulgation.
2. `법 제N조` inside a 시행령/시행규칙 → the parent statute; `영 제N조` inside a 시행규칙 → the 시행령. Alias declarations such as `「X」(이하 "법"이라 한다)` are handled.
3. Missing upper levels are filled from the previous reference inside a list (`제3조, 제5조 및 제7조`, `제15조제1항제2호 또는 제3호`, `부터/까지/내지`, parenthetical `(제3호는 제외한다)`), otherwise from the current position.
4. `같은 조/같은 항` → the previous target (the law is inherited too). `같은 법 시행령` → the 시행령 of the previous external law.
5. Numbers that are not article references are dropped: `별지 제N호서식`, `별표 N 제M호`, `같은 표`, `법률 제NNNN호`, `○○협정 제N조`.
6. In `「형법」 제2편제30장 … 중 제283조` the law is inherited across "중" after a division.

### 3.3 Defined terms (`terms.jsonl`)
- `main`: `"X"란 … 말한다` (definition articles). Scope: article title contains "정의" or text says "이 법에서" → whole law; "이 조에서 / 이 장에서" → that part. Definitions that only explain a phrase of one provision (`법 제N조에서 "X"란`) have scope `provision` (§12.3).
- `abbr`: `(이하 "X"라 한다)` short names. Without an explicit limit such as `이하 이 조에서`, the scope is **the rest of the law from that point [assumption: drafting practice]**.
- `delegation_fill`: a 시행령 sentence such as `"대통령령으로 정하는 기간"이란 …`. It is not a definition; it **fills a delegated matter** and is paired with the delegation edge.
- `term_uses.jsonl`: units in the same law where a defined term appears (longest match). Particles and homonyms are not filtered **[limitation]**.

### 3.4 Formalization order
- `law_order.json`: SCCs over inter-law references plus parent relations, ordered "dependencies first".
  The law graph has a **giant cycle of 2,290 laws**, so a Lean import DAG per law is impossible. Hence the **two-layer structure** of §5.2. §12.4 shows that at the level that matters for Lean (definitions) cycles are small.
- `article_order/{uid}.json`: the same computation over references between articles of one law. Term dependencies are handled in the vocabulary layer first and excluded here.

### 3.5 Current quality (full corpus)
- Of 781k references, 763k (97.7%) resolve to a law. Most of the 18k unresolved are renamed or repealed laws (e.g. `재생에너지 개발ㆍ이용ㆍ보급 촉진법`), treaties, or laws missing from the repository → see `unresolved_names.json` and add a `--aliases` JSON.
- 12k references (1.5%) resolve to a law but not to a unit: some are real drafting errors or missed amendments, some are extractor limits → `analysis/broken_refs.csv` → refcheck, and `03e_temporal.py drift` tells which amendment broke them.

---

## 4. LLM tasks (prompts in `prompts/`) / LLM 작업 지침

`prompts/system_base.md` is the **base instruction** included in every task. In short:

1. The source text comes first; add nothing.
2. Use only IDs that appear in the input.
3. Pick references from the [참조] list, and record any correction in `issues`.
4. Use defined terms as defined.
5. Lower `confidence` when unsure.
6. Output only the JSON schema.

Prompts are in Korean because the model reads Korean statute text.

### 4.1 Korean statutory style → modality / 문체 → 양태
| Style (문체) | Modality | Lean `Modality` |
|---|---|---|
| ~하여야 한다 | obligation | `.obligation` |
| ~하여서는 아니 된다 / ~하지 못한다 | prohibition | `.prohibition` |
| ~할 수 있다 (private party) | permission | `.permission` |
| ~할 수 있다 (agency) | power | `.power` |
| ~할 권리를 가진다 | right | `.right` |
| ~로 본다 | deeming (irrebuttable) | `.deeming`, `Deeming` |
| ~로 추정한다 | presumption (rebuttable) | `.presumption`, `Presumption` |
| ~를 둔다 | establishment | `.constitutive` |
| 목적·기본이념·책무 | declaration | `.declaration` |
| 다만, ~그러하지 아니하다 | exception | `Norm.exc`, `Defeasible` |
| ~에도 불구하고 | override | `Norm.overrides` |
| 다음 각 호의 어느 하나 / 모두 | OR / AND | `∨` / `∧` |
| 대통령령으로 정하는 X | delegation | `Delegated`, `DelegationScope` |
| ~를 준용한다 | mutatis mutandis | `Mutatis` (§12.3) |
| ~에 처한다 / 과태료를 부과한다 | sanction | `Sanction` |

### 4.2 Input packet
`article_packet()` in `lawlean/store.py` builds one per article. It contains:

- the law, the article's position and its full text (with unit IDs)
- the defined terms used and their definitions
- the extracted references and the opening of each target's text
- the delegation targets
- back-references from lower instruments
- precedents citing the article

See the real prompt with `--dry-run`.

### 4.3 IR schema (`prompts/schemas/ir.json`)
An article becomes:

- `norms[]`: source, kind, subject, conditions[c1..], condition_logic ("c1 ∧ (c2 ∨ c3)"), action, exceptions, overrides, refs, sanction, confidence
- `definitions[]`: term, genus, differentia
- `delegations[]`, `open_texture[]`, `primitives[]`, `issues[]`

**Segmentation is decided by code, not by the model** (`lawlean/slots.py`): every sentence ending in "…다." is one slot, except provisos ("다만", attached to the previous slot as exceptions), the substitution sentence after 준용, list headers ("다음과 같다") and deleted units; 호/목 that are conditions are not slots; in sanction lists ("다음 각 호의 어느 하나에 해당하는 자") every 호 is a slot. Coordinated predicates in one sentence ("대표하고, … 주재하며, … 총괄한다") are separate slots that share the subject and common conditions, and lists of matters/duties ("다음 각 호의 사항·사무·업무 …") get one slot per 호. The packet lists the slots and the model returns exactly one norm per slot. This removed most run-to-run disagreement (1 vs 5 vs 10 norms for the same article).
조문을 몇 개의 규범으로 나눌지는 코드가 정한다 (문장 = 슬롯, 단서·준용 치환·목록 머리말 제외, 벌칙 목록은 호마다).

**Compact answer format:** the model answers with short keys (`subj`, `act`, `cond`, `exc`, `pen`, `viol`, `defs`, `deleg`, `ot`, `prim`), omits empty fields, and refers to a whole 호/목 condition by its unit ID only. `lawlean/irfmt.py` expands this into the full format above before it is stored, so the lean task and the viewer are unchanged. Output tokens dominate run time, so this is the main speed lever. `issues` gets `slot_mismatch` and `slots_ok=false` when the model did not follow the slots.

**Norm-level axes (v3, 2026-12-09, `gold/norm_axes.md`):** the unit of analysis is the norm slot. Each norm carries `role` (18 values: purpose, principle, definition, scope, establishment, composition, competence, conduct, entitlement, liability, procedure, supervision, sanction_criminal, sanction_admin, delegation, transitional, effective_date, other), `kind`, `addressee` + `addressee_class` (12 classes) `object` + `object_class` (9 classes: the subject matter the norm regulates) and `target` + `target_class` (the verb's direct object; 9 classes + person), each with an optional runner-up and scores. The model no longer labels the article: `lawlean/categories.derive_categories` aggregates article and paragraph categories (role → v2 group; paragraph = norm majority, article = paragraph majority, ties → first; delegation-only paragraphs take the group of what they delegate) and keeps a `role_profile`. The bench scores per-slot role / kind / addressee_class / object_class (strict, lenient, top-2) and F1 for addressee and object names.
규범마다 역할·성격·수범자·대상 4축, 조문·항 카테고리는 집계값.

**Category = the article's role (v2, 2026-12-09)** (`lawlean/categories.py`): purpose, definition, principle, scope, substantive, procedure, organization, supervision, sanction_criminal, sanction_admin, transitional, effective_date, deleted, other. What a norm *is* (obligation, prohibition, permission, power, right, deeming …) is the per-norm `kind`, not the category. Older results with v1 categories (obligation, power, state_duty, special_rule, deeming …) are converted on load (`convert_v1`, original kept as `category_v1`). The model also gives top-2 scores (`cat2`, `cs`; per norm `k2`, `ks`); items whose two scores are within 0.2, or whose best score is below 0.5, are flagged ambiguous.
category 는 조문의 역할, 규범의 성격은 kind.
Articles whose paragraphs play different roles (제31조: organization + substantive + procedure) also get `parts` = [{units:["P1","P2"], category, cat2, cs}] covering every paragraph exactly once, expanded to `category_parts` with full unit IDs; `category` stays the main role. The bench scores `para_category_acc` (each paragraph's category, strict and lenient).
항마다 역할이 다르면 parts 로 항별 category.

Conditions are an atom list plus a logic string rather than a recursive tree, because **local models' structured output (grammars) handles recursive schemas poorly [assumption]**. The logic string is checked by a parser before stage 5 (TODO).

### 4.4 Running the LLM / 서버 운용
- **Connection:** `OLLAMA_HOST=http://<tailscale name or 100.x>:11434`, `LAWLEAN_MODEL=qwen4:latest` (default). The server must bind `OLLAMA_HOST=0.0.0.0` to be reachable over Tailscale. For vLLM/SGLang set `LAWLEAN_BACKEND=openai` (see `server/README.md`).
- **OpenRouter:** `LAWLEAN_BACKEND=openrouter OPENROUTER_API_KEY=sk-or-… LAWLEAN_MODEL=<slug, e.g. anthropic/claude-haiku-5.5>`. Optional provider routing as JSON: `LAWLEAN_OPENROUTER_PROVIDER='{"order":["anthropic"],"allow_fallbacks":false}'`. Schema requests add `require_parameters: true` so only providers with structured outputs are used. Reported cost, cached and reasoning tokens go to `runlog/*_summary.md`.
- **Several endpoints (load balancing):** `--backends backends.json` (or `LAWLEAN_BACKENDS`) in 04, 13, 14, sym_trial and bench. Copy `server/backends.example.json`: per endpoint `backend` (ollama/openai/openrouter), `base_url`, `api_key_env`, `model`, `max_concurrency`, `rpm`, `daily`, `weight`. Requests go to the endpoint with the most free capacity; on 429/timeouts the endpoint cools down and the request moves on; daily caps persist in `~/.cache/lawlean/pool_usage.json`. Answers and runlog record endpoint and model (mixed models change results). Top-level `workers` sets the default thread count (omitted: sum of `max_concurrency` of the enabled endpoints that answer); `--workers` overrides it. Details in `lawlean/pool.py`.
- **Claude (Anthropic):** `pip install anthropic`, then `ant auth login` or `ANTHROPIC_API_KEY`; `LAWLEAN_BACKEND=anthropic` (model `claude-haiku-5-5` by default). In 13 the default is Message Batches (half price, results within 24 h): rounds of submit → wait → validate in plan order → resubmit failures with their errors, state in `batch_state.json`, `--resume` collects a batch after a restart. `--sync` sends direct requests (smoke tests); 04/14 use direct requests. The system prompt and task instructions are one cached block. The estimate is printed before each submission; `--budget-usd` optionally caps it. Cost (from usage) goes to runlog.
- **Live dashboard:** 13, 04 and 14 show a full-screen view in a terminal: overall progress bar, ETA, accept rate, one row per endpoint (state incl. cooldown countdown and daily cap, in flight, ok/fail, req/min, tok/s, last error) and a log pane. Off with `--no-tui`, `-q`, `LAWLEAN_TUI=0`, or when output is not a terminal (then the usual progress lines). Ctrl-C works as before.
- **Structured output:** a JSON Schema is passed as `format` (Ollama 0.5+) or `response_format` (OpenAI-compatible). Temperature is 0.
- **Concurrency and context:** keep `--workers` at or below the server's `OLLAMA_NUM_PARALLEL`. num_ctx is set per law from its longest prompt (16k/32k/64k buckets, `LAWLEAN_NUM_CTX_MIN/MAX`), constant within a law so the model is not reloaded and the shared prompt prefix stays cached; `--num-ctx` forces one value.
- **Results:** appended to a per-law jsonl. Keys that succeeded are skipped on rerun, so runs can resume.
- **Thinking:** qwen4 supports it. Defaults are off for classify (throughput) and on for refcheck/ir/lean/conflict (accuracy); override with `--think on/off`. Only the final JSON is stored, not the thinking. Measure on pilot laws with `scripts/bench_llm.py` (speed and accuracy) and revisit the defaults **[assumption]**.

---

## 5. Lean modelling conventions (`lean/Lawlean/Core.lean`, `Legal.lean`) / Lean 모델링 규약

### 5.1 Basic types
- **Single sort:** `Entity` covers people, agencies, information and things, and `World` is a situation. Defined terms, conditions and actions are all `Pred := World → Entity → Prop`.
- **`Norm`:** {src, kind, tier, jurisdiction, subject, cond, act, exc, excRefs, overrides}, with `Norm.applies`, `violatedBy`, `licenses` and `Conflict`.
- **`Delegated τ`, `Sanction`:** record delegations and sanctions. Time, conflict resolution, 준용, 간주/추정 and the like live in `Legal.lean` (§12).
- **Example:** `lean/Lawlean/Examples/PIPA_A15.lean` is part of 개인정보 보호법 제2조 and 제15조제1항, translated by hand as the target output.
- **Build:** `cd lean && lake build` passes on Lean v4.36.0 (18 jobs, checked 2026-12-09 at 1c4085a; toolchain pinned in `lean/lean-toolchain`). There is no CI yet: re-run it after changing Lean files or regenerating examples.

### 5.2 Two layers (for the giant cycle) / 2층 구조
1. **Vocabulary** `Lawlean/Vocab/L{id}.lean`: defined terms (`def`), primitives (`opaque`), delegation placeholders. Terms only refer to terms. §12.4 measured this graph: 61 small cycles (max 8 articles, all within one law) → order per article and put each cycle in one `mutual` block.
2. **Norms** `Lawlean/Norms/L{id}.lean`: `Norm` values. Another provision is referenced either through its condition/action predicates (vocabulary layer) or only as a `Uid` string (`excRefs`, `overrides`, `forViolationOf`). Norm files therefore need not import each other.
3. **Checks** `Lawlean/Checks/`: gathers norms across laws and states or proves properties such as `Conflict` and `ConsistentAt`.

### 5.3 Names
- Norms and units: the part of the ASCII ID after the law (`namespace Lawlean.L011357`, `def A15.P1 : Norm`).
- Defined terms and primitives: Korean as written, `«개인정보처리자»` (Lean 4 does not accept Hangul as identifier characters without «»).
- **[decision needed]** whether to use romanized or English names instead of Korean identifiers. The current choice keeps the source wording.

### 5.4 Mutatis, deeming, delegation / 준용·간주·위임
- **준용:** copy the target norm, with the "reading changes" (substitution of subjects and agency names) recorded in the IR, and build it in Lean as `Mutatis.toNorm` (`{ base with subject := …, src := "the citing provision" }`).
- **간주 (deeming):** when the condition holds, the predicate is *defined* true → in the vocabulary layer, extend the `def` (∨) or state `Deeming` as an axiom. **추정 (presumption)** is a `Presumption` with a `rebut` predicate, so it can be defeated.
- **위임 (delegation):** `opaque` until the lower instrument is formalized. When the lower instrument has a `delegation_fill` definition, replace the opaque with it.

### 5.5 Forbidden
- `sorry`, or an `axiom` without grounds. Every new axiom goes on the primitives list and needs human approval.
- Making open-texture concepts ("정당한 사유", "상당한 기간") concrete with arbitrary numbers or conditions. Leave them `opaque` and list them under `open_texture`.

### 5.6 Open texture / 불확정 개념 (사법적 유동성)
Expressions left to courts or agencies, such as "정당한 사유", "지체 없이", "상당한 기간" and "필요하다고 인정하는", are handled in four layers (`OT`, `InterpSet`, `Verdict`, `ThresholdBound` in `Core.lean`):

1. **An opaque predicate per provision.** The same "정당한 사유" can mean different things in different articles, so it is written `OT.evaluative "정당한 사유" "L…A15.P1"`, taking the unit ID as an argument. Formalization uses it only as a condition and never fills in its content.
2. **Temporal and quantitative concepts become threshold parameters.** `OT.timely "지체 없이" uid "통지"` is defined as `elapsed ≤ OT.threshold …` with an opaque threshold. If a court says "7 days is a delay", only the range is narrowed: `ThresholdBound {hi := 6}`.
3. **Interpretation sets (`InterpSet`).** Precedent interpretations (`Interpretation`) are bundled with their sources. Theorems take the form `I.holds → …`, so it is explicit which interpretations they assume. Swapping the set (Supreme Court only, lower courts included, precedents before a date) shows how conclusions change.
4. **Three-valued verdict (`Verdict`).** If no interpretation set decides the question, the result is `.undetermined`: that is the point of discretion or judicial judgment. Counting such points across all statutes is itself a result.

Pipeline: `03c_open_texture.py` registers every occurrence with its `OT.*` expression (`open_texture/registry.jsonl`). It attaches, as candidate interpretations, precedents that cite the same article and use the same phrase in their holdings. When the holding task extracts a `threshold`, it becomes a `ThresholdBound`.

### 5.7 Hierarchy, territory, precedents / 위계·지역·판례
- **Hierarchy and territory:** `Norm.tier` (`Tier`: constitution > statute > presidential decree > ministerial decree > administrative rule > ordinance > local rule) and `Norm.jurisdiction` (the area an ordinance applies to). `HierarchyConflict upper lower` means a lower norm conflicts with an upper one, a candidate for illegality review. Resolution rules are in §12.1.
- **Precedents:** they are interpretations, not norms (`Interpretation`: sufficient / necessary / notSufficient / definition). Only human-approved ones enter a set. A precedent's facts and conclusion serve as `example` regression tests (`Examples/Precedent_Template.lean`).

---

## 6. Stage 3: further analyses / 추가 분석 주제 (`03_analyses.py`)

| Output | What it finds | Count | Use |
|---|---|---|---|
| `broken_refs.csv` | references to deleted or nonexistent units | 12,924 (1.9k deleted) | missed amendments, drafting errors |
| `delegation_gaps.csv` | delegation clause exists, but no lower instrument cites that article | 3,137 / 61,792 delegating articles | missing implementing rules |
| `unanchored_subordinate.csv` | lower instrument cites a parent article without a delegation clause | 10,942 | check the legal basis (distinguish 집행명령) |
| `sanction_map.csv` | penalty/fine article → violated article | 27,780 edges | ground truth for Lean `Sanction` |
| `unsanctioned_duties.csv` | statute articles with duties/prohibitions but no attached sanction | 28,095 | directory vs mandatory provisions (훈시규정 vs 효력규정) |
| `term_conflicts.csv` | the same term defined differently across laws | 1,174 terms | name clashes when merging vocabularies (narrowed in §12.3) |
| `hub_laws.csv` | laws cited most by other laws | top: 자본시장법, 조세특례제한법, 형법, 민법 | vocabulary priority |
| `open_texture.csv` | frequency of open-texture phrases | "필요하다고 인정" 15k, "지체 없이" 9k, "정당한 사유" 5k | primitive design |
| `pilot_candidates.csv` | statutes with 10–40 articles, a definition article, few external refs | 200 | pilot formalization |
| `pending_changes.csv` | effective date after the reference date | 331 | amendments not yet in force → versioning |

These numbers are **first-pass rule-based estimates**. delegation_gaps and unsanctioned_duties in particular probably have many false positives: the lower instrument may spell out the content instead of citing "법 제N조", or the sanction may sit in another law.

Topics after the LLM/Lean stages:

- Norm conflicts: one law forbids an act, another allows it. Prove or refute the `Conflict` theorem in Lean (§12.1).
- Depth of exception chains and length of 준용 chains (an interpretive difficulty index).
- Amendment history (§12.2): which articles change often, and how long lower instruments lag behind.
- Linking precedents (precedent-kr) to see how open-texture concepts are actually decided.

---

## 7. Quality control / 품질 관리

- **Regression tests:** `tests/test_refs.py` holds reference-extraction cases. Add a line for every error you find.
- **LLM output checks:** `lawlean/evalmetrics.py` (used by `bench_llm.py`) checks the following automatically:
  - schema validity
  - language mixing
  - invented IDs
  - norm sources outside the article
  - agreement with the rule-based reference graph
  - gold-label scores (`gold/README.md`)
- **Sample audit:** a person compares a random 5% of articles per law against the IR.
- **Pin versions:** with every result, record the legalize-kr commit hash, 법령MST, model name/tag and prompt file hash.

---

## 8. Recommended order / 권장 진행 순서

1. Check Core.lean and Legal.lean with `lake build` on a machine with Lean.
2. Pick pilot laws: 개인정보 보호법 (many definitions, important in practice) plus two small laws near the top of `pilot_candidates.csv` (e.g. 경범죄 처벌법, 방조제 관리법).
3. Run `--ping` → `classify` → `refcheck` → `ir` → `lean` → `05_lean_check` on the pilots only, collect error types, and fix prompts and schemas. Use `bench_llm.py --make-gold` to start a gold set.
4. Freeze IR schema v1, then run `classify` on everything (208k articles; about 3 days at 4 workers and 5 s per article **[assumption]**). Use the `skip`/`ready` ratio to narrow the IR targets.
5. Go IR → Lean starting from the vocabulary of hub laws (민법, 형법, …).

---

## 9. Known limits / 알려진 한계

- Appended tables (별표, 서식) are only linked in legalize-kr → their content has to be fetched from law.go.kr separately.
- `term_uses` is longest string match, so compounds produce false hits (the term "처리" also matches inside "처리자", "처리방침"). Consider a morphological analyzer (kiwi etc.).
- Precedent bodies (판례내용) are not given to the LLM.
- 전조 (preceding article) resolution approximates branch articles (the article before 제5조의2, etc.) and marks them ambiguous.
- Version dates are promulgation dates; before 1970 git dates collapse (§12.2).
- Constitutional Court decisions need an external source (§12.3).

---

## 10. Extension corpora: administrative rules, ordinances, precedents / 확장 코퍼스

### 10.1 Data and IDs
| Corpus | Repository | Document key | uid |
|---|---|---|---|
| administrative rules (행정규칙) | legalize-kr/admrule-kr | 행정규칙ID (else serial) | `R{ID}.A…` |
| local ordinances (자치법규) | legalize-kr/ordinance-kr | 자치법규ID | `O{ID}.A…` |
| precedents (판례) | legalize-kr/precedent-kr | 판례일련번호 | `J{n}`, 판시사항 `.H{n}`, 판결요지 `.Y{n}` |
| old statute versions | legalize-kr git history | 법령ID@법령MST | `L{법령ID}@{MST}.A…` |
- Notices without articles (about 28% of administrative rules) keep the whole body as a single `A0`.
- Ordinances write paragraphs as plain `①` (not bold, indented); the parser accepts both. Documents marked `원문오류` are left unnumbered-as-is.

### 10.2 Name resolution
- **Ordinances:** the same names repeat across local governments, so lookup goes **same municipality → same province → unique nationwide**. Administrative rules prefer the same issuing agency.
- **Declared aliases:** declarations inside a document, `「정식명」(이하 "법"/"○○법"이라 한다)`, are collected first to resolve `법 제N조` and `○○법 제N조` (`refs.scan_aliases / expand_aliases`).
- **Undeclared short names:** names such as "보조금법" or "국가계약법 시행령" are resolved with a global alias table built from declarations across the whole corpus (`aliases_global.json`). It keeps only aliases used for one law at least 90% of the time.

### 10.3 Precedent → statute version
- **Parser:** a dedicated parser for `## 참조조문` (`precedent_refs.py`) handles:
  - spaced references such as `제2조 제2호 (라)목`
  - groups `[1] … / [2] …` and `가. … / 나. …`
  - omitted law names (inherited from the previous reference)
  - `구 ○○법(… 개정되기 전의 것)`
- **Which version:**
  - "개정되기 전의 것" → the last commit **before** that date
  - "개정된 것" → up to that date
  - no date → up to the decision date **[assumption: the law at the time of judgment]**
  - If the version equals the current one, the current uid is used. If no version can be found, the edge is flagged (`version_note`), never replaced by current text.
- **Dates:** legalize-kr commit date = promulgation date. **Promulgations before 1970 are all dated 1970-01-01**, so versions cannot be told apart and are flagged ambiguous.
- **Materialization:** only the (law, version) pairs that precedents actually cite are written to `versions/`; the full history is not enumerated.
- **Precedent to precedent:** `## 참조판례` → J→J links by (case number, decision date). Precedents missing from precedent-kr stay unresolved.

### 10.4 LLM
- Administrative rules and ordinances use the same classify/ir/lean tasks. The packet header names the document kind and issuer. Lean namespaces are `Lawlean.R{ID}` / `Lawlean.O{ID}`, and `tier` is required.
- Statute packets gain a `[판례]` section with the opening of the holdings of precedents that cite the article.
- Precedents have the `holding` task (`prompts/task_holding.md`). For each holding it extracts the interpreted provision, concept, rule type, factual requirements, conclusion and threshold.

## 11. Full run / 전체 실행

```bash
scripts/run_all.sh data out        # everything, resumable (README)
# or separately:
scripts/run_rules.sh data out
OLLAMA_HOST=http://<tailscale>:11434 WORKERS=4 scripts/run_llm_all.sh out 0/1
```
- `04_llm_batch.py --all --corpus law` follows the dependency order of `law_order.json` (targets first). Order inside an SCC does not matter.
- With several servers, split by document with `--shard i/n` (`SHARD=` in run_all). Results are appended per document; successful keys are skipped on rerun. Progress: `llm/{task}/_progress.json`.
- Scale **[assumption: 5 s per article, 4 workers]**: 208k statute articles × (classify + ir + lean) ≈ 10 days; 125k precedent holdings ≈ 2 days. Decide on ordinance IR (2.29M articles) after narrowing with classify. Measure real throughput with `bench_llm.py`.

## 12. Law-specific problems / 법령이라서 생기는 문제

Lean side: `lean/Lawlean/Legal.lean`. Python side: `lawlean/legal.py`, `scripts/03d_legal_checks.py`, `scripts/03e_temporal.py`, `scripts/06_conflicts.py`, `scripts/01c_ccourt.py`.

### 12.1 After a conflict is found / 충돌을 찾은 다음

Detection is not the end. Every candidate goes through (`06_conflicts.py collect` → `04 --task conflict` → `06_conflicts.py report`):

1. **Triage / 분류**: extraction error, formalization error (IR/Lean misread the text), no conflict (scopes don't overlap), or real conflict. Errors go back to IR/Lean regeneration.
2. **Resolution rules, in order / 해소 규칙 순서**: lex superior (`Tier`) → explicit override ("…에도 불구하고", "다른 법률에 특별한 규정이 있는 경우") → lex specialis (narrower scope, `MoreSpecific`) → lex posterior (later promulgation). `Legal.lean: Resolves a b r` states what it means for rule `r` to be applied correctly.
3. **Unresolved → "needs interpretation" / 해석 필요**: bundled with precedents citing either article.
4. **Counterexample / 반례**: the LLM writes the concrete fact pattern where both cannot hold (`Counterexample`).
5. Output for readers: `conflicts/report.md`, `report.csv`, `conflicts.json` (schema `lawlean.conflicts/v1`, for the viewer).

Candidate sources today: same term defined differently between laws that cite each other (03d), lower rules citing an upper article that has no delegation clause (03d), amendment drift (03e), LLM `issues`, Lean `Conflict` proofs (05, when available).

### 12.2 Time / 시간 (판본·시점)

- legalize-kr git history = version chain per law. Dates are promulgation dates (공포일); 시행일 is in each version's frontmatter. Before 1970 git dates collapse, so those results are flagged `ambiguous`.
- `03e_temporal.py drift`: for each reference to a unit that no longer exists, walk the target law's chain back, find the amendment that removed it, and check whether the citing law was amended afterwards. `drift_src_not_updated` = 정비 누락 (citing law never updated).
- `03e_temporal.py snapshot --at DATE`: the versions in force at a date → input for Lean `ConsistentAt ns d`.
- `03e_temporal.py diff --at A --at2 B [--law X]`: what changed between two dates, unit by unit for one law — use it to find the amendment that introduced a conflict.
- Precedents are tied to the version in force at the decision date (02c). If a version can't be found it is flagged (`version_note`), never silently replaced with the current text.
- 부칙 transitional rules ("종전의 규정에 따른다") → `legal/transitional.jsonl` → Lean `Transitional` (old rule for facts before the cut-over, new rule after).

### 12.3 Structures specific to statutes / 법령 특유 구조

| Structure | Korean | Extracted to | Lean |
|---|---|---|---|
| Mutatis mutandis | 준용 (+ "이 경우 'A'는 'B'로 본다" 치환) | `legal/mutatis.jsonl` | `Mutatis.toNorm` |
| Deeming (irrebuttable) | 간주 "…로 본다" | `legal/deeming.jsonl` kind=deeming | `Deeming` (axiom) |
| Presumption (rebuttable) | 추정 "…로 추정한다" | `legal/deeming.jsonl` kind=presumption | `Presumption` (with `rebut`) |
| Nested exceptions | 본문 < 단서 < 단서의 단서 | IR exceptions | `Defeasible.Outcome` |
| Delegation limits | 위임입법의 한계 | `legal/ultra_vires.csv` | `DelegationScope`, `UltraVires` |
| Periods | 기간 (민법 §157 초일 불산입, §160, §161 공휴일 순연) | `legal/periods.jsonl`, `lawlean.legal.deadline()` | `Period`, `WithinPeriod` |
| Definition scope | 정의 범위 (이 법/장/조에서, 특정 조항 풀이) | `legal/term_scope_conflicts.csv` | per-law vocabulary namespace |
| Constitutional decisions | 위헌·헌법불합치·한정위헌 | `legal/cc_decisions.jsonl` (+ `01c_ccourt.py`) | `CCDecision.voidFrom` |
| General principles | 신의칙·권리남용·비례원칙 | caveat on conclusions | `GeneralPrincipleCaveat` |
| Territorial scope | 조례의 지역 | `Norm.jurisdiction` | `Norm.jurisdiction` |

Constitutional Court data / 헌재 결정례: legalize-kr and precedent-kr don't have it; statute text has only ~13 annotations. Use `01c_ccourt.py import --file <csv>` with a list you download, or `fetch --oc <id>` against open.law.go.kr (endpoint unverified from here, check the guide).

Formal conclusions are "formal" only: general principles (신의성실 등) can change the outcome in an individual case. Reports say so.

### 12.4 Cycles by granularity / 단위별 순환 (`03f_unit_cycles.py`)

The ~2,290-law cycle at law level mostly comes from collapsing provisions together. Full corpus, current versions:

| graph | cyclic SCCs | largest | note |
|---|---|---|---|
| law | 20 | 2,290 laws | any article of A cites any article of B and back |
| article (조) | 1,637 | 6,536 articles / 619 laws | 7.4% of articles sit in some cycle |
| unit (항·호·목) | 985 | 15 units | real provision-to-provision cycles are small |
| term definitions | 61 | 8 articles, never across laws | what Lean actually has to order |

Consequence for Lean: norms point to other provisions only by `Uid` (`excRefs`, `overrides`), so reference cycles don't block compilation. Definitional dependencies (term graph) do, and they form only 61 small groups inside single laws. Order the vocabulary layer per article (topological order of the term graph) and put each of the 61 groups in one `mutual` block. The vocab/norm split stays, but it no longer has to follow the 2,290-law SCC.
법령 단위 큰 순환은 조문을 법령으로 묶어서 생긴 것이고, Lean 이 순서를 지켜야 하는 정의어 의존은 작은 순환 61개뿐이다.

### 12.5 Terms defined in other laws / 다른 법령의 정의 (`03g_implicit_terms.py`)
A provision often uses a term it neither defines nor cites, while another law defines or regulates it: 친족 (민법 제767조 정의, 제777조 범위), 증언·감정 (민사소송법·형사소송법의 증인·감정 절차). 03g records these as **candidates with a confidence**, never as references:
- `definition` (0.8): an article titled "X의 정의/범위/의의/개념/뜻/종류" in a general law (민법, 형법, 민사소송법, 형사소송법, 행정기본법, 행정절차법 …);
- `defined` (0.6 general law, 0.45 a law the target cites): a formal "X란 …을 말한다";
- `institution` (0.5 / 0.35): an article titled exactly X in a code, or X as the headword of ≥3 titles there (증언거부권, 감정인의 지정 …): X is regulated there, not defined.
The ir packet shows them as "[다른 법령의 정의 후보]"; the model adopts a fitting one in `defs.borrowed_from` or rejects it in `issues` ("암묵정의 거부: 당사자" when 행정기본법's 당사자 = 처분의 상대방 does not fit). Generic words (업무, 법원, 관계 …) are on a stop list. A term with no candidate (법률자문) stays an open-texture/primitive concept.

