# 5단계: Lean 컴파일

`scripts/05_lean_check.py --out out --lean-root lean --law L011357` (Lean 이 설치된 머신에서 실행)

```mermaid
flowchart LR
  A["out/llm/lean/{uid}.jsonl"] --> B["lean/Lawlean/Gen/{uid}.lean"]
  B --> C[lake env lean]
  C -- 성공 --> D[규범층 파일 확정]
  C -- 오류 --> E["out/llm/lean_errors/{uid}.json"]
  E --> F[04 --task lean 재실행]
  F --> A
```

- LLM 이 `import` / `namespace` 를 넣었으면 걷어내고, 헤더는 스크립트가 통일해서 붙입니다.

```lean
import Lawlean.Core

namespace Lawlean.L011357
open Lawlean
-- (LLM 이 만든 선언)
end Lawlean.L011357
```

- 컴파일 오류는 법령별 JSON 으로 저장되어 4d(`lean`) 작업의 입력으로 되먹여진다 (repair loop).
- `sorry` 와 근거 없는 `axiom` 은 금지입니다. 새 primitive·axiom 은 사람 검토 목록으로 갑니다.

!!! warning "먼저 할 일"
    v0.1 의 `Core.lean` 은 컴파일 검증 전입니다. 5단계를 돌리기 전에 `cd lean && lake build` 로 확인하면 됩니다.
