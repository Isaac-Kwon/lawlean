#!/usr/bin/env bash
# SPDX-License-Identifier: Apache-2.0
# 규칙 기반 전 단계 (LLM 불필요) 를 한 번에. 사용: scripts/run_rules.sh DATA_DIR OUT_DIR
# DATA_DIR 에 다음이 있어야 한다:
#   legalize-kr/        (git clone --depth 1 https://github.com/legalize-kr/legalize-kr)
#   legalize-kr.git     (git clone --bare https://github.com/legalize-kr/legalize-kr)  ← 옛 판본용
#   admrule-kr/ ordinance-kr/ precedent-kr/   (각각 --depth 1)
set -euo pipefail
D=${1:?data dir}; O=${2:?out dir}
cd "$(dirname "$0")/.."
"${PYTHON:-python3}" scripts/01_enumerate.py   --repo "$D/legalize-kr" --out "$O"
for c in admrule ordinance precedent; do
  "${PYTHON:-python3}" scripts/01b_enumerate_ext.py --corpus $c --repo "$D/$c-kr" --out "$O"
done
"${PYTHON:-python3}" scripts/02a_alias_table.py --out "$O"
"${PYTHON:-python3}" scripts/02_build_graph.py  --out "$O"
"${PYTHON:-python3}" scripts/02b_ext_graph.py   --out "$O" --corpus admrule
"${PYTHON:-python3}" scripts/02b_ext_graph.py   --out "$O" --corpus ordinance
"${PYTHON:-python3}" scripts/02c_precedent_graph.py --out "$O" --history-git "$D/legalize-kr.git"
"${PYTHON:-python3}" scripts/03_analyses.py     --out "$O"
"${PYTHON:-python3}" scripts/03b_ext_analyses.py --out "$O"
"${PYTHON:-python3}" scripts/03c_open_texture.py --out "$O"
