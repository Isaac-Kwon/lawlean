#!/usr/bin/env bash
# SPDX-License-Identifier: Apache-2.0
# Run every stage over every corpus, unattended and resumable. / 전 코퍼스·전 단계 무인 실행 (재개 가능)
#
#   OLLAMA_HOST=http://<tailscale-ip>:11434 LAWLEAN_MODEL=qwen4:latest \
#     scripts/run_all.sh [DATA_DIR=data] [OUT_DIR=out]
#
# Order / 순서
#   0. clone sources (kept if present; UPDATE=1 pulls) / 원본 clone
#   1-3. rule-based stages (no LLM), stamped in OUT/.done/ so a rerun skips finished ones:
#        01 / 01b / 02a / 02 / 02b / 02c / 03 / 03b / 03c open texture / 03d law-specific structure
#        (준용·간주/추정·경과규정·기간·위헌 표시·위임 근거) / 03e amendment drift (개정 누락) / 06 conflict candidates
#   5. dashboards (OUT/viz/)
#   4. LLM batch (scripts/run_llm_all.sh): law classify→refcheck→ir→lean, precedent holding,
#      admrule/ordinance classify, conflict review → OUT/conflicts/report.md.
#      Results already in the jsonl are skipped, so the same command resumes. / 같은 명령으로 이어서 실행
#   Lean compile (05) runs separately on a machine with Lean installed: INSTRUCTIONS.md §7
#
# Environment / 환경변수
#   OLLAMA_HOST, LAWLEAN_MODEL  LLM server/model (LAWLEAN_BACKEND=openai for vLLM/SGLang)
#   WORKERS=4                    concurrent requests (match the server's OLLAMA_NUM_PARALLEL)
#   SHARD=0/1                    split across servers: 0/2, 1/2 …
#   SKIP_LLM=1                   rule-based stages only / 규칙 단계만
#   REDO=1                       ignore OUT/.done and redo rule stages
#   UPDATE=1                     git pull the sources
#   LAWLEAN_VERBOSE=1            0 quiet / 1 progress bars / 2 per document / 3 per interpretation / 4 everything
# Log: OUT/logs/run_all_<time>.log (also on screen)
set -euo pipefail
D=$(realpath -m "${1:-data}"); O=$(realpath -m "${2:-out}")
cd "$(dirname "$0")/.."
PY=${PYTHON:-python3}
mkdir -p "$D" "$O/logs" "$O/.done"
LOG="$O/logs/run_all_$(date +%Y%m%d_%H%M%S).log"
exec > >(tee -a "$LOG") 2>&1
echo "== lawlean run_all  $(date)  data=$D out=$O"
ND=$(ls "$O/.done" 2>/dev/null | wc -l)
echo "== 완료 표시 $ND개 ($O/.done) — 표시된 단계는 건너뜀. 0개인데 이어서 돌리려던 거면 DATA/OUT 경로를 처음과 같게 주세요."

NSTAGE=19; ISTAGE=0; T_ALL=$SECONDS
stage() {  # stage 이름 명령…  — 성공하면 표시, 표시가 있으면 건너뜀
  local name=$1; shift
  ISTAGE=$((ISTAGE+1))
  if [[ -f "$O/.done/$name" && -z "${REDO:-}" ]]; then echo "-- [$ISTAGE/$NSTAGE 건너뜀] $name"; return; fi
  echo "== [$ISTAGE/$NSTAGE $(date +%H:%M:%S), 총 경과 $(( (SECONDS-T_ALL)/60 ))분] $name"
  local t0=$SECONDS
  "$@"
  touch "$O/.done/$name"
  echo "-- $name 완료 ($(( (SECONDS-t0)/60 ))분)"
}

# 0. 원본
clone() {  # clone 디렉터리 URL [--bare]
  local dir=$1 url=$2; shift 2
  if [[ -d "$D/$dir" && ! -d "$D/$dir/.git" ]]; then
    echo "-- $dir 있음 (git 아님) → 그대로 씀"; return 0
  fi
  if git -C "$D/$dir" rev-parse -q --verify HEAD >/dev/null 2>&1; then
    [[ -n "${UPDATE:-}" ]] && git -C "$D/$dir" fetch -q --depth 1 origin && git -C "$D/$dir" reset -q --hard FETCH_HEAD || true
  else
    [[ -d "$D/$dir/.git" ]] && rm -rf "$D/$dir"   # 중간에 끊긴 clone 잔여물 (HEAD 없는 .git)
    echo "== clone $url → $dir"; git clone -q "$@" "$url" "$D/$dir"
  fi
}
clone legalize-kr  https://github.com/legalize-kr/legalize-kr  --depth 1
clone admrule-kr   https://github.com/legalize-kr/admrule-kr   --depth 1
clone ordinance-kr https://github.com/legalize-kr/ordinance-kr --depth 1
clone precedent-kr https://github.com/legalize-kr/precedent-kr --depth 1
# 전체 이력(bare, 큼)은 02c·03e 직전에 받는다: 앞 단계가 이 다운로드에 막히지 않고, 끊겨도 fetch 로 이어 받음
history() {
  [[ -f "$O/.done/02c_precedent" && -f "$O/.done/03e_drift" && -z "${REDO:-}" ]] && return 0
  if git -C "$D/legalize-kr.git" rev-parse -q --verify HEAD >/dev/null 2>&1; then
    [[ -n "${UPDATE:-}" ]] && git -C "$D/legalize-kr.git" fetch -q origin '+refs/heads/*:refs/heads/*'
    return 0
  fi
  if [[ -d "$D/legalize-kr.git" ]]; then
    echo "== legalize-kr 전체 이력 이어 받기"; git -C "$D/legalize-kr.git" fetch -q origin '+refs/heads/*:refs/heads/*'
  else
    echo "== clone legalize-kr 전체 이력 (옛 판본용, bare)"; git clone -q --bare https://github.com/legalize-kr/legalize-kr "$D/legalize-kr.git"
  fi
}

# 1~3. 규칙 기반
stage 01_law        $PY scripts/01_enumerate.py --repo "$D/legalize-kr" --out "$O"
for c in admrule ordinance precedent; do
  stage 01b_$c      $PY scripts/01b_enumerate_ext.py --corpus $c --repo "$D/$c-kr" --out "$O"
done
stage 02a_alias     $PY scripts/02a_alias_table.py --out "$O"
stage 02_law        $PY scripts/02_build_graph.py --out "$O"
stage 02b_admrule   $PY scripts/02b_ext_graph.py --out "$O" --corpus admrule
stage 02b_ordinance $PY scripts/02b_ext_graph.py --out "$O" --corpus ordinance
history
stage 02c_precedent $PY scripts/02c_precedent_graph.py --out "$O" --history-git "$D/legalize-kr.git"
stage 03_analyses   $PY scripts/03_analyses.py --out "$O"
stage 03b_ext       $PY scripts/03b_ext_analyses.py --out "$O"
stage 03c_ot        $PY scripts/03c_open_texture.py --out "$O"
stage 03d_legal     $PY scripts/03d_legal_checks.py --out "$O" --repo "$D/legalize-kr"
stage 03f_cycles    $PY scripts/03f_unit_cycles.py --out "$O"
stage 03g_implicit  $PY scripts/03g_implicit_terms.py --out "$O"
stage 03e_drift     $PY scripts/03e_temporal.py drift --out "$O" --history-git "$D/legalize-kr.git"
stage 06_collect    $PY scripts/06_conflicts.py collect --out "$O"
stage 07_dashboard  $PY scripts/07_visualize.py dashboard --out "$O" --html "$O/viz/dashboard.html"
stage 07_laws       $PY scripts/07_visualize.py laws --out "$O" --top 150 --html "$O/viz/laws.html"

# 4. LLM
if [[ -z "${SKIP_LLM:-}" ]]; then
  : "${OLLAMA_HOST:?OLLAMA_HOST 를 지정 (예: http://100.x.y.z:11434)}"
  PYTHON=$PY scripts/run_llm_all.sh "$O" "${SHARD:-0/1}"
fi
echo "== 끝 $(date)  로그: $LOG"
