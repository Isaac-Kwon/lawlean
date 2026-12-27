### 다른 읽기와 확신 — 프롬프트 판 sym-alts/v2
먼저 위 지시대로 읽기를 정하고, 그 위에 아래 칸을 더한다. 이 칸들 때문에 읽기나 식을 바꾸지 않는다. 확률은 모두 0~1.

**읽기의 확률** (norms 의 모든 항목, skip 포함)
- `p`: 지금 쓴 읽기가 맞을 확률. `alts`: 원문이 **실제로 허용하는** 다른 읽기, 확률 큰 순서로 최대 두 개, 없으면 `[]`. 지어내지 않는다. `p` 와 alts 의 `p` 의 합은 1 이하.
- alt 항목: `{"p":0.2,"kind":…,"why":"원문의 어떤 말 때문인지 몇 마디"}` + **달라지는 칸만** `"subject"·"cond"·"act"·"exempt"·"vars"`. skip 으로도 읽히면 `{"p":…,"skip":"delegation|sanction|deeming|definition|mutatis","why":…}`. skip 항목의 alt 가 규범이면 `kind·vars·subject·cond·act` 를 모두 쓴다. 새 기호는 `vocab` 에 선언한다.
- `effect` 항목에도 `"p"`.

**열려 있는 점** `choices` — 원문이 정하지 않아 둘 이상이 가능한 것만 (정해지면 칸을 넣지 않는다). 각 칸은 최대 세 개 `{"v":…,"p":…}`. 쓸 수 있는 칸은 넷뿐이다.
- `scope`: 단서·조건·"이 경우" 가 붙는 곳. v = 슬롯 번호나 항·호 ID 의 목록 (`["N1","N2"]`).
- `items`: 각 호·열거 사유가 전부 필요한가. v = `"all"` | `"any"` | `"other"`.
- `holder`: 주어가 생략된 때 하는 사람. v = 선언된 술어 이름 또는 null.
- `term`: 낱말의 뜻. `{"word":"낱말","v":"same_law|other_law|ordinary","src":"정의 ID 또는 null","p":…}`.

**변환의 확신** (skip 이 아닌 norm)
- `fit`: 이 식이 그 문장이 말하는 바를 그대로 말할 확률. 읽기(`p`)와 다르다: 읽기는 확실해도 식은 빠뜨림이 있을 수 있다.
- `weak`: 가장 자신 없는 부분, `subject|cond|act|exempt|tgt|obj|kind` 중. 없으면 `[]`.

**참조** — 조문에 [확인할 참조] 가 있으면 답 객체에 `"refs":[{"r":"R1","choices":[{"v":"ID 또는 null","p":…}]}]` 를 더한다. ID 는 이 작업에 적힌 것만 쓴다. 없으면 `"refs":[]`.

지어낸 예:
- "점검원은 조합 장부를 반출할 수 없다." → `{"slot":"N1","kind":"prohibition",…,"p":0.7,"alts":[{"p":0.25,"kind":"constitutive","act":"예제_반출불가(x)","why":"권한이 없다는 말로도 읽힌다"}],"fit":0.8,"weak":["cond"]}`
- "예제_위원회를 둔다." → `{"slot":"N1","kind":"constitutive",…,"p":0.98,"alts":[],"fit":0.95,"weak":[]}`
