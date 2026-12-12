-- law: 개인정보 보호법 (L011357, MST 289415) 제15조 · 개인정보 보호법 시행령 (L011468, MST 291731) 제14조의2
-- corpus: legalize-kr @ 430ea6e8 (pinned 2026-12-09)
import Lawlean.Sym
import Lawlean.Foundation.Basic

set_option linter.unusedVariables false

/-!
# 개인정보 보호법 제15조 (개인정보의 수집ㆍ이용), 제1항–제3항 — hand-written reading

Written by hand from the pinned text, sentence by sentence. Every `Source` literal is compared with the corpus by
`tests/lean/test_foundation_sources.py`. `Examples/PIPA_A15.lean` is an older sketch of 제1항 that drops the
object of the act; tests keep it as a negative example.

Shape: the norms are `Sym.NormB` values over bound variables, with the shared thematic roles of `Lawlean.Sym`
(an act is an event `e`; `«행위자» w e x` = x does e, `«대상» w e i` = e is done to i).

| Unit | Sentence | Norm here |
|---|---|---|
| 제1항 | "…수집할 수 있으며" | `A15.P1.collect` (permission) |
| 제1항 | "…그 수집 목적의 범위에서 이용할 수 있다" | `A15.P1.use` (permission) |
| 제2항 제1문 | "동의를 받을 때에는 … 알려야 한다" | `A15.P2.inform` (obligation) |
| 제2항 제2문 | "변경하는 경우에도 이를 알리고 동의를 받아야 한다" | `A15.P2.onChange` (obligation) |
| 제3항 | "…대통령령으로 정하는 바에 따라 … 동의 없이 … 이용할 수 있다" | `A15.P3.use` (permission) |
| 시행령 제14조의2제2항 | "…공개하고 … 점검해야 한다" | `Decree.A14_2.P2` (obligation) |

Readings chosen in the definitions (each is said where it is made):
* R1 `A15.P1.use`: the ground of 제1항 governs both verbs ("…경우에는 … 수집할 수 있으며 … 이용할 수 있다"),
  and "그 수집" is the collection made on that ground.
* R2 `«정보주체의동의»`: if a piece of information has several data subjects, each of them consents.
* R3 `A15.P1.I6`: the second sentence of 제6호 ("이 경우 … 에 한한다") is a further condition of the same item.
* R4 `A15.P2.onChange`: "이를" is the changed matter; the new consent is obtained with that notice.
* R5 `A15.P3.use`: consideration of the decree's four matters is part of "대통령령으로 정하는 바에 따라", and the
  outcome of the consideration is an open judgment of its own (`A15.P3.weighed`).

Contested points, stated as named assumptions (`Foundation.Assumption`) and used only as hypotheses:
* `A15.reading.informedConsent` — a consent counts for 제1항제1호 only if the 제2항 notice was given.
* `A15.reading.cumulative` — under 제3항 every one of the decree's four matters must come out in favour of the use.

Judgments the text leaves open ("불가피한", "필요한", "명백하게 … 우선하는", "합리적으로 관련된" …) are
`Sym.evaluative2` with the statutory phrase and unit. Not modelled: time (grounds and acts are read in one
situation `w`), 제22조 (manner of consent), 제22조의2 (children under 14), 제16조 (minimum collection),
제18조제1항 (use beyond the 제15조제1항 range; it names 제1항 and not 제3항).
-/

namespace Lawlean.Examples.PIPA15

open Lawlean Lawlean.Sym Lawlean.Foundation

/-! ## Source text -/
def A15.P1.src : Source := ⟨"L011357.A15.P1", "개인정보처리자는 다음 각 호의 어느 하나에 해당하는 경우에는 개인정보를 수집할 수 있으며 그 수집 목적의 범위에서 이용할 수 있다."⟩
def A15.P1.I1.src : Source := ⟨"L011357.A15.P1.I1", "정보주체의 동의를 받은 경우"⟩
def A15.P1.I2.src : Source := ⟨"L011357.A15.P1.I2", "법률에 특별한 규정이 있거나 법령상 의무를 준수하기 위하여 불가피한 경우"⟩
def A15.P1.I3.src : Source := ⟨"L011357.A15.P1.I3", "공공기관이 법령 등에서 정하는 소관 업무의 수행을 위하여 불가피한 경우"⟩
def A15.P1.I4.src : Source := ⟨"L011357.A15.P1.I4", "정보주체와 체결한 계약을 이행하거나 계약을 체결하는 과정에서 정보주체의 요청에 따른 조치를 이행하기 위하여 필요한 경우"⟩
def A15.P1.I5.src : Source := ⟨"L011357.A15.P1.I5", "명백히 정보주체 또는 제3자의 급박한 생명, 신체, 재산의 이익을 위하여 필요하다고 인정되는 경우"⟩
def A15.P1.I6.src : Source := ⟨"L011357.A15.P1.I6", "개인정보처리자의 정당한 이익을 달성하기 위하여 필요한 경우로서 명백하게 정보주체의 권리보다 우선하는 경우. 이 경우 개인정보처리자의 정당한 이익과 상당한 관련이 있고 합리적인 범위를 초과하지 아니하는 경우에 한한다."⟩
def A15.P1.I7.src : Source := ⟨"L011357.A15.P1.I7", "공중위생 등 공공의 안전과 안녕을 위하여 긴급히 필요한 경우"⟩
def A15.P2.src : Source := ⟨"L011357.A15.P2", "개인정보처리자는 제1항제1호에 따른 동의를 받을 때에는 다음 각 호의 사항을 정보주체에게 알려야 한다. 다음 각 호의 어느 하나의 사항을 변경하는 경우에도 이를 알리고 동의를 받아야 한다."⟩
def A15.P2.I1.src : Source := ⟨"L011357.A15.P2.I1", "개인정보의 수집ㆍ이용 목적"⟩
def A15.P2.I2.src : Source := ⟨"L011357.A15.P2.I2", "수집하려는 개인정보의 항목"⟩
def A15.P2.I3.src : Source := ⟨"L011357.A15.P2.I3", "개인정보의 보유 및 이용 기간"⟩
def A15.P2.I4.src : Source := ⟨"L011357.A15.P2.I4", "동의를 거부할 권리가 있다는 사실 및 동의 거부에 따른 불이익이 있는 경우에는 그 불이익의 내용"⟩
def A15.P3.src : Source := ⟨"L011357.A15.P3", "개인정보처리자는 당초 수집 목적과 합리적으로 관련된 범위에서 정보주체에게 불이익이 발생하는지 여부, 암호화 등 안전성 확보에 필요한 조치를 하였는지 여부 등을 고려하여 대통령령으로 정하는 바에 따라 정보주체의 동의 없이 개인정보를 이용할 수 있다."⟩
def Decree.A14_2.P1.src : Source := ⟨"L011468.A14_2.P1", "개인정보처리자는 법 제15조제3항 또는 제17조제4항에 따라 정보주체의 동의 없이 개인정보를 이용 또는 제공(이하 \"개인정보의 추가적인 이용 또는 제공\"이라 한다)하려는 경우에는 다음 각 호의 사항을 고려해야 한다."⟩
def Decree.A14_2.P1.I1.src : Source := ⟨"L011468.A14_2.P1.I1", "당초 수집 목적과 관련성이 있는지 여부"⟩
def Decree.A14_2.P1.I2.src : Source := ⟨"L011468.A14_2.P1.I2", "개인정보를 수집한 정황 또는 처리 관행에 비추어 볼 때 개인정보의 추가적인 이용 또는 제공에 대한 예측 가능성이 있는지 여부"⟩
def Decree.A14_2.P1.I3.src : Source := ⟨"L011468.A14_2.P1.I3", "정보주체의 이익을 부당하게 침해하는지 여부"⟩
def Decree.A14_2.P1.I4.src : Source := ⟨"L011468.A14_2.P1.I4", "가명처리 또는 암호화 등 안전성 확보에 필요한 조치를 하였는지 여부"⟩
def Decree.A14_2.P2.src : Source := ⟨"L011468.A14_2.P2", "개인정보처리자는 개인정보의 추가적인 이용 또는 제공이 지속적으로 발생하는 경우에는 제1항 각 호의 고려사항에 대한 판단 기준을 법 제30조제1항에 따른 개인정보 처리방침에 공개하고, 법 제31조제1항에 따른 개인정보 보호책임자가 해당 기준에 따라 개인정보의 추가적인 이용 또는 제공을 하고 있는지 여부를 점검해야 한다."⟩

/-! ## Terms of 제2조, taken as given
제15조 uses these defined terms; this file does not unfold their definitions (see `Examples/SymPIPA.lean`). -/
/-- 제2조제1호: i 는 개인정보 -/
opaque «개인정보» : World → Entity → Prop
/-- 제2조제3호: y 는 정보 i 의 정보주체 -/
opaque «정보주체» : World → Entity → Entity → Prop
/-- 제2조제5호: x 는 개인정보처리자 -/
opaque «개인정보처리자» : World → Entity → Prop
/-- 제2조제6호: x 는 공공기관 (나목은 대통령령에 위임) -/
opaque «공공기관» : World → Entity → Prop

/-! ## Acts and facts (primitives: the statute does not define them) -/
/-- e 는 수집 행위 -/
opaque «수집» : World → Entity → Prop
/-- e 는 이용 행위 -/
opaque «이용» : World → Entity → Prop
/-- d 는 개인정보의 수집ㆍ이용에 대한 동의 (제1항제1호의 동의) -/
opaque «수집이용동의» : World → Entity → Prop
/-- e 는 알림 행위 -/
opaque «알림» : World → Entity → Prop
/-- 동의 d 가 제1항제1호의 동의로 인정됨. 제22조(동의 방법), 제22조의2(만 14세 미만), 의사표시의 하자 같은
제15조 밖의 규칙이 정한다. 제2항의 알림이 여기에 드는지는 `A15.reading.informedConsent` 로 따로 둔다. -/
opaque «동의유효» : World → Entity → Prop
/-- 법률에 x 가 i 를 수집ㆍ이용하는 데 관한 특별한 규정이 있음 (제1항제2호 전단) -/
opaque «법률의특별한규정» : World → Entity → Entity → Prop
/-- 이용 e 가 수집 c 의 목적 범위 안에 있음 (목적은 사실, 범위의 폭은 해석) -/
opaque «수집목적범위» : World → Entity → Entity → Prop

/-- x 가 수집 행위 c 로 정보 i 를 수집함 -/
def «수집함» (w : World) (x i c : Entity) : Prop :=
  «수집» w c ∧ «행위자» w c x ∧ «대상» w c i

/-- 정보주체 y 가 개인정보처리자 x 에게 정보 i 의 수집ㆍ이용에 동의 d 를 함 -/
def «동의함» (w : World) (y x i d : Entity) : Prop :=
  «수집이용동의» w d ∧ «행위자» w d y ∧ «상대방» w d x ∧ «대상» w d i

/-- 제1항제1호 "정보주체의 동의를 받은 경우". Reading R2: i 의 정보주체가 있고, 그 모두가 동의함. -/
def «정보주체의동의» (w : World) (x i : Entity) : Prop :=
  (∃ y, «정보주체» w y i) ∧
  ∀ y, «정보주체» w y i → ∃ d, «동의함» w y x i d ∧ «동의유효» w d

/-! ## 제1항 -/
/-- 수집ㆍ이용의 근거: 처리자 x 와 정보 i 에 관한 조건 -/
abbrev Ground := World → Entity → Entity → Prop

def A15.P1.I1 : Ground := fun w x i => «정보주체의동의» w x i

def A15.P1.I2 : Ground := fun w x i =>
  «법률의특별한규정» w x i ∨
  evaluative2 "법령상 의무를 준수하기 위하여 불가피한"
    "L011357.A15.P1.I2" w x i

def A15.P1.I3 : Ground := fun w x i =>
  «공공기관» w x ∧
  evaluative2 "법령 등에서 정하는 소관 업무의 수행을 위하여 불가피한"
    "L011357.A15.P1.I3" w x i

def A15.P1.I4 : Ground := fun w x i =>
  evaluative2 "정보주체와 체결한 계약을 이행하기 위하여 필요한"
    "L011357.A15.P1.I4" w x i ∨
  evaluative2 "계약을 체결하는 과정에서 정보주체의 요청에 따른 조치를 이행하기 위하여 필요한"
    "L011357.A15.P1.I4" w x i

def A15.P1.I5 : Ground :=
  evaluative2 "명백히 정보주체 또는 제3자의 급박한 생명, 신체, 재산의 이익을 위하여 필요하다고 인정되는"
    "L011357.A15.P1.I5"

/-- 제6호 제1문 -/
def A15.P1.I6.main : Ground := fun w x i =>
  evaluative2 "개인정보처리자의 정당한 이익을 달성하기 위하여 필요한"
    "L011357.A15.P1.I6" w x i ∧
  evaluative2 "명백하게 정보주체의 권리보다 우선하는"
    "L011357.A15.P1.I6" w x i

/-- 제6호 제2문 "이 경우 … 에 한한다" (reading R3: 같은 호의 추가 조건) -/
def A15.P1.I6.proviso : Ground := fun w x i =>
  evaluative2 "개인정보처리자의 정당한 이익과 상당한 관련이 있고"
    "L011357.A15.P1.I6" w x i ∧
  ¬ evaluative2 "합리적인 범위를 초과하는"
    "L011357.A15.P1.I6" w x i

def A15.P1.I6 : Ground := fun w x i =>
  A15.P1.I6.main w x i ∧ A15.P1.I6.proviso w x i

def A15.P1.I7 : Ground :=
  evaluative2 "공중위생 등 공공의 안전과 안녕을 위하여 긴급히 필요한"
    "L011357.A15.P1.I7"

/-- "다음 각 호의 어느 하나에 해당하는 경우" -/
def A15.P1.ground : Ground := fun w x i =>
  A15.P1.I1 w x i ∨ A15.P1.I2 w x i ∨ A15.P1.I3 w x i ∨ A15.P1.I4 w x i ∨
  A15.P1.I5 w x i ∨ A15.P1.I6 w x i ∨ A15.P1.I7 w x i

/-- 제1항, 수집: 근거가 있으면 개인정보처리자 x 는 개인정보 i 를 수집할 수 있다. -/
def A15.P1.collect : NormB (Entity × Entity) :=
  { src := "L011357.A15.P1"
    kind := .permission
    subject := fun w (x, i) => «개인정보처리자» w x
    cond := fun w (x, i) =>
      «개인정보» w i ∧ A15.P1.ground w x i
    act := fun w (x, i) =>
      ∃ c, «수집» w c ∧ «행위자» w c x ∧ «대상» w c i }

/-- 제1항, 이용: 같은 근거로 수집 c 를 했으면, 그 수집 목적의 범위에서 i 를 이용할 수 있다 (reading R1). -/
def A15.P1.use : NormB (Entity × Entity × Entity) :=
  { src := "L011357.A15.P1"
    kind := .permission
    subject := fun w (x, i, c) => «개인정보처리자» w x
    cond := fun w (x, i, c) =>
      «개인정보» w i ∧ A15.P1.ground w x i ∧ «수집함» w x i c
    act := fun w (x, i, c) =>
      ∃ e, «이용» w e ∧ «행위자» w e x ∧ «대상» w e i ∧
        «수집목적범위» w e c }

/-! ## 제2항 -/
/-- 알려야 하는 사항. 제4호는 두 부분: 거부할 권리(언제나)와 불이익의 내용(불이익이 있을 때만). -/
inductive A15.P2.Matter where
  | purpose    -- 제1호 개인정보의 수집ㆍ이용 목적
  | items      -- 제2호 수집하려는 개인정보의 항목
  | retention  -- 제3호 개인정보의 보유 및 이용 기간
  | refusal    -- 제4호 동의를 거부할 권리가 있다는 사실
  | detriment  -- 제4호 동의 거부에 따른 불이익이 있는 경우 그 불이익의 내용
  deriving DecidableEq, Repr

/-- 처리자 x 가 i 에 관한 동의를 거부하면 불이익이 있음 -/
opaque «거부불이익» : World → Entity → Entity → Prop
/-- 알림 e 가 정보 i 의 처리에 관한 사항 m 을 전함 -/
opaque «알린사항» : World → Entity → Entity → A15.P2.Matter → Prop
/-- 알림 e 가 동의 d 를 받을 때 행해짐 ("동의를 받을 때에는") -/
opaque «동의받을때» : World → Entity → Entity → Prop
/-- x 가 동의 d 때 알린 i 에 관한 사항 m 을 변경함 -/
opaque «변경» : World → Entity → Entity → Entity → A15.P2.Matter → Prop

/-- 사항 m 을 알려야 하는가: 불이익의 내용은 불이익이 있을 때만 -/
def A15.P2.required (w : World) (x i : Entity) : A15.P2.Matter → Prop
  | .detriment => «거부불이익» w x i
  | _ => True

/-- 동의 d 를 받을 때 x 가 y 에게 i 에 관한 사항 m 을 알림 -/
def A15.P2.notified (w : World) (x y i d : Entity) (m : A15.P2.Matter) : Prop :=
  ∃ e, «알림» w e ∧ «행위자» w e x ∧ «상대방» w e y ∧
    «알린사항» w e i m ∧ «동의받을때» w e d

/-- 제2항 제1문: 제1항제1호의 동의 d 를 받을 때 정보주체 y 에게 각 호의 사항을 알려야 한다. -/
def A15.P2.inform : NormB (Entity × Entity × Entity × Entity) :=
  { src := "L011357.A15.P2"
    kind := .obligation
    subject := fun w (x, y, i, d) => «개인정보처리자» w x
    cond := fun w (x, y, i, d) =>
      «정보주체» w y i ∧ «동의함» w y x i d
    act := fun w (x, y, i, d) =>
      ∀ m, A15.P2.required w x i m → A15.P2.notified w x y i d m }

/-- 제2항 제2문: 사항 m 을 변경하면 그 변경을 알리고 다시 동의를 받아야 한다 (reading R4). -/
def A15.P2.onChange : NormB (Entity × Entity × Entity × Entity × A15.P2.Matter) :=
  { src := "L011357.A15.P2"
    kind := .obligation
    subject := fun w (x, y, i, d, m) => «개인정보처리자» w x
    cond := fun w (x, y, i, d, m) =>
      «정보주체» w y i ∧ «동의함» w y x i d ∧ «변경» w x i d m
    act := fun w (x, y, i, d, m) =>
      ∃ d', «동의함» w y x i d' ∧ A15.P2.notified w x y i d' m }

/-! ## 제3항 and 시행령 제14조의2 -/
/-- 시행령 제14조의2제1항 각 호: 고려해야 하는 사항 -/
inductive A15.P3.Factor where
  | related      -- 제1호 당초 수집 목적과 관련성이 있는지 여부
  | foreseeable  -- 제2호 추가적인 이용에 대한 예측 가능성이 있는지 여부
  | undueHarm    -- 제3호 정보주체의 이익을 부당하게 침해하는지 여부
  | safeguards   -- 제4호 가명처리 또는 암호화 등 안전성 확보에 필요한 조치를 하였는지 여부
  deriving DecidableEq, Repr

/-- 제3항의 위임: "대통령령으로 정하는 바에 따라" → 시행령 제14조의2 -/
def A15.P3.delegated : Delegated A15.P3.Factor :=
  { src := "L011357.A15.P3", instrument := "대통령령"
    what := "대통령령으로 정하는 바에 따라 (시행령 제14조의2: 제1항 고려사항 네 가지, 제2항 공개ㆍ점검)" }

/-- x 가 이용 e 에 대해 사항 f 를 고려함 (시행령 제14조의2제1항 "고려해야 한다") -/
opaque «고려함» : World → Entity → Entity → A15.P3.Factor → Prop
/-- 이용 e 에 대한 사항 f 의 답이 이용 쪽에 있음 (관련성 있음, 예측 가능, 부당 침해 없음, 안전조치 함) -/
opaque «충족» : World → Entity → Entity → A15.P3.Factor → Prop

/-- 고려한 결과 x 의 이용 e 가 허용되는 쪽으로 판단됨. 법률은 고려할 사항만 들고 ("…등을 고려하여")
판단의 방법은 정하지 않으므로 열린 판단으로 둔다 (reading R5). -/
def A15.P3.weighed : World → Entity → Entity → Prop :=
  evaluative2
    "불이익이 발생하는지 여부, 암호화 등 안전성 확보에 필요한 조치를 하였는지 여부 등을 고려하여"
    "L011357.A15.P3"

/-- 제3항: 처리자 x 는 수집 c 로 얻은 i 를, 당초 수집 목적과 합리적으로 관련된 범위에서, 시행령이 정한
사항을 고려하여, 정보주체의 동의 없이 이용할 수 있다. 동의는 조건에 나오지 않는다. -/
def A15.P3.use : NormB (Entity × Entity × Entity) :=
  { src := "L011357.A15.P3"
    kind := .permission
    subject := fun w (x, i, c) => «개인정보처리자» w x
    cond := fun w (x, i, c) =>
      «개인정보» w i ∧ «수집함» w x i c
    act := fun w (x, i, c) =>
      ∃ e, «이용» w e ∧ «행위자» w e x ∧ «대상» w e i ∧
        evaluative2 "당초 수집 목적과 합리적으로 관련된 범위"
          "L011357.A15.P3" w e c ∧
        (∀ f, «고려함» w x e f) ∧
        A15.P3.weighed w x e }

/-- x 의 추가적인 이용 또는 제공이 지속적으로 발생함 -/
opaque «추가이용지속» : World → Entity → Prop
/-- x 가 고려사항에 대한 판단 기준을 개인정보 처리방침(법 제30조제1항)에 공개함 -/
opaque «판단기준공개» : World → Entity → Prop
/-- x 의 개인정보 보호책임자(법 제31조제1항)가 그 기준에 따른 이용인지 점검함 -/
opaque «책임자점검» : World → Entity → Prop

/-- 시행령 제14조의2제2항 (대통령령). 제3항 허용의 조건이 아니라 별도 의무로 읽었다. -/
def Decree.A14_2.P2 : NormB Entity :=
  { src := "L011468.A14_2.P2"
    kind := .obligation
    subject := fun w x => «개인정보처리자» w x
    cond := fun w x => «추가이용지속» w x
    act := fun w x => «판단기준공개» w x ∧ «책임자점검» w x }

/-! ## Contested readings (named assumptions, never axioms) -/

/-- 제2항의 알림을 하지 않고 받은 동의는 제1항제1호의 동의가 아니다. -/
def A15.reading.informedConsent : Assumption :=
  { name := "L011357.A15.P2.notice-conditions-consent"
    claim := ∀ w x y i d, «동의함» w y x i d → «동의유효» w d →
      ∀ m, A15.P2.required w x i m → A15.P2.notified w x y i d m
    basis := "제2항은 알릴 의무만 정하고, 알리지 않은 동의의 효과는 정하지 않는다. " ++
      "그 동의를 제1호의 동의로 보지 않는 읽기와 의무 위반에 그친다는 읽기가 있을 수 있다." }

/-- 제3항: 시행령의 네 사항이 모두 이용 쪽이어야 한다 (모두 충족). 반대 읽기는 종합 판단 (`weighed` 만). -/
def A15.reading.cumulative : Assumption :=
  { name := "L011357.A15.P3.factors-cumulative"
    claim := ∀ w x e, A15.P3.weighed w x e → ∀ f, «충족» w x e f
    basis := "시행령 제14조의2제1항은 '고려해야 한다'고만 한다. 네 사항을 각각의 요건으로 " ++
      "보는지, 종합하여 판단할 요소로 보는지는 해석에 달려 있다." }

/-! ## Checks -/

/-- 정보주체 모두의 유효한 동의가 있으면 수집이 허용된다 (제1항제1호). -/
theorem A15.P1.consent_licenses (w : World) (x i c : Entity)
    (hx : «개인정보처리자» w x) (hi : «개인정보» w i) (hc : «수집함» w x i c)
    (h1 : «정보주체의동의» w x i) : A15.P1.collect.licenses w (x, i) :=
  ⟨Or.inl rfl, ⟨hx, ⟨hi, Or.inl h1⟩, not_false⟩, ⟨c, hc⟩⟩

/-- 제1항의 이용 허용은 수집 근거 없이는 걸리지 않는다 (reading R1). -/
theorem A15.P1.use_needs_ground (w : World) (x i c : Entity)
    (h : A15.P1.use.applies w (x, i, c)) : A15.P1.ground w x i :=
  h.2.1.2.1

/-- 제6호 제2문이 맞지 않으면 제6호는 근거가 되지 않는다. -/
theorem A15.P1.I6_needs_proviso (w : World) (x i : Entity)
    (h : ¬ A15.P1.I6.proviso w x i) : ¬ A15.P1.I6 w x i :=
  fun h6 => h h6.2

/-- 제3항의 이용 허용에는 동의가 조건으로 나오지 않는다: 동의가 전혀 없어도 적용될 수 있다. -/
theorem A15.P3.no_consent_needed (w : World) (x i c : Entity)
    (hx : «개인정보처리자» w x) (hi : «개인정보» w i) (hc : «수집함» w x i c)
    (_noConsent : ∀ y d, ¬ «동의함» w y x i d) : A15.P3.use.applies w (x, i, c) :=
  ⟨hx, ⟨hi, hc⟩, not_false⟩

/-- informedConsent 아래에서: 거부권을 알리지 않았다면 제1호(동의)는 근거가 아니다. -/
theorem A15.P1.I1_needs_refusal_notice (hr : A15.reading.informedConsent.claim)
    (w : World) (x i y : Entity) (hy : «정보주체» w y i)
    (hno : ∀ d, ¬ A15.P2.notified w x y i d .refusal) : ¬ A15.P1.I1 w x i :=
  fun ⟨_, hall⟩ =>
    let ⟨d, hd, hv⟩ := hall y hy
    hno d (hr w x y i d hd hv .refusal trivial)

/-- cumulative 아래에서: 안전조치 사항이 충족되지 않으면 제3항으로 이용할 수 없다. -/
theorem A15.P3.needs_safeguards (hr : A15.reading.cumulative.claim)
    (w : World) (x i c : Entity) (hno : ∀ e, ¬ «충족» w x e .safeguards) :
    ¬ A15.P3.use.act w (x, i, c) :=
  fun ⟨e, _, _, _, _, _, hw⟩ => hno e (hr w x e hw .safeguards)

end Lawlean.Examples.PIPA15
