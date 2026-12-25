-- SPDX-License-Identifier: Apache-2.0
import Lawlean.Effect.Proofs
import Lawlean.Sym

/-!
# How the effect slot agrees with `Lawlean.Sym`

`Lawlean.Sym.NormB κ` states a norm over a world as propositions: it applies when `subject ∧ cond ∧ ¬ exempt`. It has
no facts and computes nothing. `Lawlean.Effect` computes from a partial list of facts. They meet on the question
*does the norm apply*, when the facts of each situation `(w, k)` are read by a function `F w k` and a rule is read as
the norm `toNorm`: its `when_` is the condition, its provisos `unless_` are the exemption, both evaluated on `F w k`.

## What agrees (theorems below)

* `applies_of_yes`, `not_applies_of_no`: for any facts `f` that are part of `F w k` (something may still be unknown),
  the slot's decision `yes` implies that the norm applies, and `no` that it does not. So a provision read by the slot
  from partial facts never contradicts the Sym norm on the complete ones. `applies_iff` is the case where the slot can
  decide.
* `run_duty_applies`: the same for the whole evaluator. In a rule list of duties whose conditions read only input
  facts, a duty that `run` reports as definitely owed is the duty of some rule of the list whose Sym norm applies.

The subject is a parameter of `toNorm`: the slot has no predicate for who is addressed (a run names its persons in
`Scope`), so the theorems assume `subject w k`.

## What does not agree, or is not stated by one side

* Performance and breach. `NormB.act`, `alt`, `violatedBy`, `unlicensed`, `licenses` have no counterpart: a
  `.duty` effect records the duty and links to the article that says what follows, and nothing is observed to have been
  done or omitted.
* Modality. The slot's effects (`bar`, `validity`, `countAs`, `value`, …) are not the `Modality` of a Sym norm, and no
  translation between them is claimed; `toNorm` takes the modality from the caller.
* Priority. `NormB.overrides` is a list of units with no meaning given in `Sym`; the slot's `Rule.overrides` (between
  rules setting one name) and `derogate` do compute, and are outside `toNorm`.
* Sanctions and deeming. `SanctionB.capOk` is an abstract proposition and `Deeming.scopeUids` a scope by unit id; the
  slot writes a ceiling as `.value name .atMost e` and deeming as `.countAs`, with no unit scope.
* Open texture. A Sym `opaque` predicate is a proposition that may be neither provable nor refutable; here it is a
  flag that the facts give or leave unknown.
-/

namespace Lawlean
namespace Effect

/-- a rule read as a `Sym` norm over the facts `F` of each situation -/
def toNorm {κ : Type} (r : Rule) (src : Uid) (kind : Modality) (subject act : World → κ → Prop)
    (F : World → κ → Facts) : Sym.NormB κ :=
  { src, kind, subject, act,
    cond := fun w k => r.when_.eval (F w k) = .yes,
    exempt := fun w k => ∃ c ∈ r.unless_, c.eval (F w k) = .yes }

theorem defeat_no : ∀ (l : List Cond) (f : Facts), defeat l f = .no → ∀ c ∈ l, c.eval f = .no
  | [], _, _, _, h => by cases h
  | a :: t, f, h, c, hc => by
    have both : a.eval f = .no ∧ defeat t f = .no := by
      revert h
      simp only [defeat]
      cases a.eval f <;> cases defeat t f <;> simp [Tri.or, Tri.and, Tri.not]
    rcases List.mem_cons.mp hc with rfl | hc
    · exact both.1
    · exact defeat_no t f both.2 c hc

theorem defeat_yes : ∀ (l : List Cond) (f : Facts), defeat l f = .yes → ∃ c ∈ l, c.eval f = .yes
  | [], _, h => by cases h
  | a :: t, f, h => by
    have one : a.eval f = .yes ∨ defeat t f = .yes := by
      revert h
      simp only [defeat]
      cases a.eval f <;> cases defeat t f <;> simp [Tri.or, Tri.and, Tri.not]
    rcases one with h | h
    · exact ⟨a, List.mem_cons_self .., h⟩
    · obtain ⟨c, hc, e⟩ := defeat_yes t f h
      exact ⟨c, List.mem_cons_of_mem _ hc, e⟩

section Norm
variable {κ : Type} (r : Rule) (src : Uid) (kind : Modality) (subject act : World → κ → Prop)
  (F : World → κ → Facts) (w : World) (k : κ)

theorem applies_of_yes {f : Facts} (part : Sub f (F w k)) (who : subject w k) (h : r.cond f = .yes) :
    (toNorm r src kind subject act F).applies w k := by
  have full : r.cond (F w k) = .yes := (ruleCond_mono r part).1 h
  obtain ⟨hw, hu⟩ := tri_and_yes _ _ full
  refine ⟨who, hw, ?_⟩
  rintro ⟨c, hc, hy⟩
  have := defeat_no _ _ (tri_not_yes _ hu) c hc
  rw [this] at hy
  cases hy

theorem not_applies_of_no {f : Facts} (part : Sub f (F w k)) (h : r.cond f = .no) :
    ¬ (toNorm r src kind subject act F).applies w k := by
  have full : r.cond (F w k) = .no := (ruleCond_mono r part).2 h
  rintro ⟨_, hw, hx⟩
  have hw : r.when_.eval (F w k) = .yes := hw
  rcases tri_and_no _ _ full with h | h
  · rw [hw] at h; cases h
  · exact hx (defeat_yes _ _ (tri_not_no _ h))

/-- when the slot can decide from the facts of the situation, it decides what the norm says -/
theorem applies_iff (who : subject w k) (decided : ∀ ns, r.cond (F w k) ≠ .unknown ns) :
    (toNorm r src kind subject act F).applies w k ↔ r.cond (F w k) = .yes := by
  constructor
  · intro h
    cases hc : r.cond (F w k) with
    | yes => rfl
    | no => exact absurd h (not_applies_of_no r src kind subject act F w k (fun _ _ h => h) hc)
    | unknown ns => exact absurd hc (decided ns)
  · exact applies_of_yes r src kind subject act F w k (fun _ _ h => h) who

end Norm

/-! ## the whole evaluator: rule lists of duties -/

/-- a list of duties at stage 0 -/
def Duties (rs : List Rule) : Prop := ∀ r ∈ rs, (∃ b w l, r.eff = .duty b w l) ∧ r.stage = 0

/-- A definite duty of `run` is the duty of a rule whose `Sym` norm applies. Hypotheses: the rules are duties; no
condition reads a name that a rule writes (`flat`); the inputs give no value for a written name (`free`); what the
inputs say is true in the situation (`part`). -/
theorem run_duty_applies {κ : Type} (rs : List Rule) (duties : Duties rs) (scopes : List Scope)
    (inputs : List (Key × Val))
    (flat : ∀ i ∈ (mkEnv (isort mle rs) scopes inputs).insts, ∀ n ∈ i.condReads,
      (mkEnv (isort mle rs) scopes inputs).keys.contains (i.resolve n) = false)
    (free : ∀ k ∈ (mkEnv (isort mle rs) scopes inputs).keys, lookK inputs k = none)
    (x : Entry) (hx : x ∈ run rs scopes inputs) (holds : x.res = .ok (.bool true))
    (src : Uid) (kind : Modality) (subject act : World → κ → Prop) (F : World → κ → Facts) (w : World) (k : κ)
    (who : subject w k)
    (part : ∀ i ∈ (mkEnv (isort mle rs) scopes inputs).insts, ∀ n v,
      lookIn inputs (i.resolve n) n = some v → (F w k).get n = some v) :
    ∃ i ∈ (mkEnv (isort mle rs) scopes inputs).insts, i.m ∈ rs ∧ x.key ∈ i.outKeys ∧
      (toNorm i.m src kind subject act F).applies w k := by
  generalize he : mkEnv (isort mle rs) scopes inputs = e at flat free part ⊢
  have einputs : e.inputs = inputs := by rw [← he]; rfl
  have mem : ∀ i ∈ e.insts, i.m ∈ rs := by
    intro i hi
    rw [← he] at hi
    simp only [mkEnv, List.mem_flatMap, List.mem_map, List.mem_filter] at hi
    obtain ⟨_, _, m, ⟨hm, _⟩, rfl⟩ := hi
    exact (mem_isort mle m rs).mp hm
  have shape : ∀ i ∈ e.insts, (∃ b w l, i.m.eff = .duty b w l) ∧ i.m.stage = 0 :=
    fun i hi => duties i.m (mem i hi)
  have noDer : ∀ i, derogators e.insts i = [] := by
    intro i
    refine List.filter_eq_nil_iff.mpr (fun d hd => ?_)
    obtain ⟨⟨b, w, l, h⟩, _⟩ := shape d hd
    simp [h]
  -- the facts a rule's condition sees are the inputs, whatever is assigned to the written names
  have see : ∀ (M M' : Key → Option Val), ∀ i ∈ e.insts,
      mfacts e M i i.condReads = mfacts e M' i i.condReads := by
    intro M M' i hi
    have same : ∀ names : List String, (∀ n ∈ names, e.keys.contains (i.resolve n) = false) →
        mfacts e M i names = mfacts e M' i names := by
      intro names
      induction names with
      | nil => intro _; rfl
      | cons a t ih =>
        intro h
        have ht := ih (fun n hn => h n (List.mem_cons_of_mem _ hn))
        unfold mfacts at ht ⊢
        simp only [List.filterMap_cons, h a (List.mem_cons_self ..), Bool.false_eq_true, ite_false, ht]
    exact same _ (flat i hi)
  let A : Inst → Bool := fun i =>
    match i.m.cond (mfacts e (fun _ => none) i i.condReads) with
    | .yes => true
    | _ => false
  let M : Key → Option Val := fun key => if (e.writers key).filter A = [] then none else some (.bool true)
  have Ayes : ∀ i ∈ e.insts, A i = true → i.m.cond (mfacts e M i i.condReads) = .yes := by
    intro i hi h
    rw [see M (fun _ => none) i hi]
    revert h
    simp only [A]
    cases i.m.cond (mfacts e (fun _ => none) i i.condReads) <;> simp
  have says : ∀ key, ∀ i ∈ e.insts, ∀ v, Says e M key i v → v = .bool true := by
    intro key i hi v ⟨g, hy, hg⟩
    obtain ⟨⟨b, w, l, h⟩, _⟩ := shape i hi
    rw [h] at hy
    delta Eff.yield at hy; dsimp only at hy
    injection hy with hy
    subst hy
    simp only [Facts.get] at hg
    split at hg
    · injection hg with hg; exact hg.symm
    · cases hg
  have exact_ : ∀ i ∈ e.insts, isExact i = true := by
    intro i hi
    obtain ⟨⟨b, w, l, h⟩, _⟩ := shape i hi
    simp [isExact, boundOf, h]
  have model : Model e M A := by
    refine ⟨?_, ?_, ?_, ?_⟩
    · intro i hi h
      exact ⟨by rw [Ayes i hi h]; exact fun h => (by cases h), fun d hd => by rw [noDer] at hd; cases hd⟩
    · intro i hi h _
      rw [see M (fun _ => none) i hi] at h
      simp only [A, h]
    · intro key hk v ne det
      have sub : ∀ i ∈ (e.writers key).filter A, i ∈ e.insts :=
        fun i hi => writers_mem (List.mem_filter.mp hi).1
      obtain ⟨b, v1, cv, fv, base, c1, _, f1, _, l1, l2⟩ := det
      have allExact : ((e.writers key).filter A).filter isExact = (e.writers key).filter A :=
        List.filter_eq_self.mpr (fun i hi => exact_ i (sub i hi))
      have noneElse : ((e.writers key).filter A).filter (fun i => !isExact i) = [] :=
        List.filter_eq_nil_iff.mpr (fun i hi => by simp [exact_ i (sub i hi)])
      rw [noneElse] at c1 f1
      have cv0 : cv = [] := List.map_eq_nil_iff.mp c1
      have fv0 : fv = [] := List.map_eq_nil_iff.mp f1
      subst cv0 fv0
      simp only [limitAll] at l1 l2
      injection l1 with l1
      injection l2 with l2
      rw [allExact] at base
      rcases base with ⟨h, _⟩ | ⟨_, ⟨i, hi, s⟩, _⟩
      · exact absurd h ne
      · have : v = .bool true := by rw [← l2, ← l1]; exact says key i (sub i hi) b s
        simp only [M, ite_eq_right ne, this]
    · intro key hk v _ h
      rw [einputs, free key hk] at h
      cases h
  have plain : Plain e := by
    refine ⟨?_, ?_, ?_⟩
    · intro key _ i hi
      obtain ⟨⟨b, w, l, h⟩, _⟩ := shape i (writers_mem hi)
      simp [Env.isModifier, effReads, h]
    · intro key _ i hi
      obtain ⟨⟨b, w, l, h⟩, s⟩ := shape i (writers_mem hi)
      simp [stageOf, s, boundOf, isExact, h, Env.isModifier, effReads]
    · intro i hi ⟨_, _, _, h'⟩
      obtain ⟨⟨b, w, l, h⟩, _⟩ := shape i hi
      rw [h] at h'
      cases h'
  have sound : M x.key = some (.bool true) := by
    subst he
    exact definite_true rs scopes inputs M A model plain x _ hx holds
  have ne : (e.writers x.key).filter A ≠ [] := by
    intro h
    simp only [M, ite_eq_left h] at sound
    cases sound
  obtain ⟨i, hi⟩ := List.exists_mem_of_ne_nil _ ne
  obtain ⟨hw, ha⟩ := List.mem_filter.mp hi
  have inst := writers_mem hw
  refine ⟨i, inst, mem i inst, by simpa [Env.writers] using (List.mem_filter.mp hw).2, ?_⟩
  refine applies_of_yes i.m src kind subject act F w k (f := mfacts e M i i.condReads) ?_ who (Ayes i inst ha)
  intro n v h
  simp only [mfacts] at h
  rw [get_view (fun n => if e.keys.contains (i.resolve n) then M (i.resolve n)
    else lookIn e.inputs (i.resolve n) n)] at h
  split at h
  · rename_i hn
    rw [flat i inst n hn, einputs] at h
    exact part i inst n v h
  · cases h

/-! the theorem is not empty: a duty under a condition with a proviso is reported as owed -/
private def sample : Rule :=
  { id := "d", src := "sample", when_ := .flag "holds", unless_ := [.flag "excepted"], eff := .duty "keeper" "report" }

example : boolOf (run [sample] [{ who := "p" }] [(⟨"p", 0, "holds"⟩, .bool true), (⟨"p", 0, "excepted"⟩, .bool false)])
    "p" "duty.keeper.report" = some true := by decide

example : boolOf (run [sample] [{ who := "p" }] [(⟨"p", 0, "holds"⟩, .bool true)]) "p" "duty.keeper.report" = none := by
  decide

end Effect
end Lawlean
