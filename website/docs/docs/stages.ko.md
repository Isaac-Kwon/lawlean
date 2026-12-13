# 파이프라인 단계

단계는 `scripts/` 의 스크립트입니다. `lawlean-cli run <stage>` ([명령줄](cli.md))로 실행하면 run 디렉터리와 manifest 가 생깁니다. 저장소 루트에서 `--out` 디렉터리를 주고 스크립트를 직접 실행해도 됩니다 (옵션은 `-h`). 등록된 단계는 `lawlean-cli stages ls` 로 봅니다.

각 명령이 무엇을 읽고 쓰는지, 먼저 무엇을 실행해야 하는지는 [명령 흐름](cli-reference/command-flow.md)에서 볼 수 있습니다.

## LLM 단계

`13_sym_run`, `14_sym_axes`, 레거시 `04_llm_batch` 는 모델(Ollama, OpenAI 호환 서버, Anthropic)을 호출합니다. Anthropic 은 비용이 듭니다. 먼저 규모를 추정합니다.

```bash
python scripts/13_sym_run.py --out out --plan-only      # 조문 집합과 시간 추정, 모델 호출 없음
```

## Message Batch 결과 복구

`batch_recover.py` 는 Anthropic 계정 소유자용 도구입니다. 결과는 배치를 만든 뒤 29일 동안 받을 수 있습니다. `fetch-all` 은 기본으로 4개씩 동시에 받고, 다시 실행하면 이어서 받습니다.

```bash
python scripts/batch_recover.py list [--since 2026-12-09] [--json]     # needs ANTHROPIC_API_KEY
python scripts/batch_recover.py fetch-all [--since DATE] [--workers N]  # needs ANTHROPIC_API_KEY
python scripts/batch_recover.py plan --out PIPELINE_OUT
python scripts/batch_recover.py map --out PIPELINE_OUT [--recheck]
```

## 스크립트 목록

아래는 저장소의 파이프라인 설명서입니다 (영문).

{{ include: docs/pipeline-manual.md }}
