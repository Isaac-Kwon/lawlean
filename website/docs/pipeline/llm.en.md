# Stage 4: LLM tasks

`scripts/04_llm_batch.py --out out --task {classify|refcheck|ir|lean} [--law …] [--all] [--articles A15,A17_2]`

## Tasks

| Task | Input | Output | Targets | thinking default |
|---|---|---|---|:-:|
| `classify` | packet | article category, Lean readiness, actors, open-textured concepts | every article | off |
| `refcheck` | packet + references to check | actual target ID for each reference, broken or not | articles with ambiguous/broken refs | on |
| `ir` | packet | norm intermediate representation (IR) | articles selected from classification | on |
| `lean` | IR + list of existing names | draft Lean 4 declarations | articles with an IR | on |

`lean_readiness` values from `classify`: `ready` (can be formalized now), `needs_vocab` (a primitive must be decided for a key concept first), `needs_human` (interpretations diverge or references are broken), `skip` (purpose, effective date, deleted, …).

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

`article_packet()` in `lawlean/store.py` builds one per article: the law, location and full article (with unit IDs) + defined terms used and their definitions + extracted references and the opening text of each target + delegation targets + back-references from subordinate laws. Use `--dry-run` to see the actual prompts (saved to `llm/_dry/`, no server call).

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

## Running Ollama

| Setting | Value |
|---|---|
| Server | `OLLAMA_HOST=http://<tailscale name or 100.x>:11434` (or `--host`). The server must bind `OLLAMA_HOST=0.0.0.0` to be reachable over Tailscale |
| Model | `LAWLEAN_MODEL=qwen4:latest` (default, or `--model`) |
| Structured output | JSON Schema passed in `format` (Ollama 0.5+), temperature 0 |
| Concurrency | `--workers` at most the server's `OLLAMA_NUM_PARALLEL` |
| Context | `LAWLEAN_NUM_CTX` defaults to 16k (`--num-ctx`). Penalty/fine articles can produce packets over 8k tokens |
| thinking | override with `--think on/off`. The thinking text is not stored, only the final JSON |
| Resume | results appended per law to jsonl; succeeded keys skipped on re-run |

We plan to compare thinking on/off for accuracy and speed on the pilot laws and reset the defaults.
