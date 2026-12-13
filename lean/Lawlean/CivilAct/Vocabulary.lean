-- SPDX-License-Identifier: Apache-2.0
import Lawlean.Foundation

/-!
# 민법 총칙: standard vocabulary (사람, 성년, 주소, 물건, 부동산, 동산, 친족, 기간) — hand-written

Many laws use words such as 주소, 물건, 부동산, 성년 without defining them; they borrow the Civil Act's sense.
This module records the defining text of those words (`Source`, checked against the pinned corpus) and states
each definition as a proposition (`…definition : Prop`). The base vocabulary symbols (`Lawlean.Base.«물건»`
etc.) are generated and opaque, so a definition cannot be a Lean `def` of them; a proof that needs the
statute's meaning takes the proposition as a hypothesis. `standardTerms` lists word → defining unit → base
symbol, for the pipeline that links undefined words to their source.
-/

namespace Lawlean.CivilAct

open Lawlean Lawlean.Foundation Lawlean.Base

def A3.src : Source := ⟨"L001706.A3", "사람은 생존한 동안 권리와 의무의 주체가 된다."⟩
def A4.src : Source := ⟨"L001706.A4", "사람은 19세로 성년에 이르게 된다."⟩
def A18.P1.src : Source := ⟨"L001706.A18.P1", "생활의 근거되는 곳을 주소로 한다."⟩
def A18.P2.src : Source := ⟨"L001706.A18.P2", "주소는 동시에 두 곳 이상 있을 수 있다."⟩
def A98.src : Source := ⟨"L001706.A98", "본법에서 물건이라 함은 유체물 및 전기 기타 관리할 수 있는 자연력을 말한다."⟩
def A99.P1.src : Source := ⟨"L001706.A99.P1", "토지 및 그 정착물은 부동산이다."⟩
def A99.P2.src : Source := ⟨"L001706.A99.P2", "부동산 이외의 물건은 동산이다."⟩
def A777.src : Source := ⟨"L001706.A777", "친족관계로 인한 법률상 효력은 이 법 또는 다른 법률에 특별한 규정이 없는 한 다음 각호에 해당하는 자에 미친다."⟩
def A777.I1.src : Source := ⟨"L001706.A777.I1", "8촌 이내의 혈족"⟩
def A777.I2.src : Source := ⟨"L001706.A777.I2", "4촌 이내의 인척"⟩
def A777.I3.src : Source := ⟨"L001706.A777.I3", "배우자"⟩

/-! Primitives the text uses but does not define. -/
/-- x 는 (상황 w 에서) 살아 있다. 민법 제3조 "생존한 동안" -/
opaque «생존» : Pred
/-- x 는 유체물. 민법 제98조 -/
opaque «유체물» : Pred
/-- x 는 관리할 수 있는 자연력 (전기 포함). 민법 제98조 -/
opaque «관리할수있는자연력» : Pred
/-- x 는 토지 y 의 정착물. 민법 제99조제1항 -/
opaque «정착물» : Rel
/-- x 는 사람 y 의 생활의 근거되는 곳. 민법 제18조제1항 -/
opaque «생활의근거» : Rel

/-- 제3조: a living human being has legal capacity. -/
def A3.statement : Prop := ∀ w x, «사람» w x → «생존» w x → «권리능력» w x

/-- 제4조: adulthood at 19 completed years (age counted under 제158조, birth day included). -/
def adultAge : Nat := 19
def isAdult (completedYears : Nat) : Bool := adultAge ≤ completedYears

theorem A4.eighteen_is_minor : isAdult 18 = false := rfl
theorem A4.nineteen_is_adult : isAdult 19 = true := rfl

/-- 제18조제1항: 주소 is the place that is the centre of one's life. -/
def A18.definition : Prop := ∀ w p y, «주소» w p y ↔ «생활의근거» w p y

/-- 제18조제2항: one may have two or more 주소 at once. The statute denies uniqueness; nothing in this library
may assume it. As a proposition: it is not part of the law that a person has at most one 주소. -/
def A18.uniqueness : Prop := ∀ w p q y, «주소» w p y → «주소» w q y → p = q

/-- 제98조 (scope "본법에서"): 물건 is a corporeal thing or a controllable natural force. -/
def A98.definition : Prop := ∀ w x, «물건» w x ↔ «유체물» w x ∨ «관리할수있는자연력» w x

/-- 제99조제1항: land and its fixtures are 부동산. -/
def A99.P1.statement : Prop := ∀ w x, («토지» w x ∨ ∃ y, «토지» w y ∧ «정착물» w x y) → «부동산» w x

/-- 제99조제2항: things other than 부동산 are 동산. Read as a definition of 동산 within 물건. -/
def A99.P2.definition : Prop := ∀ w x, «동산» w x ↔ «물건» w x ∧ ¬ «부동산» w x

/-- Under 제99조제2항 every thing is exactly one of 부동산 and 동산. -/
theorem A99.partition (h : A99.P2.definition) {w : World} {x : Entity} (hx : «물건» w x) :
    («부동산» w x ∧ ¬ «동산» w x) ∨ (¬ «부동산» w x ∧ «동산» w x) := by
  by_cases hr : «부동산» w x
  · exact Or.inl ⟨hr, fun hd => ((h w x).1 hd).2 hr⟩
  · exact Or.inr ⟨hr, (h w x).2 ⟨hx, hr⟩⟩

/-- 제99조제1항 with 제99조제2항: land is never 동산. -/
theorem A99.land_not_movable (h1 : A99.P1.statement) (h2 : A99.P2.definition) {w : World} {x : Entity}
    (hl : «토지» w x) : ¬ «동산» w x :=
  fun hd => ((h2 w x).1 hd).2 (h1 w x (Or.inl hl))

/-- Words other laws borrow from the Civil Act: (word, defining unit, base vocabulary symbol).
친족 is delimited by 제777조 (blood relatives within 8 degrees, relatives by marriage within 4, the spouse; the
degrees are not modelled here). 기간 has no definition clause; 제155조 is the article that governs how a period
is counted (제6장), so it is the unit the word is linked to. -/
def standardTerms : List (String × Uid × String) := [
  ("사람",   "L001706.A3",     "Lawlean.Base.«사람»"),
  ("권리능력", "L001706.A3",   "Lawlean.Base.«권리능력»"),
  ("성년",   "L001706.A4",     "Lawlean.Base.«성년»"),
  ("미성년자", "L001706.A5.P1", "Lawlean.Base.«미성년자»"),
  ("주소",   "L001706.A18.P1", "Lawlean.Base.«주소»"),
  ("물건",   "L001706.A98",    "Lawlean.Base.«물건»"),
  ("부동산", "L001706.A99.P1", "Lawlean.Base.«부동산»"),
  ("동산",   "L001706.A99.P2", "Lawlean.Base.«동산»"),
  ("법률행위", "L001706.A103", "Lawlean.Base.«법률행위»"),
  ("의사표시", "L001706.A107.P1", "Lawlean.Base.«의사표시»"),
  ("선의의 제삼자", "L001706.A107.P2", "Lawlean.Base.«제삼자»"),
  ("친족",   "L001706.A777",   "Lawlean.Base.«친족»"),
  ("기간",   "L001706.A155",   "Lawlean.Base.«기간»"),
  ("취소",   "L001706.A141",   "Lawlean.Base.«취소»"),
  ("추인",   "L001706.A143.P1", "Lawlean.Base.«추인»")
]

end Lawlean.CivilAct
