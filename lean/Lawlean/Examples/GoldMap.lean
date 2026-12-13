-- SPDX-License-Identifier: Apache-2.0
import Lawlean.Core

set_option linter.unusedVariables false

/-! 자동 생성: scripts/gold_to_lean.py ← gold IR. LLM 없이 기계적 변환, 생성 후 lake build 로 확인.
    문장마다 opaque 술어 하나 (얕은 변환): 형식은 맞지만 술어를 공유하지 않는다 — sym/SPEC.md 참고. -/

namespace Lawlean.GoldMap
open Lawlean

namespace L011357

/-! ### primitives (원문 구절 그대로, 사람 검토 대상) -/
opaque «보호위원회» : Pred  -- 보호위원회
opaque «보호위원회의사무를처리하기위하여보호위원회에사무처를둔다» : Pred  -- 보호위원회의 사무를 처리하기 위하여 보호위원회에 사무처를 둔다
opaque «개인정보처리자» : Pred  -- 개인정보처리자
opaque «지체없이해당정보주체에게유출등이된개인정보의항목을(를)알림» : Pred  -- 지체 없이 해당 정보주체에게 유출등이 된 개인정보의 항목을(를) 알림
opaque «연락처를알수없는경우등정당한사유가있는경우통지를갈음하는조치» : Pred  -- 연락처를 알 수 없는 경우 등 정당한 사유가 있는 경우 통지를 갈음하는 조치
opaque «개인정보가유출등이되었음을알게되었을때» : Pred  -- 개인정보가 유출등이 되었음을 알게 되었을 때
opaque «지체없이해당정보주체에게유출등이된시점과그경위을(를)알림» : Pred  -- 지체 없이 해당 정보주체에게 유출등이 된 시점과 그 경위을(를) 알림
opaque «지체없이해당정보주체에게유출등으로인하여발생할수있는피해를최소화_43c89e» : Pred  -- 지체 없이 해당 정보주체에게 유출등으로 인하여 발생할 수 있는 피해를 최소화하기 위하여 정보주체가 할 수 있는 방법 등에 관한
opaque «지체없이해당정보주체에게개인정보처리자의대응조치및피해구제절차을_f36868» : Pred  -- 지체 없이 해당 정보주체에게 개인정보처리자의 대응조치 및 피해 구제절차을(를) 알림
opaque «지체없이해당정보주체에게정보주체에게피해가발생한경우신고등을접수_208d37» : Pred  -- 지체 없이 해당 정보주체에게 정보주체에게 피해가 발생한 경우 신고 등을 접수할 수 있는 담당부서 및 연락처을(를) 알림
opaque «지체없이해당정보주체에게개인정보유출등으로인한제39조에따른손해_7afbee» : Pred  -- 지체 없이 해당 정보주체에게 개인정보 유출등으로 인한 제39조에 따른 손해배상과 제39조의2에 따른 법정손해배상의 청구 및 제
opaque «지체없이해당정보주체에게그밖에개인정보가유출등이된정보주체의보호_0c5c56» : Pred  -- 지체 없이 해당 정보주체에게 그 밖에 개인정보가 유출등이 된 정보주체의 보호를 위하여 대통령령으로 정하는 사항을(를) 알림
opaque «지체없이유출등의가능성이있는모든정보주체에게대통령령으로정하는사_4441a4» : Pred  -- 지체 없이 유출등의 가능성이 있는 모든 정보주체에게 대통령령으로 정하는 사항을 알림
opaque «대통령령으로정하는유출등의가능성이있음을알게되었을때» : Pred  -- 대통령령으로 정하는 유출등의 가능성이 있음을 알게 되었을 때
opaque «피해를최소화하기위한대책을마련하고필요한조치» : Pred  -- 피해를 최소화하기 위한 대책을 마련하고 필요한 조치
opaque «개인정보가유출등이된경우» : Pred  -- 개인정보가 유출등이 된 경우
opaque «제1항각호의사항을지체없이보호위원회또는전문기관에신고» : Pred  -- 제1항 각 호의 사항을 지체 없이 보호위원회 또는 전문기관에 신고
opaque «유출등이있음을알게되었을때» : Pred  -- 유출등이 있음을 알게 되었을 때
opaque «보호위원회또는대통령령으로정하는전문기관» : Pred  -- 보호위원회 또는 대통령령으로 정하는 전문기관
opaque «피해확산방지,피해복구등을위한기술을지원» : Pred  -- 피해 확산방지, 피해 복구 등을 위한 기술을 지원
opaque «위반행위와관련없는매출액을제외한매출액을기준으로과징금산정» : Pred  -- 위반행위와 관련 없는 매출액을 제외한 매출액을 기준으로 과징금 산정
opaque «전체매출액기준으로산정하되매출액을추정» : Pred  -- 전체 매출액 기준으로 산정하되 매출액을 추정
opaque «정당한사유없이매출액산정자료제출을거부하거나거짓자료를제출한경우» : Pred  -- 정당한 사유 없이 매출액 산정자료 제출을 거부하거나 거짓 자료를 제출한 경우
opaque «과징금부과시위반행위의내용및정도을(를)고려» : Pred  -- 과징금 부과 시 위반행위의 내용 및 정도을(를) 고려
opaque «과징금을부과하는경우» : Pred  -- 과징금을 부과하는 경우
opaque «과징금부과시위반행위의기간및횟수을(를)고려» : Pred  -- 과징금 부과 시 위반행위의 기간 및 횟수을(를) 고려
opaque «과징금부과시위반행위로인하여취득한이익의규모을(를)고려» : Pred  -- 과징금 부과 시 위반행위로 인하여 취득한 이익의 규모을(를) 고려
opaque «과징금부과시암호화등안전성확보조치이행노력을(를)고려» : Pred  -- 과징금 부과 시 암호화 등 안전성 확보 조치 이행 노력을(를) 고려
opaque «과징금부과시개인정보가유출등이된경우위반행위와의관련성및유출등의_084a80» : Pred  -- 과징금 부과 시 개인정보가 유출등이 된 경우 위반행위와의 관련성 및 유출등의 규모을(를) 고려
opaque «과징금부과시위반행위로인한피해의회복및피해확산방지조치의이행여부_07b852» : Pred  -- 과징금 부과 시 위반행위로 인한 피해의 회복 및 피해 확산 방지 조치의 이행 여부을(를) 고려
opaque «과징금부과시개인정보처리자의업무형태및규모을(를)고려» : Pred  -- 과징금 부과 시 개인정보처리자의 업무 형태 및 규모을(를) 고려
opaque «과징금부과시개인정보처리자가처리하는개인정보의유형과정보주체에게_008fea» : Pred  -- 과징금 부과 시 개인정보처리자가 처리하는 개인정보의 유형과 정보주체에게 미치는 영향을(를) 고려
opaque «과징금부과시위반행위로인한정보주체의피해규모을(를)고려» : Pred  -- 과징금 부과 시 위반행위로 인한 정보주체의 피해 규모을(를) 고려
opaque «과징금부과시개인정보보호인증,자율적인보호활동등개인정보보호를위_5603ce» : Pred  -- 과징금 부과 시 개인정보 보호 인증, 자율적인 보호 활동 등 개인정보 보호를 위한 노력을(를) 고려
opaque «과징금부과시보호위원회와의협조등위반행위를시정하기위한조치여부을_3ad5a7» : Pred  -- 과징금 부과 시 보호위원회와의 협조 등 위반행위를 시정하기 위한 조치 여부을(를) 고려
opaque «과징금을감경» : Pred  -- 과징금을 감경
opaque «고의또는중대한과실로위반행위를한경우» : Pred  -- 고의 또는 중대한 과실로 위반행위를 한 경우
opaque «예산·인력등을투자·운영하는등대통령령으로정하는사유가있는경우» : Pred  -- 예산·인력 등을 투자·운영하는 등 대통령령으로 정하는 사유가 있는 경우
opaque «과징금을부과하지아니함» : Pred  -- 과징금을 부과하지 아니함
opaque «지급불능ㆍ지급정지또는자본잠식등의사유로객관적으로과징금을낼능력_2562ae» : Pred  -- 지급불능ㆍ지급정지 또는 자본잠식 등의 사유로 객관적으로 과징금을 낼 능력이 없다고 인정되는 경우
opaque «본인의행위가위법하지아니한것으로잘못인식할만한정당한사유가있는경_5ad9e3» : Pred  -- 본인의 행위가 위법하지 아니한 것으로 잘못 인식할 만한 정당한 사유가 있는 경우
opaque «위반행위의내용ㆍ정도가경미하거나산정된과징금이소액인경우» : Pred  -- 위반행위의 내용ㆍ정도가 경미하거나 산정된 과징금이 소액인 경우
opaque «그밖에정보주체에게피해가발생하지아니하였거나경미한경우로서대통령_715ca5» : Pred  -- 그 밖에 정보주체에게 피해가 발생하지 아니하였거나 경미한 경우로서 대통령령으로 정하는 사유가 있는 경우
opaque «미납과징금의연100분의6가산금징수» : Pred  -- 미납 과징금의 연 100분의 6 가산금 징수
opaque «납부기한까지내지아니하면» : Pred  -- 납부기한까지 내지 아니하면
opaque «가산금징수기간이60개월을초과» : Pred  -- 가산금 징수 기간이 60개월을 초과
opaque «기간을정하여독촉» : Pred  -- 기간을 정하여 독촉
opaque «과징금을내야할자가납부기한까지내지아니한경우» : Pred  -- 과징금을 내야 할 자가 납부기한까지 내지 아니한 경우
opaque «국세강제징수의예에따라징수» : Pred  -- 국세강제징수의 예에 따라 징수
opaque «독촉기간내에과징금과가산금을내지아니하면» : Pred  -- 독촉 기간 내에 과징금과 가산금을 내지 아니하면
opaque «환급가산금을지급» : Pred  -- 환급가산금을 지급
opaque «법원의판결등의사유로과징금을환급하는경우» : Pred  -- 법원의 판결 등의 사유로 과징금을 환급하는 경우
opaque «공제한나머지금액에대해서만환급가산금을계산하여지급» : Pred  -- 공제한 나머지 금액에 대해서만 환급가산금을 계산하여 지급
opaque «보호위원회의공무원이아닌위원및직원» : Pred  -- 보호위원회의 공무원이 아닌 위원 및 직원
opaque «벌칙적용시공무원으로본다» : Pred  -- 벌칙 적용 시 공무원으로 본다
opaque «위탁업무에종사하는관계기관의임직원» : Pred  -- 위탁 업무에 종사하는 관계 기관의 임직원
opaque «형법제129조부터제132조까지적용시공무원으로본다» : Pred  -- 형법 제129조부터 제132조까지 적용 시 공무원으로 본다

/-! ## L011357.A7_13 -/
/-- L011357.A7_13 N1 · role=establishment · to_class=none · obj=사무처(body) · tgt=사무처(body)
    축(role/class)은 Lean 의미에 들어가지 않음 — 색인·검수용 메타데이터. -/
def A7_13.N1 : Norm :=
  { src := "L011357.A7_13"
    kind := .constitutive
    subject := «보호위원회»
    cond := fun _ _ => True
    act := «보호위원회의사무를처리하기위하여보호위원회에사무처를둔다» }

/-- L011357.A7_13 N2 · role=delegation · to_class=rulemaker · obj=보호위원회 조직(body) · tgt=보호위원회의 조직(body)
    축(role/class)은 Lean 의미에 들어가지 않음 — 색인·검수용 메타데이터. -/
def A7_13.N2 : Delegated Pred :=
  { src := "L011357.A7_13", instrument := "대통령령", what := "이 법에 규정된 것 외에 보호위원회의 조직에 관한 사항" }

/-! ## L011357.A34 -/
/-- L011357.A34.P1.I1 N1 · role=conduct · to_class=private_entity · obj=개인정보 유출등(personal_data) · tgt=유출된 개인정보의 항목(record)
    축(role/class)은 Lean 의미에 들어가지 않음 — 색인·검수용 메타데이터. -/
def A34.P1.I1.N1 : Norm :=
  { src := "L011357.A34.P1.I1"
    kind := .obligation
    subject := «개인정보처리자»
    cond := fun w x => «개인정보가유출등이되었음을알게되었을때» w x
    act := fun w x => «지체없이해당정보주체에게유출등이된개인정보의항목을(를)알림» w x ∧ OT.timely "지체 없이" "L011357.A34.P1.I1" "지체 없이 해당 정보주체에게 유출등이 된 개인정보의 항" w x
    exc := fun w x => «연락처를알수없는경우등정당한사유가있는경우통지를갈음하는조치» w x }
-- refs (의미 연결 없음): L011357.A39, L011357.A39_2, L011357.A43

/-- L011357.A34.P1.I2 N2 · role=conduct · to_class=private_entity · obj=개인정보 유출등(personal_data) · tgt=유출 시점과 경위(record)
    축(role/class)은 Lean 의미에 들어가지 않음 — 색인·검수용 메타데이터. -/
def A34.P1.I2.N2 : Norm :=
  { src := "L011357.A34.P1.I2"
    kind := .obligation
    subject := «개인정보처리자»
    cond := fun w x => «개인정보가유출등이되었음을알게되었을때» w x
    act := fun w x => «지체없이해당정보주체에게유출등이된시점과그경위을(를)알림» w x ∧ OT.timely "지체 없이" "L011357.A34.P1.I2" "지체 없이 해당 정보주체에게 유출등이 된 시점과 그 경" w x
    exc := fun w x => «연락처를알수없는경우등정당한사유가있는경우통지를갈음하는조치» w x }
-- refs (의미 연결 없음): L011357.A39, L011357.A39_2, L011357.A43

/-- L011357.A34.P1.I3 N3 · role=conduct · to_class=private_entity · obj=개인정보 유출등(personal_data) · tgt=피해 최소화 방법(record)
    축(role/class)은 Lean 의미에 들어가지 않음 — 색인·검수용 메타데이터. -/
def A34.P1.I3.N3 : Norm :=
  { src := "L011357.A34.P1.I3"
    kind := .obligation
    subject := «개인정보처리자»
    cond := fun w x => «개인정보가유출등이되었음을알게되었을때» w x
    act := fun w x => «지체없이해당정보주체에게유출등으로인하여발생할수있는피해를최소화_43c89e» w x ∧ OT.timely "지체 없이" "L011357.A34.P1.I3" "지체 없이 해당 정보주체에게 유출등으로 인하여 발생할 " w x
    exc := fun w x => «연락처를알수없는경우등정당한사유가있는경우통지를갈음하는조치» w x }
-- refs (의미 연결 없음): L011357.A39, L011357.A39_2, L011357.A43

/-- L011357.A34.P1.I4 N4 · role=conduct · to_class=private_entity · obj=개인정보 유출등(personal_data) · tgt=대응조치·구제절차(record)
    축(role/class)은 Lean 의미에 들어가지 않음 — 색인·검수용 메타데이터. -/
def A34.P1.I4.N4 : Norm :=
  { src := "L011357.A34.P1.I4"
    kind := .obligation
    subject := «개인정보처리자»
    cond := fun w x => «개인정보가유출등이되었음을알게되었을때» w x
    act := fun w x => «지체없이해당정보주체에게개인정보처리자의대응조치및피해구제절차을_f36868» w x ∧ OT.timely "지체 없이" "L011357.A34.P1.I4" "지체 없이 해당 정보주체에게 개인정보처리자의 대응조치 " w x
    exc := fun w x => «연락처를알수없는경우등정당한사유가있는경우통지를갈음하는조치» w x }
-- refs (의미 연결 없음): L011357.A39, L011357.A39_2, L011357.A43

/-- L011357.A34.P1.I5 N5 · role=conduct · to_class=private_entity · obj=개인정보 유출등(personal_data) · tgt=피해 신고 접수처(record)
    축(role/class)은 Lean 의미에 들어가지 않음 — 색인·검수용 메타데이터. -/
def A34.P1.I5.N5 : Norm :=
  { src := "L011357.A34.P1.I5"
    kind := .obligation
    subject := «개인정보처리자»
    cond := fun w x => «개인정보가유출등이되었음을알게되었을때» w x
    act := fun w x => «지체없이해당정보주체에게정보주체에게피해가발생한경우신고등을접수_208d37» w x ∧ OT.timely "지체 없이" "L011357.A34.P1.I5" "지체 없이 해당 정보주체에게 정보주체에게 피해가 발생한" w x
    exc := fun w x => «연락처를알수없는경우등정당한사유가있는경우통지를갈음하는조치» w x }
-- refs (의미 연결 없음): L011357.A39, L011357.A39_2, L011357.A43

/-- L011357.A34.P1.I6 N6 · role=conduct · to_class=private_entity · obj=개인정보 유출등(personal_data) · tgt=손해배상 등 구제절차(record)
    축(role/class)은 Lean 의미에 들어가지 않음 — 색인·검수용 메타데이터. -/
def A34.P1.I6.N6 : Norm :=
  { src := "L011357.A34.P1.I6"
    kind := .obligation
    subject := «개인정보처리자»
    cond := fun w x => «개인정보가유출등이되었음을알게되었을때» w x
    act := fun w x => «지체없이해당정보주체에게개인정보유출등으로인한제39조에따른손해_7afbee» w x ∧ OT.timely "지체 없이" "L011357.A34.P1.I6" "지체 없이 해당 정보주체에게 개인정보 유출등으로 인한 " w x
    exc := fun w x => «연락처를알수없는경우등정당한사유가있는경우통지를갈음하는조치» w x }
-- refs (의미 연결 없음): L011357.A39, L011357.A39_2, L011357.A43

/-- L011357.A34.P1.I7 N7 · role=conduct · to_class=private_entity · obj=개인정보 유출등(personal_data) · tgt=그 밖의 보호 사항(record)
    축(role/class)은 Lean 의미에 들어가지 않음 — 색인·검수용 메타데이터. -/
def A34.P1.I7.N7 : Norm :=
  { src := "L011357.A34.P1.I7"
    kind := .obligation
    subject := «개인정보처리자»
    cond := fun w x => «개인정보가유출등이되었음을알게되었을때» w x
    act := fun w x => «지체없이해당정보주체에게그밖에개인정보가유출등이된정보주체의보호_0c5c56» w x ∧ OT.timely "지체 없이" "L011357.A34.P1.I7" "지체 없이 해당 정보주체에게 그 밖에 개인정보가 유출등" w x
    exc := fun w x => «연락처를알수없는경우등정당한사유가있는경우통지를갈음하는조치» w x }
-- refs (의미 연결 없음): L011357.A39, L011357.A39_2, L011357.A43

/-- L011357.A34.P2 N8 · role=conduct · to_class=private_entity · obj=개인정보 유출등(personal_data) · tgt=유출 가능성 통지 사항(record)
    축(role/class)은 Lean 의미에 들어가지 않음 — 색인·검수용 메타데이터. -/
def A34.P2.N8 : Norm :=
  { src := "L011357.A34.P2"
    kind := .obligation
    subject := «개인정보처리자»
    cond := fun w x => «대통령령으로정하는유출등의가능성이있음을알게되었을때» w x
    act := fun w x => «지체없이유출등의가능성이있는모든정보주체에게대통령령으로정하는사_4441a4» w x ∧ OT.timely "지체 없이" "L011357.A34.P2" "지체 없이 유출등의 가능성이 있는 모든 정보주체에게 대" w x
    overrides := ["L011357.A34.P1"] }
-- refs (의미 연결 없음): L011357.A34.P1

/-- L011357.A34.P3 N9 · role=conduct · to_class=private_entity · obj=개인정보 유출등(personal_data) · tgt=피해 최소화 대책·조치(act)
    축(role/class)은 Lean 의미에 들어가지 않음 — 색인·검수용 메타데이터. -/
def A34.P3.N9 : Norm :=
  { src := "L011357.A34.P3"
    kind := .obligation
    subject := «개인정보처리자»
    cond := fun w x => «개인정보가유출등이된경우» w x
    act := «피해를최소화하기위한대책을마련하고필요한조치» }

/-- L011357.A34.P4 N10 · role=conduct · to_class=private_entity · obj=개인정보 유출등(personal_data) · tgt=제1항 각 호의 사항(record)
    축(role/class)은 Lean 의미에 들어가지 않음 — 색인·검수용 메타데이터. -/
def A34.P4.N10 : Norm :=
  { src := "L011357.A34.P4"
    kind := .obligation
    subject := «개인정보처리자»
    cond := fun w x => «유출등이있음을알게되었을때» w x
    act := fun w x => «제1항각호의사항을지체없이보호위원회또는전문기관에신고» w x ∧ OT.timely "지체 없이" "L011357.A34.P4" "제1항 각 호의 사항을 지체 없이 보호위원회 또는 전문" w x }
-- refs (의미 연결 없음): L011357.A34.P1

/-- L011357.A34.P4 N11 · role=supervision · to_class=agency · obj=개인정보 유출등(personal_data) · tgt=기술 지원(act)
    축(role/class)은 Lean 의미에 들어가지 않음 — 색인·검수용 메타데이터. -/
def A34.P4.N11 : Norm :=
  { src := "L011357.A34.P4"
    kind := .power
    subject := «보호위원회또는대통령령으로정하는전문기관»
    cond := fun _ _ => True
    act := «피해확산방지,피해복구등을위한기술을지원» }

/-- L011357.A34.P5 N12 · role=delegation · to_class=rulemaker · obj=통지·신고 시기·방법·절차(proceeding) · tgt=통지·신고 시기·방법·절차(proceeding)
    축(role/class)은 Lean 의미에 들어가지 않음 — 색인·검수용 메타데이터. -/
def A34.P5.N12 : Delegated Pred :=
  { src := "L011357.A34.P5", instrument := "대통령령", what := "통지 및 신고의 시기, 방법, 절차" }

/-! ## L011357.A64_2 -/
/-- L011357.A64_2.P1 N1 · role=sanction_admin · to_class=agency · obj=과징금(money) · tgt=과징금(money)
    축(role/class)은 Lean 의미에 들어가지 않음 — 색인·검수용 메타데이터. -/
def A64_2.P1.N1 : Sanction :=
  { src := "L011357.A64_2.P1", penalty := "해당 개인정보처리자에게 과징금 부과",
    forViolationOf := ["L011357.A15.P1", "L011357.A17.P1", "L011357.A18.P1", "L011357.A18.P2", "L011357.A19", "L011357.A22_2.P1", "L011357.A23.P1.I1", "L011357.A24.P1", "L011357.A24_2.P1", "L011357.A26.P4", "L011357.A28_5.P1", "L011357.A28_8.P1", "L011357.A28_9.P1", "L011357.A29", "L011357.A26.P8", "L011357.A28_11"] }
-- 조건 9개는 위반 사실의 문장일 뿐, 위 Uid 의 Norm.violatedBy 와 연결되지 않음

/-- L011357.A64_2.P2 N2 · role=sanction_admin · to_class=agency · obj=과징금(money) · tgt=과징금(money)
    축(role/class)은 Lean 의미에 들어가지 않음 — 색인·검수용 메타데이터. -/
def A64_2.P2.N2 : Sanction :=
  { src := "L011357.A64_2.P2", penalty := "가중 과징금 부과",
    forViolationOf := ["L011357.A64_2.P1", "L011357.A64.P1"] }
-- 조건 3개는 위반 사실의 문장일 뿐, 위 Uid 의 Norm.violatedBy 와 연결되지 않음

/-- L011357.A64_2.P3 N3 · role=sanction_admin · to_class=agency · obj=과징금(money) · tgt=과징금(money)
    축(role/class)은 Lean 의미에 들어가지 않음 — 색인·검수용 메타데이터. -/
def A64_2.P3.N3 : Norm :=
  { src := "L011357.A64_2.P3"
    kind := .obligation
    subject := «보호위원회»
    cond := fun _ _ => True
    act := «위반행위와관련없는매출액을제외한매출액을기준으로과징금산정» }
-- refs (의미 연결 없음): L011357.A64_2.P1, L011357.A64_2.P2

/-- L011357.A64_2.P4 N4 · role=sanction_admin · to_class=agency · obj=과징금(money) · tgt=매출액(money)
    축(role/class)은 Lean 의미에 들어가지 않음 — 색인·검수용 메타데이터. -/
def A64_2.P4.N4 : Norm :=
  { src := "L011357.A64_2.P4"
    kind := .power
    subject := «보호위원회»
    cond := fun w x => «정당한사유없이매출액산정자료제출을거부하거나거짓자료를제출한경우» w x
    act := «전체매출액기준으로산정하되매출액을추정» }

/-- L011357.A64_2.P5.I1 N5 · role=sanction_admin · to_class=agency · obj=과징금(money) · tgt=과징금 고려 사항(record)
    축(role/class)은 Lean 의미에 들어가지 않음 — 색인·검수용 메타데이터. -/
def A64_2.P5.I1.N5 : Norm :=
  { src := "L011357.A64_2.P5.I1"
    kind := .obligation
    subject := «보호위원회»
    cond := fun w x => «과징금을부과하는경우» w x
    act := «과징금부과시위반행위의내용및정도을(를)고려» }

/-- L011357.A64_2.P5.I2 N6 · role=sanction_admin · to_class=agency · obj=과징금(money) · tgt=과징금 고려 사항(record)
    축(role/class)은 Lean 의미에 들어가지 않음 — 색인·검수용 메타데이터. -/
def A64_2.P5.I2.N6 : Norm :=
  { src := "L011357.A64_2.P5.I2"
    kind := .obligation
    subject := «보호위원회»
    cond := fun w x => «과징금을부과하는경우» w x
    act := «과징금부과시위반행위의기간및횟수을(를)고려» }

/-- L011357.A64_2.P5.I3 N7 · role=sanction_admin · to_class=agency · obj=과징금(money) · tgt=과징금 고려 사항(record)
    축(role/class)은 Lean 의미에 들어가지 않음 — 색인·검수용 메타데이터. -/
def A64_2.P5.I3.N7 : Norm :=
  { src := "L011357.A64_2.P5.I3"
    kind := .obligation
    subject := «보호위원회»
    cond := fun w x => «과징금을부과하는경우» w x
    act := «과징금부과시위반행위로인하여취득한이익의규모을(를)고려» }

/-- L011357.A64_2.P5.I4 N8 · role=sanction_admin · to_class=agency · obj=과징금(money) · tgt=과징금 고려 사항(record)
    축(role/class)은 Lean 의미에 들어가지 않음 — 색인·검수용 메타데이터. -/
def A64_2.P5.I4.N8 : Norm :=
  { src := "L011357.A64_2.P5.I4"
    kind := .obligation
    subject := «보호위원회»
    cond := fun w x => «과징금을부과하는경우» w x
    act := «과징금부과시암호화등안전성확보조치이행노력을(를)고려» }

/-- L011357.A64_2.P5.I5 N9 · role=sanction_admin · to_class=agency · obj=과징금(money) · tgt=과징금 고려 사항(record)
    축(role/class)은 Lean 의미에 들어가지 않음 — 색인·검수용 메타데이터. -/
def A64_2.P5.I5.N9 : Norm :=
  { src := "L011357.A64_2.P5.I5"
    kind := .obligation
    subject := «보호위원회»
    cond := fun w x => «과징금을부과하는경우» w x
    act := «과징금부과시개인정보가유출등이된경우위반행위와의관련성및유출등의_084a80» }

/-- L011357.A64_2.P5.I6 N10 · role=sanction_admin · to_class=agency · obj=과징금(money) · tgt=과징금 고려 사항(record)
    축(role/class)은 Lean 의미에 들어가지 않음 — 색인·검수용 메타데이터. -/
def A64_2.P5.I6.N10 : Norm :=
  { src := "L011357.A64_2.P5.I6"
    kind := .obligation
    subject := «보호위원회»
    cond := fun w x => «과징금을부과하는경우» w x
    act := «과징금부과시위반행위로인한피해의회복및피해확산방지조치의이행여부_07b852» }

/-- L011357.A64_2.P5.I7 N11 · role=sanction_admin · to_class=agency · obj=과징금(money) · tgt=과징금 고려 사항(record)
    축(role/class)은 Lean 의미에 들어가지 않음 — 색인·검수용 메타데이터. -/
def A64_2.P5.I7.N11 : Norm :=
  { src := "L011357.A64_2.P5.I7"
    kind := .obligation
    subject := «보호위원회»
    cond := fun w x => «과징금을부과하는경우» w x
    act := «과징금부과시개인정보처리자의업무형태및규모을(를)고려» }

/-- L011357.A64_2.P5.I8 N12 · role=sanction_admin · to_class=agency · obj=과징금(money) · tgt=과징금 고려 사항(record)
    축(role/class)은 Lean 의미에 들어가지 않음 — 색인·검수용 메타데이터. -/
def A64_2.P5.I8.N12 : Norm :=
  { src := "L011357.A64_2.P5.I8"
    kind := .obligation
    subject := «보호위원회»
    cond := fun w x => «과징금을부과하는경우» w x
    act := «과징금부과시개인정보처리자가처리하는개인정보의유형과정보주체에게_008fea» }

/-- L011357.A64_2.P5.I9 N13 · role=sanction_admin · to_class=agency · obj=과징금(money) · tgt=과징금 고려 사항(record)
    축(role/class)은 Lean 의미에 들어가지 않음 — 색인·검수용 메타데이터. -/
def A64_2.P5.I9.N13 : Norm :=
  { src := "L011357.A64_2.P5.I9"
    kind := .obligation
    subject := «보호위원회»
    cond := fun w x => «과징금을부과하는경우» w x
    act := «과징금부과시위반행위로인한정보주체의피해규모을(를)고려» }

/-- L011357.A64_2.P5.I10 N14 · role=sanction_admin · to_class=agency · obj=과징금(money) · tgt=과징금 고려 사항(record)
    축(role/class)은 Lean 의미에 들어가지 않음 — 색인·검수용 메타데이터. -/
def A64_2.P5.I10.N14 : Norm :=
  { src := "L011357.A64_2.P5.I10"
    kind := .obligation
    subject := «보호위원회»
    cond := fun w x => «과징금을부과하는경우» w x
    act := «과징금부과시개인정보보호인증,자율적인보호활동등개인정보보호를위_5603ce» }

/-- L011357.A64_2.P5.I11 N15 · role=sanction_admin · to_class=agency · obj=과징금(money) · tgt=과징금 고려 사항(record)
    축(role/class)은 Lean 의미에 들어가지 않음 — 색인·검수용 메타데이터. -/
def A64_2.P5.I11.N15 : Norm :=
  { src := "L011357.A64_2.P5.I11"
    kind := .obligation
    subject := «보호위원회»
    cond := fun w x => «과징금을부과하는경우» w x
    act := «과징금부과시보호위원회와의협조등위반행위를시정하기위한조치여부을_3ad5a7» }

/-- L011357.A64_2.P6 N16 · role=sanction_admin · to_class=agency · obj=과징금(money) · tgt=과징금(money)
    축(role/class)은 Lean 의미에 들어가지 않음 — 색인·검수용 메타데이터. -/
def A64_2.P6.N16 : Norm :=
  { src := "L011357.A64_2.P6"
    kind := .obligation
    subject := «보호위원회»
    cond := fun w x => «예산·인력등을투자·운영하는등대통령령으로정하는사유가있는경우» w x
    act := «과징금을감경»
    exc := fun w x => «고의또는중대한과실로위반행위를한경우» w x }

/-- L011357.A64_2.P7 N17 · role=sanction_admin · to_class=agency · obj=과징금(money) · tgt=과징금(money)
    축(role/class)은 Lean 의미에 들어가지 않음 — 색인·검수용 메타데이터. -/
def A64_2.P7.N17 : Norm :=
  { src := "L011357.A64_2.P7"
    kind := .power
    subject := «보호위원회»
    cond := fun w x => «지급불능ㆍ지급정지또는자본잠식등의사유로객관적으로과징금을낼능력_2562ae» w x ∨ «본인의행위가위법하지아니한것으로잘못인식할만한정당한사유가있는경_5ad9e3» w x ∨ «위반행위의내용ㆍ정도가경미하거나산정된과징금이소액인경우» w x ∨ «그밖에정보주체에게피해가발생하지아니하였거나경미한경우로서대통령_715ca5» w x
    act := «과징금을부과하지아니함» }

/-- L011357.A64_2.P8 N18 · role=delegation · to_class=rulemaker · obj=과징금(money) · tgt=산정기준·산정절차(money)
    축(role/class)은 Lean 의미에 들어가지 않음 — 색인·검수용 메타데이터. -/
def A64_2.P8.N18 : Delegated Pred :=
  { src := "L011357.A64_2.P8", instrument := "대통령령", what := "구체적인 산정기준과 산정절차" }

/-- L011357.A64_2.P9 N19 · role=sanction_admin · to_class=agency · obj=과징금(money) · tgt=가산금(money)
    축(role/class)은 Lean 의미에 들어가지 않음 — 색인·검수용 메타데이터. -/
def A64_2.P9.N19 : Norm :=
  { src := "L011357.A64_2.P9"
    kind := .obligation
    subject := «보호위원회»
    cond := fun w x => «납부기한까지내지아니하면» w x
    act := «미납과징금의연100분의6가산금징수» }

/-- L011357.A64_2.P9 N20 · role=sanction_admin · to_class=agency · obj=과징금(money) · tgt=가산금 징수 기간(money)
    축(role/class)은 Lean 의미에 들어가지 않음 — 색인·검수용 메타데이터. -/
def A64_2.P9.N20 : Norm :=
  { src := "L011357.A64_2.P9"
    kind := .prohibition
    subject := «보호위원회»
    cond := fun _ _ => True
    act := fun w x => «가산금징수기간이60개월을초과» w x ∧ OT.timely "60개월" "L011357.A64_2.P9" "가산금 징수 기간이 60개월을 초과" w x }

/-- L011357.A64_2.P10 N21 · role=sanction_admin · to_class=agency · obj=과징금(money) · tgt=독촉(measure)
    축(role/class)은 Lean 의미에 들어가지 않음 — 색인·검수용 메타데이터. -/
def A64_2.P10.N21 : Norm :=
  { src := "L011357.A64_2.P10"
    kind := .obligation
    subject := «보호위원회»
    cond := fun w x => «과징금을내야할자가납부기한까지내지아니한경우» w x
    act := «기간을정하여독촉» }

/-- L011357.A64_2.P10 N22 · role=sanction_admin · to_class=agency · obj=과징금(money) · tgt=과징금·가산금(money)
    축(role/class)은 Lean 의미에 들어가지 않음 — 색인·검수용 메타데이터. -/
def A64_2.P10.N22 : Norm :=
  { src := "L011357.A64_2.P10"
    kind := .obligation
    subject := «보호위원회»
    cond := fun w x => «독촉기간내에과징금과가산금을내지아니하면» w x
    act := «국세강제징수의예에따라징수» }
-- refs (의미 연결 없음): L011357.A64_2.P9

/-- L011357.A64_2.P11 N23 · role=sanction_admin · to_class=agency · obj=환급가산금(money) · tgt=환급가산금(money)
    축(role/class)은 Lean 의미에 들어가지 않음 — 색인·검수용 메타데이터. -/
def A64_2.P11.N23 : Norm :=
  { src := "L011357.A64_2.P11"
    kind := .obligation
    subject := «보호위원회»
    cond := fun w x => «법원의판결등의사유로과징금을환급하는경우» w x
    act := «환급가산금을지급» }

/-- L011357.A64_2.P12 N24 · role=sanction_admin · to_class=agency · obj=환급가산금(money) · tgt=환급가산금(money)
    축(role/class)은 Lean 의미에 들어가지 않음 — 색인·검수용 메타데이터. -/
def A64_2.P12.N24 : Norm :=
  { src := "L011357.A64_2.P12"
    kind := .obligation
    subject := «보호위원회»
    cond := fun _ _ => True
    act := «공제한나머지금액에대해서만환급가산금을계산하여지급»
    overrides := ["L011357.A64_2.P11"] }
-- refs (의미 연결 없음): L011357.A64_2.P11

/-! ## L011357.A69 -/
/-- L011357.A69.P1 N1 · role=sanction_criminal · to_class=official · obj=공무원 의제(rule) · tgt=공무원이 아닌 위원·직원(person)
    축(role/class)은 Lean 의미에 들어가지 않음 — 색인·검수용 메타데이터. -/
def A69.P1.N1 : Norm :=
  { src := "L011357.A69.P1"
    kind := .deeming
    subject := «보호위원회의공무원이아닌위원및직원»
    cond := fun _ _ => True
    act := «벌칙적용시공무원으로본다» }
-- refs (의미 연결 없음): L001692

/-- L011357.A69.P2 N2 · role=sanction_criminal · to_class=official · obj=공무원 의제(rule) · tgt=관계 기관의 임직원(person)
    축(role/class)은 Lean 의미에 들어가지 않음 — 색인·검수용 메타데이터. -/
def A69.P2.N2 : Norm :=
  { src := "L011357.A69.P2"
    kind := .deeming
    subject := «위탁업무에종사하는관계기관의임직원»
    cond := fun _ _ => True
    act := «형법제129조부터제132조까지적용시공무원으로본다» }
-- refs (의미 연결 없음): L001692.A129, L001692.A130, L001692.A131, L001692.A132

end L011357

namespace L011468

/-! ### primitives (원문 구절 그대로, 사람 검토 대상) -/
opaque «공공기관운영법제4조에따른공공기관» : Pred  -- 공공기관운영법 제4조에 따른 공공기관
opaque «지방공사와지방공단» : Pred  -- 지방공사와 지방공단
opaque «고시기준에해당하는공공기관» : Pred  -- 고시 기준에 해당하는 공공기관
opaque «기관» : Pred  -- 기관
opaque «개인정보보호수준평가대상기관» : Pred  -- 개인정보 보호수준 평가 대상 기관
opaque «보호위원회» : Pred  -- 보호위원회
opaque «평가시행전에평가계획을마련하여평가대상기관의장에게통보» : Pred  -- 평가 시행 전에 평가계획을 마련하여 평가대상기관의 장에게 통보
opaque «전문가를포함하여평가단을구성·운영» : Pred  -- 전문가를 포함하여 평가단을 구성·운영
opaque «다음각호의자료를제출하게함» : Pred  -- 다음 각 호의 자료를 제출하게 함
opaque «제출자료를기준으로평가하거나평가대상기관을방문하여평가» : Pred  -- 제출 자료를 기준으로 평가하거나 평가대상기관을 방문하여 평가
opaque «중앙행정기관의장등에게지원을요청» : Pred  -- 중앙행정기관의 장 등에게 지원을 요청
opaque «요청을받은중앙행정기관의장또는지방자치단체의장» : Pred  -- 요청을 받은 중앙행정기관의 장 또는 지방자치단체의 장
opaque «지원을하기위해노력» : Pred  -- 지원을 하기 위해 노력

/-! ## L011468.A13_2 -/
/-- 정의 L011468.A13_2.P1: 대통령령으로 정하는 기관(법 제11조의2제1항) -/
def «정의:대통령령으로정하는기관(법제11조의2제1항)» : Pred := fun w x => «기관» w x ∧ («공공기관운영법제4조에따른공공기관» w x ∨ «지방공사와지방공단» w x ∨ «고시기준에해당하는공공기관» w x)

/-- 정의 L011468.A13_2.P3: 평가대상기관 -/
def «정의:평가대상기관» : Pred := fun w x => «기관» w x ∧ («개인정보보호수준평가대상기관» w x)

/- L011468.A13_2.P1 N1 · role=definition · to_class=none · obj=평가대상기관(body) · tgt=평가대상 기관(body)
    축(role/class)은 Lean 의미에 들어가지 않음 — 색인·검수용 메타데이터. -/
-- TODO kind=definition: Core.lean 에 대응 구조 없음 (원문: )

/-- L011468.A13_2.P3 N2 · role=supervision · to_class=agency · obj=개인정보 보호수준 평가(measure) · tgt=평가계획(record)
    축(role/class)은 Lean 의미에 들어가지 않음 — 색인·검수용 메타데이터. -/
def A13_2.P3.N2 : Norm :=
  { src := "L011468.A13_2.P3"
    kind := .obligation
    subject := «보호위원회»
    cond := fun _ _ => True
    act := «평가시행전에평가계획을마련하여평가대상기관의장에게통보» }

/-- L011468.A13_2.P4 N3 · role=supervision · to_class=agency · obj=개인정보 보호수준 평가(measure) · tgt=평가단(body)
    축(role/class)은 Lean 의미에 들어가지 않음 — 색인·검수용 메타데이터. -/
def A13_2.P4.N3 : Norm :=
  { src := "L011468.A13_2.P4"
    kind := .power
    subject := «보호위원회»
    cond := fun _ _ => True
    act := «전문가를포함하여평가단을구성·운영» }

/-- L011468.A13_2.P5 N4 · role=supervision · to_class=agency · obj=개인정보 보호수준 평가(measure) · tgt=자료(record)
    축(role/class)은 Lean 의미에 들어가지 않음 — 색인·검수용 메타데이터. -/
def A13_2.P5.N4 : Norm :=
  { src := "L011468.A13_2.P5"
    kind := .power
    subject := «보호위원회»
    cond := fun _ _ => True
    act := «다음각호의자료를제출하게함» }
-- refs (의미 연결 없음): L011357.A11_2.P2

/-- L011468.A13_2.P6 N5 · role=supervision · to_class=agency · obj=개인정보 보호수준 평가(measure) · tgt=평가(measure)
    축(role/class)은 Lean 의미에 들어가지 않음 — 색인·검수용 메타데이터. -/
def A13_2.P6.N5 : Norm :=
  { src := "L011468.A13_2.P6"
    kind := .power
    subject := «보호위원회»
    cond := fun _ _ => True
    act := «제출자료를기준으로평가하거나평가대상기관을방문하여평가» }
-- refs (의미 연결 없음): L011468.A13_2.P5

/-- L011468.A13_2.P7 N6 · role=supervision · to_class=agency · obj=개인정보 보호수준 평가(measure) · tgt=지원(act)
    축(role/class)은 Lean 의미에 들어가지 않음 — 색인·검수용 메타데이터. -/
def A13_2.P7.N6 : Norm :=
  { src := "L011468.A13_2.P7"
    kind := .power
    subject := «보호위원회»
    cond := fun _ _ => True
    act := «중앙행정기관의장등에게지원을요청» }

/-- L011468.A13_2.P7 N7 · role=supervision · to_class=agency · obj=개인정보 보호수준 평가(measure) · tgt=지원(act)
    축(role/class)은 Lean 의미에 들어가지 않음 — 색인·검수용 메타데이터. -/
def A13_2.P7.N7 : Norm :=
  { src := "L011468.A13_2.P7"
    kind := .obligation
    subject := «요청을받은중앙행정기관의장또는지방자치단체의장»
    cond := fun _ _ => True
    act := «지원을하기위해노력» }

/-- L011468.A13_2.P8 N8 · role=delegation · to_class=rulemaker · obj=개인정보 보호수준 평가(measure) · tgt=평가 세부 사항(measure)
    축(role/class)은 Lean 의미에 들어가지 않음 — 색인·검수용 메타데이터. -/
def A13_2.P8.N8 : Delegated Pred :=
  { src := "L011468.A13_2.P8", instrument := "보호위원회", what := "평가에 관한 세부 사항을 정하여 고시" }

end L011468

end Lawlean.GoldMap
