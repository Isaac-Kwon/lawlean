# Lawlean 기초 지침 v0.1 — 한국 법령을 Lean 4 로 형식화하는 방법론

작성 2026-12-09. 입력 데이터: [legalize-kr/legalize-kr](https://github.com/legalize-kr/legalize-kr) (5,786개 법령 파일, 현행본).
표기: **[추정]** = 데이터로 확인하지 못한 가정, **[결정 필요]** = 사람이 정해야 할 사항.

---

## 0. 한 줄 요약

> 법령 텍스트 → (규칙) 열거·ID → (규칙) 참조·정의어 관계도 → (규칙) 정합성 분석
> → (LLM) 분류 → (LLM) 중간표현 IR → (LLM) Lean 선언 → (Lean) 컴파일·충돌 검사 → 사람 검토

LLM 은 **규칙으로 풀 수 없는 부분만** 맡긴다. ID, 구조, 참조 해소, 정의어 범위는 모두 결정적(재현 가능) 스크립트로 먼저 만들고, LLM 에는 그 결과를 "입력 묶음(packet)" 으로 준다. 이렇게 해야 qwen 계열 로컬 모델이 틀려도 어디서 틀렸는지 추적할 수 있다.

---

## 1. 단계별 파이프라인

| 단계 | 스크립트 | LLM | 산출물 | 비고 |
|---|---|---|---|---|
| 1 열거 | `01_enumerate.py` | ✗ | `laws.jsonl`, `units.jsonl`, `parsed/` | 전체 1분 |
| 2 관계도 | `02_build_graph.py` | ✗ | `edges.jsonl`, `terms.jsonl`, `term_uses.jsonl`, `law_order.json`, `article_order/` | 전체 1분 |
| 3 정합성 분석 | `03_analyses.py` | ✗ | `analysis/*.csv`, `summary.md` | 20초 |
| 4a 분류 | `04_llm_batch.py --task classify` | ✓ | `llm/classify/` | 조문당 1회 |
| 4b 참조 확정 | `04_llm_batch.py --task refcheck` | ✓ | `llm/refcheck/` | 애매·깨진 참조가 있는 조문만 |
| 4c IR | `04_llm_batch.py --task ir` | ✓ | `llm/ir/` | 핵심 단계 |
| 4d Lean 초안 | `04_llm_batch.py --task lean` | ✓ | `llm/lean/` | IR 만 입력 |
| 5 컴파일 | `05_lean_check.py` | ✗ | `lean/Lawlean/Gen/*.lean`, `llm/lean_errors/` | 오류를 4d 로 되먹임 |
| 1b 확장 열거 | `01b_enumerate_ext.py --corpus admrule/ordinance/precedent` | ✗ | `docs_*.jsonl`, `units_*.jsonl` | §10 |
| 2a 약칭표 | `02a_alias_table.py` | ✗ | `aliases_global.json` | "보조금법" 같은 약칭 |
| 2b 확장 관계도 | `02b_ext_graph.py` | ✗ | `edges_admrule/ordinance.jsonl` | 지자체 범위 이름 해소 |
| 2c 판례 관계도 | `02c_precedent_graph.py` | ✗ | `edges_precedent.jsonl`, `versions/` | 옛 판본 지연 생성 |
| 3b/3c 확장 분석 | `03b_ext_analyses.py`, `03c_open_texture.py` | ✗ | `analysis_ext/`, `open_texture/` | §6, §5.6 |
| 4e 판례 해석 | `04_llm_batch.py --task holding --corpus precedent` | ✓ | `llm/holding/` | §5.7 |
| 6 검토 | (사람) | | primitive·axiom·open texture 목록 | |

전체 법령에 4a 를 돌리기 전에 **시범 법령 3~5개로 4a~5 를 끝까지** 돌려 IR 스키마를 고정하는 것을 권장한다 (§8).

---

## 2. 1단계: 열거와 ID

### 2.1 원본 구조 (legalize-kr, 2026-12 관찰)
- `kr/{법령명(공백제거)}/{법률|시행령|시행규칙|대통령령|○○부령…}.md`, YAML frontmatter 에 `법령ID`, `법령MST`, `법령구분`, `시행일자`, `상태`.
- 구획: `# 제1편`, `## 제1장`, `### 제1절`, `#### 제1관` (# 개수가 아니라 키워드로 판별해야 함 — 편 없는 법은 장이 `##`).
- 조: `##### 제14조의2 (제목)`. 항: `**①**` (16항부터 `**<16>**`). 호: 2칸 들여쓰기 `1\.`/`1의2\.`. 목: 4칸 `가\.`. 그 아래 `1)`, `(1)` 은 목 텍스트에 붙인다.
- `## 부칙` 이후는 개정 이력별 부칙 블록. v0 에서는 관계도에서 제외(§9).
- 같은 디렉터리에 법령ID 가 다른 파일이 있을 수 있다 (`법률(법률).md`). 예: `국회에서의증언ㆍ감정등에관한법률/` 에 1973년 폐지법률과 현행법이 같이 있다 → 이름 해소 시 최신 공포본 우선.

### 2.2 ID 규칙 (불변 키)
```
L{법령ID}                    법령      L001706 = 민법
  .A{조}[_{가지}]            조        L001706.A14_2 = 민법 제14조의2
  .P{항}                     항
  .I{호}[_{가지}]            호        L011357.A2.I1_2 = 개인정보 보호법 제2조제1호의2
  .S{목}[_{가지}]            목(가=1)  L011357.A2.I1.S3 = 제2조제1호다목
```
- 키는 `법령ID` (개정돼도 유지). `법령MST` 는 개정마다 바뀌므로 버전 표시에만 쓴다.
- ASCII 라서 Lean 이름, 파일명, DB 키로 그대로 쓴다. 한글 표기는 `label_ko` 로 따로 둔다.
- 조문 번호가 바뀌는 전부개정이 일어나면 같은 ID 가 다른 내용을 가리킬 수 있다 → 형식화 결과에는 항상 `법령MST` (버전) 를 같이 기록한다. **[결정 필요]** 이력(git 커밋)까지 다룰지.

### 2.3 현재 수치 (2026-12-09 스냅샷)
법령 5,786 / 조 208,178 / 항 422,063 / 호 502,817 / 목 53,484. 파싱 오류 0, 번호 역행·중복 0, 빈 조문 258 (대부분 삭제 조문).

---

## 3. 2단계: 이름·참조 관계도

### 3.1 간선 종류 (`edges.jsonl`)
| kind | 뜻 | 예 |
|---|---|---|
| `ref` | 단위 → 단위 참조 | `제15조제1항제2호`, `「형법」 제283조`, `같은 항 제1호` |
| `delegation` | 하위법령 위임 | `대통령령으로 정하는` → 시행령 법령 uid |
| `mutatis` | 준용 | `…를 준용한다` (대상은 같은 문장의 ref) |
| `attachment` | 별표·별지 서식 | `별표 1`, `별지 제2호서식` |

`via` 는 해소 근거: `ext`(「」), `same_law`(같은 법), `parent`(법/영), `this`(이 법), `internal`, `same_article`, `same_paragraph`, `relative`(전조·전항), `…+list`(나열 이어받기). `ambiguous=true` 와 `dst_missing` 은 4b(refcheck)의 입력이 된다.

### 3.2 해소 규칙 요약 (`lawlean/refs.py`)
1. 「법령명」 → 정규화(공백 제거, `·`→`ㆍ`) 후 제목·원본제목 색인. 같은 이름이 여럿이면 시행 중·최신 공포 우선.
2. `법 제N조` (시행령·시행규칙 안) → 모법, `영 제N조` (시행규칙 안) → 시행령. `「X」(이하 "법"이라 한다)` 같은 약칭 선언도 처리.
3. 빠진 상위 단위 보충: 나열(`제3조, 제5조 및 제7조`, `제15조제1항제2호 또는 제3호`, `부터/까지/내지`, 괄호 `(제3호는 제외한다)`) 이면 직전 참조에서, 아니면 현재 위치에서.
4. `같은 조/같은 항` → 직전 참조 대상 (법령도 이어받음). `같은 법 시행령` → 직전 외부 법령의 시행령.
5. 조문 참조가 아닌 번호 제거: `별지 제N호서식`, `별표 N 제M호`, `같은 표`, `법률 제NNNN호`, `○○협정 제N조`.
6. `「형법」 제2편제30장 … 중 제283조` 처럼 구획 뒤 "중" 으로 이어지는 경우 법령 이어받음.

### 3.3 정의어 (`terms.jsonl`)
- `main`: `"X"란 … 말한다` (정의 조문). 범위: 조 제목에 "정의" 또는 "이 법에서" → 법령 전체, "이 조에서/이 장에서" → 해당 범위.
- `abbr`: `(이하 "X"라 한다)` 약칭. 범위: `이하 이 조에서` 등 명시가 없으면 **그 지점 이후 법령 전체 [추정: 실무 관행]**.
- `delegation_fill`: 시행령의 `"대통령령으로 정하는 기간"이란 …` — 정의가 아니라 **위임 사항을 채우는 문장**. 위임 간선과 짝지어 쓴다.
- `term_uses.jsonl`: 같은 법령 안에서 정의어 문자열이 나타나는 단위 (최장일치). 조사 결합·동음이의는 걸러지지 않음 **[한계]**.

### 3.4 형식화 순서
- `law_order.json`: 법령 간 참조 + 모법 관계로 SCC(강연결요소) 를 묶고 "의존 대상 먼저" 순서로 정렬.
  현재 법령 그래프에는 **2,290개 법령짜리 거대 순환**이 있다 → 법령 단위로 Lean import DAG 를 만들 수 없다는 뜻. 그래서 §5.2 의 **2층 구조**(어휘층/규범층)를 쓴다.
- `article_order/{uid}.json`: 법령 내부 조문 간 ref 로 같은 계산. 정의어 의존은 어휘층에서 먼저 처리하므로 제외.

### 3.5 현재 품질 (전체 코퍼스)
- 참조 781k 중 법령 해소 763k (97.7%). 미해소 18k 의 대부분은 개명·폐지 법령(예: `재생에너지 개발ㆍ이용ㆍ보급 촉진법`), 조약, 저장소에 없는 법령 → `unresolved_names.json` 을 보고 `--aliases` JSON 으로 보강.
- 법령은 해소됐지만 단위가 없는 참조 12k (1.5%): 일부는 실제 입법 오류/개정 누락, 일부는 추출기 한계 → `analysis/broken_refs.csv` → refcheck 대상.

---

## 4. LLM 작업 지침 (프롬프트 = `prompts/`)

`prompts/system_base.md` 가 모든 작업에 공통으로 들어가는 **기초 instruction** 이다. 요지:
1. 원문 우선, 보충 금지. 2. ID 는 입력에 있는 것만. 3. 참조는 [참조] 목록에서 고르고, 고치면 `issues` 에 남긴다. 4. 정의어는 정의대로. 5. 모르면 confidence 를 낮춘다. 6. JSON 스키마만 출력.

### 4.1 한국 법령 문체 → 양태 대응표
| 문체 | 양태 | Lean `Modality` |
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
| ~를 준용한다 | 준용 | 대상 규범 복제 + 읽기 변경 (§5.4) |
| ~에 처한다 / 과태료를 부과한다 | 제재 | `Sanction` |

### 4.2 입력 묶음(packet) 형식
`lawlean/store.py` 의 `article_packet()` 이 조문 하나에 대해 만든다: 법령·위치·조문 전체(단위 ID 포함) + 쓰인 정의어와 정의문 + 추출된 참조와 대상 본문 앞부분 + 위임 대상 + 하위법령의 역참조. `--dry-run` 으로 실제 프롬프트를 확인할 수 있다.

### 4.3 IR 스키마 (`prompts/schemas/ir.json`)
조문 → `norms[]` (source, kind, subject, conditions[c1..], condition_logic "c1 ∧ (c2 ∨ c3)", action, exceptions, overrides, refs, sanction, confidence) + `definitions[]` (term, genus, differentia) + `delegations[]` + `open_texture[]` + `primitives[]` + `issues[]`.
조건을 재귀 트리 대신 "원자 목록 + 논리식 문자열" 로 둔 것은 **로컬 모델의 구조화 출력(grammar) 이 재귀 스키마에 약하다는 판단 [추정]** 때문이다. 논리식은 05 단계 전에 파서로 검증한다 (v0.2 TODO).

### 4.4 Ollama 운용
- `OLLAMA_HOST=http://<tailscale 이름 또는 100.x>:11434`, `LAWLEAN_MODEL=qwen4:latest` (기본값). 서버 쪽은 `OLLAMA_HOST=0.0.0.0` 로 바인딩되어 있어야 Tailscale 로 접근 가능.
- `format` 에 JSON Schema 를 넘겨 구조화 출력을 강제 (Ollama 0.5+). temperature 0.
- `--workers` 는 서버의 `OLLAMA_NUM_PARALLEL` 이하로. `LAWLEAN_NUM_CTX` 기본 16k — 긴 조문(벌칙·과태료 조)은 packet 이 8k 토큰을 넘을 수 있다.
- 결과는 법령별 jsonl 에 append, 성공한 key 는 재실행 시 건너뜀(재개 가능).
- qwen4 는 thinking 을 지원한다 (사용자 확인). 기본값: classify 는 off(처리량 우선), refcheck/ir/lean 은 on(정확도 우선). `--think on/off` 로 덮어쓰기. thinking 내용은 저장하지 않고 최종 JSON 만 저장한다. 시범 법령에서 on/off 정확도·속도를 비교해 기본값을 다시 정할 것 **[추정]**.

---

## 5. Lean 모델링 규약 (`lean/Lawlean/Core.lean`)

### 5.1 기본 타입
- 단일 정렬: `Entity` (사람·기관·정보·물건 전부), 상황 `World`. 정의어와 조건·행위는 모두 `Pred := World → Entity → Prop`.
- `Norm` = {src, kind, subject, cond, act, exc, excRefs, overrides}. `Norm.applies`, `violatedBy`, `licenses`, `Conflict` 제공.
- `Delegated τ`, `Sanction` 은 위임·제재 기록용.
- 예시: `lean/Lawlean/Examples/PIPA_A15.lean` (개인정보 보호법 제2조 일부·제15조제1항을 손으로 옮긴 목표 출력).
- ⚠ 작성 환경에 Lean 이 없어 **컴파일 검증 전**이다. 첫 작업으로 `lake build` 확인 필요.

### 5.2 2층 구조 (거대 순환 대응)
1. **어휘층** `Lawlean/Vocab/L{id}.lean`: 정의어(def), primitive(opaque), 위임 자리표시자. 정의어끼리만 참조. 정의어 의존은 대체로 비순환 **[추정: 순환 정의는 refcheck 로 확인]**.
2. **규범층** `Lawlean/Norms/L{id}.lean`: `Norm` 값. 다른 조문 참조는 상대 조문의 *조건·행위 술어* (어휘층) 를 쓰거나, 규범 자체는 `Uid` 문자열로만 가리킨다 (`excRefs`, `overrides`, `forViolationOf`). 따라서 규범층 파일끼리는 import 하지 않아도 된다.
3. **분석층** `Lawlean/Checks/`: 여러 법령의 규범을 모아 `Conflict` 같은 성질을 진술·증명.

### 5.3 이름
- 규범·조문 단위: ASCII ID 의 법령 뒤 부분 (`namespace Lawlean.L011357`, `def A15.P1 : Norm`).
- 정의어·primitive: 한글 그대로 `«개인정보처리자»` (Lean 4 는 한글을 식별자 글자로 인정하지 않아 «» 필요).
- **[결정 필요]** 한글 식별자 대신 로마자/영문 번역 이름을 쓸지. 현재안은 원문 보존을 우선.

### 5.4 준용·간주·위임
- 준용: 대상 규범을 복제하되 "읽기 변경" (주체·기관명 치환) 을 IR 의 `issues`/notes 에 명시하고 Lean 에서는 `{ base with subject := …, src := "준용한 조문" }` 형태로 만든다.
- 간주: `deeming` 규범은 조건 성립 시 술어를 참으로 *정의*한다 → 어휘층에서 `def` 의 선언(∨ 확장)으로 반영.
- 위임: 하위법령이 형식화되기 전까지 `opaque`. 하위법령의 `delegation_fill` 정의문이 있으면 그 정의로 교체.

### 5.5 금지 사항
- `sorry`, 근거 없는 `axiom`. 새 axiom 은 반드시 primitives 목록 + 사람 승인.
- 불확정 개념("정당한 사유", "상당한 기간") 을 임의의 수치·조건으로 구체화하는 것. → `opaque` 로 두고 `open_texture` 목록에 기록.

### 5.6 불확정 개념 (사법적 유동성)
"정당한 사유", "지체 없이", "상당한 기간", "필요하다고 인정하는" 처럼 법원·행정청의 판단에 맡겨진 표현은 다음 네 겹으로 다룬다 (`Core.lean` 의 `OT`, `InterpSet`, `Verdict`, `ThresholdBound`).
1. **조문별 opaque 술어**: 같은 "정당한 사유" 라도 조문마다 뜻이 다를 수 있으므로 `OT.evaluative "정당한 사유" "L…A15.P1"` 처럼 표현 + 단위 ID 를 인자로 받는다. 형식화는 이 술어를 조건으로만 쓰고 내용을 채우지 않는다.
2. **시간·양 개념 = 임계값 매개변수**: `OT.timely "지체 없이" uid "통지"` 는 `경과일 ≤ OT.threshold …` 로 정의되고 임계값은 opaque. 판례가 "7일 경과는 지체" 라고 하면 `ThresholdBound {hi := 6}` 처럼 범위만 좁힌다.
3. **해석 묶음 `InterpSet`**: 판례 해석(`Interpretation`)을 출처와 함께 묶고, 정리는 `I.holds → …` 꼴로 어떤 해석을 가정했는지 드러낸다. 대법원 해석만 / 하급심 포함 / 특정 시점 이전 판례만 같은 식으로 묶음을 바꿔 결론이 어떻게 달라지는지 비교할 수 있다.
4. **3값 판정 `Verdict`**: 어떤 해석 묶음 아래서도 결론이 안 나면 `.undetermined` — 이것이 곧 재량·사법 판단 지점이다. 전체 법령에서 이런 지점을 세는 것 자체가 분석 결과가 된다.
파이프라인: `03c_open_texture.py` 가 모든 출현을 `OT.*` 표현과 함께 등록부(`open_texture/registry.jsonl`)로 만들고, 같은 조문을 인용하면서 판시사항에 같은 표현이 나오는 판례를 해석 후보로 붙인다. holding 작업이 `threshold` 를 뽑으면 `ThresholdBound` 로 옮긴다.

### 5.7 위계 · 지역 · 판례
- `Norm.tier` (`Tier`: 헌법 > 법률 > 대통령령 > 총리령·부령 > 행정규칙 > 조례 > 자치규칙), `Norm.jurisdiction` (조례의 적용 지역). `HierarchyConflict upper lower` = 하위 규범이 상위 규범과 충돌 → 위법성 검토 후보.
- 판례는 규범이 아니라 해석(`Interpretation`: sufficient / necessary / notSufficient / definition). 사람이 승인한 것만 묶음에 넣고, 판례의 사실·결론은 `example` 회귀 테스트로 쓴다 (`Examples/Precedent_Template.lean`).

---

## 6. 3단계: 추가 분석 주제 (관계도만으로 가능, `03_analyses.py`)

| 산출물 | 무엇을 찾나 | 현재 건수 | 쓸모 |
|---|---|---|---|
| `broken_refs.csv` | 삭제된 조문·없는 번호를 가리키는 참조 | 12,924 (삭제조문 1.9k) | 개정 누락·입법 오류 후보 |
| `delegation_gaps.csv` | 위임 문구는 있는데 하위법령이 그 조문을 인용하지 않음 | 3,137 / 위임 조문 61,792 | 위임 입법 미비 후보 |
| `unanchored_subordinate.csv` | 하위법령이 인용하는 모법 조문에 위임 문구가 없음 | 10,942 | 위임 근거 점검 (집행명령 여부 구분 필요) |
| `sanction_map.csv` | 벌칙·과태료 조 → 위반 대상 조문 | 27,780 간선 | Lean `Sanction` 의 정답지 |
| `unsanctioned_duties.csv` | 의무·금지 문구가 있는데 제재가 안 붙은 법률 조문 | 28,095 | 훈시규정 vs 효력규정 분류 대상 |
| `term_conflicts.csv` | 같은 용어를 법령마다 다르게 정의 | 1,174 용어 | 법령 간 어휘 통합 시 이름 충돌 |
| `hub_laws.csv` | 다른 법령에서 많이 인용되는 법령 | 상위: 자본시장법, 조세특례제한법, 형법, 민법 | 어휘층 우선순위 |
| `open_texture.csv` | 불확정 개념 빈도 | "필요하다고 인정" 15k, "지체 없이" 9k, "정당한 사유" 5k | primitive 설계 |
| `pilot_candidates.csv` | 조문 10~40개, 정의 조문 있음, 외부 참조 적은 법률 | 200 | 시범 형식화 대상 |
| `pending_changes.csv` | 시행일이 기준일 이후 | 331 | 개정 미시행 → 버전 관리 필요 |

이 숫자들은 **규칙 기반 1차 추정**이다. 특히 delegation_gaps 와 unsanctioned_duties 는 거짓양성이 많을 것으로 본다 (하위법령이 "법 제N조" 대신 내용을 직접 쓰는 경우, 제재가 다른 법에 있는 경우).

LLM/Lean 단계 이후 가능한 주제:
- 규범 충돌 탐지: 같은 행위를 한 법은 금지, 다른 법은 허용 (`Conflict` 정리를 Lean 에서 반증/증명).
- 예외의 예외 사슬 깊이, 준용 사슬 길이 (해석 난이도 지표).
- 개정 이력(git log) 기반: 어떤 조문이 자주 바뀌는가, 개정 후 하위법령 반영 지연.
- 판례(precedent-kr) 와 연결해 불확정 개념이 실제로 어떻게 판단되는지 수집.

---

## 7. 품질 관리

- 회귀 테스트: `tests/test_refs.py` (참조 추출 사례). 오류 사례를 찾을 때마다 한 줄씩 추가.
- LLM 출력 검증 (v0.2 TODO): IR 의 모든 ID 가 `units.jsonl` 에 존재하는지, `condition_logic` 의 원자가 모두 정의됐는지, refs 가 packet 의 [참조] 와 일치하는지 자동 점검.
- 표본 감사: 법령별 무작위 조문 5% 를 사람이 IR 과 대조.
- 버전 고정: 결과물마다 legalize-kr 커밋 해시 + 법령MST + 모델 이름/태그 + 프롬프트 파일 해시를 기록.

---

## 8. 권장 진행 순서

1. `lake build` 로 Core.lean 확인 (Lean 설치된 머신).
2. 시범 법령 선택: 개인정보 보호법(정의 많고 실무 중요) + `pilot_candidates.csv` 상위의 작은 법 2개 (예: 경범죄 처벌법, 방조제 관리법).
3. `--ping` → `classify` → `refcheck` → `ir` → `lean` → `05_lean_check` 을 시범 법령에만 돌리고 오류 유형을 모아 프롬프트·스키마 수정.
4. IR 스키마 v1 고정 후 전체 `classify` (20만 조, 4 workers·조당 5초 가정 시 약 3일 **[추정]**). `skip`/`ready` 비율을 보고 IR 대상 축소.
5. hub 법령(민법·형법 등) 어휘층부터 IR → Lean.

---

## 9. 알려진 한계 / 다음 버전

- 부칙(시행일·경과조치) 미처리. 시행일 분기는 `World` 에 시간 넣을 때 같이 설계.
- 별표(표·서식) 본문은 legalize-kr 에 링크만 있음 → 별표 내용은 law.go.kr 에서 따로 받아야 함.
- `term_uses` 는 문자열 최장일치라 합성어 오검출이 있다 (예: 정의어 "처리" 가 "처리자", "처리방침" 안에서도 잡힘). 형태소 분석기(kiwi 등) 도입 검토.
- 행정규칙·자치법규·판례는 §10 에서 포함. 다만 판례 본문(판례내용) 은 LLM 에 넣지 않는다.
- 전조(前條) 해소는 가지조문(제5조의2 다음의 전조 등) 을 근사 처리, ambiguous 로 표시.

---

## 10. 확장 코퍼스: 행정규칙 · 자치법규 · 판례

### 10.1 데이터와 ID
| 코퍼스 | 저장소 | 문서 키 | uid |
|---|---|---|---|
| 행정규칙 | legalize-kr/admrule-kr | 행정규칙ID (없으면 일련번호) | `R{ID}.A…` |
| 자치법규 | legalize-kr/ordinance-kr | 자치법규ID | `O{ID}.A…` |
| 판례 | legalize-kr/precedent-kr | 판례일련번호 | `J{번호}`, 판시사항 `.H{n}`, 판결요지 `.Y{n}` |
| 법령 옛 판본 | legalize-kr git 이력 | 법령ID@법령MST | `L{법령ID}@{MST}.A…` |
- 조문 없는 고시·공고(행정규칙의 약 28%)는 본문 전체를 `A0` 하나로 둔다.
- 자치법규 항 표기는 `①` (굵게 아님, 들여쓰기) — 파서가 둘 다 받는다. `원문오류` 가 있는 문서는 번호를 고치지 않고 그대로 둔다.

### 10.2 이름 해소
- 자치법규는 같은 이름이 지자체마다 반복되므로 **같은 기초 → 같은 광역 → 전국 유일** 순으로 찾는다. 행정규칙은 같은 발령기관 우선.
- 문서 안 `「정식명」(이하 "법"/"○○법"이라 한다)` 선언을 먼저 모아 `법 제N조`, `○○법 제N조` 를 해소한다 (`refs.scan_aliases / expand_aliases`).
- 선언 없이 쓰는 약칭("보조금법", "국가계약법 시행령")은 전체 코퍼스의 선언을 모아 만든 전역 약칭표(`aliases_global.json`, 한 법령으로 90% 이상 쓰인 약칭만)로 해소.

### 10.3 판례 → 법령 판본
- `## 참조조문` 전용 파서(`precedent_refs.py`): 띄어 쓴 `제2조 제2호 (라)목`, `[1] … / [2] …`, `가. … / 나. …`, 이름 생략(앞 법령 이어받기), `구 ○○법(… 개정되기 전의 것)`.
- 판본 결정: "개정되기 전의 것" → 그 날짜 **이전** 마지막 커밋, "개정된 것" → 그 날짜까지, 날짜 없음 → 선고일까지 **[추정: 재판 당시 법 적용]**. 현행과 같으면 현행 uid.
- legalize-kr 커밋 날짜 = 공포일. **1970 이전 공포분은 날짜가 1970-01-01 로 고정**돼 판본 구분이 안 되므로 ambiguous 로 표시.
- 판례가 실제로 인용한 (법령, 판본) 만 `versions/` 에 꺼낸다 (전체 이력 열거는 하지 않음).
- `## 참조판례` → (사건번호, 선고일) 로 J→J 연결. precedent-kr 에 없는 판례는 미해소.

### 10.4 LLM
- 행정규칙·자치법규: 기존 classify/ir/lean 을 그대로 쓰고 packet 머리에 문서 종류·발령기관이 붙는다. Lean 이름공간은 `Lawlean.R{ID}` / `Lawlean.O{ID}`, `tier` 필수.
- 법령 packet 에 `[판례]` 섹션 (그 조문을 참조조문으로 든 판례의 판시사항 앞부분) 이 추가됐다.
- 판례: `holding` 작업 (`prompts/task_holding.md`) — 판시사항별로 해석 대상 조문·개념·규칙 종류·사실 요건·결론·임계값.

## 11. 전체 실행 (모든 법령 Lean 분석)

```bash
scripts/run_rules.sh data out                 # 규칙 기반 전 단계 (수십 분)
OLLAMA_HOST=http://<tailscale>:11434 WORKERS=4 scripts/run_llm_all.sh out 0/1
```
- `04_llm_batch.py --all --corpus law` 는 `law_order.json` 의 의존 순서(참조 대상 먼저)로 돈다. 순환 묶음(SCC) 안은 순서 무관.
- 서버가 여러 대면 `--shard i/n` 으로 문서 단위로 나눠 돌린다. 결과는 문서별 jsonl 에 append, 성공한 key 는 재실행 시 건너뜀. 진행률 `llm/{task}/_progress.json`.
- 규모 [추정, 조당 5초·4 workers]: 법령 20.8만 조 × (classify+ir+lean) ≈ 10일, 판례 holding 12.5만 건 ≈ 2일. 자치법규 IR(조 229만)은 classify 결과로 대상을 줄인 뒤 결정할 것.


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
