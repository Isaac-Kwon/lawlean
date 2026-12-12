# Gold set / 정답(gold) 세트

`scripts/bench_llm.py` scores model output against these labels (`gold/<task>.jsonl`, only rows with `labeled: true`).

## What is in it (v1, 2026-12-09)

| law | ID | articles | how picked |
|---|---|---|---|
| 개인정보 보호법 | L011357 | 48 | the bench's default spread sample (`--n 48`: every 129/48-th non-deleted article) |
| 개인정보 보호법 시행령 | L011468 | 16 | spread sample of 126 |
| 국가배상법 | L001242 | 17 (all) | different style: state liability, 준용(민법·민사소송법), 간주, procedure-heavy (배상심의회) |

- `ir.jsonl` 81 articles, 328 norms (one per code slot). `classify.jsonl` 81. `refcheck.jsonl` 8 (every flagged reference in these laws).
- **Provenance:** labeled by Claude Opus (`labeler: claude-opus`, `reviewed: false`) from the statute text in legalize-kr, not by a person. Treat it as a strong draft; a human reviewer should flip `reviewed` to true row by row.
- If bench samples a different set (other `--n`, or the law changes), only overlapping keys are scored (`gold_n` in the report).

## Files

- `ir.compact.jsonl` — the source labels, written in the same compact format the model answers in (`prompts/task_ir.md`).
- `build_gold.py` — keeps review fields from the source rows (`reviewed`, `reviewer`, `reviewed_at`, `labeler`, `labeler_original`, `note`, as exported by viewer/review) and keeps an existing `refcheck.jsonl` as is (the built-in list only seeds missing rows). It checks each label against the current slots (`lawlean/corpus/slots.py`), expands it with `lawlean/llm/irfmt.py` and writes `ir.jsonl`, `classify.jsonl`, `refcheck.jsonl`. **Re-run after slots.py changes**: rows whose slot count no longer matches become `labeled: false` and are listed.
  `python gold/build_gold.py --out OUT` (OUT = output of stages 01/02)
- `baselines/<model>/*.jsonl` — Claude Sonnet / Haiku answers on the same prompts (see below).

Row format: `{"key", "task", "labeled", "labeler", "reviewed", "note", "gold": {...}}`
- ir: `category`, `norm_kinds` (multiset, scored), `refs` (other articles referenced, article level, scored), `slots` (slot unit IDs at labeling time), `ir` (full IR, `irfmt` format).
- classify: `category` (scored), `open_texture`.
- refcheck: `broken` {surface: bool} (scored), `decisions` (target ID and reason per surface).

## Segmentation / 분절

Norm count is decided by code, not by the labeler: one norm per slot from `lawlean.corpus.slots.article_slots` (b85d28a). The gold follows the slots exactly, so gold and model norms align 1:1 by `slot`.

## Labeling conventions (where the prompt is silent) / 라벨 규칙

These are the choices that decide `kind`. The prompt does not state most of them yet; aligning it would raise agreement.

1. **Multi-clause sentence** (one slot, several predicates): kind of the sentence-final predicate; the other modality goes into `issues` ("복합: …").
2. **"~할 수 있다"**: `power` when the subject acts as a public authority or a body the law designates for a public function over others (보호위원회, 위원장, 법원, 심의회, 분쟁조정위원회, 결합전문기관, 국가·지자체 as public authority); `permission` when the subject acts for itself as a private party (개인정보처리자, 정보주체, 당사자, 단체). Mixed subject lists acting as applicants (국가·지자체·단체·정보주체가 의뢰·신청할 수 있다) → `permission`, runner-up `power`. `right` only for "권리를 가진다".
3. **Declarative "~한다" by an organ**: competence or role (수행한다, 대표한다, 총괄한다, 심의·처리한다) → `power`; a mandated act (매년 수립한다, 공개한다, 각하한다, 배상한다, 징수한다) → `obligation`.
4. **Automatic legal effect** (제척된다, 직무를 대행한다, ~가 된다, 유효기간은 3년으로 한다, 효력을 잃는다, 적용하지 아니한다, 산입하지 아니한다, 입증책임을 부담한다), and setting up bodies ("둔다") → `constitutive`.
5. `declaration` only for purpose clauses and pure principles (목적으로 한다, 독립적으로 직무를 수행한다).
6. **과징금 / 몰수·추징**: `sanction` with `pen` and `viol`, category `sanction_admin` / `sanction_criminal`.
7. **"…입증하지 아니하면 책임을 면할 수 없다"** (burden shift) → `presumption`, rebuttal in `exc`.
8. Sentence-final obligation forms the slot hints miss: "빼야 한다", "포함되어야 한다", "안 된다" (= prohibition).
9. **Category = the article's role only (v2, user decision 2026-12-09)**; norm character is in the per-norm kinds. Enum: purpose, definition, principle, scope, substantive, procedure, organization, supervision, sanction_criminal, sanction_admin, transitional, effective_date, deleted, other. Definitions, tie-breaks and the old→new mapping: [category_v2.md](category_v2.md).
10. **신분보장** ("위원은 …경우를 제외하고는 그 의사에 반하여 면직 또는 해촉되지 아니한다") → `prohibition` with subject (임면권자), the excepted 호 in `exc` with `exc_logic: e1 ∨ e2 ∨ e3` in issues; runner-up `constitutive`. "독립하여 직무를 수행한다" → `declaration`.

## Top-2 scores and ambiguity / 1·2순위 점수와 애매함

Every gold row carries Opus's top-2 scores (compact: `cat2`, `cs` per article; `k2`, `ks` per norm; expanded by `lawlean/llm/irfmt.py` to `category_score` / `norms[].kind_score` = `{alt, scores:[s1,s2], margin, ambiguous}`). Scores are how well each label fits (0–1, need not sum to 1). `ambiguous` = s1 − s2 < 0.2 or s1 < 0.5. Norms without an explicit runner-up carry `ks` [0.9, 0.1] (labeler confident). `score_gold` reports strict accuracy and lenient accuracy (either gold label counts when gold is ambiguous).

With category v2 (role only), 12/81 article categories and 18/429 norm kinds are ambiguous (v1 had 22/81 categories ambiguous, mostly the role-vs-norm-character axis that v2 removes). Remaining ambiguous categories are role borderlines: procedure vs organization (제척·기피), substantive vs procedure (동의 방법, 유출 통지), supervision vs principle (기본계획, 연차보고).

모든 정답 행에 Opus 의 1·2순위 라벨 점수가 있다. 점수 차 0.2 미만이거나 1순위 0.5 미만이면 애매로 표시하고, 채점은 엄격(1순위만)과 관대(애매하면 두 라벨 모두 정답) 둘 다 낸다.

## Per-paragraph categories (`category_parts`)

Isaac (2026-12-09): an article with several roles (제31조 = organization + procedure + obligation) must be split and each part categorized. Compact rows may carry `parts`: `[{"units": ["P1","P2"], "category": …, "cat2": …, "cs": […]}]`; the units must cover every paragraph exactly once (deleted paragraphs → `deleted`), otherwise build_gold prints `!`. Gold gets `category_parts` with full unit IDs and `category_score`. Article `category` stays the article's main role. Rules used:
- A closing delegation paragraph takes the role of what it delegates (…의 방법·절차는 대통령령으로 정한다 → procedure).
- How an act is carried out (동의 시 알릴 사항, 공고, 이의 제기, 심의·의결 요청) → procedure; who must/may do what → substantive.
- 공무원 의제 inside an organization article → sanction_criminal; 적용 제외 paragraph → scope; supervisory agency powers inside a substantive article → supervision.
- 19/81 articles have parts. Models are not asked for parts yet (no score).

## Model baselines

Claude models run as subagents: each gets the same system prompt + task prompt per article that bench sends (no JSON-mode enforcement, no thinking switch). This is a proxy for an API call, not a bench run. Scored with `lawlean/quality/evalmetrics.py` against this gold. Raw answers: `baselines/<model>/` (current prompts), `baselines/<model>_prompt_<commit>/` (older; 893ac58 = category v2 run).

Prompts e978b77 (ir v3 with two object readings: `tgt` = the verb's direct object, `obj` = the subject matter; gold 4029a72). Per-slot over 429 slots, Sonnet / Haiku:

| metric | Sonnet | Haiku |
|---|---|---|
| per-slot role | **0.774** | 0.748 |
| per-slot addressee_class | **0.944** | 0.872 |
| per-slot object_class (subject matter) | 0.608 | **0.622** |
| per-slot target_class (direct object) | **0.625** | 0.604 |
| target_class strict / lenient (article mean; 56 알릴 사항 slots accept record or act) | 0.659 / 0.665 | **0.665** / **0.678** |
| addressee / object / target name F1 | **0.77** / 0.33 / 0.44 | 0.76 / **0.38** / **0.49** |
| derived article / paragraph category | **0.827** / 0.763 | 0.815 / **0.765** |
| per-slot kind | **0.974** | 0.967 |
| ref_f1 | **0.976** | 0.894 |

Splitting the object axis raised object_class from 0.47 / 0.55 to 0.61 / 0.62. Remaining target misses: 알릴 사항·공개 내용 labeled record in gold, act by the models (23 / 34 slots); delegated matter (…의 방법·절차) proceeding in gold, rule by the models (16 / 15). Role misses are unchanged in kind (supervision / conduct vs procedure, 제3조 principles as conduct).

Prompts 9b6b56b (ir v3: per-norm role / addressee / object, categories derived; gold/norm_axes.md). Gold: 429 slots with role, to/to_class, obj/obj_class (3c08024); article and paragraph categories derived (paragraph = norm majority, article = paragraph majority, e1be175). Per-slot numbers below are over all 429 slots; the rest are per-article means.

| metric | Sonnet | Haiku |
|---|---|---|
| per-slot role | **0.776** | 0.746 |
| ir slot_role strict / lenient / model top-2 (article mean) | **0.785** / **0.857** / 0.809 | 0.768 / 0.846 / **0.819** |
| per-slot addressee_class | **0.930** | 0.886 |
| per-slot object_class | 0.466 | **0.548** |
| addressee F1 / object F1 (normalized names) | **0.793** / **0.271** | 0.759 / 0.237 |
| derived article category / paragraph category | **0.864** / 0.761 | 0.840 / **0.766** |
| per-slot kind | **0.979** | 0.977 |
| ref_f1 | **0.967** | 0.930 |
| slot / schema / lang errors | 0 / 1 / 0 | 0 / 0 / 0 |

Role misses are mostly conduct ↔ procedure (17 / 19 slots), steps inside supervision articles read as procedure or conduct (24 / 23), and the 제3조 principles read as conduct (12 / 11). object_class is the weakest axis: models take the verb's immediate object (통지 → record, 동의 → act) while the gold took the article's subject matter (개인정보, the body). The object definition needs tightening before it is worth scoring. Free-text object names barely match (F1 0.24–0.27), as expected without a normalization list.

Prompts 893ac58 (category v2: article role only, 14 values; kind rules for permission vs power and 신분보장; slots b74c930, 429 gold slots). Gold ambiguous: 8/81 categories, 18/429 kinds. Scores below use the gold after Isaac's category decisions (2026-12-09: 제7조의11·제42조·제22조·제28조의3 → procedure, 제31조 → organization, 시행령 제17조의2 → procedure, 시행령 제33조 → definition):

| metric | Sonnet | Haiku |
|---|---|---|
| ir category strict / lenient / model top-2 | 0.864 / 0.889 / 0.938 | **0.926** / **0.963** / **0.988** |
| ir category acc when the model was confident / ambiguous | 0.941 (68) / 0.462 (13) | 0.938 (80) / 0 (1) |
| ir per-slot kind strict / lenient | 0.956 / 0.960 | **0.963** / **0.965** |
| ir norm_kind_f1 | 0.947 | **0.952** |
| ir ref_f1 | **0.926** | 0.826 |
| slot / schema / lang errors | 0 / 0 / 0 | 0 / 0 / 0 |

With v2, Haiku's strict category accuracy went from 0.79 (v1) to 0.93. Remaining misses are role borderlines both models agree on (제척·기피·회피, 보호책임자 지정): Isaac decided them against the models' choice. Many of these articles mix roles by paragraph, hence `category_parts` below. Sonnet's own low-margin answers are where it misses (0.31 accuracy on its ambiguous items), so its scores are informative; Haiku is almost never unsure.

Category v1 (old 23-value enum, superseded by v2; re-run pending). Prompts c86c634 (category meanings and examples in the prompt, top-2 scores `cs`/`cat2`, `k2`/`ks`; slots 75db70e, 455 gold slots). Strict = top-1 must equal gold; lenient = either gold label counts when gold is ambiguous (22/81 categories, 23/455 kinds):

| metric | Sonnet | Haiku |
|---|---|---|
| ir category strict / lenient / model top-2 | **0.827** / 0.914 / 0.951 | 0.790 / **0.938** / 0.951 |
| ir category acc when the model was confident / ambiguous | 0.882 (68) / 0.538 (13) | 0.811 (74) / 0.571 (7) |
| ir per-slot kind strict / lenient | **0.976** / **0.985** | 0.956 / 0.962 |
| ir norm_kind_f1 | **0.972** | 0.941 |
| ir ref_f1 | **0.937** | 0.879 |
| slot / schema / lang errors | 0 / 0 / 0 | 0 / 0 / 0 |

Category: 11 of Sonnet's 14 strict misses are gold-ambiguous articles where the model's top-1 is gold's runner-up (organization↔power, state_duty↔power/obligation, procedure↔obligation/organization). Giving the prompt category definitions raised Sonnet strict category from 0.753 to 0.827. Models flag fewer items as ambiguous than the gold does (Sonnet 13, Haiku 7, gold 22), so their own margins catch only part of the taxonomy problem.

Earlier, prompts dd7a5c1 (no category definitions in the prompt):

Prompts dd7a5c1 (coordinated predicates split into slots, one slot per list item, demonstratives resolved, exc_logic; gold relabeled a4a31ac, 376 slots). ir re-run; classify/refcheck carried over from 7391aaa (prompts unchanged):

| metric | Sonnet | Haiku | Sonnet 7391aaa | Haiku 7391aaa | Haiku f44da9a |
|---|---|---|---|---|---|
| ir per-slot kind acc | 0.955 | **0.968** | 0.963 | 0.954 | 0.851 |
| ir norm_kind_f1 | **0.974** | 0.966 | 0.960 | 0.951 | 0.841 |
| ir category_acc | 0.753 | **0.778** | 0.840 | 0.753 | 0.815 |
| ir ref_f1 (article level) | **0.924** | 0.822 | 0.962 | 0.923 | 0.878 |
| ir slot-id errors (articles) | 9/81 | 9/81 | 0 | 0 | 0 |
| ir schema_err / lang_mix | 0 / 0 | 0 / 0 | 0 / 0 | 0 / 0 | 0 / 0 |
| classify category_acc | **0.802** | 0.728 | 0.802 | 0.728 | 0.716 |
| refcheck (n=1 after the extractor fix) | 1/1 | 1/1 | 1/1 | 1/1 | 7/8 targets (n=8) |

Slot-id errors: one batch of 9 articles per model wrote unit IDs (L….P1) instead of N1…Nk in `slot`; counts and order matched, so per-slot kind is scored by position. Category accuracy on ir is noisy (±1 article ≈ 0.012) and the category taxonomy itself is under review (see disagreement analysis).

Caveat: the kind conventions were written by the same labeler who made the gold, then put into the prompt, so the jump from 0.85 to 0.95 partly measures prompt–gold alignment rather than reading skill. Human review of the gold (viewer/review) is what makes these numbers independent. Remaining misses are mostly borderline permission/power and power/constitutive calls. Category is the weakest field for both models.

---

## 한국어 요약

- 개인정보 보호법 48조(bench 기본 표본), 시행령 16조, 국가배상법 17조 전부 = 81조, 규범 328개. 국가배상법은 국가책임·준용·간주·절차 위주라 문체가 달라서 골랐다.
- Claude Opus 가 legalize-kr 원문을 읽고 라벨했다 (`labeler: claude-opus`, `reviewed: false`). 사람이 검토하면 줄마다 `reviewed: true` 로.
- 규범 개수는 코드 슬롯(`lawlean/corpus/slots.py`)이 정하고 정답은 슬롯마다 하나다. slots.py 가 바뀌면 `python gold/build_gold.py --out OUT` 를 다시 돌린다 (안 맞는 줄은 labeled=false).
- 위 "라벨 규칙" 1–9 는 프롬프트에 아직 없는 판단 기준이다. 특히 서술형 "~한다"(권한 배분·기속행위·효과 발생)를 어떻게 나눌지가 모델 간 불일치의 대부분이다.
- 기준선 (프롬프트 7391aaa): 슬롯별 종류 정확도 Sonnet 0.963 / Haiku 0.954 (예전 프롬프트 Haiku 0.851), 조문 분류 0.84 / 0.75, 참조 F1 0.96 / 0.92, classify 0.80 / 0.73, 스키마·언어 오류 0. 라벨 규칙을 정답 작성자가 만들어 프롬프트에 넣었으므로 사람 검토 전까지는 일치도 성격이 섞여 있다.
