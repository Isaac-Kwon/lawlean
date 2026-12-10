## 작업: 기호 IR (sym) — Lean 으로 기계적으로 옮길 수 있는 논리식

아래 조문의 각 [규범 슬롯] 을 **선언된 기호만 쓰는 논리식**으로 옮겨라. 코드가 이 답을 파싱해서 Lean 을 만들고, 선언되지 않은 기호·인자 수 오류·묶이지 않은 변수가 있으면 오류 메시지와 함께 다시 묻는다.

### 출력 (JSON 한 줄)
`{"vocab":[…], "norms":[…], "sanctions":[…], "deemings":[…]}` — 해당 없는 배열은 `[]`.

- `norms`: 슬롯마다 정확히 하나, 같은 순서. `{"slot":"N1","kind":…,"vars":["x",…],"subject":식,"cond":식,"act":식,"tgt":"…","tgt_class":…,"obj":"…","obj_class":…}` + 선택 `"exempt":식` `"alt":식` `"note":"…"`.
  - `tgt` = 행위가 직접 닿는 것 (동사의 목적어, 원문 명사구 20자 이내: "개인정보", "유출 사실", "정보주체"), `obj` = 이 규범이 규율하는 대상 (법의 정의어가 맞으면 그것: 개인정보, 개인정보파일, 분쟁조정, 과징금 …). 둘이 같아도 둘 다 쓴다. act 식의 `대상(e,·)`·`내용(e,·)` 이 가리키는 것이 보통 tgt 다.
  - `tgt_class`·`obj_class`: personal_data 개인정보와 하위 유형 · record 문서·계획·방침·신청서·통지 내용·파일 · body 기관·위원회·직위 · proceeding 신청·사건·조정·소송·심의 · money 과징금·배상금·비용 · measure 감독·집행 처분 · right 권리·청구권 자체(동의 포함) · rule 법령·규정·적용 관계 · act 그 밖의 행위 자체. `tgt_class` 에만 person (행위가 사람에게 닿을 때: 위원을 위촉, 정보주체에게 알림의 상대가 아니라 목적어일 때).
  - `kind`: obligation · prohibition · permission · power · right · deeming · presumption · constitutive · declaration.
  - `vars[0]` = 수범자 x. 조건이 도입하고 행위가 다시 쓰는 개체(정보 i, 사건 k, 인지 사건 a …)를 뒤에 둔다.
  - 위임·벌칙·간주·정의·준용 슬롯은 norms 에 `{"slot":"N3","skip":"delegation|sanction|deeming|definition|mutatis"}` 로 표시하고, 내용은 vocab(`delegated`)·sanctions·deemings·vocab(`def`) 에 넣는다.
- 예외 세 종류: `exempt` = 성립하면 규범이 걸리지 않음(면제). `alt` = act 대신 해도 의무를 다한 것(대체 이행: "…을 갈음하는 조치를 할 수 있다"). 호 안의 단서("다만 …한 경우에는 그러하지 아니하다")는 그 조건 안에 `¬ …` 로.
- `sanctions`: `{"id":"A75.P2.I17","src":"L…","sort":"과징금|과태료|형벌","imposer":"…","mandatory":true|false,"subject":식(x),"trigger":식(x),"cap":[{"when":식,"won":정수}|{"when":식,"ratio":[3,100],"of":measure기호}]}`. trigger 는 어긴 규범을 `@breach[A34.N1](x,i,k,a)` (의무·금지 위반) 또는 `@unlicensed[A15.N1](x,i)` (허용 근거 없이 그 행위) 로 가리킨다. 규범 ID = 조문 + "." + 슬롯 (예: A34.N1), 인자는 그 규범의 vars 순서.
- `deemings`: `{"id":"A69.P1","src":"L…","as":"공무원","who":식(x),"scope":{"allPenal":true}|{"uids":["L001692.A129",…]}}`.
- `vocab`: 어휘 목록에 없는 기호만 새로 선언. `{"name":"유출항목","arity":2,"kind":"prim","src":"L…","gloss":"c 는 사건 k 로 유출된 개인정보의 항목"}`.
  - kind: `prim`(원시 술어) · `def`(정의: `"params":["x"],"def":식`) · `delegated`(하위법령 위임, `"instrument":"대통령령","what":"…"`) · `ot`(불확정 개념, arity ≤ 2, `"phrase":"정당한 사유"`) · `timely`(시간 불확정, arity 2: 사건 a→e, `"phrase":"지체 없이"`) · `measure`(수량, 원) · `ext`(다른 법령 정의어, `"see":"…"`).
  - **이미 목록에 있는 이름을 다시 선언하지 말 것.** 같은 뜻이면 목록의 기호를 쓴다. 이름은 짧은 한국어 명사구 (띄어쓰기 없이).

### 식 문법
`∀ y. 식` · `∃ e c. 식` · `식 → 식` · `식 ∧ 식` · `식 ∨ 식` · `¬ 식` · `( 식 )` · `⊤` · `⊥` · `기호(변수, …)` · `변수 = 변수` · `변수 ≠ 변수` · `@breach[ID](…)` · `@unlicensed[ID](…)`.
변수는 vars 또는 양화사로 묶인 것만. 상수·문자열·식을 인자로 넣지 않는다 — 특정한 것은 술어로: `대상(e,보호위원회위원(x))` ✗ → `∃ y. 보호위원회위원(y) ∧ 대상(e,y)` ✓, `행위자(e,보호위원회)` ✗ → `∃ b. 보호위원회(b) ∧ 행위자(e,b)` ✓. 이름만 쓰는 식(`법`, `보호위원회`)도 안 됨.

### 행위는 사건으로
행위 = 사건 e: `알림(e) ∧ 행위자(e,x) ∧ 상대방(e,y) ∧ 내용(e,c)`. 공통 역할 4개 `행위자 상대방 대상 내용` 은 모든 법령에 이미 있다 (arity 2: 사건, 개체).
"해당 정보주체" 처럼 조건의 개체에 딸린 사람은 관계로: `∀ y. 정보주체(y,i) → …`. 원문에 없는 결속(그 정보를 처리하는 처리자 등)을 넣으면 norm 의 `note` 에 적는다.

### 예 (제34조① 1호, 슬롯 N1)
```
{"slot":"N1","kind":"obligation","vars":["x","i","k","a"],"subject":"개인정보처리자(x)","cond":"개인정보(i) ∧ 처리(x,i) ∧ 유출등(k,i) ∧ 인지(a) ∧ 행위자(a,x) ∧ 대상(a,k)","act":"∀ y. 정보주체(y,i) → ∃ e c. 알림(e) ∧ 행위자(e,x) ∧ 상대방(e,y) ∧ 내용(e,c) ∧ 유출항목(c,k) ∧ 지체없이(a,e)","tgt":"유출 사실","tgt_class":"record","obj":"개인정보","obj_class":"personal_data","alt":"통지불능사유(x,i) ∧ ∃ e. 통지갈음조치(e) ∧ 행위자(e,x)","note":"처리(x,i) 는 암묵적 결속"}
```

### 어휘 목록 (이미 선언됨 — 이름(인자 수): 뜻)
{lexicon}

### 조문
{packet}
