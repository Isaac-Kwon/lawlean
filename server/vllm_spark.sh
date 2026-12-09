#!/usr/bin/env bash
# vLLM (OpenAI 호환) 서버를 DGX Spark 에서 띄운다. 대량 배치에서는 Ollama 보다 처리량이 크게 높다
# (continuous batching, 공유 system prompt 의 prefix cache, NVFP4/FP8 체크포인트).
#
#   MODEL=<HuggingFace 체크포인트> server/vllm_spark.sh
#   예) MODEL=Qwen/<qwen 모델>-FP8  또는 NVFP4 로 양자화된 체크포인트 (Spark/Blackwell 에서 가장 빠름)
#   Ollama 태그(qwen4:latest)는 GGUF 라 vLLM 에서 쓰지 않는다: 같은 모델의 HF 체크포인트를 고를 것.
#
# 클라이언트:
#   export LAWLEAN_BACKEND=openai OLLAMA_HOST=http://<spark-tailscale-ip>:8000 LAWLEAN_MODEL=qwen WORKERS=16
#   scripts/run_all.sh data out
#
# 환경변수: MODEL(필수) NAME=qwen PORT=8000 MAXLEN=16384 SEQS=32 MEM=0.85 IMAGE=vllm/vllm-openai:cu130-nightly
#   SEQS  동시 디코딩 수 상한. 큰 MoE 는 4~8, 작은/중간 모델은 16~64 에서 처리량 최고 → bench_llm.py 로 확인
#   IMAGE 재현성 필요하면 nightly 대신 릴리스 태그나 digest 로 고정
#   HF_TOKEN 게이트 모델이면 지정
# 출처: vLLM blog "vLLM on the DGX Spark" (2026-06), NVIDIA build.nvidia.com/spark/vllm
set -euo pipefail
: "${MODEL:?MODEL=<HF 체크포인트> 지정}"
NAME=${NAME:-qwen}; PORT=${PORT:-8000}; MAXLEN=${MAXLEN:-16384}; SEQS=${SEQS:-32}; MEM=${MEM:-0.85}
IMAGE=${IMAGE:-vllm/vllm-openai:cu130-nightly}
docker rm -f lawlean-vllm 2>/dev/null || true
docker run -d --name lawlean-vllm --ipc=host --restart unless-stopped --gpus all -p "$PORT:8000" \
  -e HF_TOKEN="${HF_TOKEN:-}" -v ~/.cache/huggingface:/root/.cache/huggingface \
  "$IMAGE" "$MODEL" \
  --served-model-name "$NAME" \
  --max-model-len "$MAXLEN" \
  --max-num-seqs "$SEQS" \
  --gpu-memory-utilization "$MEM" \
  --reasoning-parser "${REASONING_PARSER:-qwen3}" \
  ${EXTRA_ARGS:-}
echo "기동 중 (첫 적재 10~15분 걸릴 수 있음). 로그: docker logs -f lawlean-vllm"
for _ in $(seq 1 180); do
  if curl -fsS "http://localhost:$PORT/v1/models" >/dev/null 2>&1; then
    curl -fsS "http://localhost:$PORT/v1/chat/completions" -H 'Content-Type: application/json' \
      -d "{\"model\":\"$NAME\",\"messages\":[{\"role\":\"user\",\"content\":\"hi\"}],\"max_tokens\":3}" >/dev/null && echo "준비됨 (warm-up 완료): http://<this-host>:$PORT  모델명 $NAME"
    exit 0
  fi
  sleep 10
done
echo "30분 안에 준비되지 않음: docker logs lawlean-vllm"; exit 1
