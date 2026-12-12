# 4단계: LLM 작업

`scripts/04_llm_batch.py --out out --task {classify|refcheck|ir|lean|holding} [--corpus law|admrule|ordinance|precedent] [--law …] [--all] [--articles A15,A17_2] [--shard i/n]`

## 작업 종류

| 작업 | 입력 | 출력 | 대상 | thinking 기본값 |
|---|---|---|---|:-:|
| `classify` | packet | 조문 분류, Lean 준비도, 행위자, 불확정 개념 | 모든 조문 | off |
| `refcheck` | packet + 검토 대상 참조 | 각 참조의 실제 대상 ID, broken 여부 | 애매·깨진 참조가 있는 조문 | on |
| `ir` | packet | 규범 중간표현 (IR) | 분류 결과로 고른 조문 | on |
| `lean` | IR + 기존 이름 목록 | Lean 4 선언 초안 | IR 이 있는 조문 | on |
| `conflict` | 충돌 후보 (두 조문, 규칙 기반 예비 판정, 관련 판례) | 분류·해소·반례 | `06_conflicts.py collect` 의 후보 | on |
| `holding` | 판시사항 + 판결요지 + 해소된 참조조문 | 조문 해석 (아래) | 판례 (`--corpus precedent`) | on |

`classify` 의 `lean_readiness` 값: `ready` (바로 형식화 가능), `needs_vocab` (핵심 개념의 primitive 결정이 먼저 필요), `needs_human` (해석이 갈리거나 참조가 깨짐), `skip` (목적·시행일·삭제 등).

## 전체 코퍼스 실행

- `--all --corpus law` 는 `law_order.json` 의 의존 순서(참조 대상 먼저)로 돕니다. 순환 SCC 안은 순서 무관.
- 서버가 여러 대면 `--shard i/n` 으로 문서를 나눈다 (서버 두 대면 `0/2`, `1/2`).
- 결과는 문서별 jsonl 에 append, 성공한 key 는 재실행 시 건너뜁니다. 진행률은 `llm/{task}/_progress.json`.
- `scripts/run_llm_all.sh OUT [SHARD]` 가 표준 순서로 돌립니다: 법령 classify → refcheck → ir → lean, 판례 holding, 행정규칙·자치법규 classify.
- 행정규칙·자치법규는 같은 classify/ir/lean 작업을 쓰고, packet 머리에 문서 종류·발령기관이 붙습니다. Lean 네임스페이스은 `Lawlean.R{ID}` / `Lawlean.O{ID}`, `tier` 필수.
- 규모 *[추정: 조당 5초·4 workers]*: 법령 20.8만 조 × (classify+ir+lean) ≈ 10일, 판례 holding 12.5만 건 ≈ 2일. 자치법규 IR(조 229만)은 classify 결과로 대상을 줄인 뒤 결정합니다. 서버 실측은 [bench_llm](bench.md) 으로.

## 판례 해석 (`holding`) {#holding}

판례는 새 규범이 아니라 기존 조문, 특히 불확정 개념의 의미를 정하는 근거이다 (`prompts/task_holding.md`). 판시사항 `[n]` 마다 다음을 뽑습니다.

| 필드 | 뜻 |
|---|---|
| `source` | `J….H{n}` |
| `articles` | 해석 대상 조문. 해소된 참조조문에서만 고름 (옛 판본 `L…@MST…` 그대로) |
| `concept` | 해석 대상 개념, 조문 원문 표현 그대로 ("정당한 사유", "업무상 과실") |
| `rule_type` | `sufficient` · `necessary` · `not_sufficient` · `definition` · `procedural` · `other` |
| `facts`, `conclusion` | 판결요지 원문에서 짧게 잘라 씀. 지어내지 않음 |
| `generalizable` | 사안 특유 판단이면 false |
| `threshold` | 시간·양 기준이 드러나면 ("7일이 지나 통지한 것은 지체 없이 한 것이 아니다") `{phrase, bound, value, unit}` |

이 결과가 Lean 의 `Interpretation`, `ThresholdBound` 로 옮겨진다 → [불확정 개념과 판례](../lean/open-texture.md).

## 기초 지침 (`prompts/system_base.md`)

모든 작업에 공통으로 들어가는 시스템 프롬프트입니다. 요지는 다음 여섯 가지입니다.

1. **원문 우선** — 판례·학설·상식으로 보충하지 않습니다. 보충이 필요하면 `issues` 에 적습니다.
2. **ID 그대로** — 입력에 있는 ID 만 씁니다. 새 ID 를 만들지 않습니다.
3. **참조는 [참조] 목록에서** — 목록이 틀렸으면 고친 값을 쓰고 `issues` 에 "참조수정: 표면 → 새 ID (이유)" 로 남깁니다.
4. **정의어는 정의대로** — 일상 의미가 아니라 법령의 정의를 따릅니다.
5. **모름은 모름으로** — 확신이 없으면 `confidence` 를 낮춥니다.
6. **JSON 스키마만 출력**.

??? abstract "전문 보기 — prompts/system_base.md"
    ```markdown
    --8<-- "prompts/system_base.md"
    ```

## 문체 → 양태 대응표

| 문체 | 양태 | Lean |
|---|---|---|
| ~하여야 한다 | 의무 | `.obligation` |
| ~하여서는 아니 된다 / ~하지 못한다 | 금지 | `.prohibition` |
| ~할 수 있다 (사인) | 허용 | `.permission` |
| ~할 수 있다 (행정청·기관) | 권한 | `.power` |
| ~할 권리를 가진다 | 권리 | `.right` |
| ~로 본다 | 간주 (반증 불가) | `.deeming` |
| ~로 추정한다 | 추정 (반증 가능) | `.presumption` |
| ~를 둔다 | 설치·구성 | `.constitutive` |
| 목적·기본이념·책무 | 선언 | `.declaration` |
| 다만, ~그러하지 아니하다 | 예외 | `Norm.exc` |
| ~에도 불구하고 | 배제 특칙 | `Norm.overrides` |
| 다음 각 호의 어느 하나 / 모두 | OR / AND | `∨` / `∧` |
| 대통령령으로 정하는 X | 위임 | `Delegated` |
| ~를 준용한다 | 준용 | 대상 규범 복제 + 읽기 변경 |
| ~에 처한다 / 과태료를 부과한다 | 제재 | `Sanction` |

## 입력 패킷 (packet)

`lawlean/llm/store.py` 의 `article_packet()` 이 조문 하나에 대해 만듭니다: 법령·위치·조문 전체(단위 ID 포함) + 쓰인 정의어와 정의문 + 추출된 참조와 대상 본문 앞부분 + 위임 대상 + 하위법령의 역참조. 법령 packet 에는 그 조문을 참조조문으로 든 판례의 판시사항 앞부분(`[판례]` 섹션)도 붙습니다. 실제 프롬프트는 `--dry-run` 으로 확인할 수 있다 (`llm/_dry/` 에 저장, 서버 호출 없음).

## IR 스키마 (`prompts/schemas/ir.json`)

조문 하나 → 다음 필드:

- `norms[]`: `source`, `kind`, `subject`, `conditions[c1..]`, `condition_logic` (예: `"c1 ∧ (c2 ∨ c3)"`), `action`, `exceptions`, `overrides`, `refs`, `sanction`, `confidence`
- `definitions[]`: `term`, `genus` (상위 개념), `differentia` (구별 조건)
- `delegations[]`, `open_texture[]`, `primitives[]`, `issues[]`

조건을 재귀 트리 대신 "원자 목록 + 논리식 문자열" 로 둔 것은, 로컬 모델의 구조화 출력(grammar)이 재귀 스키마에 약하다는 판단 *[추정]* 때문입니다. 논리식은 5단계 전에 파서로 검증한다 (v0.2 예정).

??? abstract "스키마 전문 — prompts/schemas/ir.json"
    ```json
    --8<-- "prompts/schemas/ir.json"
    ```

## LLM 서버·클라이언트 설정

클라이언트(`lawlean/llm/ollama.py`)는 Ollama API 와 OpenAI 호환 API(vLLM, SGLang) 를 모두 씁니다. 서버 튜닝과 측정은 [LLM 속도와 정확도](bench.md) 에 있습니다.

| 설정 | 값 |
|---|---|
| 백엔드 | `LAWLEAN_BACKEND=ollama` (기본) 또는 vLLM/SGLang 용 `openai` (`--backend`). 필요하면 `OPENAI_API_KEY` |
| 서버 주소 | `OLLAMA_HOST=http://<tailscale 이름 또는 100.x>:11434` (또는 `--host`). 서버 쪽은 `OLLAMA_HOST=0.0.0.0` 으로 바인딩해야 Tailscale 로 접근 가능 |
| 모델 | `LAWLEAN_MODEL=qwen4:latest` (기본값, 또는 `--model`) |
| 구조화 출력 | `format` 에 JSON Schema 를 넘김 (Ollama 0.5+), temperature 0 |
| 동시성 | `--workers` 는 서버의 `OLLAMA_NUM_PARALLEL` 이하 |
| 컨텍스트 길이 | `LAWLEAN_NUM_CTX` 기본 16k (`--num-ctx`). 벌칙·과태료 조는 packet 이 8k 토큰을 넘을 수 있음 |
| 최대 토큰 | `LAWLEAN_MAX_TOKENS` (`--max-tokens`) 로 thinking 폭주 차단, 예: 4096 |
| 타임아웃·keep-alive | `LAWLEAN_TIMEOUT` (기본 600초), `LAWLEAN_KEEP_ALIVE` (기본 30m) |
| thinking | `--think on/off` 로 덮어쓰기. thinking 내용은 저장하지 않고 최종 JSON 만 저장 |
| 재개 | 결과는 법령별 jsonl 에 append, 성공한 key 는 재실행 시 건너뜀 |

전체 실행 전에 [bench_llm](bench.md) 으로 thinking on/off 와 동시 요청 수를 비교해 기본값을 정합니다.
