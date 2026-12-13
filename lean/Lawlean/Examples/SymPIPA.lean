-- SPDX-License-Identifier: Apache-2.0
-- law: 개인정보 보호법 | 법령ID: 011357 | MST: 289415
-- corpus: legalize-kr @ 430ea6e88c58155121b8e0ea48b900a0a425aac3 (pinned 2026-12-09)
import Lawlean.Sym

set_option linter.unusedVariables false

/-! 자동 생성: lawlean/lean/symir.py ← 개인정보 보호법 (worked spec: 제2조·제15조①·제23조②(유출등)·제34조①·제64조의2①·제69조·제75조②17호)
    생성 후 lake build 로 확인. 축(role/class)은 주석으로만 — Lean 의미는 아래 식에서 나온다. -/

namespace Lawlean.Sym.L011357
open Lawlean Lawlean.Sym

/-! ## vocabulary -/
/-- L011357.A2.I1 [primitive] — p 는 살아 있는 개인 -/
opaque «생존자» : World → Entity → Prop
/-- L011357.A2.I1 [primitive] — 정보 i 가 개인 p 에 관한 것 -/
opaque «관한정보» : World → Entity → Entity → Prop
/-- L011357.A2.I1.S1 [primitive] — 성명·주민등록번호·영상 등으로 i 에서 p 를 알아볼 수 있음 -/
opaque «직접식별» : World → Entity → Entity → Prop
-- «결합식별» : 불확정 개념 "다른 정보와 쉽게 결합하여 알아볼 수 있는" @ L011357.A2.I1.S2 — 다른 정보와 쉽게 결합하여 i 에서 p 를 알아볼 수 있음 (결합 용이성 = 불확정 개념)
/-- L011357.A2.I1.S3 [primitive] — TODO: 제1호의2 가명처리로 정의 -/
opaque «가명정보» : World → Entity → Prop
/-- L011357.A2.I2 [primitive] — e 는 수집 행위 -/
opaque «수집» : World → Entity → Prop
/-- L011357.A2.I2 [primitive] -/
opaque «생성» : World → Entity → Prop
/-- L011357.A2.I2 [primitive] -/
opaque «저장» : World → Entity → Prop
/-- L011357.A2.I2 [primitive] -/
opaque «이용» : World → Entity → Prop
/-- L011357.A2.I2 [primitive] -/
opaque «제공» : World → Entity → Prop
/-- L011357.A2.I2 [primitive] -/
opaque «공개» : World → Entity → Prop
/-- L011357.A2.I2 [primitive] -/
opaque «파기» : World → Entity → Prop
/-- L011357.A2.I2 [primitive] — 연계·연동·기록·보유·가공·편집·검색·출력·정정·복구 및 그 밖에 이와 유사한 행위 (예시 생략분 묶음) -/
opaque «그밖의처리행위» : World → Entity → Prop
/-- L011357.A2.I4 [primitive] -/
opaque «개인정보파일» : World → Entity → Prop
/-- L011357.A2.I5 [primitive] — x 가 업무를 목적으로 파일 f 를 운용 -/
opaque «업무목적운용» : World → Entity → Entity → Prop
/-- L011357.A2.I6 [위임(대통령령)] — 가목 열거는 TODO -/
opaque «공공기관» : World → Entity → Prop
def «공공기관».delegated : Delegated Unit :=
  { src := "L011357.A2.I6", instrument := "대통령령", what := "가목 기관 + 나목 대통령령으로 정하는 기관" }
/-- L011357.A15.P1.I1 [primitive] — e 는 동의 (행위자 = 정보주체, 상대방 = 처리자, 대상 = 정보) -/
opaque «동의» : World → Entity → Prop
/-- L011357.A15.P1.I2 [primitive] — 법률에 특별한 규정이 있거나 법령상 의무 준수에 불가피 -/
opaque «법령상불가피» : World → Entity → Entity → Prop
/-- L011357.A15.P1.I3 [primitive] -/
opaque «소관업무불가피» : World → Entity → Entity → Prop
/-- L011357.A15.P1.I4 [primitive] -/
opaque «계약이행필요» : World → Entity → Entity → Prop
-- «급박한이익» : 불확정 개념 "명백히 … 급박한 … 이익을 위하여 필요" @ L011357.A15.P1.I5
-- «정당한이익우선» : 불확정 개념 "정당한 이익 … 명백하게 정보주체의 권리보다 우선" @ L011357.A15.P1.I6
-- «공공안전긴급» : 불확정 개념 "공공의 안전과 안녕을 위하여 긴급히 필요" @ L011357.A15.P1.I7
/-- L011357.A15.P1 [primitive] — 이용 e 가 정보 i 의 수집 목적 범위 안 -/
opaque «수집목적범위» : World → Entity → Entity → Prop
/-- L011357.A23.P2 [primitive] — 사건 k 는 정보 i 의 분실·도난·유출·위조·변조·훼손 -/
opaque «유출등» : World → Entity → Entity → Prop
/--  [primitive] — a 는 알게 됨(인지) 사건 — 대상 = 알게 된 사건 -/
opaque «인지» : World → Entity → Prop
/--  [primitive] — e 는 알림(통지) 행위 -/
opaque «알림» : World → Entity → Prop
/-- L011357.A34.P1.I1 [primitive] — c 는 사건 k 로 유출등이 된 개인정보의 항목 -/
opaque «유출항목» : World → Entity → Entity → Prop
/-- L011357.A34.P1.I2 [primitive] -/
opaque «유출시점경위» : World → Entity → Entity → Prop
/-- L011357.A34.P1.I7 [위임(대통령령)] -/
opaque «추가통지사항» : World → Entity → Entity → Prop
def «추가통지사항».delegated : Delegated Unit :=
  { src := "L011357.A34.P1.I7", instrument := "대통령령", what := "그 밖에 정보주체의 보호를 위하여 대통령령으로 정하는 사항" }
-- «통지불능사유» : 불확정 개념 "정보주체의 연락처를 알 수 없는 경우 등 정당한 사유" @ L011357.A34.P1
/-- L011357.A34.P1 [위임(대통령령)] -/
opaque «통지갈음조치» : World → Entity → Prop
def «통지갈음조치».delegated : Delegated Unit :=
  { src := "L011357.A34.P1", instrument := "대통령령", what := "통지를 갈음하는 조치" }
-- «지체없이» : 시간 불확정 개념 "지체 없이" @ L011357.A34.P1 — 사건 a 부터 e 까지 지체 없음
/-- L011357.A64_2.P1.I9 [primitive] — x 가 i 에 대해 제29조 안전성 확보 조치를 다함 -/
opaque «안전조치다함» : World → Entity → Entity → Prop
/-- L011357.A64_2.P1 [위임(대통령령)] -/
opaque «매출산정곤란» : World → Entity → Prop
def «매출산정곤란».delegated : Delegated Unit :=
  { src := "L011357.A64_2.P1", instrument := "대통령령", what := "매출액이 없거나 산정이 곤란한 경우" }
/-- L011357.A64_2.P1 [수량] — x 의 전체 매출액 (원) -/
opaque «전체매출액» : World → Entity → Nat
/--  [다른 법령: 국가공무원법 제2조 · 지방공무원법 제2조] — 다른 법령의 정의어 (03g 후보) -/
opaque «공무원» : World → Entity → Prop
/-- L011357.A7_2 [primitive] -/
opaque «보호위원회위원» : World → Entity → Prop
/-- L011357.A7_13 [primitive] -/
opaque «보호위원회직원» : World → Entity → Prop
/-- L011357.A69.P2 [primitive] — 보호위원회·관계 중앙행정기관의 장의 권한을 위탁한 업무에 종사하는 관계 기관의 임직원 -/
opaque «위탁업무종사임직원» : World → Entity → Prop

/-- 정의 L011357.A2.I1 -/
def «개인정보» : World → Entity → Prop :=
  fun w i => ((∃ p : Entity, ((«생존자» w p) ∧ («관한정보» w i p) ∧ ((«직접식별» w i p) ∨ (Sym.evaluative2 "다른 정보와 쉽게 결합하여 알아볼 수 있는" "L011357.A2.I1.S2" w i p)))) ∨ («가명정보» w i))
/-- 정의 L011357.A2.I2 -/
def «처리행위» : World → Entity → Prop :=
  fun w e => ((«수집» w e) ∨ («생성» w e) ∨ («저장» w e) ∨ («이용» w e) ∨ («제공» w e) ∨ («공개» w e) ∨ («파기» w e) ∨ («그밖의처리행위» w e))
/-- 정의 L011357.A2.I2 — '다른 사람을 통하여' 처리(수탁)는 아직 없음 -/
def «처리» : World → Entity → Entity → Prop :=
  fun w x i => (∃ e : Entity, ((«처리행위» w e) ∧ Sym.«행위자» w e x ∧ Sym.«대상» w e i))
/-- 정의 L011357.A2.I3 -/
def «정보주체» : World → Entity → Entity → Prop :=
  fun w y i => ((«관한정보» w i y) ∧ ((«직접식별» w i y) ∨ (Sym.evaluative2 "다른 정보와 쉽게 결합하여 알아볼 수 있는" "L011357.A2.I1.S2" w i y)))
/-- 정의 L011357.A2.I5 -/
def «개인정보처리자» : World → Entity → Prop :=
  fun w x => (∃ f : Entity, ((«개인정보파일» w f) ∧ («업무목적운용» w x f) ∧ (∃ i : Entity, ((«개인정보» w i) ∧ («처리» w x i)))))

/-! ## norms -/
/-- L011357.A15.P1 N1 · vars (x, i) · axes role=conduct to_class=private_entity obj_class=personal_data tgt=개인정보 tgt_class=personal_data -/
def A15.P1.N1 : NormB (Entity × Entity) :=
  { src := "L011357.A15.P1"
    kind := .permission
    subject := fun w (x, i) => («개인정보처리자» w x)
    cond := fun w (x, i) => ((«개인정보» w i) ∧ ((∃ y d : Entity, ((«정보주체» w y i) ∧ («동의» w d) ∧ Sym.«행위자» w d y ∧ Sym.«상대방» w d x ∧ Sym.«대상» w d i)) ∨ («법령상불가피» w x i) ∨ ((«공공기관» w x) ∧ («소관업무불가피» w x i)) ∨ («계약이행필요» w x i) ∨ (Sym.evaluative2 "명백히 … 급박한 … 이익을 위하여 필요" "L011357.A15.P1.I5" w x i) ∨ (Sym.evaluative2 "정당한 이익 … 명백하게 정보주체의 권리보다 우선" "L011357.A15.P1.I6" w x i) ∨ (Sym.evaluative2 "공공의 안전과 안녕을 위하여 긴급히 필요" "L011357.A15.P1.I7" w x i)))
    act := fun w (x, i) => (∃ e : Entity, ((«수집» w e) ∧ Sym.«행위자» w e x ∧ Sym.«대상» w e i)) }

/-- L011357.A15.P1 N2 · vars (x, i) · axes role=conduct to_class=private_entity obj_class=personal_data tgt=개인정보 tgt_class=personal_data
    원문 '수집할 수 있으며 … 이용할 수 있다': 이용의 근거는 제1항 각 호 중 수집 근거와 같다 — 여기서는 '적법하게 수집한' 을 단순히 '수집한' 으로 둠 (설계 선택 3) -/
def A15.P1.N2 : NormB (Entity × Entity) :=
  { src := "L011357.A15.P1"
    kind := .permission
    subject := fun w (x, i) => («개인정보처리자» w x)
    cond := fun w (x, i) => ((«개인정보» w i) ∧ (∃ c : Entity, ((«수집» w c) ∧ Sym.«행위자» w c x ∧ Sym.«대상» w c i)))
    act := fun w (x, i) => (∃ e : Entity, ((«이용» w e) ∧ Sym.«행위자» w e x ∧ Sym.«대상» w e i ∧ («수집목적범위» w e i))) }

/-- L011357.A34.P1.I1 N1 · vars (x, i, k, a) · axes role=conduct to_class=private_entity obj_class=personal_data tgt=유출된 개인정보의 항목 tgt_class=record
    '해당' 정보주체 = 정보 i 의 정보주체; '처리(x,i)' 는 원문에 없는 암묵적 결속 (설계 선택 4) -/
def A34.P1.I1 : NormB (Entity × Entity × Entity × Entity) :=
  { src := "L011357.A34.P1.I1"
    kind := .obligation
    subject := fun w (x, i, k, a) => («개인정보처리자» w x)
    cond := fun w (x, i, k, a) => ((«개인정보» w i) ∧ («처리» w x i) ∧ («유출등» w k i) ∧ («인지» w a) ∧ Sym.«행위자» w a x ∧ Sym.«대상» w a k)
    act := fun w (x, i, k, a) => (∀ y : Entity, ((«정보주체» w y i) → (∃ e c : Entity, ((«알림» w e) ∧ Sym.«행위자» w e x ∧ Sym.«상대방» w e y ∧ Sym.«내용» w e c ∧ («유출항목» w c k) ∧ (Sym.timely "지체 없이" "L011357.A34.P1" w a e)))))
    alt := fun w (x, i, k, a) => ((Sym.evaluative2 "정보주체의 연락처를 알 수 없는 경우 등 정당한 사유" "L011357.A34.P1" w x i) ∧ (∃ e : Entity, ((«통지갈음조치» w e) ∧ Sym.«행위자» w e x))) }

/-- L011357.A34.P1.I2 N2 · vars (x, i, k, a) · axes role=conduct to_class=private_entity obj_class=personal_data tgt=유출 시점과 경위 tgt_class=record -/
def A34.P1.I2 : NormB (Entity × Entity × Entity × Entity) :=
  { src := "L011357.A34.P1.I2"
    kind := .obligation
    subject := fun w (x, i, k, a) => («개인정보처리자» w x)
    cond := fun w (x, i, k, a) => ((«개인정보» w i) ∧ («처리» w x i) ∧ («유출등» w k i) ∧ («인지» w a) ∧ Sym.«행위자» w a x ∧ Sym.«대상» w a k)
    act := fun w (x, i, k, a) => (∀ y : Entity, ((«정보주체» w y i) → (∃ e c : Entity, ((«알림» w e) ∧ Sym.«행위자» w e x ∧ Sym.«상대방» w e y ∧ Sym.«내용» w e c ∧ («유출시점경위» w c k) ∧ (Sym.timely "지체 없이" "L011357.A34.P1" w a e)))))
    alt := fun w (x, i, k, a) => ((Sym.evaluative2 "정보주체의 연락처를 알 수 없는 경우 등 정당한 사유" "L011357.A34.P1" w x i) ∧ (∃ e : Entity, ((«통지갈음조치» w e) ∧ Sym.«행위자» w e x))) }

/-- L011357.A34.P1.I7 N7 · vars (x, i, k, a) · axes role=conduct to_class=private_entity obj_class=personal_data tgt=대통령령으로 정하는 사항 tgt_class=record -/
def A34.P1.I7 : NormB (Entity × Entity × Entity × Entity) :=
  { src := "L011357.A34.P1.I7"
    kind := .obligation
    subject := fun w (x, i, k, a) => («개인정보처리자» w x)
    cond := fun w (x, i, k, a) => ((«개인정보» w i) ∧ («처리» w x i) ∧ («유출등» w k i) ∧ («인지» w a) ∧ Sym.«행위자» w a x ∧ Sym.«대상» w a k)
    act := fun w (x, i, k, a) => (∀ y : Entity, ((«정보주체» w y i) → (∃ e c : Entity, ((«알림» w e) ∧ Sym.«행위자» w e x ∧ Sym.«상대방» w e y ∧ Sym.«내용» w e c ∧ («추가통지사항» w c k) ∧ (Sym.timely "지체 없이" "L011357.A34.P1" w a e)))))
    alt := fun w (x, i, k, a) => ((Sym.evaluative2 "정보주체의 연락처를 알 수 없는 경우 등 정당한 사유" "L011357.A34.P1" w x i) ∧ (∃ e : Entity, ((«통지갈음조치» w e) ∧ Sym.«행위자» w e x))) }

/-! ## sanctions -/
/-- L011357.A64_2.P1 과징금 (재량, 보호위원회)
    1호 중 제15조제1항 부분과 9호만. 9호 단서('안전성 확보 조치를 다한 경우에는 그러하지 아니하다')는 조건 안의 ¬ (조건 수준 단서) -/
def A64_2.P1 : SanctionB :=
  { src := "L011357.A64_2.P1", sort := "과징금", imposer := "보호위원회", mandatory := false
    subject := fun w x => («개인정보처리자» w x)
    trigger := fun w x => ((∃ i : Entity, (Sym.NormB.unlicensed A15.P1.N1 w (x, i))) ∨ (∃ i k : Entity, ((«개인정보» w i) ∧ («처리» w x i) ∧ («유출등» w k i) ∧ ¬ («안전조치다함» w x i))))
    capOk := fun w x m => (¬ («매출산정곤란» w x) → m * 100 ≤ 3 * «전체매출액» w x) ∧ ((«매출산정곤란» w x) → m ≤ 2000000000)
    violates := ["L011357.A15.P1"] }

/-- L011357.A75.P2.I17 과태료 (필수, 보호위원회) -/
def A75.P2.I17 : SanctionB :=
  { src := "L011357.A75.P2.I17", sort := "과태료", imposer := "보호위원회", mandatory := true
    subject := fun w x => True
    trigger := fun w x => (∃ i k a : Entity, ((Sym.NormB.violatedBy A34.P1.I1 w (x, i, k, a)) ∨ (Sym.NormB.violatedBy A34.P1.I2 w (x, i, k, a)) ∨ (Sym.NormB.violatedBy A34.P1.I7 w (x, i, k, a))))
    capOk := fun w x m => (True → m ≤ 30000000)
    violates := ["L011357.A34.P1"] }

/-! ## deemings -/
/-- L011357.A69.P1: … 은(는) 범위 안에서 «공무원» 로 본다. 쓰는 쪽: `A69.P1.extend ctx penal «공무원»` -/
def A69.P1 : Deeming :=
  { src := "L011357.A69.P1"
    who := fun w x => (((«보호위원회위원» w x) ∨ («보호위원회직원» w x)) ∧ ¬ («공무원» w x))
    scopeAllPenal := true }

/-- L011357.A69.P2: … 은(는) 범위 안에서 «공무원» 로 본다. 쓰는 쪽: `A69.P2.extend ctx penal «공무원»` -/
def A69.P2 : Deeming :=
  { src := "L011357.A69.P2"
    who := fun w x => («위탁업무종사임직원» w x)
    scopeUids := ["L001692.A129", "L001692.A130", "L001692.A131", "L001692.A132"] }

/-! ## checks (사람이 쓴 회귀 정리: 벌칙 연결 등) -/
/-- 제34조①1호 위반이면 제75조②17호 과태료 대상 — 벌칙 연결이 증명으로 확인됨 -/
theorem check.breach_A34_fined : ∀ w : World, (∀ x i k a : Entity, ((Sym.NormB.violatedBy A34.P1.I1 w (x, i, k, a)) → (A75.P2.I17.trigger w x))) :=
  by intro w x i k a h; dsimp only [A75.P2.I17]; exact ⟨i, k, a, Or.inl h⟩

end Lawlean.Sym.L011357
