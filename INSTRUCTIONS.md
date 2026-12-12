# Lawlean instructions — a method for formalizing Korean statutes in Lean 4 / 한국 법령 Lean 4 형식화 지침

Written 2026-12-09. Input data: [legalize-kr/legalize-kr](https://github.com/legalize-kr/legalize-kr) (5,786 statute files, current versions) and its sibling repositories (§10).
Markers: **[assumption]** = not verified against data, **[decision needed]** = a person has to decide.
Korean statutory phrases are kept in Korean where the meaning depends on the wording (문체 → 양태 등).

The method reference is split into pages under [`docs/method/`](docs/method/). Section numbers are unchanged, so references such as "INSTRUCTIONS §12.3" in the code still resolve through this index.

| Section | Page |
|---|---|
| §0 | [Summary / 한 줄 요약](docs/method/overview.md) |
| §1 | [Pipeline / 단계별 파이프라인](docs/method/overview.md) |
| §2 | [Stage 1: enumeration and IDs / 열거와 ID](docs/method/ids-and-graph.md) |
| §3 | [Stage 2: name and reference graph / 이름·참조 관계도](docs/method/ids-and-graph.md) |
| §4 | [LLM tasks (prompts in `prompts/`) / LLM 작업 지침](docs/method/llm.md) |
| §5 | [Lean modelling conventions (`lean/Lawlean/Core.lean`, `Legal.lean`) / Lean 모델링 규약](docs/method/lean-modelling.md) |
| §6 | [Stage 3: further analyses / 추가 분석 주제 (`03_analyses.py`)](docs/method/analyses.md) |
| §7 | [Quality control / 품질 관리](docs/method/quality.md) |
| §8 | [Recommended order / 권장 진행 순서](docs/method/overview.md) |
| §9 | [Known limits / 알려진 한계](docs/method/quality.md) |
| §10 | [Extension corpora: administrative rules, ordinances, precedents / 확장 코퍼스](docs/method/corpora.md) |
| §11 | [Full run / 전체 실행](docs/method/overview.md) |
| §12 | [Law-specific problems / 법령이라서 생기는 문제](docs/method/law-specific.md) |
