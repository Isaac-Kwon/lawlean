# LLM 서버 속도 올리기 (DGX Spark 기준)

한 요청의 tok/s 는 메모리 대역폭이 정하므로 크게 못 올린다. 전체 코퍼스 시간은 **동시 처리 수**와 **요청당 토큰 수**로 줄인다.

1. **측정 먼저**: `python scripts/bench_llm.py --out out --task ir --workers 1,2,4,8,16 --think off,on`
   → `out/bench/*.md` 에 설정별 합계 tok/s, 건/분, 전체 법령 예상 일수.
2. **Ollama 그대로**: `sudo server/ollama_tune.sh 8` (병렬 8, flash attention, KV q8_0, keep-alive) → `WORKERS=8`.
3. **vLLM 으로 교체 (대량 배치 권장)**: `MODEL=<HF 체크포인트> server/vllm_spark.sh`
   → 클라이언트 `LAWLEAN_BACKEND=openai OLLAMA_HOST=http://<spark>:8000 LAWLEAN_MODEL=qwen WORKERS=16`.
   NVFP4/FP8 체크포인트가 Spark(Blackwell)에서 가장 빠르다. 같은 system prompt 는 prefix cache 로 재사용.
4. **토큰 줄이기**:
   - classify 는 thinking 끄기 (기본값).
   - `LAWLEAN_MAX_TOKENS=4096` 으로 thinking 폭주 차단 (bench 의 thinking 글자 평균 참고).
   - 쉬운 단계(classify)는 작은 모델: `LAWLEAN_MODEL=<작은 모델>`.
5. **여러 서버**: 서버마다 `SHARD=0/2`, `SHARD=1/2` 로 나눠 run_all 실행.
