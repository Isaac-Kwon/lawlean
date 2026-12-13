-- SPDX-License-Identifier: Apache-2.0
import Lawlean.Sym

/-!
# Lawlean.Check — defects a statute corpus can have, stated in Lean

Two levels.

1. **Semantic lemmas** over `Sym.NormB` / `Sym.SanctionB` (section *semantics*). They say *why* a pattern is a
   defect: a sanction keyed to the breach of a permission can never fire, two norms that demand and forbid the
   same act leave no lawful choice, a norm whose condition cannot hold never applies, and so on. They are proved
   once, for all norms.
2. **Finite fact checks** (sections *facts* … *run*). `scripts/17_check.py lean` exports one fact module per law
   (units, references, delegations, terms, and the symbolic IR reduced to heads and propositional skeletons). Each
   `DefectClass` has a decidable predicate here; `run` lists the findings, and the generated module compares them
   with the Python report, failing the build when the two implementations disagree.

The catalogue (`catalogue`) is the single list of defect classes; Python (`lawlean/lean/defects.py`) uses the same
codes. Propositional skeletons (`Fm`) abstract each atom and each quantified subformula to a variable, so
*unsatisfiable skeleton ⇒ unsatisfiable formula* (sound for "dead condition"); a satisfiable skeleton says nothing.

법령에 생길 수 있는 결함을 Lean 으로 적는다. 의미 수준의 보조정리(왜 결함인가)와, 생성된 사실 모듈에 대해 돌리는
유한 검사(어디에 있는가) 두 층으로 나뉜다. 코드는 `lawlean/lean/defects.py` 와 같다.
-/

set_option linter.unusedVariables false

namespace Lawlean
namespace Check

/-! ## catalogue -/

inductive Layer where
  | graph     -- 원문 관계도 (02_build_graph): 참조·위임·정의어
  | sym       -- 기호 IR (13_sym_run): 규범·벌칙·간주·어휘
  | temporal  -- 시행일·부칙·위헌결정
  deriving Repr, DecidableEq, BEq

structure DefectClass where
  code     : String
  layer    : Layer
  en       : String
  ko       : String
  /-- 3 = 법적 효과가 깨짐, 2 = 검토 필요, 1 = 참고 -/
  severity : Nat
  deriving Repr

def catalogue : List DefectClass := [
  ⟨"R1", .graph, "reference to a unit that does not exist", "없는 조문을 가리키는 참조", 3⟩,
  ⟨"R2", .graph, "reference to a deleted unit", "삭제된 조문을 가리키는 참조", 3⟩,
  ⟨"R3", .graph, "law name that resolves to no current law (renamed or repealed)", "현행 법령으로 해소되지 않는 법령명 (개명·폐지)", 2⟩,
  ⟨"R4", .graph, "reference to a law that is not in force", "시행 중이 아닌 법령을 가리키는 참조", 2⟩,
  ⟨"R5", .graph, "ambiguous reference", "대상이 둘 이상으로 읽히는 참조", 1⟩,
  ⟨"R6", .graph, "circular reference between articles", "조문 사이 순환 참조", 1⟩,
  ⟨"R7", .graph, "gap in item numbering", "항·호·목 번호의 빈칸", 1⟩,
  ⟨"D1", .graph, "delegation that no subordinate rule takes up", "하위법령이 받지 않은 위임", 2⟩,
  ⟨"D2", .graph, "subordinate rule citing an article without a delegation clause", "위임 문구 없는 조문에 기댄 하위법령", 2⟩,
  ⟨"D3", .graph, "delegation to a subordinate rule that is not in the corpus", "코퍼스에 없는 하위법령으로의 위임", 2⟩,
  ⟨"T1", .graph, "same term defined twice in one law", "한 법령 안에서 같은 용어를 두 번 정의", 2⟩,
  ⟨"T2", .graph, "same term defined differently in laws that cite each other", "서로 인용하는 법령 사이 같은 용어 다른 정의", 2⟩,
  ⟨"T3", .sym, "circular definition", "순환 정의", 3⟩,
  ⟨"T4", .graph, "defined term never used", "정의만 있고 쓰이지 않는 용어", 1⟩,
  ⟨"T5", .sym, "symbol used but never declared", "선언 없이 쓰인 기호", 1⟩,
  ⟨"T6", .sym, "same symbol with different arities", "같은 기호, 다른 인자 수", 1⟩,
  ⟨"N1", .sym, "duty without sanction", "제재 없는 의무·금지", 1⟩,
  ⟨"N2", .sym, "sanction without an identifiable duty", "어떤 의무 위반인지 특정되지 않는 제재", 2⟩,
  ⟨"N3", .sym, "sanction keyed to the breach of a norm that cannot be breached", "위반될 수 없는 규범의 위반에 걸린 제재", 3⟩,
  ⟨"N4", .sym, "obligation and prohibition of the same act", "같은 행위를 명하고 금하는 규범 쌍", 3⟩,
  ⟨"N5", .sym, "permission and prohibition of the same act", "같은 행위를 허용하고 금하는 규범 쌍", 2⟩,
  ⟨"N6", .sym, "condition that can never hold (dead norm)", "성립할 수 없는 요건 (죽은 규범)", 3⟩,
  ⟨"N7", .sym, "exemption that always holds (norm never applies)", "언제나 성립하는 면제 (적용될 수 없는 규범)", 3⟩,
  ⟨"N8", .sym, "impossible or vacuous duty", "이행할 수 없거나 내용 없는 의무", 2⟩,
  ⟨"N9", .sym, "norm without an addressee", "수범자가 없는 규범", 2⟩,
  ⟨"N10", .sym, "duplicate norm", "같은 내용의 규범 중복", 1⟩,
  ⟨"N11", .sym, "penalty without a statutory cap", "상한 없는 벌칙", 2⟩,
  ⟨"N12", .sym, "sanction or override pointing at a norm or unit that is missing", "없는 규범·조문을 가리키는 벌칙·배제", 3⟩,
  ⟨"N13", .sym, "deeming whose scope names missing units", "범위가 없는 조문을 가리키는 간주", 2⟩,
  ⟨"N14", .sym, "delegated symbol never filled", "채워지지 않은 위임 기호", 1⟩,
  ⟨"X1", .temporal, "law or amendment not yet in force", "아직 시행되지 않은 법령·개정", 1⟩,
  ⟨"X2", .temporal, "reference broken by a later amendment the citing law never followed", "개정으로 깨졌는데 인용하는 쪽이 따라 고치지 않은 참조", 2⟩,
  ⟨"X3", .temporal, "reference to a provision held unconstitutional", "위헌·헌법불합치 조문을 가리키는 참조", 3⟩
]

def DefectClass.find? (code : String) : Option DefectClass := catalogue.find? (·.code == code)

/-! ## semantics — why each sym defect is a defect (proved for every norm) -/

namespace Sem
open Sym
variable {κ : Type}

/-- N3: a norm that is neither an obligation nor a prohibition is never violated, so a sanction whose trigger is
its breach never fires. -/
theorem breach_of_nonduty_never (n : NormB κ) (h1 : n.kind ≠ .obligation) (h2 : n.kind ≠ .prohibition) :
    ∀ w k, ¬ n.violatedBy w k := by
  intro w k hv
  unfold NormB.violatedBy at hv
  cases hk : n.kind <;> simp_all

/-- N6: if the condition can never hold, the norm never applies and is never violated. -/
theorem dead_cond_never_applies (n : NormB κ) (h : ∀ w k, ¬ n.cond w k) : ∀ w k, ¬ n.applies w k :=
  fun w k ha => h w k ha.2.1

theorem dead_cond_never_violated (n : NormB κ) (h : ∀ w k, ¬ n.cond w k) : ∀ w k, ¬ n.violatedBy w k := by
  intro w k hv
  unfold NormB.violatedBy at hv
  cases hk : n.kind <;> simp_all [NormB.applies]

/-- N7: an exemption that holds whenever the condition holds switches the norm off. -/
theorem total_exempt_never_applies (n : NormB κ) (h : ∀ w k, n.cond w k → n.exempt w k) :
    ∀ w k, ¬ n.applies w k :=
  fun w k ha => ha.2.2 (h w k ha.2.1)

/-- N4: an obligation and a prohibition whose acts coincide leave no lawful choice wherever both apply. -/
theorem dilemma (a b : NormB κ) (ha : a.kind = .obligation) (hb : b.kind = .prohibition)
    (hact : ∀ w k, a.fulfilled w k ↔ b.act w k) :
    ∀ w k, a.applies w k → b.applies w k → a.violatedBy w k ∨ b.violatedBy w k := by
  intro w k hA hB
  unfold NormB.violatedBy
  rw [ha, hb]
  by_cases hf : a.fulfilled w k
  · exact Or.inr ⟨hB, (hact w k).1 hf⟩
  · exact Or.inl ⟨hA, hf⟩

/-- N5: a permission that licenses what a prohibition forbids, in the same case, is a conflict in the sense of
`Core.Conflict` (one norm makes the act a violation, the other licenses it). -/
theorem permission_vs_prohibition (a b : NormB κ) (ha : a.kind = .permission) (hb : b.kind = .prohibition)
    (w : World) (k : κ) (hA : a.applies w k) (hB : b.applies w k) (hact : a.act w k → b.act w k) (hdo : a.act w k) :
    a.licenses w k ∧ b.violatedBy w k := by
  refine ⟨⟨Or.inl ha, hA, hdo⟩, ?_⟩
  unfold NormB.violatedBy
  rw [hb]
  exact ⟨hB, hact hdo⟩

/-- N8: an obligation whose act (and alternative) can never be done is violated whenever it applies
("ought implies can" fails). -/
theorem impossible_duty (n : NormB κ) (h : n.kind = .obligation) (himp : ∀ w k, ¬ n.fulfilled w k) :
    ∀ w k, n.applies w k → n.violatedBy w k := by
  intro w k ha
  unfold NormB.violatedBy
  rw [h]
  exact ⟨ha, himp w k⟩

/-- N8 (vacuous side): an obligation whose act always holds is never violated. -/
theorem vacuous_duty (n : NormB κ) (h : n.kind = .obligation) (htriv : ∀ w k, n.act w k) :
    ∀ w k, ¬ n.violatedBy w k := by
  intro w k hv
  unfold NormB.violatedBy at hv
  rw [h] at hv
  exact hv.2 (Or.inl (htriv w k))

/-- N10: two norms with the same kind and the same subject/cond/act/exempt/alt are violated in exactly the same
cases; one of them is redundant. -/
theorem duplicate_same_violations (a b : NormB κ) (hk : a.kind = b.kind) (hs : a.subject = b.subject)
    (hc : a.cond = b.cond) (hx : a.act = b.act) (he : a.exempt = b.exempt) (hl : a.alt = b.alt) :
    ∀ w k, a.violatedBy w k ↔ b.violatedBy w k := by
  intro w k
  unfold NormB.violatedBy NormB.applies NormB.fulfilled
  rw [hk, hs, hc, hx, he, hl]

end Sem

/-! ## propositional skeletons -/

/-- Propositional skeleton of a sym formula: atoms and quantified subformulas become variables `atom i`. -/
inductive Fm where
  | tt | ff
  | atom (i : Nat)
  | neg (a : Fm)
  | and (a b : Fm)
  | or (a b : Fm)
  | imp (a b : Fm)
  | iff (a b : Fm)
  deriving Repr, BEq, Inhabited

namespace Fm

def eval (v : Nat → Bool) : Fm → Bool
  | tt => true
  | ff => false
  | atom i => v i
  | neg a => !(eval v a)
  | and a b => eval v a && eval v b
  | or a b => eval v a || eval v b
  | imp a b => !(eval v a) || eval v b
  | iff a b => eval v a == eval v b

def width : Fm → Nat
  | tt | ff => 0
  | atom i => i + 1
  | neg a => width a
  | and a b | or a b | imp a b | iff a b => max (width a) (width b)

/-- Skeletons wider than this are not decided (`sat` answers `true`, i.e. "not shown unsatisfiable"). -/
def maxWidth : Nat := 16

/-- Truth-table satisfiability. Python (`lawlean/lean/propfm.py`) numbers atoms from 0 and uses the same bound. -/
def sat (f : Fm) : Bool :=
  if f.width > maxWidth then true
  else (List.range (2 ^ f.width)).any fun m => f.eval (fun i => m.testBit i)

/-- Every assignment makes `f` true (checked on the skeleton; same width bound). -/
def valid (f : Fm) : Bool := !(sat (neg f))

theorem sat_of_eval (f : Fm) (m : Nat) (hm : m < 2 ^ f.width) (h : f.eval (fun i => m.testBit i) = true) :
    f.sat = true := by
  unfold sat
  split
  · rfl
  · rw [List.any_eq_true]
    exact ⟨m, List.mem_range.mpr hm, h⟩

example : (and (atom 0) (neg (atom 0))).sat = false := by decide
example : (or (atom 0) (neg (atom 0))).valid = true := by decide
example : (and (atom 0) (atom 1)).sat = true := by decide

end Fm

/-! ## facts (one module per law, generated by `scripts/17_check.py lean`) -/

structure UnitF where
  id      : String
  deleted : Bool := false
  deriving Repr

/-- A resolved or unresolved reference. `dst = ""` when the 법령명 did not resolve. -/
structure RefF where
  src       : String
  dst       : String
  kind      : String := "ref"     -- ref | mutatis | transitional
  lawName   : String := ""
  ambiguous : Bool := false
  deriving Repr

/-- 위임 문구: `src` 조문이 `instrument` 에 위임. `subLaws` = 그 위임을 받을 수 있는 하위법령 (저장소에 있는 것) -/
structure DelegF where
  src        : String
  instrument : String
  subLaws    : List String
  deriving Repr

structure TermF where
  id        : String
  term      : String
  definedIn : String
  scope     : String
  body      : String
  deriving Repr

/-- A norm reduced to what the finite checks need. `skel*` are skeletons over one atom table per norm (pairs of
norms in N4/N5 use `act`/`subj` head names instead). -/
structure NormF where
  id        : String
  src       : String
  kind      : Modality
  subjHeads : List String
  actHeads  : List String
  /-- subject ∧ cond -/
  skelApplies : Fm
  /-- (subject ∧ cond) → exempt -/
  skelExemptAll : Fm
  /-- act ∨ alt -/
  skelAct   : Fm
  /-- canonical text of (kind, subject, cond, act, exempt, alt) with variables renamed -/
  canon     : String
  /-- units this norm sets aside ("…에도 불구하고") -/
  overrides : List String := []
  /-- what the act is about and its object, as the sym IR names them (spaces and quotation marks dropped);
  `""` = unknown. N4/N5 compare them (`rolesOk`). -/
  tgt       : String := ""
  obj       : String := ""
  deriving Repr

/-- N4/N5 candidate pair: `a` obliges or permits, `b` prohibits; `joint` = skeleton of both applying at once
(atoms abstracted to predicate names, so the two norms' variables need not line up) -/
structure PairF where
  a     : String
  b     : String
  joint : Fm
  deriving Repr

structure SanctionF where
  id        : String
  sort      : String
  breaches  : List String   -- resolved norm ids from @breach[…]
  unlicensed : List String
  dangling  : List String   -- @breach/@unlicensed targets that are not in the law group
  triggers  : List String := []  -- @trigger[…] of other sanctions (양벌규정 등)
  violates  : List String   -- unit ids in `violates`
  caps      : Nat
  /-- the trigger describes the offence itself (형법 style: atoms beyond the subject's), so no duty norm is needed -/
  selfContained : Bool := false
  deriving Repr

structure VocabF where
  name  : String
  kind  : String
  arity : Nat
  deps  : List String       -- def: symbols in the body
  src   : String := ""
  deriving Repr

structure Facts where
  /-- law group (a statute with its 시행령·시행규칙, as 13_sym_run groups them) -/
  law         : String
  members     : List String := []
  /-- units of this law, plus every unit of another law that a reference here points at and that exists -/
  units       : List UnitF
  refs        : List RefF
  delegs      : List DelegF := []
  /-- (cited article of this law, citing unit) for citations from subordinate rules -/
  inbound     : List (String × String) := []
  /-- laws that exist in the corpus and are in force (for R4/D3 the export lists only the ones referenced) -/
  lawsInForce : List String := []
  lawsKnown   : List String := []
  terms       : List TermF := []
  termUses    : List String := []    -- defined-in ids of terms that some unit uses
  norms       : List NormF := []
  pairs       : List PairF := []
  sanctions   : List SanctionF := []
  vocab       : List VocabF := []
  /-- (symbol, arity) at each use -/
  uses        : List (String × Nat) := []
  deriving Repr

structure Finding where
  code : String
  at_  : String
  info : String := ""
  deriving Repr, BEq

/-! ## checks — each a decidable predicate on the facts -/

namespace Facts
variable (F : Facts)

def unit? (id : String) : Option UnitF := F.units.find? (·.id == id)
def article (id : String) : String := ".".intercalate ((id.splitOn ".").take 2)
def lawOf (id : String) : String := (id.splitOn ".").headD ""

/-- R1 -/
def missingTarget (r : RefF) : Bool := r.dst != "" && (F.unit? r.dst).isNone
/-- R2 -/
def deletedTarget (r : RefF) : Bool :=
  r.dst != "" && ((F.unit? r.dst).any (·.deleted) || (F.unit? (article r.dst)).any (·.deleted))
/-- R3 -/
def unresolvedLaw (r : RefF) : Bool := r.dst == "" && r.lawName != ""
/-- R4 -/
def notInForce (r : RefF) : Bool :=
  r.dst != "" && !F.members.contains (lawOf r.dst) && F.lawsKnown.contains (lawOf r.dst)
    && !F.lawsInForce.contains (lawOf r.dst)

/-- D1: a delegation whose subordinate rules exist but none of them cites the delegating article -/
def delegGap (d : DelegF) : Bool :=
  !d.subLaws.isEmpty && !(F.inbound.any fun (a, _) => a == article d.src)
/-- D2 -/
def unanchored (a : String) : Bool := !(F.delegs.any fun d => article d.src == a)
/-- D3: delegation to an instrument for which no subordinate rule exists at all -/
def delegNoInstrument (d : DelegF) : Bool := d.subLaws.isEmpty && d.instrument != "조례" && d.instrument != "규칙"

/-- T1: two definitions of the same term with the same scope in this law, with different bodies -/
def dupDef (t : TermF) : Bool :=
  F.terms.any fun u => u.term == t.term && u.scope == t.scope && u.definedIn != t.definedIn && u.body != t.body
    && decide (u.definedIn < t.definedIn)
/-- T4 -/
def unusedTerm (t : TermF) : Bool := !F.termUses.contains t.id

/-- N1 -/
def isDuty (n : NormF) : Bool := n.kind == .obligation || n.kind == .prohibition
def unsanctioned (n : NormF) : Bool :=
  isDuty n && !(F.sanctions.any fun s => s.breaches.contains n.id || s.unlicensed.contains n.id)
/-- N2 -/
def noDuty (s : SanctionF) : Bool :=
  s.breaches.isEmpty && s.unlicensed.isEmpty && s.dangling.isEmpty && s.violates.isEmpty && s.triggers.isEmpty
    && !s.selfContained
/-- N3 -/
def breachesNonDuty (s : SanctionF) : List String :=
  s.breaches.filter fun i => (F.norms.find? (·.id == i)).any (fun n => !isDuty n)
/-- N4 / N5: same addressee head and same act head, compatible role slots, neither sets the other aside, and both
can apply at once (skeleton satisfiable). A candidate, not a proof: the skeleton forgets arguments. -/
def headsMeet (a b : NormF) : Bool :=
  a.subjHeads.any (b.subjHeads.contains ·) && a.actHeads.any (b.actHeads.contains ·)
/-- Two role slots may name the same thing: equal, or at least one unknown. -/
def slotsCompatible (x y : String) : Bool := x == "" || y == "" || x == y
/-- N4/N5 argument roles: the norms agree on what the act is about (`tgt`) and on its object (`obj`), or leave
the slot open. The heads alone also meet across acts that only share a verb. -/
def rolesOk (a b : NormF) : Bool := slotsCompatible a.tgt b.tgt && slotsCompatible a.obj b.obj
def pairOk (a b : NormF) : Bool :=
  headsMeet a b && !a.overrides.contains b.src && !b.overrides.contains a.src && rolesOk a b
def norm? (i : String) : Option NormF := F.norms.find? (·.id == i)
def pairCode (p : PairF) : Option String :=
  match F.norm? p.a, F.norm? p.b with
  | some a, some b =>
    if pairOk a b && b.kind == .prohibition && p.joint.sat then
      if a.kind == .obligation then some "N4"
      else if a.kind == .permission || a.kind == .right || a.kind == .power then some "N5"
      else none
    else none
  | _, _ => none
/-- N6 -/
def deadCond (n : NormF) : Bool := !n.skelApplies.sat
/-- N7 -/
def exemptAll (n : NormF) : Bool := n.skelApplies.sat && n.skelExemptAll.valid
/-- N8 -/
def impossibleOrVacuous (n : NormF) : Bool :=
  isDuty n && (!n.skelAct.sat || n.skelAct.valid)
/-- N9 -/
def noAddressee (n : NormF) : Bool :=
  n.subjHeads.isEmpty && (isDuty n || n.kind == .permission || n.kind == .power || n.kind == .right)
/-- N10 -/
def duplicate (n : NormF) : Bool := F.norms.any fun m => m.canon == n.canon && decide (m.id < n.id)
/-- N11 -/
def uncapped (s : SanctionF) : Bool := s.caps == 0
/-- N12 (overrides: only when the export carries units) -/
def missingOverrides (n : NormF) : List String :=
  if F.units.isEmpty then [] else n.overrides.filter fun o => (F.unit? o).isNone
def danglingSanction (s : SanctionF) : Bool := !s.dangling.isEmpty
/-- T3: `deps` reachable back to itself within `fuel` steps -/
def depsOf (v : String) : List String := ((F.vocab.find? (·.name == v)).map (·.deps)).getD []
def reach : Nat → List String → List String → List String
  | 0, _, seen => seen
  | _ + 1, [], seen => seen
  | fuel + 1, x :: xs, seen =>
    if seen.contains x then reach fuel xs seen else reach fuel (F.depsOf x ++ xs) (x :: seen)
/-- enough fuel: each step pops one pushed name or visits a new one -/
def fuel : Nat := F.vocab.foldl (fun a v => a + v.deps.length + 1) 0 + 8
def circular (v : VocabF) : Bool := v.kind == "def" && (F.reach F.fuel v.deps []).contains v.name
/-- T5 -/
def undeclared (s : String) : Bool := !(F.vocab.any (·.name == s))
/-- T6 -/
def arityClash (s : String) : Bool :=
  match F.vocab.find? (·.name == s) with
  | some v => F.uses.any fun (t, n) => t == s && n != v.arity
  | none => false
/-- N14: a delegated symbol whose delegation no subordinate rule takes up (D1) -/
def unfilled (v : VocabF) : Bool :=
  v.kind == "delegated" && F.delegs.any fun d => article d.src == article v.src && F.delegGap d

end Facts

/-! ## run -/

def dedup (xs : List String) : List String := xs.foldl (fun acc x => if acc.contains x then acc else acc ++ [x]) []

def run (F : Facts) : List Finding :=
  let fr (c : String) (p : RefF → Bool) := (F.refs.filter p).map fun r => ({ code := c, at_ := r.src, info := r.dst ++ r.lawName } : Finding)
  let refs := fr "R1" F.missingTarget ++ fr "R2" F.deletedTarget ++ fr "R3" Facts.unresolvedLaw ++ fr "R4" F.notInForce
              ++ fr "R5" (·.ambiguous)
  let delegs := (F.delegs.filter F.delegGap).map (fun d => ({ code := "D1", at_ := d.src, info := d.instrument } : Finding))
              ++ (F.delegs.filter Facts.delegNoInstrument).map (fun d => ({ code := "D3", at_ := d.src, info := d.instrument } : Finding))
              ++ ((dedup (F.inbound.map (·.1))).filter F.unanchored).map (fun a => ({ code := "D2", at_ := a } : Finding))
  let terms := (F.terms.filter F.dupDef).map (fun t => ({ code := "T1", at_ := t.definedIn, info := t.term } : Finding))
              ++ (F.terms.filter F.unusedTerm).map (fun t => ({ code := "T4", at_ := t.definedIn, info := t.term } : Finding))
  let used := dedup (F.uses.map (·.1))
  let vocab := (F.vocab.filter F.circular).map (fun v => ({ code := "T3", at_ := v.name } : Finding))
              ++ (used.filter F.undeclared).map (fun s => ({ code := "T5", at_ := s } : Finding))
              ++ (used.filter F.arityClash).map (fun s => ({ code := "T6", at_ := s } : Finding))
              ++ (F.vocab.filter F.unfilled).map (fun v => ({ code := "N14", at_ := v.name } : Finding))
  let norms := (F.norms.filter F.unsanctioned).map (fun n => ({ code := "N1", at_ := n.id } : Finding))
              ++ (F.norms.filter Facts.deadCond).map (fun n => ({ code := "N6", at_ := n.id } : Finding))
              ++ (F.norms.filter Facts.exemptAll).map (fun n => ({ code := "N7", at_ := n.id } : Finding))
              ++ (F.norms.filter Facts.impossibleOrVacuous).map (fun n => ({ code := "N8", at_ := n.id } : Finding))
              ++ (F.norms.filter Facts.noAddressee).map (fun n => ({ code := "N9", at_ := n.id } : Finding))
              ++ (F.norms.filter F.duplicate).map (fun n => ({ code := "N10", at_ := n.id } : Finding))
              ++ F.norms.flatMap (fun n => (F.missingOverrides n).map fun o => ({ code := "N12", at_ := n.id, info := o } : Finding))
              ++ F.pairs.filterMap (fun p => (F.pairCode p).map fun c => ({ code := c, at_ := p.a, info := p.b } : Finding))
  let sancs := (F.sanctions.filter Facts.noDuty).map (fun s => ({ code := "N2", at_ := s.id } : Finding))
              ++ (F.sanctions.flatMap fun s => (F.breachesNonDuty s).map fun i => ({ code := "N3", at_ := s.id, info := i } : Finding))
              ++ (F.sanctions.filter Facts.uncapped).map (fun s => ({ code := "N11", at_ := s.id } : Finding))
              ++ (F.sanctions.filter Facts.danglingSanction).map (fun s => ({ code := "N12", at_ := s.id } : Finding))
  refs ++ delegs ++ terms ++ vocab ++ norms ++ sancs

/-- (code, count) in catalogue order, codes with no finding left out -/
def counts (fs : List Finding) : List (String × Nat) :=
  (catalogue.map fun c => (c.code, (fs.filter (·.code == c.code)).length)).filter (·.2 > 0)

/-- Used by generated modules: compare with the Python report and fail the build on disagreement. -/
def expect (F : Facts) (expected : List (String × Nat)) : IO Unit := do
  let got := counts (run F)
  if got != expected then
    throw <| IO.userError s!"{F.law}: Lean {got} ≠ Python {expected}"
  IO.println s!"{F.law}: {got}"

/-! ## concept closure — every concept reachable from a start node over typed edges -/

/-- (from, relation, to). Relations: defines, uses_term, refs, delegates, isa, def_uses, norm_uses, sanctions, deems … -/
abbrev Edge := String × String × String

/-- Breadth-first closure, at most `fuel` expansions; `rels = []` follows every relation, `back` also follows edges
backwards. Returns (node, depth). -/
def closure (g : List Edge) (start : String) (rels : List String := []) (back : Bool := true) (fuel : Nat := 100000) :
    List (String × Nat) :=
  let ok (r : String) := rels.isEmpty || rels.contains r
  let step (x : String) : List String :=
    (g.filter fun (a, r, _) => a == x && ok r).map (·.2.2) ++
    (if back then (g.filter fun (_, r, b) => b == x && ok r).map (·.1) else [])
  let rec go : Nat → List (String × Nat) → List (String × Nat) → List (String × Nat)
    | 0, _, seen => seen
    | _ + 1, [], seen => seen
    | f + 1, (x, d) :: q, seen =>
      let nxt := (step x).filter fun y => !(seen.any (·.1 == y)) && !(q.any (·.1 == y))
      go f (q ++ nxt.map (·, d + 1)) (seen ++ nxt.map (·, d + 1))
  go fuel [(start, 0)] [(start, 0)]

example : (closure [("a", "refs", "b"), ("b", "isa", "c"), ("d", "refs", "a")] "a").map (·.1) = ["a", "b", "d", "c"] := by
  decide

end Check
end Lawlean
