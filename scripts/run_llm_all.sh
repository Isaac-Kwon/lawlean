#!/usr/bin/env bash
# SPDX-License-Identifier: Apache-2.0
# 전체 코퍼스 LLM 배치 (재개 가능). 사용: scripts/run_llm_all.sh OUT_DIR [SHARD i/n]
# 순서: 법령 classify → refcheck → ir → lean → (Lean 머신에서 05) / 판례 holding / 행정규칙·자치법규 classify·ir
# OLLAMA_HOST, LAWLEAN_MODEL 환경변수 필요. 서버 여러 대면 SHARD 를 0/2, 1/2 처럼 나눠 각 서버에서 실행.
set -euo pipefail
O=${1:?out dir}; SH=${2:-0/1}; W=${WORKERS:-4}
cd "$(dirname "$0")/.."
"${PYTHON:-python3}" scripts/04_llm_batch.py --out "$O" --ping
for t in classify refcheck ir lean; do
  echo "== [LLM 법령 $t] $(date +%H:%M:%S)  진행: $O/llm/$t/_progress.json"
  "${PYTHON:-python3}" scripts/04_llm_batch.py --out "$O" --task $t --all --corpus law --skip-deleted --shard "$SH" --workers "$W"
done
"${PYTHON:-python3}" scripts/04_llm_batch.py --out "$O" --task holding --all --corpus precedent --shard "$SH" --workers "$W"
for c in admrule ordinance; do
  "${PYTHON:-python3}" scripts/04_llm_batch.py --out "$O" --task classify --all --corpus $c --skip-deleted --shard "$SH" --workers "$W"
done
# 충돌 후보 LLM 검토 → 보고서 / conflict review → report
"${PYTHON:-python3}" scripts/04_llm_batch.py --out "$O" --task conflict --workers "$W"
"${PYTHON:-python3}" scripts/06_conflicts.py report --out "$O"
