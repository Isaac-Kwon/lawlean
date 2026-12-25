-- SPDX-License-Identifier: Apache-2.0
import Lawlean.Effect

/-!
# Properties of the effect evaluator (`Lawlean.Effect.run`)

* `eval_mono`, `cond_mono`: a definite value or truth value does not change when facts are added.
* `definite_stable`: a definite answer of a whole rule list does not change when facts are added.
* `definite_true`: a definite answer is true in every model of the rule list (lists with no self-reading rule,
  limits at one stage, no presumption).
* `run_perm`: the caller's order of the rules does not matter.
-/
namespace Lawlean
namespace Effect

def Sub (f g : Facts) : Prop := ∀ n v, f.get n = some v → g.get n = some v

theorem get_append (r f : Facts) (n : String) :
    Facts.get (r ++ f) n = match Facts.get r n with | some v => some v | none => Facts.get f n := by
  induction r with
  | nil => simp [Facts.get]
  | cons p t ih => obtain ⟨k, v⟩ := p; simp only [List.cons_append, Facts.get]; split <;> simp [ih]

theorem sub_append (r : Facts) {f g : Facts} (h : Sub f g) : Sub (r ++ f) (r ++ g) := by
  intro n v hv
  rw [get_append] at hv ⊢
  cases hr : Facts.get r n with
  | some w => simpa [hr] using hv
  | none => simp only [hr] at hv ⊢; exact h n v hv

theorem tri_and_yes (a b : Tri) (h : a.and b = .yes) : a = .yes ∧ b = .yes := by
  cases a <;> cases b <;> simp [Tri.and] at h ⊢
theorem tri_and_no (a b : Tri) (h : a.and b = .no) : a = .no ∨ b = .no := by
  cases a <;> cases b <;> simp [Tri.and] at h ⊢
theorem tri_no_and (b : Tri) : Tri.no.and b = .no := by cases b <;> rfl
theorem tri_and_no' (a : Tri) : a.and .no = .no := by cases a <;> rfl
theorem tri_not_yes (a : Tri) (h : a.not = .yes) : a = .no := by cases a <;> simp [Tri.not] at h ⊢
theorem tri_not_no (a : Tri) (h : a.not = .no) : a = .yes := by cases a <;> simp [Tri.not] at h ⊢

/-- `t'` keeps every definite truth value of `t` -/
def Keeps (t t' : Tri) : Prop := (t = .yes → t' = .yes) ∧ (t = .no → t' = .no)

theorem keeps_not {a a' : Tri} (h : Keeps a a') : Keeps a.not a'.not :=
  ⟨fun e => by rw [h.2 (tri_not_yes _ e)]; rfl, fun e => by rw [h.1 (tri_not_no _ e)]; rfl⟩
theorem keeps_and {a a' b b' : Tri} (ha : Keeps a a') (hb : Keeps b b') : Keeps (a.and b) (a'.and b') := by
  constructor
  · intro e; have := tri_and_yes _ _ e; rw [ha.1 this.1, hb.1 this.2]; rfl
  · intro e; rcases tri_and_no _ _ e with h | h
    · rw [ha.2 h]; exact tri_no_and _
    · rw [hb.2 h]; exact tri_and_no' _
theorem keeps_or {a a' b b' : Tri} (ha : Keeps a a') (hb : Keeps b b') : Keeps (a.or b) (a'.or b') :=
  keeps_not (keeps_and (keeps_not ha) (keeps_not hb))

/-- `r'` keeps a definite value of `r` -/
def KeepsR (r r' : Res) : Prop := ∀ v, r = .ok v → r' = .ok v

theorem op_mono (o : Op) {a a' b b' : Res} (ha : KeepsR a a') (hb : KeepsR b b') : KeepsR (o.run a b) (o.run a' b') := by
  intro v h
  cases a with
  | need _ => cases b <;> simp [Op.run] at h
  | ok va =>
    cases b with
    | need _ => cases va <;> simp [Op.run] at h
    | ok vb => rw [ha _ rfl, hb _ rfl]; exact h

theorem cmp_mono (s : Bool) {a a' b b' : Res} (ha : KeepsR a a') (hb : KeepsR b b') : Keeps (cmpRes s a b) (cmpRes s a' b') := by
  cases a with
  | need _ => constructor <;> intro h <;> cases b <;> simp [cmpRes] at h
  | ok va =>
    cases b with
    | need _ => constructor <;> intro h <;> cases va <;> simp [cmpRes] at h
    | ok vb => rw [ha _ rfl, hb _ rfl]; exact ⟨id, id⟩

/-! ## tables -/
theorem holds_mono {f g : Facts} (s : Sub f g) (c : KeyCond) (b : Bool) (h : c.holds f = some b) : c.holds g = some b := by
  cases c with
  | range k lo hi =>
    simp only [KeyCond.holds] at h ⊢
    cases hk : Facts.get f k with
    | none => simp [hk] at h
    | some v => rw [s k v hk]; rw [hk] at h; exact h
  | is k w =>
    simp only [KeyCond.holds] at h ⊢
    cases hk : Facts.get f k with
    | none => simp [hk] at h
    | some v => rw [s k v hk]; rw [hk] at h; exact h

theorem filter_congr' {α} (p q : α → Bool) (l : List α) (h : ∀ x ∈ l, p x = q x) : l.filter p = l.filter q := by
  induction l with
  | nil => rfl
  | cons a t ih =>
    simp only [List.filter_cons, h a (List.mem_cons_self ..)]
    rw [ih (fun x hx => h x (List.mem_cons_of_mem _ hx))]

theorem lookup_mono (t : Table) {f g : Facts} (s : Sub f g) : KeepsR (t.lookup f) (t.lookup g) := by
  intro v h
  simp only [Table.lookup] at h ⊢
  split at h
  case isFalse => cases h
  rename_i hn
  have hn' : (t.rows.filter (rowOk f)).flatMap (rowNeed f) = [] := by simpa using hn
  have known : ∀ r ∈ t.rows.filter (rowOk f), ∀ c ∈ r.keys, ∃ b, c.holds f = some b := by
    intro r hr c hc
    cases hh : c.holds f with
    | some b => exact ⟨b, rfl⟩
    | none =>
      have : c.key ∈ (t.rows.filter (rowOk f)).flatMap (rowNeed f) :=
        List.mem_flatMap.mpr ⟨r, hr, List.mem_filterMap.mpr ⟨c, hc, by simp [hh]⟩⟩
      simp [hn'] at this
  have same : ∀ r ∈ t.rows, rowOk g r = rowOk f r := by
    intro r hr
    cases hf : rowOk f r with
    | true =>
      have mem : r ∈ t.rows.filter (rowOk f) := List.mem_filter.mpr ⟨hr, hf⟩
      simp only [rowOk, List.all_eq_true] at hf ⊢
      intro c hc
      obtain ⟨b, hb⟩ := known r mem c hc
      have := hf c hc
      rw [holds_mono s c b hb]; rw [hb] at this; exact this
    | false =>
      simp only [rowOk, List.all_eq_false] at hf ⊢
      obtain ⟨c, hc, hne⟩ := hf
      have : c.holds f = some false := by simpa using hne
      exact ⟨c, hc, by rw [holds_mono s c false this]; simp⟩
  have live : t.rows.filter (rowOk g) = t.rows.filter (rowOk f) := filter_congr' _ _ _ same
  have need : (t.rows.filter (rowOk g)).flatMap (rowNeed g) = [] := by
    rw [live, List.flatMap_eq_nil_iff]
    intro r hr
    simp only [rowNeed, List.filterMap_eq_nil_iff]
    intro c hc
    obtain ⟨b, hb⟩ := known r hr c hc
    simp [holds_mono s c b hb]
  rw [need]; simp only [List.isEmpty_nil, ite_true]; rw [live]
  -- the single live row and its general rules
  have gen : ∀ (l : List GenRule) (acc : Except String (Rat × Rat)) (p : Rat × Rat),
      l.foldl (genStep f) acc = .ok p → l.foldl (genStep g) acc = .ok p := by
    intro l
    induction l with
    | nil => intro acc p h; exact h
    | cons a t ih =>
      intro acc p h
      simp only [List.foldl_cons] at h ⊢
      have step : ∀ q, genStep f acc a = .ok q → genStep g acc a = .ok q := by
        intro q hq
        cases acc with
        | error e => simp [genStep] at hq
        | ok p0 =>
          cases a with
          | aggravate fl k =>
            simp only [genStep, GenRule.apply] at hq ⊢
            cases hk : Facts.get f fl with
            | none => simp [hk] at hq
            | some w => rw [s fl w hk]; rw [hk] at hq; exact hq
          | mitigate fl k =>
            simp only [genStep, GenRule.apply] at hq ⊢
            cases hk : Facts.get f fl with
            | none => simp [hk] at hq
            | some w => rw [s fl w hk]; rw [hk] at hq; exact hq
          | cap m => exact hq
          | cutDown u => exact hq
      cases ha : genStep f acc a with
      | ok q => rw [step q ha]; rw [ha] at h; exact ih _ _ h
      | error e =>
        rw [ha] at h
        have : ∀ l : List GenRule, l.foldl (genStep f) (.error e) = .error e := by
          intro l; induction l with
          | nil => rfl
          | cons _ _ ih => simpa [List.foldl_cons, genStep] using ih
        rw [this] at h; cases h
  generalize t.rows.filter (rowOk f) = l at h ⊢
  match l, h with
  | [], h => exact h
  | [r], h =>
    simp only [Table.pick] at h ⊢
    split at h
    · cases h
    · rename_i hu
      rw [ite_eq_right hu]
      cases hp : t.rules.foldl (genStep f) (.ok (r.value, r.value)) with
      | ok p => rw [gen _ _ _ hp]; rw [hp] at h; exact h
      | error e => rw [hp] at h; cases h
  | _ :: _ :: _, h => exact h

theorem sum_mono (e : Expr) {f g : Facts} (ih : ∀ r : Facts, KeepsR (e.eval (r ++ f)) (e.eval (r ++ g))) :
    ∀ (rs : List Facts) (a a' : Res), KeepsR a a' →
      KeepsR (rs.foldl (fun acc r => Op.add.run acc (e.eval (r ++ f))) a)
             (rs.foldl (fun acc r => Op.add.run acc (e.eval (r ++ g))) a')
  | [], _, _, h => h
  | r :: t, _, _, h => sum_mono e ih t _ _ (op_mono _ h (ih r))

/-! ## expressions and conditions -/
mutual
theorem eval_mono : ∀ (e : Expr) (f g : Facts), Sub f g → KeepsR (e.eval f) (e.eval g)
  | .table t, f, g, s => by intro v h; simp only [Expr.eval] at h ⊢; exact lookup_mono t s v h
  | .lit _, _, _, _ => by intro v h; exact h
  | .str _, _, _, _ => by intro v h; exact h
  | .dat _ _ _, _, _, _ => by intro v h; exact h
  | .missing _, _, _, _ => by intro v h; exact h
  | .var n, f, g, s => by
      intro v h
      simp only [Expr.eval] at h ⊢
      cases hk : Facts.get f n with
      | none => simp [hk] at h
      | some w => rw [s n w hk]; rw [hk] at h; exact h
  | .bin o a b, f, g, s => by
      intro v h; simp only [Expr.eval] at h ⊢
      exact op_mono o (eval_mono a f g s) (eval_mono b f g s) v h
  | .round u q e, f, g, s => by
      intro v h; simp only [Expr.eval] at h ⊢
      cases he : e.eval f with
      | need _ => simp [he] at h
      | ok w => rw [eval_mono e f g s w he]; rw [he] at h; exact h
  | .choose a b, f, g, s => by
      intro v h; simp only [Expr.eval] at h ⊢
      cases ha : a.eval f with
      | need _ => cases hb : b.eval f <;> simp [ha, hb] at h
      | ok x =>
        cases hb : b.eval f with
        | need _ => cases x <;> simp [ha, hb] at h
        | ok y => rw [eval_mono a f g s x ha, eval_mono b f g s y hb]; rw [ha, hb] at h; exact h
  | .ite c a b, f, g, s => by
      intro v h; simp only [Expr.eval] at h ⊢
      cases hc : c.eval f with
      | yes => rw [(cond_mono c f g s).1 hc]; rw [hc] at h; exact eval_mono a f g s v h
      | no => rw [(cond_mono c f g s).2 hc]; rw [hc] at h; exact eval_mono b f g s v h
      | unknown _ => simp [hc] at h
  | .brackets x t, f, g, s => by
      intro v h; simp only [Expr.eval] at h ⊢
      cases hx : x.eval f with
      | need _ => simp [hx] at h
      | ok w => rw [eval_mono x f g s w hx]; rw [hx] at h; exact h
  | .sum n e, f, g, s => by
      intro v h; simp only [Expr.eval] at h ⊢
      cases hk : Facts.get f n with
      | none => simp [hk] at h
      | some w =>
        rw [s n w hk]; rw [hk] at h
        cases w with
        | rows rs =>
          exact sum_mono e (fun r => eval_mono e _ _ (sub_append r s)) rs _ _ (fun _ h => h) v h
        | num _ _ => exact h
        | date _ => exact h
        | bool _ => exact h
        | str _ => exact h
  | .after a y m d, f, g, s => by
      intro v h; simp only [Expr.eval] at h ⊢
      cases ha : a.eval f with
      | need _ => simp [ha] at h
      | ok w => rw [eval_mono a f g s w ha]; rw [ha] at h; exact h
  | .plusDays a n, f, g, s => by
      intro v h; simp only [Expr.eval] at h ⊢
      cases ha : a.eval f with
      | need _ => cases hb : n.eval f <;> simp [ha, hb] at h
      | ok x =>
        cases hb : n.eval f with
        | need _ => cases x <;> simp [ha, hb] at h
        | ok y => rw [eval_mono a f g s x ha, eval_mono n f g s y hb]; rw [ha, hb] at h; exact h
  | .roll a, f, g, s => by
      intro v h; simp only [Expr.eval] at h ⊢
      cases ha : a.eval f with
      | need _ => cases hk : Facts.get f "holidays" <;> simp [ha, hk] at h
      | ok x =>
        cases hk : Facts.get f "holidays" with
        | none => cases x <;> simp [ha, hk] at h
        | some w => rw [eval_mono a f g s x ha, s _ w hk]; rw [ha, hk] at h; exact h
  | .daysIncl a b, f, g, s => by
      intro v h; simp only [Expr.eval] at h ⊢
      cases ha : a.eval f with
      | need _ => cases hb : b.eval f <;> simp [ha, hb] at h
      | ok x =>
        cases hb : b.eval f with
        | need _ => cases x <;> simp [ha, hb] at h
        | ok y => rw [eval_mono a f g s x ha, eval_mono b f g s y hb]; rw [ha, hb] at h; exact h
theorem cond_mono : ∀ (c : Cond) (f g : Facts), Sub f g → Keeps (c.eval f) (c.eval g)
  | .tt, _, _, _ => by exact ⟨id, id⟩
  | .flag n, f, g, s => by
      simp only [Cond.eval]
      cases hk : Facts.get f n with
      | none => exact ⟨fun h => (by simp at h), fun h => (by simp at h)⟩
      | some w => rw [s n w hk]; exact ⟨id, id⟩
  | .is n x, f, g, s => by
      simp only [Cond.eval]
      cases hk : Facts.get f n with
      | none => exact ⟨fun h => (by simp at h), fun h => (by simp at h)⟩
      | some w => rw [s n w hk]; exact ⟨id, id⟩
  | .lt a b, f, g, s => by
      simp only [Cond.eval]; exact cmp_mono _ (eval_mono a f g s) (eval_mono b f g s)
  | .le a b, f, g, s => by
      simp only [Cond.eval]; exact cmp_mono _ (eval_mono a f g s) (eval_mono b f g s)
  | .not c, f, g, s => by simp only [Cond.eval]; exact keeps_not (cond_mono c f g s)
  | .and a b, f, g, s => by simp only [Cond.eval]; exact keeps_and (cond_mono a f g s) (cond_mono b f g s)
  | .or a b, f, g, s => by simp only [Cond.eval]; exact keeps_or (cond_mono a f g s) (cond_mono b f g s)
end

theorem defeat_mono : ∀ (l : List Cond) (f g : Facts), Sub f g → Keeps (defeat l f) (defeat l g)
  | [], _, _, _ => ⟨id, id⟩
  | c :: t, f, g, s => keeps_or (cond_mono c f g s) (defeat_mono t f g s)

theorem ruleCond_mono (r : Rule) {f g : Facts} (s : Sub f g) : Keeps (r.cond f) (r.cond g) :=
  keeps_and (cond_mono _ _ _ s) (keeps_not (defeat_mono _ _ _ s))

def Presumes (e : Eff) : Prop := ∃ x a fr, e = .countAs x a .presumed fr

theorem yield_mono (e : Eff) (np : ¬ Presumes e) {f g : Facts} (s : Sub f g) (out : Facts)
    (h : e.yield f = .ok out) : e.yield g = .ok out := by
  have ev : ∀ x : Expr, ∀ v, x.eval f = .ok v → x.eval g = .ok v := fun x => eval_mono x f g s
  cases e with
  | change op rel hh cp fr =>
    cases fr with
    | none => exact h
    | some x =>
      delta Eff.yield at h ⊢; dsimp only at h ⊢
      cases hx : x.eval f with
      | need _ => simp [hx] at h
      | ok w => rw [ev x w hx]; rw [hx] at h; exact h
  | validity => exact h
  | value n b x =>
    delta Eff.yield at h ⊢; dsimp only at h ⊢
    cases hx : x.eval f with
    | need _ => simp [hx] at h
    | ok w => rw [ev x w hx]; rw [hx] at h; exact h
  | bar w t u =>
    cases u with
    | none => exact h
    | some x =>
      delta Eff.yield at h ⊢; dsimp only at h ⊢
      cases hx : x.eval f with
      | need _ => simp [hx] at h
      | ok w => rw [ev x w hx]; rw [hx] at h; exact h
  | countAs x a st fr =>
    cases st with
    | presumed => exact absurd ⟨x, a, fr, rfl⟩ np
    | deemed =>
      cases fr with
      | none => exact h
      | some y =>
        delta Eff.yield at h ⊢; dsimp only at h ⊢
        cases hx : y.eval f with
        | need _ => simp [hx] at h
        | ok w => rw [ev y w hx]; rw [hx] at h; exact h
  | rank => exact h
  | power => exact h
  | classify => exact h
  | derogate => exact h
  | deny => exact h
  | duty => exact h

/-! ## the facts a rule sees -/
theorem get_view (h : String → Option Val) (names : List String) (m : String) :
    Facts.get (names.filterMap (fun n => (h n).map (fun v => (n, v)))) m = if m ∈ names then h m else none := by
  induction names with
  | nil => simp [Facts.get]
  | cons a t ih =>
    cases ha : h a with
    | none =>
      simp only [List.filterMap_cons, ha, Option.map_none, ih, List.mem_cons]
      by_cases e : m = a
      · subst e; simp [ha]
      · simp [e]
    | some v =>
      simp only [List.filterMap_cons, ha, Option.map_some, Facts.get, ih, List.mem_cons]
      by_cases e : a = m
      · subst e; simp [ha]
      · have : ¬ m = a := fun x => e x.symm
        simp [e, this]

/-! ## combining the values of several rules: more that is known changes no definite result -/
theorem collect_ok {l : List (Inst × Res')} {bv} (h : collect l = .ok bv) :
    (∀ x ∈ l, ∃ v, x.2 = .ok v) ∧ bv = oksOf l := by
  simp only [collect] at h
  split at h
  · rename_i he
    injection h with h
    refine ⟨fun x hx => ?_, h.symm⟩
    have := List.all_eq_true.mp he x hx
    cases hr : x.2 with
    | ok v => exact ⟨v, rfl⟩
    | error _ => simp [hr, isOk] at this
  · cases h

/-- on the rules of `on`, `g'` gives every list of definite values that `g` gives -/
def Carries (g g' : Give) (on : List Inst) : Prop := ∀ l : List Inst, (∀ i ∈ l, i ∈ on) → ∀ s bv,
  collect (l.map (fun i => (i, g i s))) = .ok bv → collect (l.map (fun i => (i, g' i s))) = .ok bv

theorem stageStep_on {g g' : Give} {on ws : List Inst} (m : Carries g g' on) (sub : ∀ i ∈ ws, i ∈ on) (k : Key)
    (cur o : Out) (h : stageStep g ws k cur = .ok o) : stageStep g' ws k cur = .ok o := by
  have f : ∀ (p : Inst → Bool), ∀ i ∈ ws.filter p, i ∈ on := fun p i hi => sub i (List.mem_filter.mp hi).1
  have md : ∀ (l : List Inst), (∀ i ∈ l, i ∈ on) → ∀ cur o, modStep g l cur = .ok o → modStep g' l cur = .ok o := by
    intro l hl cur o h
    simp only [modStep] at h ⊢
    cases h1 : collect (l.map (fun i => (i, g i (some cur.val)))) with
    | error _ => simp [h1] at h
    | ok mv => rw [m l hl _ _ h1]; rw [h1] at h; exact h
  have lm : ∀ (c d : List Inst), (∀ i ∈ c, i ∈ on) → (∀ i ∈ d, i ∈ on) → ∀ cur o,
      limStep g c d cur = .ok o → limStep g' c d cur = .ok o := by
    intro c d hc hd cur o h
    simp only [limStep] at h ⊢
    cases h2 : collect (c.map (fun i => (i, g i (some cur.val)))) with
    | error _ => simp [h2] at h
    | ok cv =>
      cases h3 : collect (d.map (fun i => (i, g i (some cur.val)))) with
      | error _ => simp [h2, h3] at h
      | ok fv =>
        rw [m c hc _ _ h2, m d hd _ _ h3]
        rw [h2, h3] at h
        exact h
  simp only [stageStep] at h ⊢
  cases h1 : modStep g (ws.filter (fun i => Env.isModifier i k && isExact i)) cur with
  | error _ => simp [h1] at h
  | ok mo =>
    rw [md _ (f _) _ _ h1]
    rw [h1] at h
    exact lm _ _ (f _) (f _) _ _ h

theorem stages_on {g g' : Give} {on adj : List Inst} (m : Carries g g' on) (sub : ∀ i ∈ adj, i ∈ on) (k : Key) :
    ∀ (l : List Nat) (cur o : Out), stages g k adj l cur = .ok o → stages g' k adj l cur = .ok o
  | [], _, _, h => h
  | s :: t, cur, o, h => by
    simp only [stages] at h ⊢
    split at h
    · rename_i o' ho
      rw [stageStep_on m (fun i hi => sub i (List.mem_filter.mp hi).1) _ _ _ ho]
      exact stages_on m sub k t _ _ h
    · cases h

theorem combine_on {g g' : Give} {on : List Inst} (m : Carries g g' on) (input : Option Val) (ids : List String)
    (k : Key) (o : Out) (h : combine g input ids k on = .ok o) : combine g' input ids k on = .ok o := by
  have f : ∀ (p : Inst → Bool), ∀ i ∈ on.filter p, i ∈ on := fun p i hi => (List.mem_filter.mp hi).1
  simp only [combine] at h ⊢
  cases h1 : collect ((on.filter (fun i => stageOf i k == 0)).map (fun i => (i, g i none))) with
  | error _ => simp [h1] at h
  | ok bv =>
    rw [m _ (f _) _ _ h1]
    simp only [h1] at h ⊢
    cases bv with
    | nil =>
      cases input with
      | some v => exact stages_on m (f _) _ _ _ _ h
      | none =>
        exfalso
        dsimp only at h
        split at h
        · cases h
        rename_i o' hx
        split at hx
        · cases hx
        split at hx
        · cases hx
        split at hx <;> cases hx
    | cons a t =>
      cases input with
      | some v => simp at h
      | none =>
        dsimp only at h ⊢
        cases hs : settle (a :: t) with
        | error _ => simp [hs] at h
        | ok r => simp only [hs] at h ⊢; exact stages_on m (f _) _ _ _ _ h

/-! ## order independence, proved -/
section Perm
variable {α : Type} (le : α → α → Bool)
  (total : ∀ a b, le a b = true ∨ le b a = true)
  (trans : ∀ a b c, le a b = true → le b c = true → le a c = true)
include total trans

theorem ins_comm (a b : α) (l : List α) (anti : le a b = true → le b a = true → a = b) :
    ins le a (ins le b l) = ins le b (ins le a l) := by
  induction l with
  | nil =>
    cases hab : le a b <;> cases hba : le b a <;> simp [ins, hab, hba]
    · exact absurd (total a b) (by simp [hab, hba])
    · have := anti hab hba; subst this; simp
  | cons y t ih =>
    cases hay : le a y <;> cases hby : le b y <;> cases hab : le a b <;> cases hba : le b a <;>
      simp [ins, hay, hby, hab, hba, ih]
    all_goals first
      | (have := anti hab hba; subst this; simp_all; done)
      | (have h := total a b; simp [hab, hba] at h; done)
      | (have h := trans _ _ _ hab hby; simp [hay] at h; done)
      | (have h := trans _ _ _ hba hay; simp [hby] at h; done)

omit total trans in
theorem mem_isort (x : α) (l : List α) : x ∈ isort le l ↔ x ∈ l := by
  have hins : ∀ (y : α) (s : List α), x ∈ ins le y s ↔ x = y ∨ x ∈ s := by
    intro y s
    induction s with
    | nil => simp [ins]
    | cons z t ih =>
      simp only [ins]; split
      · simp
      · simp only [List.mem_cons, ih]
        constructor <;> (intro h; rcases h with h | h | h <;> simp [h])
  induction l with
  | nil => simp [isort]
  | cons y t ih =>
    show x ∈ ins le y (isort le t) ↔ _
    exact (hins y _).trans ((or_congr Iff.rfl ih).trans List.mem_cons.symm)

theorem isort_perm {l l' : List α} (p : l.Perm l')
    (anti : ∀ a ∈ l, ∀ b ∈ l, le a b = true → le b a = true → a = b) : isort le l = isort le l' := by
  induction p with
  | nil => rfl
  | cons x _ ih =>
    have h := ih (fun a ha b hb => anti a (List.mem_cons_of_mem _ ha) b (List.mem_cons_of_mem _ hb))
    exact congrArg (ins le x) h
  | swap x y l =>
    show ins le y (ins le x (isort le l)) = ins le x (ins le y (isort le l))
    exact ins_comm le total trans y x _ (anti y (by simp) x (by simp))
  | trans p₁ _ ih₁ ih₂ =>
    rw [ih₁ anti]
    exact ih₂ (fun a ha b hb => anti a (p₁.mem_iff.mpr ha) b (p₁.mem_iff.mpr hb))
end Perm

theorem lexLe_total : ∀ a b, lexLe a b = true ∨ lexLe b a = true
  | [], _ => by simp [lexLe]
  | _ :: _, [] => by simp [lexLe]
  | a :: s, b :: t => by
    have ih := lexLe_total s t
    simp only [lexLe]
    by_cases h1 : a < b
    · simp [h1]
    · by_cases h2 : b < a
      · simp [h2]
      · simp [h1, h2, ih]

theorem lexLe_trans : ∀ a b c, lexLe a b = true → lexLe b c = true → lexLe a c = true
  | [], _, _, _, _ => by simp [lexLe]
  | _ :: _, [], _, h, _ => by simp [lexLe] at h
  | _ :: _, _ :: _, [], _, h => by simp [lexLe] at h
  | a :: s, b :: t, c :: u, h1, h2 => by
    simp only [lexLe] at h1 h2 ⊢
    by_cases ab : a < b
    · by_cases bc : b < c
      · simp [show a < c by omega]
      · by_cases cb : c < b
        · simp [bc, cb] at h2
        · simp [show a < c by omega]
    · by_cases ba : b < a
      · simp [ab, ba] at h1
      · by_cases bc : b < c
        · simp [show a < c by omega]
        · by_cases cb : c < b
          · simp [bc, cb] at h2
          · simp [ab, ba] at h1
            simp [bc, cb] at h2
            simp [show ¬ a < c by omega, show ¬ c < a by omega, lexLe_trans s t u h1 h2]

/-- if no two rules share an id, the result does not depend on the order in which the caller lists them -/
theorem run_perm (rs rs' : List Rule) (p : rs.Perm rs') (scopes : List Scope) (inputs : List (Key × Val))
    (unique : ∀ a ∈ rs, ∀ b ∈ rs, code a = code b → a = b) : run rs scopes inputs = run rs' scopes inputs := by
  have anti : ∀ a ∈ rs, ∀ b ∈ rs, mle a b = true → mle b a = true → a = b := by
    intro a ha b hb h1 h2
    apply unique a ha b hb
    have key : ∀ x y : List Nat, lexLe x y = true → lexLe y x = true → x = y := by
      intro x
      induction x with
      | nil => intro y _ h; cases y <;> simp_all [lexLe]
      | cons c s ih =>
        intro y h1 h2
        cases y with
        | nil => simp [lexLe] at h1
        | cons d t =>
          simp only [lexLe] at h1 h2
          by_cases cd : c < d
          · simp [cd, show ¬ d < c by omega] at h2
          · by_cases dc : d < c
            · simp [cd, dc] at h1
            · simp [cd, dc] at h1 h2
              rw [show c = d by omega, ih t h1 h2]
    exact key _ _ h1 h2
  unfold run
  rw [isort_perm mle (fun a b => lexLe_total _ _) (fun a b c => lexLe_trans _ _ _) p anti]

/-! ## a whole rule list: definite answers are stable -/
structure Extends (e e' : Env) : Prop where
  insts : e'.insts = e.insts
  keys  : e'.keys = e.keys
  /-- no new input for a name that a rule writes -/
  base  : ∀ k ∈ e.keys, lookK e'.inputs k = lookK e.inputs k
  more  : ∀ k n v, lookIn e.inputs k n = some v → lookIn e'.inputs k n = some v
  law   : ∀ i ∈ e.insts, ¬ Presumes i.m.eff

/-- same names, and what is definitely known in `d` is known in `d'` -/
def Grows (d d' : List Entry) : Prop := ∀ k,
  match lookE d k, lookE d' k with
  | none, none => True
  | some x, some y => ∀ v, x.res = .ok v → y.res = .ok v
  | _, _ => False

theorem grows_nil : Grows [] [] := fun _ => trivial
theorem grows_cons {x y : Entry} {d d' : List Entry} (hk : x.key = y.key) (hv : ∀ v, x.res = .ok v → y.res = .ok v)
    (g : Grows d d') : Grows (x :: d) (y :: d') := by
  intro k
  simp only [lookE, ← hk]
  by_cases h : x.key = k
  · simp only [ite_eq_left h]; exact hv
  · simp only [ite_eq_right h]; exact g k

/-- a name the rule sees without any open reason stays so, and keeps its value -/
theorem see_stable {e e' : Env} (x : Extends e e') {d d' : List Entry} (gr : Grows d d') (i : Inst)
    (self : Option (Key × Val)) (n : String) :
    (∀ v, (e.seeName d i self n).1 = some v → (e'.seeName d' i self n).1 = some v) ∧
    ((e.seeName d i self n).2 = [] → (e'.seeName d' i self n).2 = []) := by
  simp only [Env.seeName, x.keys]
  split
  · exact ⟨fun _ h => h, fun h => h⟩
  split
  · rename_i hk
    have g := gr (i.resolve n)
    cases h : lookE d (i.resolve n) with
    | none => exact ⟨fun v h => (by simp at h), fun h => (by simp at h)⟩
    | some a =>
      cases h' : lookE d' (i.resolve n) with
      | none => simp [h, h'] at g
      | some b =>
        simp only [h, h'] at g ⊢
        cases hr : a.res with
        | ok va => rw [g va hr]; exact ⟨fun _ h => h, fun h => h⟩
        | error w =>
          refine ⟨fun v h => (by simp at h), fun h => ?_⟩
          dsimp only at h
          split at h
          · cases h
          · rename_i hw; subst h; simp at hw
  · exact ⟨fun v h => x.more _ _ _ h, fun h => h⟩

theorem view_sub {e e' : Env} (x : Extends e e') {d d' : List Entry} (gr : Grows d d') (i : Inst)
    (self : Option (Key × Val)) (names : List String) :
    Sub (e.view d i self names) (e'.view d' i self names) := by
  intro m v h
  simp only [Env.view] at h ⊢
  rw [get_view (fun n => (e.seeName d i self n).1)] at h
  rw [get_view (fun n => (e'.seeName d' i self n).1)]
  split at h
  · rename_i hm
    rw [ite_eq_left hm]; exact (see_stable x gr i self m).1 v h
  · cases h

theorem blocked_stable {e e' : Env} (x : Extends e e') {d d' : List Entry} (gr : Grows d d') (i : Inst)
    (self : Option (Key × Val)) (names : List String) (h : (e.blocked d i self names).isEmpty = true) :
    (e'.blocked d' i self names).isEmpty = true := by
  simp only [Env.blocked, List.isEmpty_iff, List.flatMap_eq_nil_iff] at h ⊢
  exact fun n hn => (see_stable x gr i self n).2 (h n hn)

/-! ### whether a rule is on -/
theorem decide_on {ds : List Act} {bad : List Why} {c : Tri} (h : decideAct ds bad c = .on) :
    ds.all Act.isOff = true ∧ bad.isEmpty = true ∧ c = .yes := by
  simp only [decideAct] at h
  split at h
  · cases h
  split at h
  · cases h
  rename_i hb
  cases c with
  | no => cases h
  | unknown _ => cases h
  | yes =>
    dsimp only at h
    split at h
    · rename_i ha; exact ⟨ha, by simpa using hb, rfl⟩
    · cases h

theorem decide_off {ds : List Act} {bad : List Why} {c : Tri} (h : decideAct ds bad c = .off) :
    ds.any Act.isOn = true ∨ (ds.any Act.isOn = false ∧ bad.isEmpty = true ∧ c = .no) := by
  simp only [decideAct] at h
  split at h
  · rename_i ha; exact .inl ha
  rename_i ha
  split at h
  · cases h
  rename_i hb
  cases c with
  | no => exact .inr ⟨by simpa using ha, by simpa using hb, rfl⟩
  | unknown _ => cases h
  | yes => dsimp only at h; split at h <;> cases h

theorem off_not_on (l : List Act) (h : l.all Act.isOff = true) : l.any Act.isOn = false := by
  rw [List.any_eq_false]
  intro a ha
  have := List.all_eq_true.mp h a ha
  cases a <;> simp [Act.isOff, Act.isOn] at this ⊢

theorem decide_mk_on {ds : List Act} {bad : List Why} {c : Tri}
    (h1 : ds.all Act.isOff = true) (h2 : bad.isEmpty = true) (h3 : c = .yes) : decideAct ds bad c = .on := by
  simp [decideAct, off_not_on ds h1, h2, h3, h1]

theorem active_stable {e e' : Env} (x : Extends e e') {d d' : List Entry} (gr : Grows d d') :
    ∀ (n : Nat) (i : Inst), (e.active d n i = .on → e'.active d' n i = .on) ∧
      (e.active d n i = .off → e'.active d' n i = .off)
  | 0, i => by simp [Env.active]
  | n+1, i => by
    have ih := active_stable x gr n
    simp only [Env.active, x.insts]
    constructor
    · intro h
      obtain ⟨h1, h2, h3⟩ := decide_on h
      refine decide_mk_on ?_ (blocked_stable x gr _ _ _ h2)
        ((ruleCond_mono i.m (view_sub x gr i none i.condReads)).1 h3)
      rw [List.all_map, List.all_eq_true] at h1 ⊢
      intro z hz
      have := h1 z hz
      simp only [Function.comp] at this ⊢
      cases hz' : e.active d n z <;> simp [hz', Act.isOff] at this
      rw [(ih z).2 hz']; rfl
    · intro h
      have carry : ((derogators e.insts i).map (Env.active e d n)).any Act.isOn = true →
          ((derogators e.insts i).map (Env.active e' d' n)).any Act.isOn = true := by
        intro h
        rw [List.any_map, List.any_eq_true] at h ⊢
        obtain ⟨z, hz, hon⟩ := h
        refine ⟨z, hz, ?_⟩
        simp only [Function.comp] at hon ⊢
        cases hz' : e.active d n z <;> simp [hz', Act.isOn] at hon
        rw [(ih z).1 hz']; rfl
      rcases decide_off h with h1 | ⟨_, h2, h3⟩
      · simp [decideAct, carry h1]
      · simp only [decideAct]
        split
        · rfl
        rw [(ruleCond_mono i.m (view_sub x gr i none i.condReads)).2 h3]
        simp [blocked_stable x gr _ _ _ h2]

/-! ### the values of the rules -/
theorem give_stable {e e' : Env} (x : Extends e e') {d d' : List Entry} (gr : Grows d d') (k : Key) (i : Inst)
    (hi : i ∈ e.insts) (s : Option (Key × Val)) (v : Val) (h : e.give d k i s = .ok v) :
    e'.give d' k i s = .ok v := by
  simp only [Env.give] at h ⊢
  split at h
  · cases h
  rename_i hb
  have hb' := blocked_stable x gr i s (effReads i.m.eff) (by simpa using hb)
  rw [ite_eq_right (by simp [hb'])]
  cases hy : i.m.eff.yield (e.view d i s (effReads i.m.eff)) with
  | error _ => simp [hy] at h
  | ok g =>
    rw [yield_mono _ (x.law i hi) (view_sub x gr i s _) g hy]
    rw [hy] at h; exact h

/-- the same, for the rules of one list -/
theorem collect_on {l : List Inst} {g g' : Inst → Res'} (m : ∀ i ∈ l, ∀ v, g i = .ok v → g' i = .ok v) {bv}
    (h : collect (l.map (fun i => (i, g i))) = .ok bv) : collect (l.map (fun i => (i, g' i))) = .ok bv := by
  have same : l.map (fun i => (i, g' i)) = l.map (fun i => (i, g i)) := by
    apply List.map_congr_left
    intro i hi
    obtain ⟨v, hv⟩ := (collect_ok h).1 (i, g i) (List.mem_map.mpr ⟨i, hi, rfl⟩)
    simp only at hv
    rw [hv, m i hi v hv]
  rw [same]; exact h

/-! ### a rule that states a fixed truth value -/
theorem const_parts {i : Inst} {n : String} {b : Bool} (h : constOf i n = some b) :
    (effReads i.m.eff) = [] ∧ i.m.overrides = [] ∧ i.m.stage = 0 ∧ isExact i = true ∧
    ∃ g, i.m.eff.yield [] = .ok g ∧ Facts.get g n = some (.bool b) := by
  simp only [constOf] at h
  split at h
  case isFalse => cases h
  rename_i c
  simp only [Bool.and_eq_true, List.isEmpty_iff, beq_iff_eq] at c
  refine ⟨c.1.1.1, c.1.1.2, c.1.2, c.2, ?_⟩
  cases hy : i.m.eff.yield [] with
  | error _ => simp [hy] at h
  | ok g =>
    refine ⟨g, rfl, ?_⟩
    simp only [hy] at h
    cases hg : Facts.get g n with
    | none => simp [hg] at h
    | some v => cases v <;> simp [hg] at h ⊢; exact h

theorem agreed_all {ws : List Inst} {n : String} {b : Bool} (h : agreed ws n = some b) :
    ∀ w ∈ ws, constOf w n = some b := by
  cases ws with
  | nil => simp [agreed] at h
  | cons w t =>
    simp only [agreed] at h
    cases hw : constOf w n with
    | none => simp [hw] at h
    | some c =>
      simp only [hw] at h
      split at h
      · rename_i ha
        injection h with h; subst h
        intro z hz
        rcases List.mem_cons.mp hz with rfl | hz
        · exact hw
        · simpa using List.all_eq_true.mp ha z hz
      · cases h

theorem const_give (e : Env) (d : List Entry) (k : Key) (i : Inst) (b : Bool) (h : constOf i k.name = some b)
    (s : Option (Key × Val)) : e.give d k i s = .ok (.bool b) := by
  obtain ⟨h1, _, _, _, g, hy, hg⟩ := const_parts h
  simp [Env.give, Env.blocked, Env.view, h1, hy, hg]

theorem const_stage {i : Inst} {k : Key} {b : Bool} (h : constOf i k.name = some b) : stageOf i k = 0 := by
  obtain ⟨h1, _, h3, h4, _⟩ := const_parts h
  have : boundOf i = .exactly := by
    simp only [isExact] at h4
    cases hb : boundOf i <;> simp [hb] at h4 ⊢
  simp [stageOf, h3, this, Env.isModifier, h1]

theorem const_combine (give : Give) (ids : List String) (k : Key) (on : List Inst) (b : Bool) (ne : on ≠ [])
    (c : ∀ i ∈ on, constOf i k.name = some b) (gv : ∀ i ∈ on, give i none = .ok (.bool b)) :
    ∃ o, combine give none ids k on = .ok o ∧ o.val = .bool b := by
  have base : on.filter (fun i => stageOf i k == 0) = on :=
    List.filter_eq_self.mpr (fun i hi => by simp [const_stage (c i hi)])
  have adj : on.filter (fun i => stageOf i k != 0) = [] :=
    List.filter_eq_nil_iff.mpr (fun i hi => by simp [const_stage (c i hi)])
  have bv : collect (on.map (fun i => (i, give i none))) = .ok (on.map (fun i => (i, Val.bool b))) := by
    have m : on.map (fun i => (i, give i none)) = on.map (fun i => (i, (Except.ok (.bool b) : Res'))) :=
      List.map_congr_left (fun i hi => by rw [gv i hi])
    have o : ∀ l : List Inst, oksOf (l.map (fun i => (i, (Except.ok (.bool b) : Res')))) = l.map (fun i => (i, Val.bool b)) := by
      intro l
      induction l with
      | nil => rfl
      | cons a t ih => simp only [List.map_cons, oksOf, List.filterMap_cons] at ih ⊢; rw [ih]
    rw [m]; simp only [collect]
    rw [ite_eq_left (by simp [isOk]), o]
  have free : unbeaten (on.map (fun i => (i, Val.bool b))) = on.map (fun i => (i, Val.bool b)) := by
    refine List.filter_eq_self.mpr (fun z hz => ?_)
    have : (on.map (fun i => (i, Val.bool b))).any (fun d => beats d.1 z.1) = false := by
      rw [List.any_eq_false]
      intro w hw
      obtain ⟨i, hi, rfl⟩ := List.mem_map.mp hw
      simp [beats, (const_parts (c i hi)).2.1]
    simp [this]
  cases on with
  | nil => exact absurd rfl ne
  | cons a t =>
    simp only [combine, base, adj, bv]
    simp only [List.map_cons] at free
    have s : settle ((a :: t).map (fun i => (i, Val.bool b))) = .ok (.bool b, a) := by
      simp only [List.map_cons, settle, free]
      rw [ite_eq_left (by simp [sameVal])]
    simp only [List.map_cons] at s ⊢
    simp only [s]
    exact ⟨_, rfl, rfl⟩

/-! ### one name -/
theorem onOf_mem {e : Env} {d : List Entry} {k : Key} {i : Inst} :
    i ∈ onOf (e.acts d k) ↔ i ∈ e.writers k ∧ e.active d (e.insts.length + 1) i = .on := by
  simp only [onOf, Env.acts, List.mem_filterMap, List.mem_map]
  constructor
  · rintro ⟨a, ⟨j, hj, rfl⟩, h⟩
    split at h
    · rename_i on
      injection h with h; subst h
      refine ⟨hj, ?_⟩
      cases hh : e.active d (e.insts.length + 1) j <;> simp [hh, Act.isOn] at on ⊢
    · cases h
  · rintro ⟨hj, h⟩
    exact ⟨(i, .on), ⟨i, hj, by rw [h]⟩, by simp [Act.isOn]⟩

theorem writers_mem {e : Env} {k : Key} {i : Inst} (h : i ∈ e.writers k) : i ∈ e.insts := (List.mem_filter.mp h).1

theorem solve_stable {e e' : Env} (x : Extends e e') {d d' : List Entry} (gr : Grows d d') (k : Key)
    (hk : k ∈ e.keys) (o : Out) (h : e.solve d k = .ok o) : ∃ o', e'.solve d' k = .ok o' ∧ o'.val = o.val := by
  have w : e'.writers k = e.writers k := by simp [Env.writers, x.insts]
  have act : ∀ i, e.active d (e.insts.length + 1) i = .on → e'.active d' (e'.insts.length + 1) i = .on := by
    intro i hi; rw [x.insts]; exact (active_stable x gr _ i).1 hi
  have gm : ∀ i ∈ e.insts, ∀ (s : Option Val) (v : Val),
      e.give d k i (s.map (fun v => (k, v))) = .ok v → e'.give d' k i (s.map (fun v => (k, v))) = .ok v :=
    fun i hi s v hv => give_stable x gr k i hi _ v hv
  /- when every rule is decided, the answer is literally the same -/
  have settled : (e.acts d k).all (fun a => a.2.settled) = true → e'.acts d' k = e.acts d k := by
    intro hs
    simp only [Env.acts, w]
    refine List.map_congr_left (fun i hi => ?_)
    have := List.all_eq_true.mp hs (i, e.active d (e.insts.length + 1) i)
      (List.mem_map.mpr ⟨i, hi, rfl⟩)
    simp only at this
    rw [x.insts]
    cases ha : e.active d (e.insts.length + 1) i with
    | on => rw [(active_stable x gr _ i).1 ha]
    | off => rw [(active_stable x gr _ i).2 ha]
    | unknown _ => simp [ha, Act.settled] at this
  have comb : (e.acts d k).all (fun a => a.2.settled) = true →
      ∀ o, combine (fun i s => e.give d k i (s.map (fun v => (k, v)))) (lookK e.inputs k)
        ((e.writers k).map Inst.id) k (onOf (e.acts d k)) = .ok o →
      e'.solve d' k = .ok o := by
    intro hs o h
    simp only [Env.solve, settled hs, ite_eq_left hs, x.base k hk, w]
    have sub : ∀ i ∈ onOf (e.acts d k), i ∈ e.insts := fun i hi => writers_mem (onOf_mem.mp hi).1
    revert h sub
    generalize onOf (e.acts d k) = on
    intro h sub
    -- only rules that are on are asked for a value
    have cm : ∀ (l : List Inst), (∀ i ∈ l, i ∈ on) → ∀ (s : Option Val) bv,
        collect (l.map (fun i => (i, e.give d k i (s.map (fun v => (k, v)))))) = .ok bv →
        collect (l.map (fun i => (i, e'.give d' k i (s.map (fun v => (k, v)))))) = .ok bv :=
      fun l hl s bv hb => collect_on (fun i hi v hv => gm i (sub i (hl i hi)) s v hv) hb
    exact combine_on cm _ _ _ _ h
  simp only [Env.solve] at h
  split at h
  · rename_i hs
    exact ⟨o, comb hs o h, rfl⟩
  · rename_i hs
    split at h
    case h_2 => cases h
    rename_i b hag hne hin
    injection h with h; subst h
    have c := agreed_all hag
    have ne : onOf (e.acts d k) ≠ [] := by
      intro he; simp [he] at hne
    by_cases hs' : (e'.acts d' k).all (fun a => a.2.settled) = true
    · simp only [Env.solve, ite_eq_left hs', x.base k hk, hin, w]
      have sub : ∀ i ∈ onOf (e'.acts d' k), constOf i k.name = some b := by
        intro i hi; rw [← w] at c; exact c i (onOf_mem.mp hi).1
      have ne' : onOf (e'.acts d' k) ≠ [] := by
        obtain ⟨i, hi⟩ := List.exists_mem_of_ne_nil _ ne
        refine List.ne_nil_of_mem (a := i) (onOf_mem.mpr ⟨?_, act i (onOf_mem.mp hi).2⟩)
        rw [w]; exact (onOf_mem.mp hi).1
      exact const_combine _ _ k _ b ne' sub (fun i hi => const_give e' d' k i b (sub i hi) _)
    · have ne' : onOf (e'.acts d' k) ≠ [] := by
        obtain ⟨i, hi⟩ := List.exists_mem_of_ne_nil _ ne
        refine List.ne_nil_of_mem (a := i) (onOf_mem.mpr ⟨?_, act i (onOf_mem.mp hi).2⟩)
        rw [w]; exact (onOf_mem.mp hi).1
      have emp : (onOf (e'.acts d' k)).isEmpty = false := by simpa using ne'
      refine ⟨⟨.bool b, (onOf (e'.acts d' k)).map (fun i => (i.id, i.m.src)), []⟩, ?_, rfl⟩
      simp only [Env.solve, ite_eq_right hs', x.base k hk, hin, w, hag, emp]

/-! ### the whole run -/
theorem deps_same {e e' : Env} (x : Extends e e') : e'.deps = e.deps := by
  funext k; simp [Env.deps, Env.writers, x.insts, x.keys]
theorem ready_same {e e' : Env} (x : Extends e e') : e'.ready = e.ready := by
  funext p; simp [Env.ready, deps_same x]
theorem group_same {e e' : Env} (x : Extends e e') : e'.group = e.group := by
  funext p; simp [Env.group, deps_same x]
theorem cycle_same {e e' : Env} (x : Extends e e') : e'.cycleEntries = e.cycleEntries := by
  funext p; simp [Env.cycleEntries, Env.writers, x.insts]

theorem entry_key (e : Env) (d : List Entry) (k : Key) : (e.entry d k).key = k := by
  unfold Env.entry; split <;> rfl

theorem entry_stable {e e' : Env} (x : Extends e e') {d d' : List Entry} (gr : Grows d d') (k : Key)
    (hk : k ∈ e.keys) : ∀ v, (e.entry d k).res = .ok v → (e'.entry d' k).res = .ok v := by
  intro v h
  unfold Env.entry at h ⊢
  cases hs : e.solve d k with
  | error _ => simp [hs] at h
  | ok o =>
    obtain ⟨o', ho, hv⟩ := solve_stable x gr k hk o hs
    simp only [hs, ho] at h ⊢
    rw [hv]; exact h

theorem grows_append {d d' : List Entry} (g : Grows d d') : ∀ l : List Entry, Grows (l ++ d) (l ++ d')
  | [] => g
  | _ :: t => grows_cons rfl (fun _ h => h) (grows_append g t)

theorem group_sub (e : Env) (p : List Key) : ∀ k ∈ e.group p, k ∈ p := by
  intro k h
  simp only [Env.group] at h
  split at h
  · cases h
  · exact (List.mem_filter.mp (List.mem_filter.mp h).1).1

theorem loop_stable {e e' : Env} (x : Extends e e') : ∀ (n : Nat) (p : List Key) (d d' : List Entry),
    (∀ k ∈ p, k ∈ e.keys) → Grows d d' → Grows (e.loop n p d) (e'.loop n p d')
  | 0, _, _, _, _, gr => gr
  | n+1, p, d, d', sub, gr => by
    simp only [Env.loop, ready_same x, group_same x, cycle_same x]
    split
    · exact gr
    split
    · rename_i k hk
      have hp : k ∈ p := List.mem_of_find?_eq_some hk
      refine loop_stable x n _ _ _ (fun j hj => sub j (List.mem_filter.mp hj).1) (grows_cons ?_ ?_ gr)
      · rw [entry_key, entry_key]
      · exact entry_stable x gr k (sub k hp)
    · split
      · exact gr
      exact loop_stable x n _ _ _ (fun j hj => sub j (List.mem_filter.mp hj).1) (grows_append gr _)

/-- A definite answer of a rule list does not change when facts are added. Added facts may be for any scope, but not
a new input for a name that some rule writes. -/
theorem definite_stable (rs : List Rule) (scopes : List Scope) (inputs inputs' : List (Key × Val))
    (law : ∀ r ∈ rs, ¬ Presumes r.eff)
    (base : ∀ k ∈ (mkEnv (isort mle rs) scopes inputs).keys, lookK inputs' k = lookK inputs k)
    (more : ∀ k n v, lookIn inputs k n = some v → lookIn inputs' k n = some v)
    (k : Key) (x : Entry) (v : Val) (h : lookE (run rs scopes inputs) k = some x) (hv : x.res = .ok v) :
    ∃ y, lookE (run rs scopes inputs') k = some y ∧ y.res = .ok v := by
  have ext : Extends (mkEnv (isort mle rs) scopes inputs) (mkEnv (isort mle rs) scopes inputs') := by
    refine ⟨rfl, rfl, base, more, ?_⟩
    intro i hi
    simp only [mkEnv, List.mem_flatMap, List.mem_map, List.mem_filter] at hi
    obtain ⟨_, _, m, ⟨hm, _⟩, rfl⟩ := hi
    exact law m ((mem_isort mle m rs).mp hm)
  have g := loop_stable ext ((mkEnv (isort mle rs) scopes inputs).keys.length + 1)
    (mkEnv (isort mle rs) scopes inputs).keys [] [] (fun _ h => h) grows_nil k
  have gk : lookE (run rs scopes inputs) k = some x := h
  unfold run Env.all at gk ⊢
  rw [gk] at g
  have keys : (mkEnv (isort mle rs) scopes inputs').keys = (mkEnv (isort mle rs) scopes inputs).keys := rfl
  rw [keys]
  cases hy : lookE ((mkEnv (isort mle rs) scopes inputs').loop
      ((mkEnv (isort mle rs) scopes inputs).keys.length + 1) (mkEnv (isort mle rs) scopes inputs).keys []) k with
  | none => simp [hy] at g
  | some y =>
    simp only [hy] at g
    exact ⟨y, rfl, g v hv⟩

/-! ## what a definite answer means: every model of the rule list agrees -/

/-- the facts a rule sees in an assignment `M` of values to the names that rules write -/
def mfacts (e : Env) (M : Key → Option Val) (i : Inst) (names : List String) : Facts :=
  names.filterMap (fun n =>
    (if e.keys.contains (i.resolve n) then M (i.resolve n) else lookIn e.inputs (i.resolve n) n).map (fun v => (n, v)))

/-- rule `i` gives `v` to the name `k` -/
def Says (e : Env) (M : Key → Option Val) (k : Key) (i : Inst) (v : Val) : Prop :=
  ∃ g, i.m.eff.yield (mfacts e M i (effReads i.m.eff)) = .ok g ∧ Facts.get g k.name = some v

/-- `v` is what the rules that are on say about `k`: the value of the base rules (those no other base rule overrides,
which must agree; or the input when there is no base rule), then every cap, then every floor -/
def Determines (e : Env) (M : Key → Option Val) (k : Key) (on : List Inst) (v : Val) : Prop :=
  ∃ b v1 : Val, ∃ cv fv : List (Inst × Val),
    ((on.filter isExact = [] ∧ lookK e.inputs k = some b) ∨
     (lookK e.inputs k = none ∧ (∃ i ∈ on.filter isExact, Says e M k i b) ∧
       ∀ i ∈ on.filter isExact, (∀ j ∈ on.filter isExact, beats j i = false) → Says e M k i b)) ∧
    cv.map (·.1) = (on.filter (fun i => !isExact i)).filter isCap ∧ (∀ p ∈ cv, Says e M k p.1 p.2) ∧
    fv.map (·.1) = (on.filter (fun i => !isExact i)).filter isFloor ∧ (∀ p ∈ fv, Says e M k p.1 p.2) ∧
    limitAll false b cv = .ok v1 ∧ limitAll true v1 fv = .ok v

/-- a model: values `M` of the written names and a choice `A` of the rules that apply -/
structure Model (e : Env) (M : Key → Option Val) (A : Inst → Bool) : Prop where
  /-- a rule that applies has a condition that is not false, and no derogating rule applies -/
  onlyIf : ∀ i ∈ e.insts, A i = true →
    i.m.cond (mfacts e M i i.condReads) ≠ .no ∧ ∀ d ∈ derogators e.insts i, A d = false
  /-- a rule whose condition holds and that nothing derogates applies -/
  ifTrue : ∀ i ∈ e.insts, i.m.cond (mfacts e M i i.condReads) = .yes →
    (∀ d ∈ derogators e.insts i, A d = false) → A i = true
  /-- what the applying rules determine is the value -/
  value : ∀ k ∈ e.keys, ∀ v, (e.writers k).filter A ≠ [] → Determines e M k ((e.writers k).filter A) v → M k = some v
  /-- when no rule applies, an input for a written name stands -/
  given : ∀ k ∈ e.keys, ∀ v, (e.writers k).filter A = [] → lookK e.inputs k = some v → M k = some v

/-- the fragment covered: no rule reads the name it sets, a value is at stage 0 and a limit at stage 1,
and nothing is only presumed -/
structure Plain (e : Env) : Prop where
  noSelf : ∀ k ∈ e.keys, ∀ i ∈ e.writers k, Env.isModifier i k = false
  stages : ∀ k ∈ e.keys, ∀ i ∈ e.writers k, stageOf i k = if isExact i then 0 else 1
  law    : ∀ i ∈ e.insts, ¬ Presumes i.m.eff

/-- every definite entry has the model's value -/
def Sound (M : Key → Option Val) (d : List Entry) : Prop := ∀ x ∈ d, ∀ v, x.res = .ok v → M x.key = some v

theorem see_model {e : Env} {M : Key → Option Val} {d : List Entry} (sd : Sound M d) (i : Inst)
    (self : Option (Key × Val)) (n : String) (ns : ∀ k v, self = some (k, v) → k ≠ i.resolve n) (v : Val)
    (h : (e.seeName d i self n).1 = some v) :
    (if e.keys.contains (i.resolve n) then M (i.resolve n) else lookIn e.inputs (i.resolve n) n) = some v := by
  have same : e.seeName d i self n = e.seeName d i none n := by
    cases self with
    | none => rfl
    | some p =>
      obtain ⟨k', w'⟩ := p
      simp only [Env.seeName, ite_eq_right (ns k' w' rfl)]
  rw [same] at h
  simp only [Env.seeName] at h
  split at h
  · rename_i hk
    rw [ite_eq_left hk]
    cases hl : lookE d (i.resolve n) with
    | none => simp [hl] at h
    | some x =>
      simp only [hl] at h
      cases hr : x.res with
      | error _ => simp [hr] at h
      | ok w =>
        simp only [hr] at h
        have key : ∀ l : List Entry, lookE l (i.resolve n) = some x → x ∈ l ∧ x.key = i.resolve n := by
          intro l
          induction l with
          | nil => simp [lookE]
          | cons a t ih =>
            simp only [lookE]; split
            · rename_i ha; intro h; injection h with h; subst h; exact ⟨List.mem_cons_self .., ha⟩
            · intro h; exact ⟨List.mem_cons_of_mem _ (ih h).1, (ih h).2⟩
        have hm := key d hl
        rw [← hm.2, sd x hm.1 w hr]; exact h
  · rename_i hk
    rw [ite_eq_right hk]; exact h

theorem view_model {e : Env} {M : Key → Option Val} {d : List Entry} (sd : Sound M d) (i : Inst)
    (self : Option (Key × Val)) (names : List String)
    (ns : ∀ n ∈ names, ∀ k v, self = some (k, v) → k ≠ i.resolve n) :
    Sub (e.view d i self names) (mfacts e M i names) := by
  intro m v h
  simp only [Env.view, mfacts] at h ⊢
  rw [get_view (fun n => (e.seeName d i self n).1)] at h
  rw [get_view (fun n => if e.keys.contains (i.resolve n) then M (i.resolve n) else lookIn e.inputs (i.resolve n) n)]
  split at h
  · rename_i hm
    rw [ite_eq_left hm]; exact see_model sd i self m (ns m hm) v h
  · cases h

theorem active_model {e : Env} {M A} (md : Model e M A) {d : List Entry} (sd : Sound M d) :
    ∀ (n : Nat) (i : Inst), i ∈ e.insts → (e.active d n i = .on → A i = true) ∧ (e.active d n i = .off → A i = false)
  | 0, i, _ => by simp [Env.active]
  | n+1, i, hi => by
    have ih := active_model md sd n
    have dm : ∀ z ∈ derogators e.insts i, z ∈ e.insts := fun z hz => (List.mem_filter.mp hz).1
    have vm := view_model (e := e) sd i none i.condReads (fun _ _ _ _ h => by cases h)
    simp only [Env.active]
    constructor
    · intro h
      obtain ⟨h1, _, h3⟩ := decide_on h
      refine md.ifTrue i hi ((ruleCond_mono i.m vm).1 h3) (fun z hz => ?_)
      rw [List.all_map, List.all_eq_true] at h1
      have := h1 z hz
      simp only [Function.comp] at this
      cases hz' : e.active d n z <;> simp [hz', Act.isOff] at this
      exact (ih z (dm z hz)).2 hz'
    · intro h
      cases hA : A i with
      | false => rfl
      | true =>
        obtain ⟨c, der⟩ := md.onlyIf i hi hA
        rcases decide_off h with h1 | ⟨_, _, h3⟩
        · rw [List.any_map, List.any_eq_true] at h1
          obtain ⟨z, hz, hon⟩ := h1
          simp only [Function.comp] at hon
          cases hz' : e.active d n z <;> simp [hz', Act.isOn] at hon
          have h4 := der z hz
          rw [(ih z (dm z hz)).1 hz'] at h4
          cases h4
        · exact absurd ((ruleCond_mono i.m vm).2 h3) c

theorem sameVal_eq (a b : Val) (h : sameVal a b = true) : a = b := by
  cases a <;> cases b <;> simp [sameVal] at h ⊢ <;> exact h

theorem collect_map {l : List Inst} {g : Inst → Res'} {bv} (h : collect (l.map (fun i => (i, g i))) = .ok bv) :
    bv.map (·.1) = l ∧ ∀ p ∈ bv, p.1 ∈ l ∧ g p.1 = .ok p.2 := by
  obtain ⟨all, rfl⟩ := collect_ok h
  have oks : ∀ i ∈ l, ∃ v, g i = .ok v := fun i hi => all (i, g i) (List.mem_map.mpr ⟨i, hi, rfl⟩)
  clear h all
  induction l with
  | nil => exact ⟨rfl, fun p h => by cases h⟩
  | cons a t ih =>
    obtain ⟨v, hv⟩ := oks a (List.mem_cons_self ..)
    have ih := ih (fun i hi => oks i (List.mem_cons_of_mem _ hi))
    have e : oksOf ((a :: t).map (fun i => (i, g i))) = (a, v) :: oksOf (t.map (fun i => (i, g i))) := by
      simp [oksOf, hv]
    rw [e]
    refine ⟨by simp [ih.1], fun p hp => ?_⟩
    rcases List.mem_cons.mp hp with rfl | hp
    · exact ⟨List.mem_cons_self .., hv⟩
    · exact ⟨List.mem_cons_of_mem _ (ih.2 p hp).1, (ih.2 p hp).2⟩

/-- what `settle` returns is the value of some rule and of every rule that no other overrides -/
theorem settle_ok {cs : List (Inst × Val)} {v : Val} {w : Inst} (h : settle cs = .ok (v, w)) :
    (∃ p ∈ cs, p.2 = v) ∧ ∀ p ∈ cs, (∀ q ∈ cs, beats q.1 p.1 = false) → p.2 = v := by
  simp only [settle] at h
  cases hu : unbeaten cs with
  | nil => simp [hu] at h
  | cons c t =>
    simp only [hu] at h
    split at h
    case isFalse => cases h
    rename_i ha
    injection h with h; injection h with h1 h2
    refine ⟨⟨c, ?_, h1⟩, fun p hp free => ?_⟩
    · have : c ∈ unbeaten cs := hu ▸ List.mem_cons_self ..
      exact (List.mem_filter.mp this).1
    · have : p ∈ unbeaten cs := by
        refine List.mem_filter.mpr ⟨hp, ?_⟩
        have : cs.any (fun q => beats q.1 p.1) = false :=
          List.any_eq_false.mpr (fun q hq => by simp [free q hq])
        simp [this]
      rw [hu] at this
      rcases List.mem_cons.mp this with rfl | hm
      · exact h1
      · rw [← h1]; exact (sameVal_eq _ _ (List.all_eq_true.mp ha p hm)).symm

theorem combine_means {e : Env} {M : Key → Option Val} {k : Key} {give : Give} {ids : List String} {on : List Inst}
    {o : Out} (st : ∀ i ∈ on, stageOf i k = if isExact i then 0 else 1)
    (nm : ∀ i ∈ on, Env.isModifier i k = false)
    (gv : ∀ i ∈ on, ∀ s v, give i s = .ok v → Says e M k i v)
    (h : combine give (lookK e.inputs k) ids k on = .ok o) : Determines e M k on o.val := by
  have f0 : on.filter (fun i => stageOf i k == 0) = on.filter isExact :=
    filter_congr' _ _ _ (fun i hi => by rw [st i hi]; cases isExact i <;> rfl)
  have f1 : on.filter (fun i => stageOf i k != 0) = on.filter (fun i => !isExact i) :=
    filter_congr' _ _ _ (fun i hi => by rw [st i hi]; cases isExact i <;> rfl)
  simp only [combine, f0, f1] at h
  cases hb : collect ((on.filter isExact).map (fun i => (i, give i none))) with
  | error _ => simp [hb] at h
  | ok bv =>
    simp only [hb] at h
    have bm := collect_map hb
    have inEx : ∀ i ∈ on.filter isExact, i ∈ on := fun i hi => (List.mem_filter.mp hi).1
    have inAdj : ∀ i ∈ on.filter (fun i => !isExact i), i ∈ on := fun i hi => (List.mem_filter.mp hi).1
    split at h
    · cases h
    rename_i base hbase
    -- the base value
    have B : ((on.filter isExact = [] ∧ lookK e.inputs k = some base.val) ∨
        (lookK e.inputs k = none ∧ (∃ i ∈ on.filter isExact, Says e M k i base.val) ∧
          ∀ i ∈ on.filter isExact, (∀ j ∈ on.filter isExact, beats j i = false) → Says e M k i base.val)) := by
      cases bv with
      | nil =>
        cases hi : lookK e.inputs k with
        | some v =>
          rw [hi] at hbase
          injection hbase with hbase; subst hbase
          exact .inl ⟨by rw [← bm.1]; rfl, rfl⟩
        | none =>
          exfalso
          rw [hi] at hbase
          dsimp only at hbase
          split at hbase
          · cases hbase
          split at hbase
          · cases hbase
          split at hbase <;> cases hbase
      | cons a t =>
        cases hi : lookK e.inputs k with
        | some v => rw [hi] at hbase; cases hbase
        | none =>
          rw [hi] at hbase
          dsimp only at hbase
          cases hs : settle (a :: t) with
          | error _ => simp [hs] at hbase
          | ok r =>
            obtain ⟨v, w⟩ := r
            simp only [hs] at hbase
            injection hbase with hbase; subst hbase
            obtain ⟨⟨p, hp, hpv⟩, hall⟩ := settle_ok hs
            refine .inr ⟨rfl, ⟨p.1, (bm.2 p hp).1, ?_⟩, fun i hi free => ?_⟩
            · exact hpv ▸ gv _ (inEx _ (bm.2 p hp).1) none _ (bm.2 p hp).2
            · rw [← bm.1] at hi
              obtain ⟨q, hq, rfl⟩ := List.mem_map.mp hi
              have : q.2 = v := hall q hq (fun r hr => free r.1 (bm.1 ▸ List.mem_map_of_mem hr))
              exact this ▸ gv _ (inEx _ (bm.2 q hq).1) none _ (bm.2 q hq).2
    -- the limits
    have key : ∃ v1 cv fv,
        cv.map (·.1) = (on.filter (fun i => !isExact i)).filter isCap ∧ (∀ p ∈ cv, Says e M k p.1 p.2) ∧
        fv.map (·.1) = (on.filter (fun i => !isExact i)).filter isFloor ∧ (∀ p ∈ fv, Says e M k p.1 p.2) ∧
        limitAll false base.val cv = .ok v1 ∧ limitAll true v1 fv = .ok o.val := by
      have st1 : ∀ i ∈ on.filter (fun i => !isExact i), stageOf i k = 1 := by
        intro i hi
        have m := List.mem_filter.mp hi
        rw [st i m.1]; simpa using m.2
      cases hadj : on.filter (fun i => !isExact i) with
      | nil =>
        rw [hadj] at h
        simp only [List.map_nil, List.foldr_nil, stages] at h
        injection h with h; subst h
        exact ⟨base.val, [], [], rfl, (fun p hp => by cases hp), rfl, (fun p hp => by cases hp), rfl, rfl⟩
      | cons a t =>
        rw [hadj] at h st1 inAdj
        have one : ∀ l : List Inst, (∀ i ∈ l, stageOf i k = 1) → l ≠ [] →
            (l.map (fun i => stageOf i k)).foldr insNat [] = [1] := by
          intro l
          induction l with
          | nil => intro _ h; exact absurd rfl h
          | cons b u ih =>
            intro hs _
            simp only [List.map_cons, List.foldr_cons, hs b (List.mem_cons_self ..)]
            cases u with
            | nil => rfl
            | cons c w =>
              rw [ih (fun i hi => hs i (List.mem_cons_of_mem _ hi)) (List.cons_ne_nil _ _)]
              rfl
        rw [one (a :: t) st1 (List.cons_ne_nil _ _)] at h
        have all1 : (a :: t).filter (fun i => stageOf i k == 1) = a :: t :=
          List.filter_eq_self.mpr (fun i hi => by simp [st1 i hi])
        simp only [stages, all1] at h
        cases hstep : stageStep give (a :: t) k base with
        | error _ => simp [hstep] at h
        | ok o' =>
          simp only [hstep] at h
          injection h with h; subst h
          have mods : (a :: t).filter (fun i => Env.isModifier i k && isExact i) = [] :=
            List.filter_eq_nil_iff.mpr (fun i hi => by simp [nm i (inAdj i hi)])
          have m0 : modStep give [] base = .ok base := rfl
          simp only [stageStep, mods, m0, limStep] at hstep
          cases hc : collect (((a :: t).filter isCap).map (fun i => (i, give i (some base.val)))) with
          | error _ => simp [hc] at hstep
          | ok cv =>
            cases hf : collect (((a :: t).filter isFloor).map (fun i => (i, give i (some base.val)))) with
            | error _ => simp [hc, hf] at hstep
            | ok fv =>
              simp only [hc, hf] at hstep
              split at hstep
              · cases hstep
              cases h1 : limitAll false base.val cv with
              | error _ => simp [h1] at hstep
              | ok v1 =>
                simp only [h1] at hstep
                cases h2 : limitAll true v1 fv with
                | error _ => simp [h2] at hstep
                | ok v2 =>
                  simp only [h2] at hstep
                  injection hstep with hstep; subst hstep
                  have cm := collect_map hc
                  have fm := collect_map hf
                  exact ⟨v1, cv, fv, cm.1,
                    fun p hp => gv _ (inAdj _ (List.mem_filter.mp (cm.2 p hp).1).1) _ _ (cm.2 p hp).2, fm.1,
                    fun p hp => gv _ (inAdj _ (List.mem_filter.mp (fm.2 p hp).1).1) _ _ (fm.2 p hp).2, h1, h2⟩
    obtain ⟨v1, cv, fv, c1, c2, c3, c4, c5, c6⟩ := key
    exact ⟨base.val, v1, cv, fv, B, c1, c2, c3, c4, c5, c6⟩

theorem give_model {e : Env} {M} {d : List Entry} (sd : Sound M d) {k : Key} {i : Inst}
    (nm : Env.isModifier i k = false) (np : ¬ Presumes i.m.eff) (s : Option Val) (v : Val)
    (h : e.give d k i (s.map (fun v => (k, v))) = .ok v) : Says e M k i v := by
  simp only [Env.give] at h
  split at h
  · cases h
  cases hy : i.m.eff.yield (e.view d i (s.map (fun v => (k, v))) (effReads i.m.eff)) with
  | error _ => simp [hy] at h
  | ok g =>
    simp only [hy] at h
    cases hg : Facts.get g k.name with
    | none => simp [hg] at h
    | some w =>
      simp only [hg] at h
      injection h with h; subst h
      refine ⟨g, yield_mono _ np (view_model sd i _ _ ?_) g hy, hg⟩
      intro n hn k' v' hs he
      cases s with
      | none => cases hs
      | some a =>
        injection hs with hs; injection hs with h1 _
        have := List.any_eq_false.mp (by simpa [Env.isModifier] using nm : (effReads i.m.eff).any
          (fun n => decide (i.resolve n = k)) = false) n hn
        exact this (by simp [← he, ← h1])

theorem solve_model {e : Env} {M A} (md : Model e M A) (pl : Plain e) {d : List Entry} (sd : Sound M d) (k : Key)
    (hk : k ∈ e.keys) (o : Out) (h : e.solve d k = .ok o) : M k = some o.val := by
  have act := active_model md sd (e.insts.length + 1)
  have says : ∀ i ∈ (e.writers k).filter A, ∀ (s : Option Val) v,
      e.give d k i (s.map (fun v => (k, v))) = .ok v → Says e M k i v := by
    intro i hi s v hv
    have hw := (List.mem_filter.mp hi).1
    exact give_model sd (pl.noSelf k hk i hw) (pl.law i (writers_mem hw)) s v hv
  simp only [Env.solve] at h
  split at h
  · rename_i hs
    have same : onOf (e.acts d k) = (e.writers k).filter A := by
      simp only [onOf, Env.acts, List.filterMap_map]
      have : ∀ l : List Inst, (∀ i ∈ l, i ∈ e.writers k) →
          l.filterMap (fun i => if (e.active d (e.insts.length + 1) i).isOn then some i else none) = l.filter A := by
        intro l
        induction l with
        | nil => intro _; rfl
        | cons a t ih =>
          intro sub
          have ha := sub a (List.mem_cons_self ..)
          have set := List.all_eq_true.mp hs (a, e.active d (e.insts.length + 1) a)
            (List.mem_map.mpr ⟨a, ha, rfl⟩)
          have ih := ih (fun i hi => sub i (List.mem_cons_of_mem _ hi))
          simp only [List.filterMap_cons, List.filter_cons]
          cases hh : e.active d (e.insts.length + 1) a with
          | on =>
            simp only [Act.isOn, (act a (writers_mem ha)).1 hh, ite_true]
            exact congrArg _ ih
          | off =>
            simp only [Act.isOn, (act a (writers_mem ha)).2 hh, Bool.false_eq_true, ite_false]
            exact ih
          | unknown _ => simp [hh, Act.settled] at set
      exact this _ (fun _ h => h)
    rw [same] at h
    by_cases empty : (e.writers k).filter A = []
    · refine md.given k hk _ empty ?_
      rw [empty] at h
      cases hi : lookK e.inputs k with
      | none => rw [hi] at h; simp [combine, collect, oksOf] at h
      | some v =>
        rw [hi] at h
        simp [combine, collect, oksOf, stages] at h
        rw [← h]
    refine md.value k hk _ empty ?_
    exact combine_means (fun i hi => pl.stages k hk i (List.mem_filter.mp hi).1)
      (fun i hi => pl.noSelf k hk i (List.mem_filter.mp hi).1) (fun i hi s v hv => says i hi s v hv) h
  · split at h
    case h_2 => cases h
    rename_i b hag hne hin
    injection h with h; subst h
    have c := agreed_all hag
    have neA : (e.writers k).filter A ≠ [] := by
      have empty : onOf (e.acts d k) ≠ [] := by
        intro he; simp [he] at hne
      obtain ⟨i, hi⟩ := List.exists_mem_of_ne_nil _ empty
      obtain ⟨hw, ha⟩ := onOf_mem.mp hi
      exact List.ne_nil_of_mem (a := i) (List.mem_filter.mpr ⟨hw, (act i (writers_mem hw)).1 ha⟩)
    refine md.value k hk _ neA ?_
    have cA : ∀ i ∈ (e.writers k).filter A, constOf i k.name = some b := fun i hi => c i (List.mem_filter.mp hi).1
    obtain ⟨o', ho, hv⟩ := const_combine (fun i s => e.give d k i (s.map (fun v => (k, v))))
      ((e.writers k).map Inst.id) k _ b neA cA (fun i hi => const_give e d k i b (cA i hi) _)
    rw [← hin] at ho
    have := combine_means (fun i hi => pl.stages k hk i (List.mem_filter.mp hi).1)
      (fun i hi => pl.noSelf k hk i (List.mem_filter.mp hi).1) (fun i hi s v hv => says i hi s v hv) ho
    rw [hv] at this; exact this

/-- loop invariant -/
theorem loop_model {e : Env} {M A} (md : Model e M A) (pl : Plain e) 
    :
    ∀ (n : Nat) (p : List Key) (d : List Entry), (∀ k ∈ p, k ∈ e.keys) → Sound M d → Sound M (e.loop n p d)
  | 0, _, _, _, sd => sd
  | n+1, p, d, sub, sd => by
    simp only [Env.loop]
    split
    · exact sd
    split
    · rename_i k hk
      have hp : k ∈ e.keys := sub k (List.mem_of_find?_eq_some hk)
      refine loop_model md pl n _ _ (fun j hj => sub j (List.mem_filter.mp hj).1) ?_
      intro x hx v hv
      rcases List.mem_cons.mp hx with rfl | hx
      · rw [entry_key]
        unfold Env.entry at hv
        cases hs : e.solve d k with
        | error _ => simp [hs] at hv
        | ok o =>
          simp only [hs] at hv
          injection hv with hv; subst hv
          exact solve_model md pl sd k hp o hs
      · exact sd x hx v hv
    · split
      · exact sd
      refine loop_model md pl n _ _ (fun j hj => sub j (List.mem_filter.mp hj).1) ?_
      intro x hx v hv
      rcases List.mem_append.mp hx with hx | hx
      · simp only [Env.cycleEntries, List.mem_map] at hx
        obtain ⟨_, _, rfl⟩ := hx
        cases hv
      · exact sd x hx v hv

/-- A definite answer is true in every model of the rule list. -/
theorem definite_true (rs : List Rule) (scopes : List Scope) (inputs : List (Key × Val))
    (M : Key → Option Val) (A : Inst → Bool)
    (md : Model (mkEnv (isort mle rs) scopes inputs) M A) (pl : Plain (mkEnv (isort mle rs) scopes inputs))
    (x : Entry) (v : Val) (h : x ∈ run rs scopes inputs) (hv : x.res = .ok v) : M x.key = some v :=
  loop_model md pl _ _ [] (fun _ h => h) (fun _ h => by cases h) x h v hv

end Effect
end Lawlean
