-- SPDX-License-Identifier: Apache-2.0
import Lawlean.Civil.MinorFacts
import Std.Data.HashMap

/-!
# Decision table of the minors' acts model

`lean --run Lawlean/Civil/MinorTable.lean <output directory>` enumerates the whole finite fact space (a question
that is not relevant is skipped and keeps answer 0, so every row is one distinct reachable situation) and writes

* `table.json`: the rows, each the answers to the questions in order (`null` for a skipped one) and a decision index,
  and the decisions (outcome, trace);
* `facts.json`: each question with its text, article, answers and the condition under which it is relevant.

Before writing it checks the relevance conditions against `decideWith`: a skipped question never changes a
decision (every canonical row with every single answer changed, and 20000 pseudo-random full fact sets), and every
question is relevant somewhere. Exit code 1 if a check fails. Output is deterministic (no times, no randomness
beyond a fixed generator).
-/

namespace Lawlean.Civil.Minor

/-! ## Names -/

/-- The last component of a constructor name. -/
def lastName (s : String) : String := (s.splitOn ".").getLast!

def Rule.id (r : Rule) : String := lastName (reprStr r)
def ValidReason.id (r : ValidReason) : String := lastName (reprStr r)
def ExtCause.id (r : ExtCause) : String := lastName (reprStr r)
def Who.id (r : Who) : String := lastName (reprStr r)

def jstr (s : String) : String :=
  "\"" ++ (s.replace "\\" "\\\\" |>.replace "\"" "\\\"" |>.replace "\n" "\\n") ++ "\""

def jlist (xs : List String) : String := "[" ++ ",".intercalate xs ++ "]"

def jobj (kvs : List (String × String)) : String :=
  "{" ++ ",".intercalate (kvs.map fun (k, v) => jstr k ++ ":" ++ v) ++ "}"

def Outcome.json : Outcome → String
  | .valid r => jobj [("kind", jstr "valid"), ("reason", jstr r.id)]
  | .voidable ws => jobj [("kind", jstr "voidable"), ("who", jlist (ws.map fun w => jstr w.id))]
  | .extinguished c => jobj [("kind", jstr "extinguished"), ("cause", jstr c.id)]
  | .rescinded e => jobj [("kind", jstr "rescinded"), ("voidFromStart", toString e.voidFromStart),
      ("restitutionLimitedToExistingBenefit", toString e.restitutionLimitedToExistingBenefit)]

/-- Headline of the outcome kind: (Korean, English). -/
def Outcome.headline : Outcome → String × String
  | .valid _ => ("이 규정들에 따르면 그 행위는 유효하고, 미성년자라는 이유로는 취소할 수 없습니다.",
      "Under these rules the act stands; it cannot be rescinded on the ground of minority.")
  | .voidable _ => ("그 행위는 취소할 수 있습니다. 취소할 수 있는 사람은 제한능력자 본인, 그의 대리인, 승계인입니다.",
      "The act can be rescinded. Those who may rescind: the person lacking capacity, a representative, or a successor.")
  | .extinguished _ => ("그 행위는 취소할 수 있었으나, 취소권이 이미 없어졌습니다.",
      "The act could have been rescinded, but the right of rescission has ended.")
  | .rescinded _ => ("취소되었습니다. 그 행위는 처음부터 무효인 것으로 보고, 제한능력자는 받은 이익이 현존하는 한도에서 돌려줄 책임이 있습니다.",
      "The act was rescinded. It is treated as void from the start; the person lacking capacity returns only the benefit that still exists.")

def Decision.json (d : Decision) : String :=
  let h := d.outcome.headline
  jobj [("outcome", d.outcome.json), ("ko", jstr h.1), ("en", jstr h.2),
    ("trace", jlist (d.trace.map fun r => jstr r.id))]

def Cond.json : Cond → String
  | .tt => jobj [("op", jstr "true")]
  | .eq x v => jobj [("op", jstr "eq"), ("fact", jstr x.id), ("value", toString v)]
  | .ne x v => jobj [("op", jstr "ne"), ("fact", jstr x.id), ("value", toString v)]
  | .and a b => jobj [("op", jstr "and"), ("args", jlist [a.json, b.json])]
  | .or a b => jobj [("op", jstr "or"), ("args", jlist [a.json, b.json])]
  | .not a => jobj [("op", jstr "not"), ("args", jlist [a.json])]

/-! ## Enumeration -/

/-- Every canonical fact set: questions in order, a relevant one takes each of its answers, others stay 0. -/
def enumerate : List Fid → Facts → List Facts
  | [], f => [f]
  | x :: xs, f =>
    if x.relevant.eval f then (List.range x.card).flatMap fun v => enumerate xs (x.set f v)
    else enumerate xs f

/-- Reset the answers of the questions that are not relevant. -/
def canon (g : Facts) : Facts :=
  Fid.all.foldl (fun c x => if x.relevant.eval c then x.set c (x.get g) else c) {}

def dec (f : Facts) : Decision := decideWith {} f

/-- Trace ends with the rule that matches the outcome. -/
def traceConsistent (d : Decision) : Bool :=
  match d.outcome, d.trace.getLast? with
  | .valid _, some r => r != .defaultVoidable && r != .whoMayRescind && r != .rescissionEffect
  | .voidable _, some r => r == .whoMayRescind
  | .rescinded _, some r => r == .rescissionEffect
  | .extinguished _, some r => r == .ratifiedByLegalRep || r == .ratifiedByActor || r == .statutoryRatification
      || r == .threeYears || r == .tenYears
  | _, _ => false

/-- A fixed linear congruential generator (no randomness from outside). -/
def lcg (s : Nat) : Nat := (s * 6364136223846793005 + 1442695040888963407) % 18446744073709551616

def randomFacts (seed : Nat) : Facts × Nat := Id.run do
  let mut s := seed
  let mut f : Facts := {}
  for x in Fid.all do
    s := lcg s
    f := x.set f ((s / 65536) % x.card)
  return (f, s)

def check (rows : List Facts) : IO Bool := do
  let mut ok := true
  -- 1. every single change of a canonical row decides like its canonical form
  let mut n := 0
  for f in rows do
    for x in Fid.all do
      for v in List.range x.card do
        let g := x.set f v
        n := n + 1
        if dec g != dec (canon g) then
          IO.eprintln s!"check 1 failed: {x.id}={v} from {repr f}"
          ok := false
  IO.println s!"check 1: {n} single-answer changes decide like their canonical form"
  -- 2. pseudo-random full fact sets
  let mut s := 20261213
  for _ in List.range 20000 do
    let (g, s') := randomFacts s
    s := s'
    if dec g != dec (canon g) then
      IO.eprintln s!"check 2 failed: {repr g}"
      ok := false
  IO.println "check 2: 20000 pseudo-random fact sets decide like their canonical form"
  -- 3. every question is relevant somewhere and changes a decision there
  for x in Fid.all do
    let hit := rows.any fun f => x.relevant.eval f && (List.range x.card).any fun v => dec (x.set f v) != dec f
    if !hit then
      IO.eprintln s!"check 3 failed: {x.id} never changes a decision where it is relevant"
      ok := false
  IO.println "check 3: every question changes a decision somewhere it is relevant"
  -- 4. traces are consistent with outcomes
  for f in rows do
    if !traceConsistent (dec f) then
      IO.eprintln s!"check 4 failed: {repr f}"
      ok := false
  IO.println "check 4: every trace ends with the rule of its outcome"
  -- 5. each derivation number is the model constant: at the number the answer is yes, one below it is no
  for x in Fid.all do
    match x.derivation, x.boundaryAnswers with
    | some d, some (below, at_) =>
      let yrs := d.years.getD 0
      let expected : Nat := match x with
        | .adultAtAct => ageOfMajority | .threeYearsPassed => ratifiablePeriodYears | _ => actPeriodYears
      if yrs != expected || below != false || at_ != true then
        IO.eprintln s!"check 5 failed: {x.id}"
        ok := false
    | some d, none =>
      if d.years.isSome && d.years != some ageOfMajority then
        IO.eprintln s!"check 5 failed: {x.id} number is not a model constant"
        ok := false
    | none, some _ =>
      IO.eprintln s!"check 5 failed: {x.id} has no derivation"
      ok := false
    | none, none => pure ()
  IO.println "check 5: every derivation number is a model constant and flips the answer at the boundary"
  return ok

def Derivation.json (d : Derivation) : String :=
  jobj [("kind", jstr d.kind), ("years", match d.years with | some n => toString n | none => "null"),
    ("from", jstr d.fromEvent), ("to", jstr d.toEvent), ("yesWhen", jstr d.yesWhen), ("boundary", jstr d.boundary),
    ("articles", jlist (d.articles.map jstr))]

def factsJson : String :=
  let facts := Fid.all.zipIdx.map fun (x, i) =>
    jobj ([("id", jstr x.id), ("index", toString i), ("article", jstr x.article), ("ko", jstr x.ko), ("en", jstr x.en),
      ("answers", jlist ((List.range x.card).map fun v =>
        let l := x.label v
        jobj [("value", toString v), ("ko", jstr l.1), ("en", jstr l.2)])),
      ("relevant", x.relevant.json)] ++ (match x.derivation with
        | some d => [("derivation", d.json)] | none => []))
  let rules := [Rule.capacityByAge, .marriageDeemedAdult, .benefitOnlyAct, .consentStands, .consentRevoked,
    .lateRevocationIgnored, .lateRevocationApplied, .disposalPermitted, .disposalPermitRevoked, .outsideDisposalScope,
    .businessPermitted, .businessPermitRevokedGoodFaith, .businessPermitRevoked, .outsideBusiness, .deception,
    .defaultVoidable, .ratifiedByLegalRep, .ratifiedByActor, .ratificationBeforeCapacity, .statutoryRatification,
    .statutoryActBeforeRatifiable, .objectionReserved, .threeYears, .tenYears, .whoMayRescind, .rescissionEffect]
  let ruleJs := rules.map fun r =>
    jobj [("id", jstr r.id), ("article", jstr r.article), ("ko", jstr r.ko), ("en", jstr r.en)]
  jobj [("schema", jstr "lawlean.civil-minor-facts/v1"), ("law", jstr "민법"), ("promulgated", jstr "2026-03-17"),
    ("facts", jlist facts), ("rules", jlist ruleJs)] ++ "\n"

def paramsJson : String :=
  let d : Params := {}
  jlist [
    jobj [("id", jstr "lateRevocationEffective"), ("default", toString d.lateRevocationEffective),
      ("article", jstr "제7조"), ("contraReading", jstr "contra7")],
    jobj [("id", jstr "outsideScopeIsNotCovered"), ("default", toString d.outsideScopeIsNotCovered),
      ("article", jstr "제6조, 제8조제1항"), ("contraReading", jstr "contra6, contra8")],
    jobj [("id", jstr "eitherPeriodExtinguishes"), ("default", toString d.eitherPeriodExtinguishes),
      ("article", jstr "제146조"), ("contraReading", jstr "none")]]

def tableJson (rows : List Facts) : String := Id.run do
  let mut decisions : Array String := #[]
  let mut index : Std.HashMap String Nat := {}
  let mut rowJs : Array String := #[]
  for f in rows do
    let dj := (dec f).json
    let i ← match index[dj]? with
      | some i => pure i
      | none => do
        let i := decisions.size
        decisions := decisions.push dj
        index := index.insert dj i
        pure i
    let answers := Fid.all.map fun x => if x.relevant.eval f then toString (x.get f) else "null"
    rowJs := rowJs.push (jlist (answers ++ [toString i]))
  return jobj [("schema", jstr "lawlean.civil-minor-table/v1"), ("law", jstr "민법"),
    ("promulgated", jstr "2026-03-17"), ("fact_order", jlist (Fid.all.map fun x => jstr x.id)),
    ("params", paramsJson), ("decisions", jlist decisions.toList),
    ("rows", "[\n" ++ ",\n".intercalate rowJs.toList ++ "\n]")] ++ "\n"

end Lawlean.Civil.Minor

open Lawlean.Civil.Minor in
def main (args : List String) : IO UInt32 := do
  let rows := enumerate Fid.all {}
  IO.println s!"rows: {rows.length}"
  let ok ← check rows
  if !ok then return 1
  match args with
  | [dir] =>
    IO.FS.createDirAll dir
    IO.FS.writeFile (System.FilePath.mk dir / "table.json") (tableJson rows)
    IO.FS.writeFile (System.FilePath.mk dir / "facts.json") factsJson
    IO.println "wrote table.json and facts.json"
  | _ => pure ()
  return 0
