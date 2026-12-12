# Stage 4: LLM tasks

`scripts/04_llm_batch.py --out out --task {classify|refcheck|ir|lean|holding} [--corpus law|admrule|ordinance|precedent] [--law …] [--all] [--articles A15,A17_2] [--shard i/n]`

## Tasks

| Task | Input | Output | Targets | thinking default |
|---|---|---|---|:-:|
| `classify` | packet | article category, Lean readiness, actors, open-textured concepts | every article | off |
| `refcheck` | packet + references to check | actual target ID for each reference, broken or not | articles with ambiguous/broken refs | on |
| `ir` | packet | norm intermediate representation (IR) | articles selected from classification | on |
| `lean` | IR + list of existing names | draft Lean 4 declarations | articles with an IR | on |
| `conflict` | a conflict candidate (two provisions, rule-based resolution, related decisions) | triage, resolution, counterexample | candidates from `06_conflicts.py collect` | on |
| `holding` | issues decided + summary of judgment + resolved cited provisions | interpretation of provisions (see below) | court decisions (`--corpus precedent`) | on |

`lean_readiness` values from `classify`: `ready` (can be formalized now), `needs_vocab` (a primitive must be decided for a key concept first), `needs_human` (interpretations diverge or references are broken), `skip` (purpose, effective date, deleted, …).

## Running the whole corpus

- `--all --corpus law` walks laws in the dependency order of `law_order.json` (targets first). Inside a cycle (SCC) the order does not matter.
- With several servers, split the documents with `--shard i/n` (e.g. `0/2` and `1/2` on two servers).
- Results are appended to one jsonl per document and succeeded keys are skipped on re-runs. Progress is written to `llm/{task}/_progress.json`.
- `scripts/run_llm_all.sh OUT [SHARD]` runs the standard order: statutes classify → refcheck → ir → lean, then decision holdings, then classify for administrative rules and ordinances.
- Administrative rules and ordinances use the same classify/ir/lean tasks; the packet starts with the document type and issuing body, the Lean namespace is `Lawlean.R{ID}` / `Lawlean.O{ID}`, and `tier` is required.
- Scale *[assumption: 5 s per article, 4 workers]*: 208k statute articles × (classify + ir + lean) ≈ 10 days; 125k decision holdings ≈ 2 days. IR for ordinances (2.29M articles) should be decided after classify narrows the targets. Measure your own server with [bench_llm](bench.md).

## Case-law holdings (`holding`) {#holding}

Decisions are not new norms; they fix the meaning of existing provisions, especially open-textured concepts (`prompts/task_holding.md`). For each `[n]` of the issues decided, the model returns:

| Field | Meaning |
|---|---|
| `source` | `J….H{n}` |
| `articles` | provisions interpreted, chosen only from the resolved 참조조문 (former editions `L…@MST…` kept as is) |
| `concept` | the concept interpreted, in the provision's own words ("정당한 사유", "업무상 과실") |
| `rule_type` | `sufficient` · `necessary` · `not_sufficient` · `definition` · `procedural` · `other` |
| `facts`, `conclusion` | short excerpts from the summary of judgment, never paraphrased |
| `generalizable` | false if the judgment is specific to the case |
| `threshold` | when a time/amount bound appears ("notice after 7 days is not 'without delay'"): `{phrase, bound, value, unit}` |

These feed `Interpretation` and `ThresholdBound` in Lean → [Open texture & case law](../lean/open-texture.md).

## Base instructions (`prompts/system_base.md`)

The system prompt shared by every task (written in Korean, since the input is Korean). Its six rules:

1. **Text first**: never fill gaps from case law, doctrine or common sense; put what is missing in `issues`.
2. **IDs as given**: use only IDs present in the input; never invent one.
3. **Pick references from the [참조] (references) list**: if the list is wrong, use the corrected value and log "참조수정: surface → new ID (reason)" in `issues`.
4. **Defined terms as defined**: follow the law's definition, not everyday meaning.
5. **Unknown is unknown**: lower `confidence` when unsure.
6. **Output only the JSON schema**.

??? abstract "Full text — prompts/system_base.md (Korean)"
    ```markdown
    --8<-- "prompts/system_base.md"
    ```

## Drafting style → modality

| Korean wording | Modality | Lean |
|---|---|---|
| ~하여야 한다 (shall) | obligation | `.obligation` |
| ~하여서는 아니 된다 / ~하지 못한다 (shall not) | prohibition | `.prohibition` |
| ~할 수 있다 (may; private party) | permission | `.permission` |
| ~할 수 있다 (may; agency or body) | power | `.power` |
| ~할 권리를 가진다 (has the right to) | right | `.right` |
| ~로 본다 (is deemed) | deeming (irrebuttable) | `.deeming` |
| ~로 추정한다 (is presumed) | presumption (rebuttable) | `.presumption` |
| ~를 둔다 (there shall be established) | constitutive | `.constitutive` |
| purpose, principles, general duties | declaration | `.declaration` |
| 다만, ~그러하지 아니하다 (provided that … this shall not apply) | exception | `Norm.exc` |
| ~에도 불구하고 (notwithstanding) | overriding special rule | `Norm.overrides` |
| 다음 각 호의 어느 하나 / 모두 (any / all of the following) | OR / AND | `∨` / `∧` |
| 대통령령으로 정하는 X (X prescribed by Presidential Decree) | delegation | `Delegated` |
| ~를 준용한다 (applies *mutatis mutandis*) | *mutatis mutandis* | copy target norm + reading changes |
| ~에 처한다 / 과태료를 부과한다 (shall be punished / fined) | sanction | `Sanction` |

## Input packet

`article_packet()` in `lawlean/llm/store.py` builds one per article: the law, location and full article (with unit IDs) + defined terms used and their definitions + extracted references and the opening text of each target + delegation targets + back-references from subordinate laws. Statute packets also carry a `[판례]` (case law) section: the opening of the holdings of decisions that cite the article. Use `--dry-run` to see the actual prompts (saved to `llm/_dry/`, no server call).

## IR schema (`prompts/schemas/ir.json`)

One article → these fields:

- `norms[]`: `source`, `kind`, `subject`, `conditions[c1..]`, `condition_logic` (e.g. `"c1 ∧ (c2 ∨ c3)"`), `action`, `exceptions`, `overrides`, `refs`, `sanction`, `confidence`
- `definitions[]`: `term`, `genus`, `differentia`
- `delegations[]`, `open_texture[]`, `primitives[]`, `issues[]`

Conditions are an "atom list + formula string" instead of a recursive tree because local models' structured output (grammars) seems weak on recursive schemas *[assumption]*. The formula is to be parsed and checked before stage 5.

??? abstract "Full schema — prompts/schemas/ir.json"
    ```json
    --8<-- "prompts/schemas/ir.json"
    ```

## LLM server and client settings

The client (`lawlean/llm/ollama.py`) speaks either the Ollama API or an OpenAI-compatible API (vLLM, SGLang). Server tuning and measurements are on [LLM speed & accuracy](bench.md).

| Setting | Value |
|---|---|
| Backend | `LAWLEAN_BACKEND=ollama` (default) or `openai` for vLLM/SGLang (`--backend`); `OPENAI_API_KEY` if the server needs one |
| Server | `OLLAMA_HOST=http://<tailscale name or 100.x>:11434` (or `--host`). The server must bind `OLLAMA_HOST=0.0.0.0` to be reachable over Tailscale |
| Model | `LAWLEAN_MODEL=qwen4:latest` (default, or `--model`) |
| Structured output | JSON Schema passed in `format` (Ollama 0.5+), temperature 0 |
| Concurrency | `--workers` at most the server's `OLLAMA_NUM_PARALLEL` |
| Context | `LAWLEAN_NUM_CTX` defaults to 16k (`--num-ctx`). Penalty/fine articles can produce packets over 8k tokens |
| Max tokens | `LAWLEAN_MAX_TOKENS` (`--max-tokens`) caps runaway thinking, e.g. 4096 |
| Timeout, keep-alive | `LAWLEAN_TIMEOUT` (default 600 s), `LAWLEAN_KEEP_ALIVE` (default 30m) |
| thinking | override with `--think on/off`. The thinking text is not stored, only the final JSON |
| Resume | results appended per law to jsonl; succeeded keys skipped on re-run |

Compare thinking on/off and concurrency levels with [bench_llm](bench.md) before choosing defaults for the full run.
