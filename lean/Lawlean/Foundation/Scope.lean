-- SPDX-License-Identifier: Apache-2.0
import Lawlean.Core
import Lawlean.Foundation.Basic

/-!
# Lawlean.Foundation.Scope — where a whole law applies (`LawScopeFilter`)

General laws limit their own reach in two ways:

* **exclusion** (적용 제외): "이 법은 다음 각 호의 어느 하나에 해당하는 사항에 대하여는 적용하지 아니한다"
  (행정절차법 제3조제2항). Listed matters are outside the law, whatever its articles say.
* **subsidiarity** (보충 적용): "다른 법률에 특별한 규정이 있는 경우를 제외하고는 이 법에서 정하는 바에
  따른다" (행정절차법 제3조제1항, 행정기본법 제5조제1항). The law applies unless another law has a special
  provision on the matter.

`LawScopeFilter.restrict` folds a filter into every norm of the law, through `Norm.jurisdiction` (the norm's
field for "where it applies"), so the article's own condition `cond` stays as written. Two facts make the
filter safe to use in checks: a restricted norm never applies to an excluded matter, and restriction can only
remove conflict candidates, never add them (`Conflict.of_restrict_left`).

Whether a matter falls under an item (many items are evaluative, e.g. 제3조제2항제7호 "현저히 해칠 우려") and
whether another law's provision counts as "특별한 규정" are judgments. Items are opaque predicates per item
UID (`ScopeMatter`); the special-provision test is an explicit parameter `special` of `restrict`.
-/

namespace Lawlean.Foundation

/-- Matters covered by an exclusion item, one opaque predicate per item UID. Its content is left to case law
and the delegated decree where the item delegates (e.g. 행정절차법 제3조제2항제9호 → 대통령령). -/
opaque ScopeMatter (item : Uid) : Pred

/-- One exclusion item: its source text and the matters it covers. Most items limit the whole law (행정절차법
제3조제2항). Some limit one provision only: 행정기본법 제36조제8항 says "이 조를 적용하지 아니한다". `within` names
the units (each with everything below it) whose norms the item limits; empty means every norm of the law. -/
structure ScopeItem where
  src    : Source
  matter : Pred := ScopeMatter src.uid
  within : List Uid := []

/-- The item limits the norm `n`: it covers the whole law, or `n` stands in one of the units of `within`. -/
def ScopeItem.governs (i : ScopeItem) (n : Norm) : Prop :=
  i.within = [] ∨ ∃ u ∈ i.within, n.src = u ∨ (u ++ ".").isPrefixOf n.src = true

/-- The self-limitation of a law. -/
structure LawScopeFilter where
  /-- the law whose application is limited, e.g. "L001362" -/
  law        : Uid
  /-- matters excluded from the law (적용 제외) -/
  excluded   : List ScopeItem := []
  /-- the law yields to a special provision of another law (보충 적용), with the clause that says so -/
  subsidiary : Option Source := none

namespace LawScopeFilter

/-- The matter falls under some exclusion item that limits the norm `n`. -/
def Excluded (f : LawScopeFilter) (n : Norm) (w : World) (x : Entity) : Prop :=
  ∃ i ∈ f.excluded, i.governs n ∧ i.matter w x

/-- The law reaches the matter for the norm `n`: not excluded, and (if subsidiary) no special provision governs it.
`special w x` = another law has a special provision for this matter (a judgment, passed in). -/
def Reaches (f : LawScopeFilter) (special : Pred) (n : Norm) (w : World) (x : Entity) : Prop :=
  ¬ f.Excluded n w x ∧ (f.subsidiary.isSome → ¬ special w x)

/-- A norm of the law, restricted to the law's reach. -/
def restrict (f : LawScopeFilter) (special : Pred) (n : Norm) : Norm :=
  { n with jurisdiction := fun w x => n.jurisdiction w x ∧ f.Reaches special n w x }

variable (f : LawScopeFilter) (special : Pred) (n : Norm)

theorem restrict_applies_iff (w : World) (x : Entity) :
    (f.restrict special n).applies w x ↔ n.applies w x ∧ f.Reaches special n w x := by
  simp only [restrict, Norm.applies]
  constructor
  · rintro ⟨⟨hj, hr⟩, hs, hc, he⟩; exact ⟨⟨hj, hs, hc, he⟩, hr⟩
  · rintro ⟨⟨hj, hs, hc, he⟩, hr⟩; exact ⟨⟨hj, hr⟩, hs, hc, he⟩

/-- A restricted norm never applies to an excluded matter. -/
theorem not_applies_of_excluded {w : World} {x : Entity} (h : f.Excluded n w x) :
    ¬ (f.restrict special n).applies w x := fun ha =>
  ((f.restrict_applies_iff special n w x).1 ha).2.1 h

/-- A subsidiary law's norm does not apply where a special provision governs. -/
theorem not_applies_of_special {w : World} {x : Entity} (hs : f.subsidiary.isSome) (h : special w x) :
    ¬ (f.restrict special n).applies w x := fun ha =>
  ((f.restrict_applies_iff special n w x).1 ha).2.2 hs h

theorem violatedBy_of_restrict {w : World} {x : Entity} (h : (f.restrict special n).violatedBy w x) :
    n.violatedBy w x := by
  have key : (f.restrict special n).applies w x → n.applies w x :=
    fun ha => ((f.restrict_applies_iff special n w x).1 ha).1
  unfold Norm.violatedBy at h ⊢
  simp only [restrict] at h
  cases hk : n.kind <;> simp only [hk] at h ⊢
  · exact ⟨key h.1, h.2⟩
  · exact ⟨key h.1, h.2⟩

theorem licenses_of_restrict {w : World} {x : Entity} (h : (f.restrict special n).licenses w x) :
    n.licenses w x :=
  ⟨h.1, ((f.restrict_applies_iff special n w x).1 h.2.1).1, h.2.2⟩

end LawScopeFilter

/-- Restricting a norm to its law's reach can only remove conflicts. -/
theorem Conflict.of_restrict_left {f : LawScopeFilter} {special : Pred} {n m : Norm}
    (h : Conflict (f.restrict special n) m) : Conflict n m :=
  let ⟨w, x, hv, hl⟩ := h
  ⟨w, x, f.violatedBy_of_restrict special n hv, hl⟩

theorem Conflict.of_restrict_right {f : LawScopeFilter} {special : Pred} {n m : Norm}
    (h : Conflict n (f.restrict special m)) : Conflict n m :=
  let ⟨w, x, hv, hl⟩ := h
  ⟨w, x, hv, f.licenses_of_restrict special m hl⟩

/-! ## Instances (hand-written from the pinned corpus) -/

namespace Scope

/-- 행정절차법 (L001362) 제3조: subsidiary (제1항) and nine excluded matters (제2항). -/
def adminProcedureAct : LawScopeFilter where
  law := "L001362"
  subsidiary := some ⟨"L001362.A3.P1", "처분, 신고, 확약, 위반사실 등의 공표, 행정계획, 행정상 입법예고, 행정예고 및 행정지도의 절차(이하 \"행정절차\"라 한다)에 관하여 다른 법률에 특별한 규정이 있는 경우를 제외하고는 이 법에서 정하는 바에 따른다."⟩
  excluded := [
    { src := ⟨"L001362.A3.P2.I1", "국회 또는 지방의회의 의결을 거치거나 동의 또는 승인을 받아 행하는 사항"⟩ },
    { src := ⟨"L001362.A3.P2.I2", "법원 또는 군사법원의 재판에 의하거나 그 집행으로 행하는 사항"⟩ },
    { src := ⟨"L001362.A3.P2.I3", "헌법재판소의 심판을 거쳐 행하는 사항"⟩ },
    { src := ⟨"L001362.A3.P2.I4", "각급 선거관리위원회의 의결을 거쳐 행하는 사항"⟩ },
    { src := ⟨"L001362.A3.P2.I5", "감사원이 감사위원회의의 결정을 거쳐 행하는 사항"⟩ },
    { src := ⟨"L001362.A3.P2.I6", "형사(刑事), 행형(行刑) 및 보안처분 관계 법령에 따라 행하는 사항"⟩ },
    { src := ⟨"L001362.A3.P2.I7", "국가안전보장ㆍ국방ㆍ외교 또는 통일에 관한 사항 중 행정절차를 거칠 경우 국가의 중대한 이익을 현저히 해칠 우려가 있는 사항"⟩ },
    { src := ⟨"L001362.A3.P2.I8", "심사청구, 해양안전심판, 조세심판, 특허심판, 행정심판, 그 밖의 불복절차에 따른 사항"⟩ },
    { src := ⟨"L001362.A3.P2.I9", "「병역법」에 따른 징집ㆍ소집, 외국인의 출입국ㆍ난민인정ㆍ귀화, 공무원 인사 관계 법령에 따른 징계와 그 밖의 처분, 이해 조정을 목적으로 하는 법령에 따른 알선ㆍ조정ㆍ중재(仲裁)ㆍ재정(裁定) 또는 그 밖의 처분 등 해당 행정작용의 성질상 행정절차를 거치기 곤란하거나 거칠 필요가 없다고 인정되는 사항과 행정절차에 준하는 절차를 거친 사항으로서 대통령령으로 정하는 사항"⟩ }
  ]

/-- 행정기본법 (L014041) 제5조제1항: subsidiary. Three provisions switch themselves off for matters of their own
(each item limits only the provisions named in `within`, so a norm of 제5조 is never restricted by them):
제30조제3항 (제5절 행정상 강제: 제30조–제33조), 제36조제8항 (이 조) and 제37조제8항 (이 조). -/
def adminBasicAct : LawScopeFilter where
  law := "L014041"
  subsidiary := some ⟨"L014041.A5.P1", "행정에 관하여 다른 법률에 특별한 규정이 있는 경우를 제외하고는 이 법에서 정하는 바에 따른다."⟩
  excluded := [
    -- 제30조제3항: two matters in one clause, kept as one item
    { src := ⟨"L014041.A30.P3", "형사(刑事), 행형(行刑) 및 보안처분 관계 법령에 따라 행하는 사항이나 외국인의 출입국ㆍ난민인정ㆍ귀화ㆍ국적회복에 관한 사항에 관하여는 이 절을 적용하지 아니한다."⟩,
      within := ["L014041.A30", "L014041.A31", "L014041.A32", "L014041.A33"] },
    -- 제36조제8항 (이의신청)
    { src := ⟨"L014041.A36.P8.I1", "공무원 인사 관계 법령에 따른 징계 등 처분에 관한 사항"⟩, within := ["L014041.A36"] },
    { src := ⟨"L014041.A36.P8.I2", "「국가인권위원회법」 제30조에 따른 진정에 대한 국가인권위원회의 결정"⟩, within := ["L014041.A36"] },
    { src := ⟨"L014041.A36.P8.I3", "「노동위원회법」 제2조의2에 따라 노동위원회의 의결을 거쳐 행하는 사항"⟩, within := ["L014041.A36"] },
    { src := ⟨"L014041.A36.P8.I4", "형사, 행형 및 보안처분 관계 법령에 따라 행하는 사항"⟩, within := ["L014041.A36"] },
    { src := ⟨"L014041.A36.P8.I5", "외국인의 출입국ㆍ난민인정ㆍ귀화ㆍ국적회복에 관한 사항"⟩, within := ["L014041.A36"] },
    { src := ⟨"L014041.A36.P8.I6", "과태료 부과 및 징수에 관한 사항"⟩, within := ["L014041.A36"] },
    -- 제37조제8항 (처분의 재심사)
    { src := ⟨"L014041.A37.P8.I1", "공무원 인사 관계 법령에 따른 징계 등 처분에 관한 사항"⟩, within := ["L014041.A37"] },
    { src := ⟨"L014041.A37.P8.I2", "「노동위원회법」 제2조의2에 따라 노동위원회의 의결을 거쳐 행하는 사항"⟩, within := ["L014041.A37"] },
    { src := ⟨"L014041.A37.P8.I3", "형사, 행형 및 보안처분 관계 법령에 따라 행하는 사항"⟩, within := ["L014041.A37"] },
    { src := ⟨"L014041.A37.P8.I4", "외국인의 출입국ㆍ난민인정ㆍ귀화ㆍ국적회복에 관한 사항"⟩, within := ["L014041.A37"] },
    { src := ⟨"L014041.A37.P8.I5", "과태료 부과 및 징수에 관한 사항"⟩, within := ["L014041.A37"] },
    { src := ⟨"L014041.A37.P8.I6", "개별 법률에서 그 적용을 배제하고 있는 경우"⟩, within := ["L014041.A37"] }
  ]

/-- A matter under 행정절차법 제3조제2항제6호 (criminal, penal execution, security measures) is outside every
norm of that Act. -/
theorem adminProcedure_not_criminal_matters (special : Pred) (n : Norm) (w : World) (x : Entity)
    (h : ScopeMatter "L001362.A3.P2.I6" w x) : ¬ (adminProcedureAct.restrict special n).applies w x :=
  adminProcedureAct.not_applies_of_excluded special n
    ⟨_, List.mem_cons_of_mem _ (List.mem_cons_of_mem _ (List.mem_cons_of_mem _ (List.mem_cons_of_mem _
      (List.mem_cons_of_mem _ (List.mem_cons_self ..))))), Or.inl rfl, h⟩

/-- 행정기본법 제36조제8항제6호: a fine matter (과태료 부과 및 징수) is outside every norm of 제36조 (이의신청). -/
theorem adminBasic_fine_no_objection (special : Pred) (n : Norm) (w : World) (x : Entity)
    (hn : n.src = "L014041.A36") (h : ScopeMatter "L014041.A36.P8.I6" w x) :
    ¬ (adminBasicAct.restrict special n).applies w x :=
  adminBasicAct.not_applies_of_excluded special n
    ⟨_, List.mem_cons_of_mem _ (List.mem_cons_of_mem _ (List.mem_cons_of_mem _ (List.mem_cons_of_mem _
      (List.mem_cons_of_mem _ (List.mem_cons_of_mem _ (List.mem_cons_self ..)))))),
      Or.inr ⟨"L014041.A36", List.mem_singleton_self _, Or.inl hn⟩, h⟩

/-- An item limited to 제36조 does not limit a norm of 제5조: 제5조제1항 is not restricted by 제36조제8항. -/
theorem adminBasic_objection_items_stay_in_A36 (i : ScopeItem) (hi : i.within = ["L014041.A36"]) (n : Norm)
    (hn : n.src = "L014041.A5.P1") : ¬ i.governs n := by
  simp [ScopeItem.governs, hi, hn, String.isPrefixOf]

end Scope

end Lawlean.Foundation
