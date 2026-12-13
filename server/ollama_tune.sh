#!/usr/bin/env bash
# SPDX-License-Identifier: Apache-2.0
# Ollama 처리량 설정 (Linux systemd). 서버 머신에서: sudo server/ollama_tune.sh [병렬수=8]
#
# 핵심: 한 요청의 속도(tok/s)는 메모리 대역폭이 정한다. 전체 코퍼스 소요 시간은 "동시에 몇 개를
# 디코딩하느냐"로 줄인다 → OLLAMA_NUM_PARALLEL 을 올리고 클라이언트 WORKERS 를 같게 맞춘다.
#   OLLAMA_NUM_PARALLEL   동시 요청 슬롯 (KV 캐시 = num_ctx × 병렬수 만큼 메모리 사용)
#   OLLAMA_FLASH_ATTENTION=1   긴 프롬프트 처리 빠르게 + 메모리 절약
#   OLLAMA_KV_CACHE_TYPE=q8_0  KV 캐시 메모리 절반 → 더 많은 병렬 슬롯 (품질 영향 거의 없음)
#   OLLAMA_MAX_LOADED_MODELS=1 모델 하나만 상주 (메모리를 KV 캐시에)
#   OLLAMA_KEEP_ALIVE=-1       모델을 내리지 않음 (재적재 지연 제거)
#   OLLAMA_CONTEXT_LENGTH      기본 컨텍스트 (lawlean 은 요청마다 num_ctx=LAWLEAN_NUM_CTX 를 보냄)
#   OLLAMA_HOST=0.0.0.0        Tailscale 에서 접속 허용
# 적용 후 클라이언트에서 scripts/bench_llm.py 로 1,2,4,8,16 을 재서 가장 빠른 값으로 정한다.
set -euo pipefail
P=${1:-8}
CTX=${CTX:-16384}
[[ $EUID -eq 0 ]] || { echo "sudo 로 실행"; exit 1; }
mkdir -p /etc/systemd/system/ollama.service.d
cat > /etc/systemd/system/ollama.service.d/lawlean.conf <<EOF
[Service]
Environment="OLLAMA_HOST=0.0.0.0:11434"
Environment="OLLAMA_NUM_PARALLEL=$P"
Environment="OLLAMA_FLASH_ATTENTION=1"
Environment="OLLAMA_KV_CACHE_TYPE=q8_0"
Environment="OLLAMA_MAX_LOADED_MODELS=1"
Environment="OLLAMA_KEEP_ALIVE=-1"
Environment="OLLAMA_CONTEXT_LENGTH=$CTX"
EOF
systemctl daemon-reload
systemctl restart ollama
sleep 3
systemctl show ollama -p Environment | tr ' ' '\n' | grep OLLAMA_
echo "적용됨. 클라이언트: WORKERS=$P 로 실행, 먼저 scripts/bench_llm.py --workers 1,2,4,$P 로 확인"
echo "모델 양자화 확인: ollama show <모델> (Q4_K_M 이면 Q8/FP16 보다 빠름; 큰 모델은 Q4 권장)"
