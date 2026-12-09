#!/usr/bin/env bash
# 전 코퍼스 · 전 단계를 한 번에 (무인 실행 · 재개 가능).
#
#   OLLAMA_HOST=http://<tailscale-ip>:11434 LAWLEAN_MODEL=qwen4:latest \
#     scripts/run_all.sh [DATA_DIR=data] [OUT_DIR=out]
#
# 순서
#   0. 원본 저장소 clone (이미 있으면 그대로 둔다. UPDATE=1 이면 git pull)
#   1~3. 규칙 기반 단계: 01 / 01b / 02a / 02 / 02b / 02c / 03 / 03b / 03c   (끝난 단계는 OUT/.done/ 에 표시 → 다시 돌리면 건너뜀)
#   4. LLM 배치 (scripts/run_llm_all.sh): 법령 classify→refcheck→ir→lean, 판례 holding, 행정규칙·자치법규 classify
#      결과 jsonl 에 이미 있는 건은 건너뛰므로 중간에 끊겨도 같은 명령으로 이어서 실행된다.
#   5. 시각화 대시보드 (OUT/viz/)
#   Lean 컴파일(05)은 Lean(elan) 이 설치된 머신에서 따로: INSTRUCTIONS.md §7
#
# 환경변수
#   OLLAMA_HOST, LAWLEAN_MODEL  Ollama 서버/모델 (필수: LLM 단계)
#   WORKERS=4                    동시 요청 수 (서버의 OLLAMA_NUM_PARALLEL 과 맞추기)
#   SHARD=0/1                    서버 여러 대일 때 0/2, 1/2 …
#   SKIP_LLM=1                   규칙 단계만
#   REDO=1                       규칙 단계를 처음부터 다시 (OUT/.done 무시)
#   UPDATE=1                     원본 저장소 git pull
#   LAWLEAN_VERBOSE=1            0 조용히 / 1 진행 막대 / 2 문서 / 3 해석 / 4 전부
# 로그: OUT/logs/run_all_<시각>.log (+ 화면)
set -euo pipefail
D=$(realpath -m "${1:-data}"); O=$(realpath -m "${2:-out}")
cd "$(dirname "$0")/.."
PY=${PYTHON:-python3}
mkdir -p "$D" "$O/logs" "$O/.done"
LOG="$O/logs/run_all_$(date +%Y%m%d_%H%M%S).log"
exec > >(tee -a "$LOG") 2>&1
echo "== lawlean run_all  $(date)  data=$D out=$O"

NSTAGE=14; ISTAGE=0; T_ALL=$SECONDS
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
  if [[ -d "$D/$dir" ]]; then
    [[ -n "${UPDATE:-}" ]] && git -C "$D/$dir" fetch -q --depth 1 origin && git -C "$D/$dir" reset -q --hard FETCH_HEAD || true
  else
    echo "== clone $url → $dir"; git clone -q "$@" "$url" "$D/$dir"
  fi
}
clone legalize-kr  https://github.com/legalize-kr/legalize-kr  --depth 1
clone admrule-kr   https://github.com/legalize-kr/admrule-kr   --depth 1
clone ordinance-kr https://github.com/legalize-kr/ordinance-kr --depth 1
clone precedent-kr https://github.com/legalize-kr/precedent-kr --depth 1
if [[ ! -d "$D/legalize-kr.git" ]]; then
  echo "== clone legalize-kr 전체 이력 (옛 판본용, bare)"; git clone -q --bare https://github.com/legalize-kr/legalize-kr "$D/legalize-kr.git"
elif [[ -n "${UPDATE:-}" ]]; then git -C "$D/legalize-kr.git" fetch -q origin '+refs/heads/*:refs/heads/*'; fi

# 1~3. 규칙 기반
stage 01_law        $PY scripts/01_enumerate.py --repo "$D/legalize-kr" --out "$O"
for c in admrule ordinance precedent; do
  stage 01b_$c      $PY scripts/01b_enumerate_ext.py --corpus $c --repo "$D/$c-kr" --out "$O"
done
stage 02a_alias     $PY scripts/02a_alias_table.py --out "$O"
stage 02_law        $PY scripts/02_build_graph.py --out "$O"
stage 02b_admrule   $PY scripts/02b_ext_graph.py --out "$O" --corpus admrule
stage 02b_ordinance $PY scripts/02b_ext_graph.py --out "$O" --corpus ordinance
stage 02c_precedent $PY scripts/02c_precedent_graph.py --out "$O" --history-git "$D/legalize-kr.git"
stage 03_analyses   $PY scripts/03_analyses.py --out "$O"
stage 03b_ext       $PY scripts/03b_ext_analyses.py --out "$O"
stage 03c_ot        $PY scripts/03c_open_texture.py --out "$O"
stage 07_dashboard  $PY scripts/07_visualize.py dashboard --out "$O" --html "$O/viz/dashboard.html"
stage 07_laws       $PY scripts/07_visualize.py laws --out "$O" --top 150 --html "$O/viz/laws.html"

# 4. LLM
if [[ -z "${SKIP_LLM:-}" ]]; then
  : "${OLLAMA_HOST:?OLLAMA_HOST 를 지정 (예: http://100.x.y.z:11434)}"
  PYTHON=$PY scripts/run_llm_all.sh "$O" "${SHARD:-0/1}"
fi
echo "== 끝 $(date)  로그: $LOG"
