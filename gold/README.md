# 정답(gold) 세트

`scripts/bench_llm.py` 가 정확도를 사람 정답과 비교할 때 쓴다. 파일: `gold/<task>.jsonl` (classify / ir / refcheck).

만드는 법
1. `python scripts/bench_llm.py --out out --task ir --law 개인정보 보호법 --workers 1 --think on --n 60 --make-gold`
   → `gold/ir.draft.jsonl` : 모델 출력으로 미리 채운 틀 (조문당 한 줄)
2. 각 줄의 `gold` 를 원문과 대조해 고치고 `"labeled": true`, `"labeler": "이름"` 으로 바꾼다. 확신 없으면 `note` 에 적고 labeled 는 false 로 둔다.
3. `gold/ir.jsonl` 로 이름을 바꿔 커밋. 이후 bench 는 labeled=true 줄만 채점한다.

필드
- classify: `category` (스키마 enum 중 하나)
- ir: `category`, `norm_kinds` (규범 종류 목록, 중복 허용), `refs` (참조하는 다른 조, `L…A…` 조 단위)
- refcheck: `broken` = {참조 표현(surface): 깨졌으면 true}

권장 규모: 파일럿 법령 2~3개(개인정보 보호법·시행령, 형법 일부)에서 조문 50~100개. 정의 조문·벌칙·위임·준용이 고루 섞이게.
