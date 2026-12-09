# LLM 속도와 정확도

전체 코퍼스는 LLM 호출이 수십만 건이라, 실행 시간은 서버의 **전체 처리량**이, 실행할 가치는 모델의 **정확도**가 정합니다. `scripts/bench_llm.py` 가 파일럿 법령의 실제 프롬프트로 둘 다 잽니다.

## 벤치마크 실행

```bash
# Ollama: 서버를 OLLAMA_NUM_PARALLEL=8 로 띄운 뒤
python scripts/bench_llm.py --out out --law "개인정보 보호법" --task ir --workers 1,2,4,8 --think off,on --n 16

# vLLM / SGLang (OpenAI 호환)
LAWLEAN_BACKEND=openai OLLAMA_HOST=http://spark:8000 LAWLEAN_MODEL=qwen4 \
  python scripts/bench_llm.py --out out --law "개인정보 보호법" --task classify --workers 1,4,8,16,32
```

`--workers` × `--think` 조합 하나가 설정 하나입니다. 결과는 `out/bench/bench_<시각>.csv` 와 `.md` 에 저장되고, 전체 코퍼스 예상 소요 시간이 같이 나옵니다. 두 서버를 비교하려면 `--host` 를 바꿔 두 번 돌리고 보고서를 나란히 봅니다.

| 옵션 | 뜻 |
|---|---|
| `--task` | `classify`, `ir`, `refcheck`, `holding` |
| `--law` | 파일럿 법령 (기본: 개인정보 보호법) |
| `--workers` | 동시 요청 수, 쉼표로 여러 값 |
| `--think` | `off`, `on` 또는 둘 다 |
| `--n` | 설정마다 보낼 요청 수 (`--workers` 최댓값 이상 권장) |
| `--backend`, `--host`, `--model`, `--max-tokens` | `04_llm_batch.py` 와 같음 |
| `--gold` | 채점할 사람 정답 (기본 `gold/<task>.jsonl`) |
| `--make-gold` | 모델 출력으로 미리 채운 정답 초안 만들기 |

## 속도 지표

- 동시 요청 전체의 합계 출력 tok/s (전체 코퍼스 시간을 정하는 값)
- 요청당 지연 p50 / p90
- JSON 실패율
- 평균 출력 토큰 (thinking 포함)

## 정확도 지표 (`lawlean/evalmetrics.py`)

결과마다 계산해서 설정별로 평균합니다. 사람 정답이 없어도 됩니다.

| 지표 | 잡아내는 것 |
|---|---|
| `schema_err` | JSON Schema 위반 (required, enum, type) |
| `lang_mix` | 한국어·ASCII·원문에 있던 한자 외의 문자 (중국어 간체, 원문에 없는 한자, 가나, 키릴 등) — 다국어 로컬 모델의 흔한 실패 |
| `bad_id` | ir/refcheck 가 낸 단위 ID 가 실제로 없음 (지어낸 ID) |
| `bad_source` | `norms[].source` 가 그 조문 밖이거나 없는 ID |
| `ref_recall` / `ref_precision` | IR 의 `refs` 와 규칙 기반 관계도(2단계)의 조 단위 일치도. 규칙 쪽도 완벽하지 않으므로 *일치도*로 읽습니다. 낮으면 둘 중 하나가 틀린 것이니 표본을 열어 봅니다 |
| `agree` | 첫 번째(기준) 설정과 같은 답인가: classify 는 category, ir 는 category + 규범 종류, refcheck 는 broken 판정 |

### 정답(gold) 채점

사람이 고친 정답 `gold/<task>.jsonl` 이 있으면 (`"labeled": true` 인 줄만 채점):

| 작업 | 점수 |
|---|---|
| classify | category 정확도 |
| ir | category 정확도, 규범 종류(multiset) F1, refs F1 (조 단위) |
| refcheck | 참조 표현별 broken 판정 정확도 |

정답 만드는 법:

1. `python scripts/bench_llm.py --out out --task ir --law "개인정보 보호법" --workers 1 --think on --n 60 --make-gold` → `gold/ir.draft.jsonl` (조문당 한 줄, 모델 출력으로 미리 채움)
2. 각 줄의 `gold` 를 원문과 대조해 고치고 `"labeled": true`, `"labeler": "이름"` 으로 바꿉니다. 확신이 없으면 `note` 에 적고 `labeled` 는 false.
3. `gold/ir.jsonl` 로 이름을 바꿔 커밋.

권장 규모: 파일럿 법령 2~3개(개인정보 보호법·시행령, 형법 일부)에서 조문 50~100개. 정의 조문·벌칙·위임·준용이 고루 섞이게.

## 서버 속도 올리기

한 요청의 tok/s 는 메모리 대역폭이 정하므로 크게 못 올립니다. 전체 시간은 **동시 처리 수**와 **요청당 토큰 수**로 줄입니다 (`server/README.md`, NVIDIA DGX Spark 기준).

1. **측정 먼저**: `bench_llm.py`.
2. **Ollama 튜닝**: `sudo server/ollama_tune.sh 8` — 병렬 8, flash attention, KV q8_0, keep-alive → `WORKERS=8` 로 실행.
3. **vLLM 으로 교체** (대량 배치 권장): `MODEL=<HF 체크포인트> server/vllm_spark.sh`, 클라이언트는 `LAWLEAN_BACKEND=openai OLLAMA_HOST=http://<spark>:8000 LAWLEAN_MODEL=qwen WORKERS=16`. Blackwell 에서는 NVFP4/FP8 체크포인트가 가장 빠르고, 같은 system prompt 는 prefix cache 로 재사용됩니다.
4. **토큰 줄이기**: classify 는 thinking 끄기 (기본값), `LAWLEAN_MAX_TOKENS=4096` 으로 thinking 폭주 차단, 쉬운 작업은 작은 모델.
5. **여러 서버**: 서버마다 `SHARD=0/2`, `SHARD=1/2` 로 `run_all.sh` 실행.
