-- SPDX-License-Identifier: Apache-2.0
/-!
# Lawlean.Effect — the effect slot of the IR and its one evaluator

`Lawlean.Sym` states a norm as formulas (who, when, what act); this module states what a provision *does* (an `Eff`:
creates or ends a relation, makes an act void, sets or bounds a value, bars a claim, deems, ranks, records a duty),
under which condition (`when_`, `unless_`), and computes it from given facts in three values: a definite value, or the
names it still needs, never a guess. Annex tables are data here (`Table`); the Python calculator
`lawlean/annex/calc.py` applies the same lookup rule.

* `run rules scopes inputs` is the evaluator: every name the rules write gets an `Entry` with a value or the reasons
  it has none. Properties are proved in `Lawlean/Effect/Proofs.lean`; how this agrees with `Lawlean.Sym`, and where it
  does not, is stated in `Lawlean/Effect/Agree.lean`.
* Dates here are day numbers (`Int`, day 0 = 1970-01-01) because rules compute with them. `Lawlean.Quantity.Date` is
  the calendar value of a number written in a statute; the two follow the same reading of 민법 제157조·제160조 and no
  theorem relates them.
* `Role`, `Position`, `RightKind`, `ActClass` classify a rule and do not change evaluation.

Lean core only: no `sorry`, no new axiom, no `noncomputable`.
-/
namespace Lawlean
namespace Effect

/-! ## dates (proleptic Gregorian, day 0 = 1970-01-01) -/
def isLeap (y : Int) : Bool := y % 4 == 0 && (y % 100 != 0 || y % 400 == 0)
def monthLen (y m : Int) : Int :=
  if m == 2 then (if isLeap y then 29 else 28)
  else if m == 4 || m == 6 || m == 9 || m == 11 then 30 else 31
def dayNum (y m d : Int) : Int :=
  let y' := if m ≤ 2 then y - 1 else y
  let era := y' / 400
  let yoe := y' - era * 400
  let mp := if m > 2 then m - 3 else m + 9
  let doy := (153 * mp + 2) / 5 + d - 1
  let doe := yoe * 365 + yoe / 4 - yoe / 100 + doy
  era * 146097 + doe - 719468
def civil (z : Int) : Int × Int × Int :=
  let z' := z + 719468
  let era := z' / 146097
  let doe := z' - era * 146097
  let yoe := (doe - doe / 1460 + doe / 36524 - doe / 146096) / 365
  let y := yoe + era * 400
  let doy := doe - (365 * yoe + yoe / 4 - yoe / 100)
  let mp := (5 * doy + 2) / 153
  let d := doy - (153 * mp + 2) / 5 + 1
  let m := if mp < 10 then mp + 3 else mp - 9
  (if m ≤ 2 then y + 1 else y, m, d)
/-- last day of a period of `years months days` counted from event day `a`, first day not counted
(민법 제157조, 제159조, 제160조) -/
def periodEnd (a years months days : Int) : Int :=
  if years == 0 && months == 0 then a + days
  else
    let (y, m, d) := civil a
    let t := y * 12 + (m - 1) + years * 12 + months
    let y2 := t / 12
    let m2 := t % 12 + 1
    let last := monthLen y2 m2
    (if d ≤ last then dayNum y2 m2 d else dayNum y2 m2 last) + days
/-- 0 = Sunday … 6 = Saturday -/
def weekday (z : Int) : Int := (z + 4) % 7

/-! ## values and facts -/
inductive Val where
  | num (lo hi : Rat)
  | date (d : Int)
  | bool (b : Bool)
  | str (s : String)
  | rows (r : List (List (String × Val)))

abbrev Facts := List (String × Val)
def Facts.get (f : Facts) (n : String) : Option Val :=
  match f with
  | [] => none
  | (k, v) :: t => if k == n then some v else Facts.get t n

inductive Res where
  | ok (v : Val)
  | need (n : List String)

def Res.num (q : Rat) : Res := .ok (.num q q)

inductive Tri where
  | yes | no
  | unknown (n : List String)

def Tri.not : Tri → Tri
  | .yes => .no | .no => .yes | .unknown n => .unknown n
def Tri.and : Tri → Tri → Tri
  | .no, _ => .no | _, .no => .no
  | .unknown a, .unknown b => .unknown (a ++ b)
  | .unknown a, _ => .unknown a | _, .unknown b => .unknown b
  | _, _ => .yes
def Tri.or (a b : Tri) : Tri := (a.not.and b.not).not

def rmin (a b : Rat) : Rat := if a ≤ b then a else b
def rmax (a b : Rat) : Rat := if a ≤ b then b else a
def min4 (a b c d : Rat) := rmin (rmin a b) (rmin c d)
def max4 (a b c d : Rat) := rmax (rmax a b) (rmax c d)

inductive Op where | add | sub | mul | div | min | max

def Op.run (o : Op) : Res → Res → Res
  | .need a, .need b => .need (a ++ b)
  | .need a, _ => .need a
  | _, .need b => .need b
  | .ok (.num al ah), .ok (.num bl bh) =>
    match o with
    | .add => .ok (.num (al + bl) (ah + bh))
    | .sub => .ok (.num (al - bh) (ah - bl))
    | .mul => .ok (.num (min4 (al*bl) (al*bh) (ah*bl) (ah*bh)) (max4 (al*bl) (al*bh) (ah*bl) (ah*bh)))
    | .div => if bl ≤ 0 then .need ["positive divisor"]
              else .ok (.num (min4 (al/bl) (al/bh) (ah/bl) (ah/bh)) (max4 (al/bl) (al/bh) (ah/bl) (ah/bh)))
    | .min => .ok (.num (rmin al bl) (rmin ah bh))
    | .max => .ok (.num (rmax al bl) (rmax ah bh))
  | _, _ => .need ["number expected"]

/-- one bracket of a progressive table: applies to `x ≤ upper` (or to all if `none`):
`base + (x - over) * rate` -/
structure Bracket where
  upper : Option Rat
  base  : Rat
  over  : Rat
  rate  : Rat

def bracketAt : List Bracket → Rat → Option Rat
  | [], _ => none
  | b :: t, x =>
    if (match b.upper with | none => true | some u => decide (x ≤ u)) then some (b.base + (x - b.over) * b.rate)
    else bracketAt t x

def floorQ (q : Rat) : Rat := (q.floor : Int)
def ceilQ (q : Rat) : Rat := - floorQ (-q)

/-- roll a last day past Saturdays, Sundays and listed holidays (민법 제161조) -/
def rollDay (hol : List Int) : Nat → Int → Int
  | 0, d => d
  | n+1, d => if weekday d == 0 || weekday d == 6 || hol.contains d then rollDay hol n (d+1) else d

def holidayList : List (List (String × Val)) → List Int
  | [] => []
  | r :: t => (match Facts.get r "day" with | some (.date d) => [d] | _ => []) ++ holidayList t

/-! ## annex tables (별표). Data only; no table of the corpus is typed in here. -/
/-- a key condition: a number in an interval with open or closed ends (이상/초과, 이하/미만), or a word -/
inductive KeyCond where
  | range (key : String) (lo : Option (Rat × Bool)) (hi : Option (Rat × Bool))   -- Bool: end included
  | is (key value : String)
structure TableRow where
  keys  : List KeyCond
  value : Rat
  unit  : String
/-- general rules of a table, applied in the order listed -/
inductive GenRule where
  /-- 가중: multiply by 1 .. 1+frac when the flag holds -/
  | aggravate (flag : String) (frac : Rat)
  /-- 감경: multiply by 1-frac .. 1 when the flag holds -/
  | mitigate (flag : String) (frac : Rat)
  /-- 상한 on the result so far -/
  | cap (max : Rat)
  /-- 끝수: cut down to a multiple of unit -/
  | cutDown (unit : Rat)
/-- 합산 over several violations is `Expr.sum` over a list fact with `Expr.table` inside -/
structure Table where
  ref   : String
  unit  : String
  rows  : List TableRow
  rules : List GenRule := []

mutual
inductive Expr where
  | table (t : Table)
  | lit (q : Rat)
  | str (s : String)
  | dat (y m d : Int)
  | var (name : String)
  | bin (op : Op) (a b : Expr)
  /-- round down (`up = false`) or up to a multiple of `unit` -/
  | round (up : Bool) (unit : Rat) (e : Expr)
  /-- discretion: any value between the two -/
  | choose (lo hi : Expr)
  | ite (c : Cond) (a b : Expr)
  | brackets (x : Expr) (table : List Bracket)
  /-- sum of `e` over the rows of a list fact -/
  | sum (rows : String) (e : Expr)
  /-- last day of a period counted from a date -/
  | after (from_ : Expr) (years months days : Int)
  | plusDays (d n : Expr)
  /-- roll past weekends and holidays; needs the fact `holidays` -/
  | roll (d : Expr)
  /-- days from a to b, both counted -/
  | daysIncl (a b : Expr)
  /-- the text needed is not in the data (별표, earlier version, ordinance, notice) -/
  | missing (what : String)

inductive Cond where
  | tt
  | flag (name : String)
  | lt (a b : Expr)
  | le (a b : Expr)
  | is (name value : String)
  | not (c : Cond)
  | and (a b : Cond)
  | or (a b : Cond)
end

/-- does the row's key condition hold; `none`: the key is missing or not a single number -/
def KeyCond.holds (f : Facts) : KeyCond → Option Bool
  | .range k lo hi => match Facts.get f k with
    | some (.num x y) =>
      if x = y then
        some ((match lo with | none => true | some (a, inc) => decide (a < x) || (inc && decide (a = x))) &&
              (match hi with | none => true | some (b, inc) => decide (x < b) || (inc && decide (x = b))))
      else none
    | _ => none
  | .is k v => match Facts.get f k with | some (.str s) => some (s == v) | _ => none
def KeyCond.key : KeyCond → String | .range k _ _ => k | .is k _ => k

def rowOk (f : Facts) (r : TableRow) : Bool := r.keys.all (fun c => c.holds f != some false)
def rowNeed (f : Facts) (r : TableRow) : List String :=
  r.keys.filterMap (fun c => if c.holds f = none then some c.key else none)

def GenRule.apply (f : Facts) (p : Rat × Rat) : GenRule → Except String (Rat × Rat)
  | .aggravate fl k => match Facts.get f fl with
    | some (.bool true) => .ok (p.1, p.2 * (1 + k)) | some (.bool false) => .ok p | _ => .error fl
  | .mitigate fl k => match Facts.get f fl with
    | some (.bool true) => .ok (p.1 * (1 - k), p.2) | some (.bool false) => .ok p | _ => .error fl
  | .cap m => .ok (rmin p.1 m, rmin p.2 m)
  | .cutDown u => .ok (floorQ (p.1 / u) * u, floorQ (p.2 / u) * u)

def genStep (f : Facts) (acc : Except String (Rat × Rat)) (g : GenRule) : Except String (Rat × Rat) :=
  match acc with | .ok p => g.apply f p | .error e => .error e

def Table.pick (t : Table) (f : Facts) : List TableRow → Res
  | [] => .need ["no row of " ++ t.ref ++ " applies"]
  | [r] => if r.unit != t.unit then .need ["unit of " ++ t.ref] else
      match t.rules.foldl (genStep f) (Except.ok (r.value, r.value)) with
      | .ok p => .ok (.num p.1 p.2)
      | .error n => .need [n]
  | _ => .need ["more than one row of " ++ t.ref ++ " applies"]

def Table.lookup (t : Table) (f : Facts) : Res :=
  let live := t.rows.filter (rowOk f)
  let need := live.flatMap (rowNeed f)
  if need.isEmpty then t.pick f live else .need need.eraseDups

def cmpRes (strict : Bool) : Res → Res → Tri
  | .need a, .need b => .unknown (a ++ b)
  | .need a, _ => .unknown a
  | _, .need b => .unknown b
  | .ok (.num al ah), .ok (.num bl bh) =>
    if (if strict then decide (ah < bl) else decide (ah ≤ bl)) then .yes
    else if (if strict then decide (bh ≤ al) else decide (bh < al)) then .no
    else .unknown ["choice within discretion"]
  | .ok (.date a), .ok (.date b) => if (if strict then decide (a < b) else decide (a ≤ b)) then .yes else .no
  | _, _ => .unknown ["comparable values"]

mutual
def Expr.eval : Expr → Facts → Res
  | .table t, f => t.lookup f
  | .lit q, _ => .num q
  | .str s, _ => .ok (.str s)
  | .dat y m d, _ => .ok (.date (dayNum y m d))
  | .var n, f => match f.get n with | some v => .ok v | none => .need [n]
  | .bin o a b, f => o.run (a.eval f) (b.eval f)
  | .round up u e, f =>
    match e.eval f with
    | .ok (.num l h) =>
      let r := fun q => (if up then ceilQ (q / u) else floorQ (q / u)) * u
      .ok (.num (r l) (r h))
    | r => r
  | .choose a b, f =>
    match a.eval f, b.eval f with
    | .ok (.num al _), .ok (.num _ bh) => .ok (.num al bh)
    | .need x, _ => .need x
    | _, .need y => .need y
    | _, _ => .need ["number expected"]
  | .ite c a b, f =>
    match c.eval f with
    | .yes => a.eval f
    | .no => b.eval f
    | .unknown n => .need n
  | .brackets x t, f =>
    match x.eval f with
    | .ok (.num l h) =>
      match bracketAt t l, bracketAt t h with
      | some a, some b => .ok (.num a b)
      | _, _ => .need ["bracket table does not cover the value"]
    | r => r
  | .sum n e, f =>
    match f.get n with
    | some (.rows rs) => rs.foldl (fun acc r => Op.add.run acc (e.eval (r ++ f))) (.num 0)
    | _ => .need [n]
  | .after a y m d, f =>
    match a.eval f with
    | .ok (.date z) => .ok (.date (periodEnd z y m d))
    | .need x => .need x
    | _ => .need ["date expected"]
  | .plusDays a n, f =>
    match a.eval f, n.eval f with
    | .ok (.date z), .ok (.num l h) => if l = h then .ok (.date (z + l.floor)) else .need ["choice within discretion"]
    | .need x, _ => .need x
    | _, .need y => .need y
    | _, _ => .need ["date and number expected"]
  | .roll a, f =>
    match a.eval f, f.get "holidays" with
    | .ok (.date z), some (.rows h) => .ok (.date (rollDay (holidayList h) 30 z))
    | .need x, _ => .need x
    | _, _ => .need ["holidays"]
  | .daysIncl a b, f =>
    match a.eval f, b.eval f with
    | .ok (.date x), .ok (.date y) => .num ((y - x + 1 : Int) : Rat)
    | .need x, _ => .need x
    | _, .need y => .need y
    | _, _ => .need ["dates expected"]
  | .missing w, _ => .need [w]
def Cond.eval : Cond → Facts → Tri
  | .tt, _ => .yes
  | .flag n, f => match f.get n with | some (.bool true) => .yes | some (.bool false) => .no | _ => .unknown [n]
  | .lt a b, f => cmpRes true (a.eval f) (b.eval f)
  | .le a b, f => cmpRes false (a.eval f) (b.eval f)
  | .is n v, f => match f.get n with | some (.str s) => (if s == v then .yes else .no) | _ => .unknown [n]
  | .not c, f => (c.eval f).not
  | .and a b, f => (a.eval f).and (b.eval f)
  | .or a b, f => (a.eval f).or (b.eval f)
end

def defeat : List Cond → Facts → Tri
  | [], _ => .no
  | c :: t, f => (c.eval f).or (defeat t f)

/-! ## effects -/
inductive Change where
  | create | terminate | transfer | modify
  | arise | succeed | constitute
  | modifyContent | modifyOperation
  | extinguish | lose
  | suspend
inductive Bound where | exactly | atMost | atLeast
inductive Status where
  | void | voidable | effective | ineffective
  | notFormed | voidRelative | floating
inductive Strength where | deemed | presumed

/-- another article; `source` is the real reference or the named source it is taken from -/
structure Link where
  article : String
  source  : String

inductive Eff where
  | change (op : Change) (rel holder counterparty : String) (from_ : Option Expr := none)
  | validity (act : String) (s : Status) (retroactive : Bool)
  | value (name : String) (b : Bound) (e : Expr)
  /-- something cannot be done, claimed or asserted. `what` is the name a grant writes, when there is one -/
  | bar (what towards : String) (until_ : Option Expr := none)
  | countAs (x as_ : String) (s : Strength) (from_ : Option Expr := none)
  | rank (first second : String)
  | power (holder what : String)
  | classify (x term : String)
  | derogate (target : String)
  /-- the words state the opposite: the name is false (not merely "not established") -/
  | deny (name : String)
  /-- a duty; what follows from breach is in the linked article, not invented here -/
  | duty (bearer what : String) (consequence : Option Link := none)

/-! doctrinal attributes: they classify, they do not change evaluation -/
inductive Role where | grounds | impedes | extinguishes | suspends
inductive Position where | claim | duty | privilege | noRight | power | liability | immunity | disability
inductive RightKind where | dominion | claimRight | formative | dilatoryDefence | peremptoryDefence
inductive ActClass where
  | order | permit | exemption | grant | approval | proxy | confirmation | notarisation | notice | acceptance
  | cancellation | withdrawal | lapse
inductive ClassSource where | text | precedent | doctrine | model
structure Doctrine where
  role     : Option Role := none
  position : Option Position := none
  right    : Option RightKind := none
  act      : Option ActClass := none
  certain  : Bool := false
  source   : ClassSource := .model

/-- why one rule prevails over another that sets the same name -/
inductive Over where | special | later | exception

structure Rule where
  id        : String
  src       : String
  when_     : Cond := .tt
  unless_   : List Cond := []
  eff       : Eff
  doc       : Doctrine := {}
  /-- 0: base value. Modifiers and limits apply by increasing stage (limit default 1, modifier default 2) -/
  stage     : Nat := 0
  overrides : List (String × Over) := []
  from_     : Option Int := none
  to_       : Option Int := none
  /-- "subject to article X": only from a real reference or a named source -/
  subjectTo : List Link := []

/-- the name a change writes: the holder is part of it -/
def relKey (rel holder : String) : String := if holder == "" then rel else rel ++ "/" ++ holder

/-- the facts an effect states -/
def Eff.yield (e : Eff) (f : Facts) : Except (List String) Facts :=
  let dated := fun (k : String) (fr : Option Expr) (base : Facts) => match fr with
    | none => Except.ok base
    | some x => match x.eval f with
      | .ok v => .ok ((k ++ ".from", v) :: base)
      | .need n => .error n
  match e with
  | .change op rel h _ fr =>
    let k := relKey rel h
    dated k fr [(k, .bool (match op with | .terminate | .extinguish | .lose => false | _ => true)),
      (k ++ ".suspended", .bool (match op with | .suspend => true | _ => false))]
  | .validity a s retro =>
    .ok [(a ++ ".effective", .bool (match s with | .effective => true | .voidable => true | _ => false)),
         (a ++ ".floating", .bool (match s with | .floating => true | _ => false)),
         (a ++ ".voidable", .bool (match s with | .voidable => true | _ => false)),
         (a ++ ".retroactive", .bool retro)]
  | .value n _ x => match x.eval f with
    | .ok v => .ok [(n, v)]
    | .need m => .error m
  | .bar w _ u => match u with
    | none => .ok [("barred." ++ w, .bool true), (w, .bool false)]
    | some x => match x.eval f with
      | .ok v => .ok [("barred." ++ w, .bool true), (w, .bool false), ("barred." ++ w ++ ".until", v)]
      | .need n => .error n
  | .countAs x a s fr =>
    let k := x ++ "~" ++ a
    let held := match s with
      | .deemed => true
      -- 추정한다: holds unless the contrary is shown (the one default the law itself states)
      | .presumed => match f.get ("contrary." ++ k) with | some (.bool true) => false | _ => true
    dated k fr [(k, .bool held)]
  | .rank a b => .ok [("prior." ++ a ++ ">" ++ b, .bool true)]
  | .power h w => .ok [("power." ++ h ++ "." ++ w, .bool true)]
  | .classify x t => .ok [(x ++ ":" ++ t, .bool true)]
  | .derogate _ => .ok []
  | .deny n => .ok [(n, .bool false)]
  | .duty b w _ => .ok [("duty." ++ b ++ "." ++ w, .bool true)]

/-! ## names read and written -/
mutual
def reads : Expr → List String
  | .table t => t.rows.flatMap (fun r => r.keys.map KeyCond.key) ++
      t.rules.flatMap (fun g => match g with | .aggravate f _ => [f] | .mitigate f _ => [f] | _ => [])
  | .lit _ => [] | .str _ => [] | .dat _ _ _ => [] | .missing _ => []
  | .var n => [n]
  | .bin _ a b => reads a ++ reads b
  | .round _ _ e => reads e
  | .choose a b => reads a ++ reads b
  | .ite c a b => creads c ++ reads a ++ reads b
  | .brackets x _ => reads x
  | .sum n e => n :: reads e
  | .after a _ _ _ => reads a
  | .plusDays a n => reads a ++ reads n
  | .roll a => "holidays" :: reads a
  | .daysIncl a b => reads a ++ reads b
def creads : Cond → List String
  | .tt => [] | .flag n => [n] | .is n _ => [n]
  | .lt a b => reads a ++ reads b
  | .le a b => reads a ++ reads b
  | .not c => creads c
  | .and a b => creads a ++ creads b
  | .or a b => creads a ++ creads b
end

def oreads : Option Expr → List String | none => [] | some e => reads e
def effReads : Eff → List String
  | .change _ _ _ _ fr => oreads fr
  | .value _ _ e => reads e
  | .bar _ _ u => oreads u
  | .countAs x a s fr => (match s with | .presumed => ["contrary." ++ x ++ "~" ++ a] | _ => []) ++ oreads fr
  | _ => []
def writes : Eff → List String
  | .change _ rel h _ fr => [relKey rel h, relKey rel h ++ ".suspended"] ++ (if fr.isSome then [relKey rel h ++ ".from"] else [])
  | .validity a _ _ => [a ++ ".effective", a ++ ".floating", a ++ ".voidable", a ++ ".retroactive"]
  | .value n _ _ => [n]
  | .bar w _ u => ["barred." ++ w, w] ++ (if u.isSome then ["barred." ++ w ++ ".until"] else [])
  | .countAs x a _ fr => [x ++ "~" ++ a] ++ (if fr.isSome then [x ++ "~" ++ a ++ ".from"] else [])
  | .rank a b => ["prior." ++ a ++ ">" ++ b]
  | .power h w => ["power." ++ h ++ "." ++ w]
  | .classify x t => [x ++ ":" ++ t]
  | .derogate _ => []
  | .deny n => [n]
  | .duty b w _ => ["duty." ++ b ++ "." ++ w]

/-! ## scoped names, reasons, results -/
structure Key where
  who  : String
  on   : Int
  name : String
deriving DecidableEq

structure Scope where
  who   : String
  on    : Int := 0
  links : List (String × Key) := []

inductive Why where
  | need (n : String)
  | notFired (ids : List String)
  | cycle (ids : List String)
  | conflict (ids : List String)
  | bounded (atLeast atMost : Option Rat)
deriving DecidableEq

structure Inst where
  m  : Rule
  sc : Scope

abbrev Res' := Except (List Why) Val
structure Entry where
  key   : Key
  res   : Res'
  used  : List (String × String) := []          -- rule id, source
  won   : List (String × String × String) := [] -- winner, loser, why
  notes : List String := []                     -- what was not looked at

def lookK (l : List (Key × α)) (k : Key) : Option α :=
  match l with | [] => none | (k', v) :: t => if k' = k then some v else lookK t k
def lookE (l : List Entry) (k : Key) : Option Entry :=
  match l with | [] => none | e :: t => if e.key = k then some e else lookE t k

def Inst.resolve (i : Inst) (n : String) : Key :=
  match i.sc.links.find? (·.1 == n) with | some (_, k) => k | none => ⟨i.sc.who, i.sc.on, n⟩
def Inst.id (i : Inst) : String := i.m.id
def Inst.outKeys (i : Inst) : List Key := (writes i.m.eff).map (fun n => ⟨i.sc.who, i.sc.on, n⟩)
def Inst.condReads (i : Inst) : List String := creads i.m.when_ ++ i.m.unless_.flatMap creads
def Inst.allReads (i : Inst) : List String := i.condReads ++ effReads i.m.eff

def derogators (is : List Inst) (i : Inst) : List Inst :=
  is.filter (fun d => d.sc.who == i.sc.who && d.sc.on == i.sc.on &&
    (match d.m.eff with | .derogate t => t == i.id | _ => false))
def derogTree (is : List Inst) : Nat → Inst → List Inst
  | 0, _ => []
  | n+1, i => (derogators is i).flatMap (fun d => d :: derogTree is n d)

structure Env where
  insts  : List Inst
  keys   : List Key
  inputs : List (Key × Val)

def Env.writers (e : Env) (k : Key) : List Inst := e.insts.filter (fun i => i.outKeys.contains k)

/-- an input of this person and day, else a global one -/
def lookIn (inputs : List (Key × Val)) (k : Key) (n : String) : Option Val :=
  match lookK inputs k with | some v => some v | none => lookK inputs ⟨"", 0, n⟩

/-- the value a name has for a rule, and the reasons if it is a name that is itself undetermined -/
def Env.seeName (e : Env) (done : List Entry) (i : Inst) (self : Option (Key × Val)) (n : String) :
    Option Val × List Why :=
  let k := i.resolve n
  match (match self with | some (k', v) => (if k' = k then some v else none) | none => none) with
  | some v => (some v, [])
  | none =>
    if e.keys.contains k then
      match lookE done k with
      | some x => (match x.res with | .ok v => (some v, []) | .error w => (none, if w.isEmpty then [.need n] else w))
      | none => (none, [.need n])
    else (lookIn e.inputs k n, [])

def Env.view (e : Env) (done : List Entry) (i : Inst) (self : Option (Key × Val)) (names : List String) : Facts :=
  names.filterMap (fun n => (e.seeName done i self n).1.map (fun v => (n, v)))
def Env.blocked (e : Env) (done : List Entry) (i : Inst) (self : Option (Key × Val)) (names : List String) : List Why :=
  names.flatMap (fun n => (e.seeName done i self n).2)

inductive Act where
  | on | off
  | unknown (w : List Why)
def Act.isOn : Act → Bool | .on => true | _ => false
def Act.isOff : Act → Bool | .off => true | _ => false
def Act.whys : Act → List Why | .unknown w => w | _ => []
def Act.settled : Act → Bool | .unknown _ => false | _ => true

/-- not derogated, condition true, no proviso true -/
def decideAct (ds : List Act) (bad : List Why) (c : Tri) : Act :=
  if ds.any Act.isOn then .off else
  if !bad.isEmpty then .unknown (ds.flatMap Act.whys ++ bad) else
  match c with
  | .no => .off
  | .yes => if ds.all Act.isOff then .on else .unknown (ds.flatMap Act.whys)
  | .unknown ns => .unknown (ds.flatMap Act.whys ++ ns.map .need)

def Rule.cond (r : Rule) (f : Facts) : Tri := (r.when_.eval f).and (defeat r.unless_ f).not

def Env.active (e : Env) (done : List Entry) : Nat → Inst → Act
  | 0, i => .unknown [.cycle [i.id]]
  | n+1, i =>
    decideAct ((derogators e.insts i).map (Env.active e done n)) (e.blocked done i none i.condReads)
      (i.m.cond (e.view done i none i.condReads))

def Env.isModifier (i : Inst) (k : Key) : Bool := (effReads i.m.eff).any (fun n => i.resolve n = k)
def boundOf (i : Inst) : Bound := match i.m.eff with | .value _ b _ => b | _ => .exactly
def isExact (i : Inst) : Bool := match boundOf i with | .exactly => true | _ => false
def isCap (i : Inst) : Bool := match boundOf i with | .atMost => true | _ => false
def isFloor (i : Inst) : Bool := match boundOf i with | .atLeast => true | _ => false
def stageOf (i : Inst) (k : Key) : Nat :=
  if i.m.stage != 0 then i.m.stage
  else match boundOf i with
    | .exactly => if Env.isModifier i k then 2 else 0
    | _ => 1

/-- the value one rule gives to `k` -/
def Env.give (e : Env) (done : List Entry) (k : Key) (i : Inst) (self : Option (Key × Val)) : Res' :=
  let bad := e.blocked done i self (effReads i.m.eff)
  if !bad.isEmpty then .error bad else
  match i.m.eff.yield (e.view done i self (effReads i.m.eff)) with
  | .ok g => match Facts.get g k.name with | some v => .ok v | none => .error [.need k.name]
  | .error ns => .error (ns.map .need)

def sameVal : Val → Val → Bool
  | .num a b, .num c d => a == c && b == d
  | .date a, .date b => a == b
  | .bool a, .bool b => a == b
  | .str a, .str b => a == b
  | _, _ => false

abbrev Won := List (String × String × String)
def beats (a b : Inst) : Bool := a.m.overrides.any (·.1 == b.id)
/-- the rules that no other active rule overrides -/
def unbeaten (cs : List (Inst × Val)) : List (Inst × Val) := cs.filter (fun c => !cs.any (fun d => beats d.1 c.1))
def wonNotes (cs live : List (Inst × Val)) : Won :=
  cs.flatMap (fun c => live.filterMap (fun d => (d.1.m.overrides.find? (·.1 == c.1.id)).map (fun o =>
    (d.1.id, c.1.id, match o.2 with | .special => "special" | .later => "later" | .exception => "exception"))))

/-- several rules give a value: an overridden one drops out; differing values left over are a conflict -/
def settle (cs : List (Inst × Val)) : Except (List Why) (Val × Inst) :=
  match unbeaten cs with
  | [] => .error [.conflict (cs.map (·.1.id))]
  | c :: t => if t.all (fun d => sameVal c.2 d.2) then .ok (c.2, c.1)
              else .error [.conflict ((c :: t).map (·.1.id))]

def errsOf (l : List (Inst × Res')) : List Why := l.flatMap (fun x => match x.2 with | .error w => w | _ => [])
def oksOf (l : List (Inst × Res')) : List (Inst × Val) := l.filterMap (fun x => match x.2 with | .ok v => some (x.1, v) | _ => none)
def isOk (r : Res') : Bool := match r with | .ok _ => true | .error _ => false
def collect (l : List (Inst × Res')) : Except (List Why) (List (Inst × Val)) :=
  if l.all (fun x => isOk x.2) then .ok (oksOf l) else .error (errsOf l)

/-- limit a number: the smaller (`lower = false`) or larger of two intervals -/
def limit (lower : Bool) (a b : Val) : Except (List Why) Val :=
  match a, b with
  | .num al ah, .num bl bh =>
    if lower then .ok (.num (rmax al bl) (rmax ah bh)) else .ok (.num (rmin al bl) (rmin ah bh))
  | _, _ => .error [.need "number expected"]
def limitAll (lower : Bool) : Val → List (Inst × Val) → Except (List Why) Val
  | a, [] => .ok a
  | a, c :: t => match limit lower a c.2 with | .ok v => limitAll lower v t | .error w => .error w

def floorAbove (cv fv : List (Inst × Val)) : Bool :=
  cv.any (fun c => fv.any (fun f => match c.2, f.2 with
    | .num cl _, .num fl _ => decide (cl < fl) | _, _ => false))

def usedOf (l : List (Inst × Val)) : List (String × String) := l.map (fun c => (c.1.id, c.1.m.src))
structure Out where
  val  : Val
  used : List (String × String) := []
  won  : Won := []

abbrev Give := Inst → Option Val → Res'

/-- the modifiers of a stage: rules that read the name they set -/
def modStep (give : Give) (mods : List Inst) (cur : Out) : Except (List Why) Out :=
  match collect (mods.map (fun i => (i, give i (some cur.val)))) with
  | .error w => .error w
  | .ok [] => .ok cur
  | .ok (a :: t) =>
    match settle (a :: t) with
    | .ok (v, i) => .ok ⟨v, cur.used ++ [(i.id, i.m.src)], cur.won ++ wonNotes (a :: t) (unbeaten (a :: t))⟩
    | .error w => .error w
/-- the caps and floors of a stage -/
def limStep (give : Give) (caps floors : List Inst) (m : Out) : Except (List Why) Out :=
  match collect (caps.map (fun i => (i, give i (some m.val)))),
        collect (floors.map (fun i => (i, give i (some m.val)))) with
  | .error w, _ => .error w
  | _, .error w => .error w
  | .ok cv, .ok fv =>
    if floorAbove cv fv then .error [.conflict (cv.map (·.1.id) ++ fv.map (·.1.id))] else
    match limitAll false m.val cv with
    | .error w => .error w
    | .ok v1 => match limitAll true v1 fv with
      | .error w => .error w
      | .ok v2 => .ok ⟨v2, m.used ++ usedOf (cv ++ fv), m.won⟩

/-- one stage: modifiers, then caps and floors -/
def stageStep (give : Give) (ws : List Inst) (k : Key) (cur : Out) : Except (List Why) Out :=
  match modStep give (ws.filter (fun i => Env.isModifier i k && isExact i)) cur with
  | .error w => .error w
  | .ok m => limStep give (ws.filter isCap) (ws.filter isFloor) m

def stages (give : Give) (k : Key) (adj : List Inst) : List Nat → Out → Except (List Why) Out
  | [], o => .ok o
  | s :: t, o => match stageStep give (adj.filter (fun i => stageOf i k == s)) k o with
    | .ok o' => stages give k adj t o'
    | .error w => .error w

def insNat (x : Nat) : List Nat → List Nat
  | [] => [x]
  | y :: t => if x < y then x :: y :: t else if x == y then y :: t else y :: insNat x t

def boundsOnly (bs : List (Inst × Val)) (want : Inst → Bool) (f : Rat → Rat → Rat) : Option Rat :=
  bs.foldl (fun a c => if want c.1 then
      match c.2 with | .num x _ => some (match a with | none => x | some y => f x y) | _ => a
    else a) none

/-- the value of a name from the rules that are on: base value, then the stages. Limits alone give no value. -/
def combine (give : Give) (input : Option Val) (ids : List String) (k : Key) (on : List Inst) :
    Except (List Why) Out :=
  let base := on.filter (fun i => stageOf i k == 0)
  let adj := on.filter (fun i => stageOf i k != 0)
  match collect (base.map (fun i => (i, give i none))) with
  | .error w => .error w
  | .ok bv =>
  match (match bv, input with
      | [], some v => (Except.ok ⟨v, [("input", "input")], []⟩ : Except (List Why) Out)
      | [], none =>
        if on.isEmpty then .error [.notFired ids] else
        match collect ((adj.filter (fun i => !isExact i)).map (fun i => (i, give i none))) with
        | .error w => .error w
        | .ok bs => if bs.isEmpty then .error [.need k.name]
                    else .error [.bounded (boundsOnly bs isFloor rmax) (boundsOnly bs isCap rmin)]
      | _, some _ => .error [.conflict ("input" :: bv.map (fun c : Inst × Val => c.1.id))]
      | _, none => match settle bv with
        | .ok (v, i) => .ok ⟨v, [(i.id, i.m.src)], wonNotes bv (unbeaten bv)⟩
        | .error w => .error w) with
  | .error w => .error w
  | .ok o => stages give k adj ((adj.map (fun i => stageOf i k)).foldr insNat []) o

def Env.acts (e : Env) (done : List Entry) (k : Key) : List (Inst × Act) :=
  (e.writers k).map (fun i => (i, e.active done (e.insts.length + 1) i))
def onOf (l : List (Inst × Act)) : List Inst := l.filterMap (fun a => if a.2.isOn then some a.1 else none)
def unkOf (l : List (Inst × Act)) : List Why := l.flatMap (fun a => a.2.whys)

/-- the fixed truth value a rule states for a name, when it reads nothing and has no priority or stage -/
def constOf (i : Inst) (n : String) : Option Bool :=
  if (effReads i.m.eff).isEmpty && i.m.overrides.isEmpty && i.m.stage == 0 && isExact i then
    match i.m.eff.yield [] with
    | .ok g => match Facts.get g n with | some (.bool b) => some b | _ => none
    | .error _ => none
  else none

/-- every rule that writes `k` states the same truth value: an undecided one cannot change the answer -/
def agreed (ws : List Inst) (n : String) : Option Bool :=
  match ws with
  | [] => none
  | w :: t => match constOf w n with
    | some b => if t.all (fun x => constOf x n == some b) then some b else none
    | none => none

def Env.solve (e : Env) (done : List Entry) (k : Key) : Except (List Why) Out :=
  if (e.acts done k).all (fun a => a.2.settled) then
    combine (fun i s => e.give done k i (s.map (fun v => (k, v)))) (lookK e.inputs k)
      ((e.writers k).map Inst.id) k (onOf (e.acts done k))
  else
    match agreed (e.writers k) k.name, (onOf (e.acts done k)).isEmpty, lookK e.inputs k with
    | some b, false, none => .ok ⟨.bool b, (onOf (e.acts done k)).map (fun i => (i.id, i.m.src)), []⟩
    | _, _, _ => .error (unkOf (e.acts done k)).eraseDups

/-! ## the order -/
def Env.deps (e : Env) (k : Key) : List Key :=
  let ws := e.writers k
  let all := ws ++ ws.flatMap (derogTree e.insts e.insts.length)
  let ds := all.flatMap (fun i => i.allReads.map i.resolve)
  (ds.filter (fun d => d != k && e.keys.contains d)).eraseDups

/-- what an answer for `k` has not looked at: links of the rules writing it and of what they read -/
def Env.notes (e : Env) (done : List Entry) (k : Key) : List String :=
  let own := (e.writers k).flatMap (fun i =>
    (match i.m.subjectTo with
      | [] => ["exceptions elsewhere not checked: " ++ i.id]
      | ls => ls.map (fun l => i.id ++ " subject to " ++ l.article ++ " [" ++ l.source ++ "] (not evaluated)")) ++
    (match i.m.eff with
      | .duty _ _ (some l) => [i.id ++ " breach: see " ++ l.article ++ " [" ++ l.source ++ "]"]
      | .duty _ _ none => [i.id ++ " breach: consequence not recorded"]
      | _ => []))
  (own ++ (e.deps k).flatMap (fun d => match lookE done d with | some x => x.notes | none => [])).eraseDups

def Env.entry (e : Env) (done : List Entry) (k : Key) : Entry :=
  match e.solve done k with
  | .ok o => ⟨k, .ok o.val, o.used, o.won, e.notes done k⟩
  | .error w => ⟨k, .error w.eraseDups, [], [], e.notes done k⟩

def reach (deps : Key → List Key) : Nat → List Key → List Key
  | 0, seen => seen
  | n+1, seen => reach deps n (seen ++ ((seen.flatMap deps).filter (fun d => !seen.contains d)).eraseDups)

def Env.ready (e : Env) (pending : List Key) : Option Key :=
  pending.find? (fun k => (e.deps k).all (fun d => !pending.contains d))

/-- names on the first cycle among those pending -/
def Env.group (e : Env) (pending : List Key) : List Key :=
  let cyc := pending.filter (fun k => (reach e.deps pending.length (e.deps k)).contains k)
  match cyc with
  | [] => []
  | k :: _ => cyc.filter (fun j => (reach e.deps pending.length (e.deps k)).contains j &&
                                    (reach e.deps pending.length (e.deps j)).contains k)

def Env.cycleEntries (e : Env) (group : List Key) : List Entry :=
  let ids := (group.flatMap (fun j => (e.writers j).map Inst.id)).eraseDups
  group.map (fun j => ⟨j, .error [.cycle ids], [], [], []⟩)

def Env.loop (e : Env) : Nat → List Key → List Entry → List Entry
  | 0, _, done => done
  | n+1, pending, done =>
    if pending.isEmpty then done else
    match e.ready pending with
    | some k => e.loop n (pending.filter (· != k)) (e.entry done k :: done)
    | none =>
      if (e.group pending).isEmpty then done else
      e.loop n (pending.filter (fun j => !(e.group pending).contains j)) (e.cycleEntries (e.group pending) ++ done)

/-! ## canonical order of the rules, and the one evaluator -/
def lexLe : List Nat → List Nat → Bool
  | [], _ => true
  | _ :: _, [] => false
  | a :: s, b :: t => if a < b then true else if b < a then false else lexLe s t
def code (m : Rule) : List Nat := m.id.toList.map Char.toNat
def mle (a b : Rule) : Bool := lexLe (code a) (code b)
def ins (le : α → α → Bool) (x : α) : List α → List α
  | [] => [x]
  | y :: t => if le x y then x :: y :: t else y :: ins le x t
def isort (le : α → α → Bool) (l : List α) : List α := l.foldr (ins le) []

def inForce (m : Rule) (s : Scope) : Bool :=
  (match m.from_ with | none => true | some a => decide (a ≤ s.on)) &&
  (match m.to_ with | none => true | some b => decide (s.on ≤ b))

def mkEnv (rs : List Rule) (scopes : List Scope) (inputs : List (Key × Val)) : Env :=
  let insts := scopes.flatMap (fun s => (rs.filter (inForce · s)).map (fun m => (⟨m, s⟩ : Inst)))
  { insts, keys := (insts.flatMap Inst.outKeys).eraseDups, inputs }
def Env.all (e : Env) : List Entry := e.loop (e.keys.length + 1) e.keys []

/-- newest first -/
def run (rs : List Rule) (scopes : List Scope) (inputs : List (Key × Val)) : List Entry :=
  (mkEnv (isort mle rs) scopes inputs).all

/-! ## checks on a rule list: a bar beside a grant -/
def grantNames : Eff → List String
  | .change op rel h _ _ => (match op with | .terminate | .extinguish | .lose | .suspend => [] | _ => [relKey rel h])
  | .power h w => ["power." ++ h ++ "." ++ w]
  | .value n _ _ => [n]
  | _ => []
/-- a bar and a grant on the same name with no stated priority: if both can fire, the run reports a conflict -/
def grantBarPairs (rs : List Rule) : List (String × String) :=
  rs.flatMap (fun b => match b.eff with
    | .bar w _ _ => rs.filterMap (fun g => if (grantNames g.eff).contains w &&
        !b.overrides.any (·.1 == g.id) then some (g.id, b.id) else none)
    | _ => [])
/-- bars that name nothing any rule grants: a proviso written beside its grant under another name shows here -/
def unlinkedBars (rs : List Rule) : List String :=
  rs.filterMap (fun b => match b.eff with
    | .bar w _ _ => if rs.any (fun g => (grantNames g.eff).contains w) then none else some b.id
    | _ => none)

/-! ## a proviso that states the opposite -/
def anyOf : List Cond → Cond
  | [] => .not .tt
  | [c] => c
  | c :: t => .or c (anyOf t)
/-- `r` with its provisos, and beside it the statement that `name` is false when a proviso holds. Use only when the
words say the opposite or a named reading does (`basis`). -/
def denying (r : Rule) (name basis : String) : List Rule :=
  [r, { id := r.id ++ ".not", src := r.src ++ " (" ++ basis ++ ")", when_ := .and r.when_ (anyOf r.unless_),
        eff := .deny name, subjectTo := r.subjectTo }]

/-! ## 준용 with replaced words -/
def sub1 (s : List (String × String)) (n : String) : String :=
  match s with | [] => n | (a, b) :: t => if a == n then b else sub1 t n
mutual
def Expr.subst (s : List (String × String)) : Expr → Expr
  | .table t => .table t
  | .var n => .var (sub1 s n)
  | .bin o a b => .bin o (a.subst s) (b.subst s)
  | .round u q e => .round u q (e.subst s)
  | .choose a b => .choose (a.subst s) (b.subst s)
  | .ite c a b => .ite (c.subst s) (a.subst s) (b.subst s)
  | .brackets x t => .brackets (x.subst s) t
  | .sum n e => .sum (sub1 s n) (e.subst s)
  | .after a y m d => .after (a.subst s) y m d
  | .plusDays a n => .plusDays (a.subst s) (n.subst s)
  | .roll a => .roll (a.subst s)
  | .daysIncl a b => .daysIncl (a.subst s) (b.subst s)
  | .lit q => .lit q
  | .str x => .str x
  | .dat y m d => .dat y m d
  | .missing w => .missing w
def Cond.subst (s : List (String × String)) : Cond → Cond
  | .tt => .tt
  | .flag n => .flag (sub1 s n)
  | .lt a b => .lt (a.subst s) (b.subst s)
  | .le a b => .le (a.subst s) (b.subst s)
  | .is n v => .is (sub1 s n) (sub1 s v)
  | .not c => .not (c.subst s)
  | .and a b => .and (a.subst s) (b.subst s)
  | .or a b => .or (a.subst s) (b.subst s)
end
def Eff.subst (s : List (String × String)) : Eff → Eff
  | .change o r h c fr => .change o (sub1 s r) (sub1 s h) (sub1 s c) (fr.map (·.subst s))
  | .validity a st r => .validity (sub1 s a) st r
  | .value n b e => .value (sub1 s n) b (e.subst s)
  | .bar w t u => .bar (sub1 s w) (sub1 s t) (u.map (·.subst s))
  | .countAs x a st fr => .countAs (sub1 s x) (sub1 s a) st (fr.map (·.subst s))
  | .rank a b => .rank (sub1 s a) (sub1 s b)
  | .power h w => .power (sub1 s h) (sub1 s w)
  | .classify x t => .classify (sub1 s x) (sub1 s t)
  | .derogate t => .derogate t
  | .deny n => .deny (sub1 s n)
  | .duty b w l => .duty (sub1 s b) (sub1 s w) l
def Rule.mutatis (s : List (String × String)) (src : String) (r : Rule) : Rule :=
  { r with id := r.id ++ "@" ++ src, src := src, when_ := r.when_.subst s,
           unless_ := r.unless_.map (·.subst s), eff := r.eff.subst s }

/-! ## reading results -/
def entryOf (s : List Entry) (who name : String) (on : Int := 0) : Option Entry := lookE s ⟨who, on, name⟩
def numOf (s : List Entry) (who name : String) (on : Int := 0) : Option (Rat × Rat) :=
  match entryOf s who name on with | some x => (match x.res with | .ok (.num a b) => some (a, b) | _ => none) | _ => none
def boolOf (s : List Entry) (who name : String) (on : Int := 0) : Option Bool :=
  match entryOf s who name on with | some x => (match x.res with | .ok (.bool b) => some b | _ => none) | _ => none
def whyOf (s : List Entry) (who name : String) (on : Int := 0) : List Why :=
  match entryOf s who name on with | some x => (match x.res with | .error w => w | _ => []) | _ => []
def notesOf (s : List Entry) (who name : String) (on : Int := 0) : List String :=
  match entryOf s who name on with | some x => x.notes | _ => []

end Effect
end Lawlean
