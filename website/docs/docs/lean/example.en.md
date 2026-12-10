# Example — Personal Information Protection Act, Articles 2 and 15(1)

`lean/Lawlean/Examples/PIPA_A15.lean` is a hand-written target output showing the shape of code the LLM `lean` task should produce.

## Source text

> **제15조(개인정보의 수집ㆍ이용)** ① 개인정보처리자는 다음 각 호의 어느 하나에 해당하는 경우에는 개인정보를 수집할 수 있으며 그 수집 목적의 범위에서 이용할 수 있다.
> 1. 정보주체의 동의를 받은 경우
> 2. 법률에 특별한 규정이 있거나 법령상 의무를 준수하기 위하여 불가피한 경우
> 3. … (up to subparagraph 7)

*Gloss:* **Article 15 (Collection and Use of Personal Information)** (1) A personal information controller may collect personal information, and use it within the scope of the purpose of collection, in any of the following cases: 1. where the consent of the data subject has been obtained; 2. where there are special provisions in an Act, or it is unavoidable to comply with a legal obligation; 3. … (up to 7).

## How to read it

| Text | IR | Lean |
|---|---|---|
| 개인정보처리자는 (a personal information controller) | subject | `subject := «개인정보처리자»` (defined in Art. 2 subpara. 5) |
| 다음 각 호의 어느 하나에 해당하는 경우 (in any of the following cases) | conditions c1..c7, `c1 ∨ … ∨ c7` | `cond := fun w x => A15.P1.I1 w x ∨ …` |
| 수집할 수 있으며 (may collect) | kind = permission (private subject) | `kind := .permission` |
| 개인정보를 수집 (collect personal information) | action | `act := «수집»` |
| 정보주체의 동의를 받은 경우 (consent obtained) | c1 | `def A15.P1.I1 : Pred := «정보주체의동의를받음»` |
| 정당한 이익, 명백하게 우선 (legitimate interest, clearly overriding; subpara. 6) | open_texture | `opaque A15.P1.I6 : Pred` |

The defined term `«개인정보»` (personal information) is a `def` transcribing Article 2 subparagraph 1. Concepts the Act does not define, such as "information relating to a living individual", are collected at the top of the file as `opaque` primitives. The delegation ("institutions prescribed by Presidential Decree") is recorded as a `Delegated` value.

!!! note "Still to do"
    - Item (c) of subparagraph 1 (pseudonymized information) is added after subparagraph 1-2 (pseudonymization) is formalized (`TODO(L011357.A2.I1.S3)`).
    - "may use it within the scope of the purpose of collection" should be split out as a separate norm.

## Full source

```lean
--8<-- "lean/Lawlean/Examples/PIPA_A15.lean"
```
