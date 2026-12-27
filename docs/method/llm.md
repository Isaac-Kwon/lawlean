# LLM tasks

Section numbers (§) follow the index in [INSTRUCTIONS.md](../../INSTRUCTIONS.md).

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
`article_packet()` in `lawlean/llm/store.py` builds one per article. It contains:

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

**Segmentation is decided by code, not by the model** (`lawlean/corpus/slots.py`): every sentence ending in "…다." is one slot, except provisos ("다만", attached to the previous slot as exceptions), the substitution sentence after 준용, list headers ("다음과 같다") and deleted units; 호/목 that are conditions are not slots; in sanction lists ("다음 각 호의 어느 하나에 해당하는 자") every 호 is a slot. Coordinated predicates in one sentence ("대표하고, … 주재하며, … 총괄한다") are separate slots that share the subject and common conditions, and lists of matters/duties ("다음 각 호의 사항·사무·업무 …") get one slot per 호. The packet lists the slots and the model returns exactly one norm per slot. This removed most run-to-run disagreement (1 vs 5 vs 10 norms for the same article).
조문을 몇 개의 규범으로 나눌지는 코드가 정한다 (문장 = 슬롯, 단서·준용 치환·목록 머리말 제외, 벌칙 목록은 호마다).

**Compact answer format:** the model answers with short keys (`subj`, `act`, `cond`, `exc`, `pen`, `viol`, `defs`, `deleg`, `ot`, `prim`), omits empty fields, and refers to a whole 호/목 condition by its unit ID only. `lawlean/llm/irfmt.py` expands this into the full format above before it is stored, so the lean task and the viewer are unchanged. Output tokens dominate run time, so this is the main speed lever. `issues` gets `slot_mismatch` and `slots_ok=false` when the model did not follow the slots.

**Norm-level axes (v3, 2026-12-09, `gold/norm_axes.md`):** the unit of analysis is the norm slot. Each norm carries `role` (18 values: purpose, principle, definition, scope, establishment, composition, competence, conduct, entitlement, liability, procedure, supervision, sanction_criminal, sanction_admin, delegation, transitional, effective_date, other), `kind`, `addressee` + `addressee_class` (12 classes) `object` + `object_class` (9 classes: the subject matter the norm regulates) and `target` + `target_class` (the verb's direct object; 9 classes + person), each with an optional runner-up and scores. The model no longer labels the article: `lawlean/categories.derive_categories` aggregates article and paragraph categories (role → v2 group; paragraph = norm majority, article = paragraph majority, ties → first; delegation-only paragraphs take the group of what they delegate) and keeps a `role_profile`. The bench scores per-slot role / kind / addressee_class / object_class (strict, lenient, top-2) and F1 for addressee and object names.
규범마다 역할·성격·수범자·대상 4축, 조문·항 카테고리는 집계값.

**Category = the article's role (v2, 2026-12-09)** (`lawlean/llm/categories.py`): purpose, definition, principle, scope, substantive, procedure, organization, supervision, sanction_criminal, sanction_admin, transitional, effective_date, deleted, other. What a norm *is* (obligation, prohibition, permission, power, right, deeming …) is the per-norm `kind`, not the category. Older results with v1 categories (obligation, power, state_duty, special_rule, deeming …) are converted on load (`convert_v1`, original kept as `category_v1`). The model also gives top-2 scores (`cat2`, `cs`; per norm `k2`, `ks`); items whose two scores are within 0.2, or whose best score is below 0.5, are flagged ambiguous.
category 는 조문의 역할, 규범의 성격은 kind.
Articles whose paragraphs play different roles (제31조: organization + substantive + procedure) also get `parts` = [{units:["P1","P2"], category, cat2, cs}] covering every paragraph exactly once, expanded to `category_parts` with full unit IDs; `category` stays the main role. The bench scores `para_category_acc` (each paragraph's category, strict and lenient).
항마다 역할이 다르면 parts 로 항별 category.

Conditions are an atom list plus a logic string rather than a recursive tree, because **local models' structured output (grammars) handles recursive schemas poorly [assumption]**. The logic string is checked by a parser before stage 5 (TODO).

### 4.4 Running the LLM / 서버 운용
- **Connection:** `OLLAMA_HOST=http://<tailscale name or 100.x>:11434`, `LAWLEAN_MODEL=qwen4:latest` (default). The server must bind `OLLAMA_HOST=0.0.0.0` to be reachable over Tailscale. For vLLM/SGLang set `LAWLEAN_BACKEND=openai` (see `server/README.md`).
- **OpenRouter:** `LAWLEAN_BACKEND=openrouter OPENROUTER_API_KEY=sk-or-… LAWLEAN_MODEL=<slug, e.g. anthropic/claude-haiku-5.5>`. Optional provider routing as JSON: `LAWLEAN_OPENROUTER_PROVIDER='{"order":["anthropic"],"allow_fallbacks":false}'`. Schema requests add `require_parameters: true` so only providers with structured outputs are used. Reported cost, cached and reasoning tokens go to `runlog/*_summary.md`.
- **Several endpoints (load balancing):** `--backends backends.json` (or `LAWLEAN_BACKENDS`) in 04, 13, 14, sym_trial and bench. Copy `server/backends.example.json`: per endpoint `backend` (ollama/openai/openrouter), `base_url`, `api_key_env`, `model`, `max_concurrency`, `rpm`, `daily`, `weight`. Requests go to the endpoint with the most free capacity; on 429/timeouts the endpoint cools down and the request moves on; daily caps persist in `~/.cache/lawlean/pool_usage.json`. Answers and runlog record endpoint and model (mixed models change results). Top-level `workers` sets the default thread count (omitted: sum of `max_concurrency` of the enabled endpoints that answer); `--workers` overrides it. Details in `lawlean/llm/pool.py`.
- **Claude (Anthropic):** `pip install anthropic`, then `ant auth login` or `ANTHROPIC_API_KEY`; `LAWLEAN_BACKEND=anthropic` (model `claude-haiku-5-5` by default). In 13 the default is Message Batches (half price, results within 24 h): rounds of submit → wait → validate in plan order → resubmit failures with their errors, state in `batch_state.json`, `--resume` collects a batch after a restart. `--sync` sends direct requests (smoke tests); 04/14 use direct requests. The system prompt and task instructions are one cached block. The estimate is printed before each submission; `--budget-usd` optionally caps it. Cost (from usage) goes to runlog.
- **Live dashboard:** 13, 04 and 14 show a full-screen view in a terminal: overall progress bar, ETA, accept rate, one row per endpoint (state incl. cooldown countdown and daily cap, in flight, ok/fail, req/min, tok/s, last error) and a log pane. Off with `--no-tui`, `-q`, `LAWLEAN_TUI=0`, or when output is not a terminal (then the usual progress lines). Ctrl-C works as before.
- **Ranked choices:** where the answer is a pick from a fixed list (classify, refcheck, conflict, holding, sym axes, judge scores) the model gives up to three choices with probabilities; the field keeps the first, so results downstream are unchanged, and `<field>_ranked` holds the list ([contract](../contracts/ranked.md)). A stated probability of a model is an ordering, not a calibrated figure, until it is measured against labels. `04 --task refcheck --review-list` and `06_conflicts.py report` can sort by p or by the margin p1 - p2 (`--sort`).
- **Structured output:** a JSON Schema is passed as `format` (Ollama 0.5+) or `response_format` (OpenAI-compatible). Temperature is 0.
- **Concurrency and context:** keep `--workers` at or below the server's `OLLAMA_NUM_PARALLEL`. num_ctx is set per law from its longest prompt (16k/32k/64k buckets, `LAWLEAN_NUM_CTX_MIN/MAX`), constant within a law so the model is not reloaded and the shared prompt prefix stays cached; `--num-ctx` forces one value.
- **Results:** appended to a per-law jsonl. Keys that succeeded are skipped on rerun, so runs can resume.
- **Thinking:** qwen4 supports it. Defaults are off for classify (throughput) and on for refcheck/ir/lean/conflict (accuracy); override with `--think on/off`. For haiku no thinking setting is sent (the model's default) unless `--think` is given. Only the final JSON is stored, not the thinking. Measure on pilot laws with `scripts/bench_llm.py` (speed and accuracy) and revisit the defaults **[assumption]**.
