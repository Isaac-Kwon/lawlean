-- SPDX-License-Identifier: Apache-2.0
import Lawlean.Core

set_option linter.unusedVariables false

/-! 자동 생성: scripts/gold_to_lean.py ← 2164aac7-w8_thinkoff.jsonl (model output). LLM 없이 기계적 변환, 생성 후 lake build 로 확인.
    문장마다 opaque 술어 하나 (얕은 변환): 형식은 맞지만 술어를 공유하지 않는다 — sym/SPEC.md 참고. -/

namespace Lawlean.QwenIR
open Lawlean

namespace L001242

/-! ### primitives (원문 구절 그대로, 사람 검토 대상) -/
opaque «-» : Pred  -- -
opaque «이법은국가나지방자치단체의손해배상의책임과배상절차를규정함을목적_61aa0f» : Pred  -- 이 법은 국가나 지방자치단체의 손해배상의 책임과 배상절차를 규정함을 목적으로 한다
opaque «국가배상을받을권리» : Pred  -- 국가배상을 받을 권리
opaque «양도하거나압류하지못한다» : Pred  -- 양도하거나 압류하지 못한다
opaque «「민법」에따른다» : Pred  -- 「민법」에 따른다
opaque «「민법」외의법률에다른규정이있을때» : Pred  -- 「민법」 외의 법률에 다른 규정이 있을 때
opaque «이법» : Pred  -- 이 법
opaque «외국인이피해자인경우해당국가와상호보증이있을때에만적용한다» : Pred  -- 외국인이 피해자인 경우 해당 국가와 상호 보증이 있을 때에만 적용한다
opaque «해당국가와상호보증이없는경우» : Pred  -- 해당 국가와 상호 보증이 없는 경우
opaque «외국인이피해자인경우» : Pred  -- 외국인이 피해자인 경우
opaque «배상심의회» : Pred  -- 배상심의회
opaque «이법에따른손해배상의소송» : Pred  -- 이 법에 따른 손해배상의 소송
opaque «배상심의회에배상신청을하지아니하고도제기할수있다» : Pred  -- 배상심의회에 배상신청을 하지 아니하고도 제기할 수 있다
opaque «손해배상액에서그이익에상당하는금액을빼야한다» : Pred  -- 손해배상액에서 그 이익에 상당하는 금액을 빼야 한다
opaque «피해자가손해를입은동시에이익을얻은경우» : Pred  -- 피해자가 손해를 입은 동시에 이익을 얻은 경우
opaque «한꺼번에신청하는경우에는중간이자를빼야한다» : Pred  -- 한꺼번에 신청하는 경우에는 중간이자를 빼야 한다
opaque «유족배상·장해배상·장래요양비등을한꺼번에신청하는경우» : Pred  -- 유족배상·장해배상·장래 요양비 등을 한꺼번에 신청하는 경우
opaque «국가나지방자치단체» : Pred  -- 국가나 지방자치단체
opaque «그손해를배상하여야한다» : Pred  -- 그 손해를 배상하여야 한다
opaque «도로·하천,그밖의공공의영조물의설치나관리에하자가있기때문에타인_3f28d7» : Pred  -- 도로·하천, 그 밖의 공공의 영조물의 설치나 관리에 하자가 있기 때문에 타인에게 손해를 발생하게 하였을 때
opaque «그자에게구상할수있다» : Pred  -- 그 자에게 구상할 수 있다
opaque «제1항을적용할때손해의원인에대하여책임을질자가따로있으면» : Pred  -- 제1항을 적용할 때 손해의 원인에 대하여 책임을 질 자가 따로 있으면
opaque «빈칸» : Pred  -- 
opaque «비용을부담하는자» : Pred  -- 비용을 부담하는 자
opaque «손해를배상하여야한다» : Pred  -- 손해를 배상하여야 한다
opaque «제2조·제3조및제5조에따라국가나지방자치단체가손해를배상할책임_237f50» : Pred  -- 제2조·제3조 및 제5조에 따라 국가나 지방자치단체가 손해를 배상할 책임이 있는 경우
opaque «공무원의선임·감독또는영조물의설치·관리를맡은자와비용부담자가동_0f49d7» : Pred  -- 공무원의 선임·감독 또는 영조물의 설치·관리를 맡은 자와 비용 부담자가 동일하지 아니하면
opaque «손해를배상한자» : Pred  -- 손해를 배상한 자
opaque «그손해를배상할책임이있는자에게구상할수있다» : Pred  -- 그 손해를 배상할 책임이 있는 자에게 구상할 수 있다
opaque «제1항의경우» : Pred  -- 제1항의 경우
opaque «국가나지방자치단체의공무원» : Pred  -- 국가나 지방자치단체의 공무원
opaque «공무를위탁받은사인» : Pred  -- 공무를 위탁받은 사인
opaque «배상책임주체의행위자» : Pred  -- 배상책임 주체의 행위자
opaque «이법에따라그손해를배상하여야한다» : Pred  -- 이 법에 따라 그 손해를 배상하여야 한다
opaque «군인·군무원·경찰공무원또는예비군대원이전투·훈련등직무집행과관_d738ae» : Pred  -- 군인·군무원·경찰공무원 또는 예비군대원이 전투·훈련 등 직무 집행과 관련하여 전사·순직하거나 공상을 입은 경우 본인이나 그 유
opaque «공무원(공무원또는공무를위탁받은사인)이직무를집행하면서고의또는_ccd34d» : Pred  -- 공무원(공무원 또는 공무를 위탁받은 사인)이 직무를 집행하면서 고의 또는 과실로 법령을 위반하여 타인에게 손해를 입히거나, 자
opaque «그공무원에게구상할수있다» : Pred  -- 그 공무원에게 구상할 수 있다
opaque «제1항본문의경우이고공무원에게고의또는중대한과실이있는경우» : Pred  -- 제1항 본문의 경우이고 공무원에게 고의 또는 중대한 과실이 있는 경우
opaque «전사하거나순직한군인·군무원·경찰공무원또는예비군대원의유족» : Pred  -- 전사하거나 순직한 군인·군무원·경찰공무원 또는 예비군대원의 유족
opaque «자신의정신적고통에대한위자료를청구할수있다» : Pred  -- 자신의 정신적 고통에 대한 위자료를 청구할 수 있다
opaque «본부심의회와특별심의회» : Pred  -- 본부심의회와 특별심의회
opaque «제13조제6항에따라지구심의회로부터송부받은사건을심의·처리» : Pred  -- 제13조제6항에 따라 지구심의회로부터 송부받은 사건을 심의·처리
opaque «제15조의2에따른재심신청사건을심의·처리» : Pred  -- 제15조의2에 따른 재심신청사건을 심의·처리
opaque «법령에따라그소관(본부심의회와특별심의회의소관)에속하는사항(그_e9a7c3» : Pred  -- 법령에 따라 그 소관(본부심의회와 특별심의회의 소관)에 속하는 사항(그 밖에)을 심의·처리
opaque «각지구심의회» : Pred  -- 각 지구심의회
opaque «그관할에속하는국가나지방자치단체에대한배상신청사건을심의·처리» : Pred  -- 그 관할에 속하는 국가나 지방자치단체에 대한 배상신청사건을 심의·처리
opaque «심의회» : Pred  -- 심의회
opaque «배상결정을하면그결정정본(決定正本)을신청인에게송달하여야한다» : Pred  -- 배상결정을 하면 그 결정정본(決定正本)을 신청인에게 송달하여야 한다
opaque «배상금을지급받으려는자» : Pred  -- 배상금을 지급받으려는 자
opaque «배상신청을하여야한다» : Pred  -- 배상신청을 하여야 한다
opaque «그주소지ㆍ소재지또는배상원인발생지를관할하는» : Pred  -- 그 주소지ㆍ소재지 또는 배상원인 발생지를 관할하는
opaque «공무원의소속기관의장» : Pred  -- 공무원의 소속 기관의 장
opaque «피해자나유족을위하여제1항의신청을권장하여야한다» : Pred  -- 피해자나 유족을 위하여 제1항의 신청을 권장하여야 한다
opaque «심의회의위원장» : Pred  -- 심의회의 위원장
opaque «상당한기간을정하여보정을요구하여야한다» : Pred  -- 상당한 기간을 정하여 보정을 요구하여야 한다
opaque «배상신청이부적법하지만보정할수있다고인정하는경우» : Pred  -- 배상신청이 부적법하지만 보정할 수 있다고 인정하는 경우
opaque «처음부터적법하게배상신청을한것으로본다» : Pred  -- 처음부터 적법하게 배상신청을 한 것으로 본다
opaque «제3항에따른보정을하였을때» : Pred  -- 제3항에 따른 보정을 하였을 때
opaque «배상결정기간에산입하지아니한다» : Pred  -- 배상결정 기간에 산입하지 아니한다
opaque «배상결정을받은신청인» : Pred  -- 배상결정을 받은 신청인
opaque «지체없이그결정(배상결정)에대한동의서를첨부하여국가나지방자치단_f22b0c» : Pred  -- 지체 없이 그 결정(배상결정)에 대한 동의서를 첨부하여 국가나 지방자치단체에 배상금 지급을 청구
opaque «배상결정을받은신청인이배상금지급을청구하지아니하거나지방자치단체_de9b23» : Pred  -- 배상결정을 받은 신청인이 배상금 지급을 청구하지 아니하거나 지방자치단체가 대통령령으로 정하는 기간 내에 배상금을 지급하지 아니
opaque «배상결정을받은신청인이배상금지급을청구하지아니하면» : Pred  -- 배상결정을 받은 신청인이 배상금 지급을 청구하지 아니하면
opaque «지방자치단체가대통령령으로정하는기간내에배상금을지급하지아니하면» : Pred  -- 지방자치단체가 대통령령으로 정하는 기간 내에 배상금을 지급하지 아니하면
opaque «배상신청사건을심의하기위하여법무부에본부심의회를둔다» : Pred  -- 배상신청사건을 심의하기 위하여 법무부에 본부심의회를 둔다
opaque «군인이나군무원이타인에게입힌손해에대한배상신청사건을심의하기위하_b31172» : Pred  -- 군인이나 군무원이 타인에게 입힌 손해에 대한 배상신청사건을 심의하기 위하여 국방부에 특별심의회를 둔다
opaque «대통령령으로정하는바에따라지구심의회를둔다» : Pred  -- 대통령령으로 정하는 바에 따라 지구심의회를 둔다
opaque «본부심의회와특별심의회와지구심의회» : Pred  -- 본부심의회와 특별심의회와 지구심의회
opaque «법무부장관의지휘를받아야한다» : Pred  -- 법무부장관의 지휘를 받아야 한다
opaque «각심의회에는위원장을둔다» : Pred  -- 각 심의회에는 위원장을 둔다
opaque «위원장» : Pred  -- 위원장
opaque «심의회의업무를총괄하고» : Pred  -- 심의회의 업무를 총괄하고
opaque «심의회를대표한다» : Pred  -- 심의회를 대표한다
opaque «공무원이아닌위원» : Pred  -- 공무원이 아닌 위원
opaque «형법제127조및제129조부터제132조까지의규정을적용할때에는_4bd65a» : Pred  -- 형법 제127조 및 제129조부터 제132조까지의 규정을 적용할 때에는 공무원으로 본다
opaque «배상신청이기각또는각하된신청인» : Pred  -- 배상신청이 기각 또는 각하된 신청인
opaque «그심의회를거쳐본부심의회나특별심의회에재심을신청할수있다» : Pred  -- 그 심의회를 거쳐 본부심의회나 특별심의회에 재심을 신청할 수 있다
opaque «배상신청이기각(일부기각된경우를포함한다)또는각하된» : Pred  -- 배상신청이 기각(일부기각된 경우를 포함한다) 또는 각하된
opaque «재심신청을받은지구심의회» : Pred  -- 재심신청을 받은 지구심의회
opaque «배상신청기록일체를본부심의회나특별심의회에송부하여야한다» : Pred  -- 배상신청기록 일체를 본부심의회나 특별심의회에 송부하여야 한다
opaque «본부심의회나특별심의회» : Pred  -- 본부심의회나 특별심의회
opaque «제1항의신청에대하여심의를거쳐4주일이내에다시배상결정을하여야한_e3d89d» : Pred  -- 제1항의 신청에 대하여 심의를 거쳐 4주일 이내에 다시 배상결정을 하여야 한다
opaque «제1항의신청에대하여» : Pred  -- 제1항의 신청에 대하여
opaque «배상신청을각하한지구심의회의결정이법령에위반되면사건을그지구심의_1b82d0» : Pred  -- 배상신청을 각하한 지구심의회의 결정이 법령에 위반되면 사건을 그 지구심의회에 환송할 수 있다
opaque «배상신청을각하한지구심의회의결정이법령에위반되면» : Pred  -- 배상신청을 각하한 지구심의회의 결정이 법령에 위반되면
opaque «배상신청이각하된신청인이잘못된부분을보정하여재심신청을하면사건을_3eac32» : Pred  -- 배상신청이 각하된 신청인이 잘못된 부분을 보정하여 재심신청을 하면 사건을 해당 지구심의회에 환송할 수 있다
opaque «배상신청이각하된신청인이잘못된부분을보정하여재심신청을하면» : Pred  -- 배상신청이 각하된 신청인이 잘못된 부분을 보정하여 재심신청을 하면
opaque «국가·지방자치단체» : Pred  -- 국가·지방자치단체
opaque «유족배상» : Pred  -- 유족배상
opaque «타인을사망하게한경우» : Pred  -- 타인을 사망하게 한 경우
opaque «장례비배상» : Pred  -- 장례비 배상
opaque «요양비배상» : Pred  -- 요양비 배상
opaque «타인의신체에해를입힌경우» : Pred  -- 타인의 신체에 해를 입힌 경우
opaque «휴업배상» : Pred  -- 휴업배상
opaque «요양으로인하여수입에손실이있는경우» : Pred  -- 요양으로 인하여 수입에 손실이 있는 경우
opaque «장해배상» : Pred  -- 장해배상
opaque «피해자가완치후신체에장해가있는경우» : Pred  -- 피해자가 완치 후 신체에 장해가 있는 경우
opaque «교환가액·수리비배상» : Pred  -- 교환가액·수리비 배상
opaque «타인의물건을멸실·훼손한경우» : Pred  -- 타인의 물건을 멸실·훼손한 경우
opaque «수리로인하여수입에손실이있는경우» : Pred  -- 수리로 인하여 수입에 손실이 있는 경우
opaque «배상» : Pred  -- 배상
opaque «불법행위와상당한인과관계가있는범위» : Pred  -- 불법행위와 상당한 인과관계가 있는 범위
opaque «정신적고통에대한위자료를배상» : Pred  -- 정신적 고통에 대한 위자료를 배상
opaque «사망하거나신체의해를입은피해자의직계존속·직계비속및배우자» : Pred  -- 사망하거나 신체의 해를 입은 피해자의 직계존속·직계비속 및 배우자
opaque «신체의해나그밖의해를입은피해자» : Pred  -- 신체의 해나 그 밖의 해를 입은 피해자
opaque «증명이나그밖의공신력있는증명에의함» : Pred  -- 증명이나 그 밖의 공신력 있는 증명에 의함
opaque «대통령령으로정하는바에따름» : Pred  -- 대통령령으로 정하는 바에 따름
opaque «이를증명할수없을때» : Pred  -- 이를 증명할 수 없을 때
opaque «지구심의회» : Pred  -- 지구심의회
opaque «배상신청을받으면지체없이증거조사후심의를거쳐4주일이내에배상결정_4f6133» : Pred  -- 배상신청을 받으면 지체 없이 증거조사 후 심의를 거쳐 4주일 이내에 배상결정을 하여야 한다
opaque «배상신청을받으면» : Pred  -- 배상신청을 받으면
opaque «긴급한사유가있다고인정할때에는장례비·요양비및수리비의일부를사전_238a23» : Pred  -- 긴급한 사유가 있다고 인정할 때에는 장례비·요양비 및 수리비의 일부를 사전에 지급하도록 결정할 수 있다
opaque «긴급한사유가있다고인정할때» : Pred  -- 긴급한 사유가 있다고 인정할 때
opaque «배상결정후배상금을지급할때에그금액(사전지급금액)을빼야한다» : Pred  -- 배상결정 후 배상금을 지급할 때에 그 금액(사전 지급 금액)을 빼야 한다
opaque «사전지급을한경우» : Pred  -- 사전 지급을 한 경우
opaque «지구심의회위원장» : Pred  -- 지구심의회 위원장
opaque «직권으로사전지급을결정할수있다» : Pred  -- 직권으로 사전 지급을 결정할 수 있다
opaque «회의를소집할시간적여유가없거나그밖의부득이한사유가있으면» : Pred  -- 회의를 소집할 시간적 여유가 없거나 그 밖의 부득이한 사유가 있으면
opaque «지구심의회에그사실(직권사전지급결정사실)을보고하고» : Pred  -- 지구심의회에 그 사실(직권 사전 지급 결정 사실)을 보고하고
opaque «이경우(사전지급을한경우)» : Pred  -- 이 경우(사전 지급을 한 경우)
opaque «추인(追認)을받아야하며» : Pred  -- 추인(追認)을 받아야 하며
opaque «그결정(직권사전지급결정)» : Pred  -- 그 결정(직권 사전 지급 결정)
opaque «지구심의회추인을받지못하면효력을잃는다» : Pred  -- 지구심의회 추인을 받지 못하면 효력을 잃는다
opaque «지구심의회추인을받지못하면» : Pred  -- 지구심의회 추인을 받지 못하면
opaque «제3조와제3조의2의기준에따라배상금지급을심의·결정하여야한다» : Pred  -- 제3조와 제3조의2의 기준에 따라 배상금 지급을 심의·결정하여야 한다
opaque «사건이각호에해당하면지체없이사건기록에심의결과를첨부하여본부심의_431701» : Pred  -- 사건이 각 호에 해당하면 지체 없이 사건기록에 심의 결과를 첨부하여 본부심의회나 특별심의회에 송부하여야 한다
opaque «사건기록을송부받으면4주일이내에배상결정을하여야한다» : Pred  -- 사건기록을 송부받으면 4주일 이내에 배상결정을 하여야 한다
opaque «제6항에따라사건기록을송부받으면» : Pred  -- 제6항에 따라 사건기록을 송부받으면
opaque «각호에해당하면배상신청을각하한다» : Pred  -- 각 호에 해당하면 배상신청을 각하한다
opaque «기각결정을받은신청인이중요한증거가새로발견되었음을소명하는경우» : Pred  -- 기각결정을 받은 신청인이 중요한 증거가 새로 발견되었음을 소명하는 경우

/-! ## L001242.A1 -/
/-- L001242.A1 N1 · role=purpose · to_class=none · obj=국가나 지방자치단체의 손해배상의 책임과 배상절차(rule) · tgt=-(rule)
    축(role/class)은 Lean 의미에 들어가지 않음 — 색인·검수용 메타데이터. -/
def A1.N1 : Norm :=
  { src := "L001242.A1"
    kind := .declaration
    subject := «-»
    cond := fun _ _ => True
    act := «이법은국가나지방자치단체의손해배상의책임과배상절차를규정함을목적_61aa0f» }

/-! ## L001242.A4 -/
/-- L001242.A4 N1 · role=conduct · to_class=none · obj=국가배상을 받을 권리(right) · tgt=국가배상을 받을 권리(right)
    축(role/class)은 Lean 의미에 들어가지 않음 — 색인·검수용 메타데이터. -/
def A4.N1 : Norm :=
  { src := "L001242.A4"
    kind := .prohibition
    subject := «국가배상을받을권리»
    cond := fun _ _ => True
    act := «양도하거나압류하지못한다» }

/-! ## L001242.A8 -/
/-- L001242.A8 N1 · role=scope · to_class=none · obj=국가나 지방자치단체의 손해배상 책임(money) · tgt=「민법」(rule)
    축(role/class)은 Lean 의미에 들어가지 않음 — 색인·검수용 메타데이터. -/
def A8.N1 : Norm :=
  { src := "L001242.A8"
    kind := .declaration
    subject := «-»
    cond := fun _ _ => True
    act := «「민법」에따른다»
    exc := fun w x => «「민법」외의법률에다른규정이있을때» w x }
-- refs (의미 연결 없음): L001706

/-! ## L001242.A7 -/
/-- L001242.A7 N1 · role=scope · to_class=none · obj=외국인(personal_data) · tgt=이 법(rule)
    축(role/class)은 Lean 의미에 들어가지 않음 — 색인·검수용 메타데이터. -/
def A7.N1 : Norm :=
  { src := "L001242.A7"
    kind := .constitutive
    subject := «이법»
    cond := fun w x => «외국인이피해자인경우» w x
    act := «외국인이피해자인경우해당국가와상호보증이있을때에만적용한다»
    exc := fun w x => «해당국가와상호보증이없는경우» w x }

/-! ## L001242.A9 -/
/-- 정의 L001242.A9: 심의회 -/
def «정의:심의회» : Pred := fun w x => «배상심의회» w x ∧ (True)

/-- L001242.A9 N1 · role=scope · to_class=none · obj=소송(proceeding) · tgt=소송(proceeding)
    축(role/class)은 Lean 의미에 들어가지 않음 — 색인·검수용 메타데이터. -/
def A9.N1 : Norm :=
  { src := "L001242.A9"
    kind := .permission
    subject := «이법에따른손해배상의소송»
    cond := fun _ _ => True
    act := «배상심의회에배상신청을하지아니하고도제기할수있다» }
-- refs (의미 연결 없음): L001242.A9

/-! ## L001242.A3_2 -/
/-- L001242.A3_2.P1 N1 · role=liability · to_class=none · obj=손해배상액(money) · tgt=이익에 상당하는 금액(money)
    축(role/class)은 Lean 의미에 들어가지 않음 — 색인·검수용 메타데이터. -/
def A3_2.P1.N1 : Norm :=
  { src := "L001242.A3_2.P1"
    kind := .obligation
    subject := «-»
    cond := fun w x => «피해자가손해를입은동시에이익을얻은경우» w x
    act := «손해배상액에서그이익에상당하는금액을빼야한다» }
-- refs (의미 연결 없음): L001242.A2.P1

/-- L001242.A3_2.P2 N2 · role=liability · to_class=none · obj=유족배상·장해배상·장래 요양비 등(money) · tgt=중간이자(money)
    축(role/class)은 Lean 의미에 들어가지 않음 — 색인·검수용 메타데이터. -/
def A3_2.P2.N2 : Norm :=
  { src := "L001242.A3_2.P2"
    kind := .obligation
    subject := «-»
    cond := fun w x => «유족배상·장해배상·장래요양비등을한꺼번에신청하는경우» w x
    act := «한꺼번에신청하는경우에는중간이자를빼야한다» }
-- refs (의미 연결 없음): L001242.A3.P1, L001242.A3.P2

/-- L001242.A3_2.P3 N3 · role=delegation · to_class=rulemaker · obj=중간이자를 빼는 방식(proceeding) · tgt=중간이자를 빼는 방식(proceeding)
    축(role/class)은 Lean 의미에 들어가지 않음 — 색인·검수용 메타데이터. -/
def A3_2.P3.N3 : Delegated Pred :=
  { src := "L001242.A3_2.P3", instrument := "대통령", what := "중간이자를 빼는 방식은 대통령령으로 정한다" }

/-! ## L001242.A5 -/
/-- L001242.A5.P1 N1 · role=liability · to_class=state · obj=공공의 영조물의 설치·관리 하자(act) · tgt=그 손해(타인에게 발생한 손해)(money)
    축(role/class)은 Lean 의미에 들어가지 않음 — 색인·검수용 메타데이터. -/
def A5.P1.N1 : Norm :=
  { src := "L001242.A5.P1"
    kind := .obligation
    subject := «국가나지방자치단체»
    cond := fun w x => «도로·하천,그밖의공공의영조물의설치나관리에하자가있기때문에타인_3f28d7» w x
    act := «그손해를배상하여야한다» }
-- refs (의미 연결 없음): L001242.A2.P1, L001242.A3, L001242.A3_2

/- L001242.A5.P1 N2 · role=scope · to_class=none · obj=제2조제1항 단서, 제3조 및 제3조의2(rule) · tgt=제2조제1항 단서, 제3조 및 제3조의2(rule)
    축(role/class)은 Lean 의미에 들어가지 않음 — 색인·검수용 메타데이터. -/
-- TODO kind=mutatis: Core.lean 에 대응 구조 없음 (원문: 제2조제1항 단서, 제3조 및 제3조의2를 준용한다)

/-- L001242.A5.P2 N3 · role=liability · to_class=state · obj=손해의 원인에 대하여 책임을 질 자에 대한 구상(money) · tgt=그 자(손해의 원인에 대하여 책임을 질 자)(money)
    축(role/class)은 Lean 의미에 들어가지 않음 — 색인·검수용 메타데이터. -/
def A5.P2.N3 : Norm :=
  { src := "L001242.A5.P2"
    kind := .permission
    subject := «국가나지방자치단체»
    cond := fun w x => «제1항을적용할때손해의원인에대하여책임을질자가따로있으면» w x
    act := «그자에게구상할수있다» }
-- refs (의미 연결 없음): L001242.A5.P1

/-! ## L001242.A6 -/
/-- 정의 L001242.A6.P1: 공무원 -/
def «정의:공무원» : Pred := fun w x => «빈칸» w x ∧ (True)

/-- L001242.A6.P1 N1 · role=liability · to_class=mixed · obj=손해(money) · tgt=손해(money)
    축(role/class)은 Lean 의미에 들어가지 않음 — 색인·검수용 메타데이터. -/
def A6.P1.N1 : Norm :=
  { src := "L001242.A6.P1"
    kind := .obligation
    subject := «비용을부담하는자»
    cond := fun w x => «제2조·제3조및제5조에따라국가나지방자치단체가손해를배상할책임_237f50» w x ∧ «공무원의선임·감독또는영조물의설치·관리를맡은자와비용부담자가동_0f49d7» w x
    act := «손해를배상하여야한다» }
-- refs (의미 연결 없음): L001242.A2, L001242.A3, L001242.A5

/-- L001242.A6.P2 N2 · role=liability · to_class=mixed · obj=손해(money) · tgt=배상할 책임이 있는 자(person)
    축(role/class)은 Lean 의미에 들어가지 않음 — 색인·검수용 메타데이터. -/
def A6.P2.N2 : Norm :=
  { src := "L001242.A6.P2"
    kind := .permission
    subject := «손해를배상한자»
    cond := fun w x => «제1항의경우» w x
    act := «그손해를배상할책임이있는자에게구상할수있다» }
-- refs (의미 연결 없음): L001242.A6.P1

/-! ## L001242.A2 -/
/-- 정의 L001242.A2.P1: 공무원 -/
def «정의:공무원'» : Pred := fun w x => «배상책임주체의행위자» w x ∧ («국가나지방자치단체의공무원» w x ∧ «공무를위탁받은사인» w x)

/-- L001242.A2.P1 N1 · role=liability · to_class=state · obj=손해(money) · tgt=손해(money)
    축(role/class)은 Lean 의미에 들어가지 않음 — 색인·검수용 메타데이터. -/
def A2.P1.N1 : Norm :=
  { src := "L001242.A2.P1"
    kind := .obligation
    subject := «국가나지방자치단체»
    cond := fun w x => «공무원(공무원또는공무를위탁받은사인)이직무를집행하면서고의또는_ccd34d» w x
    act := «이법에따라그손해를배상하여야한다»
    exc := fun w x => «군인·군무원·경찰공무원또는예비군대원이전투·훈련등직무집행과관_d738ae» w x }
-- refs (의미 연결 없음): L001746, L001706

/-- L001242.A2.P2 N2 · role=liability · to_class=state · obj=구상(money) · tgt=그 공무원(person)
    축(role/class)은 Lean 의미에 들어가지 않음 — 색인·검수용 메타데이터. -/
def A2.P2.N2 : Norm :=
  { src := "L001242.A2.P2"
    kind := .permission
    subject := «국가나지방자치단체»
    cond := fun w x => «제1항본문의경우이고공무원에게고의또는중대한과실이있는경우» w x
    act := «그공무원에게구상할수있다» }

/-- L001242.A2.P3 N3 · role=entitlement · to_class=individual · obj=위자료(money) · tgt=위자료(money)
    축(role/class)은 Lean 의미에 들어가지 않음 — 색인·검수용 메타데이터. -/
def A2.P3.N3 : Norm :=
  { src := "L001242.A2.P3"
    kind := .permission
    subject := «전사하거나순직한군인·군무원·경찰공무원또는예비군대원의유족»
    cond := fun _ _ => True
    act := «자신의정신적고통에대한위자료를청구할수있다»
    overrides := ["L001242.A2.P1"] }

/-! ## L001242.A11 -/
/-- L001242.A11.P1.I1 N1 · role=competence · to_class=agency · obj=사건(proceeding) · tgt=사건(proceeding)
    축(role/class)은 Lean 의미에 들어가지 않음 — 색인·검수용 메타데이터. -/
def A11.P1.I1.N1 : Norm :=
  { src := "L001242.A11.P1.I1"
    kind := .power
    subject := «본부심의회와특별심의회»
    cond := fun _ _ => True
    act := «제13조제6항에따라지구심의회로부터송부받은사건을심의·처리» }
-- refs (의미 연결 없음): L001242.A13.P6

/-- L001242.A11.P1.I2 N2 · role=competence · to_class=agency · obj=재심신청사건(proceeding) · tgt=재심신청사건(proceeding)
    축(role/class)은 Lean 의미에 들어가지 않음 — 색인·검수용 메타데이터. -/
def A11.P1.I2.N2 : Norm :=
  { src := "L001242.A11.P1.I2"
    kind := .power
    subject := «본부심의회와특별심의회»
    cond := fun _ _ => True
    act := «제15조의2에따른재심신청사건을심의·처리» }
-- refs (의미 연결 없음): L001242.A15_2

/-- L001242.A11.P1.I3 N3 · role=competence · to_class=agency · obj=사항(proceeding) · tgt=사항(proceeding)
    축(role/class)은 Lean 의미에 들어가지 않음 — 색인·검수용 메타데이터. -/
def A11.P1.I3.N3 : Norm :=
  { src := "L001242.A11.P1.I3"
    kind := .power
    subject := «본부심의회와특별심의회»
    cond := fun _ _ => True
    act := «법령에따라그소관(본부심의회와특별심의회의소관)에속하는사항(그_e9a7c3» }

/-- L001242.A11.P2 N4 · role=competence · to_class=agency · obj=배상신청사건(proceeding) · tgt=배상신청사건(proceeding)
    축(role/class)은 Lean 의미에 들어가지 않음 — 색인·검수용 메타데이터. -/
def A11.P2.N4 : Norm :=
  { src := "L001242.A11.P2"
    kind := .power
    subject := «각지구심의회»
    cond := fun _ _ => True
    act := «그관할에속하는국가나지방자치단체에대한배상신청사건을심의·처리» }

/-! ## L001242.A14 -/
/-- L001242.A14.P1 N1 · role=procedure · to_class=agency · obj=배상결정(proceeding) · tgt=결정정본(決定正本)(record)
    축(role/class)은 Lean 의미에 들어가지 않음 — 색인·검수용 메타데이터. -/
def A14.P1.N1 : Norm :=
  { src := "L001242.A14.P1"
    kind := .obligation
    subject := «심의회»
    cond := fun _ _ => True
    act := fun w x => «배상결정을하면그결정정본(決定正本)을신청인에게송달하여야한다» w x ∧ OT.timely "한 날부터 1주일 이내" "L001242.A14.P1" "배상결정을 하면 그 결정정본(決定正本)을 신청인에게 송" w x }

/- L001242.A14.P2 N2 · role=procedure · to_class=none · obj=송달(proceeding) · tgt=「민사소송법」의 송달에 관한 규정(rule)
    축(role/class)은 Lean 의미에 들어가지 않음 — 색인·검수용 메타데이터. -/
-- TODO kind=mutatis: Core.lean 에 대응 구조 없음 (원문: 제1항의 송달에 관하여는 「민사소송법」의 송달에 관한 규정을 준용한다)

/-! ## L001242.A12 -/
/-- 정의 L001242.A12.P2: 공무원 -/
def «정의:공무원''» : Pred := fun w x => «빈칸» w x ∧ (True)

/-- 정의 L001242.A12.P2: 유족 -/
def «정의:유족» : Pred := fun w x => «빈칸» w x ∧ (True)

/-- 정의 L001242.A12.P3: 심의회 -/
def «정의:심의회'» : Pred := fun w x => «빈칸» w x ∧ (True)

/-- L001242.A12.P1 N1 · role=procedure · to_class=individual · obj=배상신청(proceeding) · tgt=배상신청(proceeding)
    축(role/class)은 Lean 의미에 들어가지 않음 — 색인·검수용 메타데이터. -/
def A12.P1.N1 : Norm :=
  { src := "L001242.A12.P1"
    kind := .obligation
    subject := «배상금을지급받으려는자»
    cond := fun w x => «그주소지ㆍ소재지또는배상원인발생지를관할하는» w x
    act := «배상신청을하여야한다» }

/-- L001242.A12.P2 N2 · role=procedure · to_class=agency · obj=배상신청(proceeding) · tgt=제1항의 신청(proceeding)
    축(role/class)은 Lean 의미에 들어가지 않음 — 색인·검수용 메타데이터. -/
def A12.P2.N2 : Norm :=
  { src := "L001242.A12.P2"
    kind := .obligation
    subject := «공무원의소속기관의장»
    cond := fun _ _ => True
    act := «피해자나유족을위하여제1항의신청을권장하여야한다» }
-- refs (의미 연결 없음): L001242.A12.P1

/-- L001242.A12.P3 N3 · role=procedure · to_class=agency · obj=배상신청의 보정(proceeding) · tgt=보정(proceeding)
    축(role/class)은 Lean 의미에 들어가지 않음 — 색인·검수용 메타데이터. -/
def A12.P3.N3 : Norm :=
  { src := "L001242.A12.P3"
    kind := .obligation
    subject := «심의회의위원장»
    cond := fun w x => «배상신청이부적법하지만보정할수있다고인정하는경우» w x
    act := «상당한기간을정하여보정을요구하여야한다» }

/-- L001242.A12.P4 N4 · role=procedure · to_class=none · obj=배상신청(proceeding) · tgt=배상신청(proceeding)
    축(role/class)은 Lean 의미에 들어가지 않음 — 색인·검수용 메타데이터. -/
def A12.P4.N4 : Norm :=
  { src := "L001242.A12.P4"
    kind := .deeming
    subject := «-»
    cond := fun w x => «제3항에따른보정을하였을때» w x
    act := «처음부터적법하게배상신청을한것으로본다» }
-- refs (의미 연결 없음): L001242.A12.P3

/-- L001242.A12.P5 N5 · role=procedure · to_class=none · obj=보정기간(proceeding) · tgt=배상결정 기간(proceeding)
    축(role/class)은 Lean 의미에 들어가지 않음 — 색인·검수용 메타데이터. -/
def A12.P5.N5 : Norm :=
  { src := "L001242.A12.P5"
    kind := .constitutive
    subject := «-»
    cond := fun _ _ => True
    act := «배상결정기간에산입하지아니한다» }
-- refs (의미 연결 없음): L001242.A12.P3, L001242.A13.P1

/-! ## L001242.A15 -/
/-- L001242.A15.P1 N1 · role=procedure · to_class=individual · obj=배상금 지급 청구(proceeding) · tgt=배상금(money)
    축(role/class)은 Lean 의미에 들어가지 않음 — 색인·검수용 메타데이터. -/
def A15.P1.N1 : Norm :=
  { src := "L001242.A15.P1"
    kind := .obligation
    subject := «배상결정을받은신청인»
    cond := fun _ _ => True
    act := fun w x => «지체없이그결정(배상결정)에대한동의서를첨부하여국가나지방자치단_f22b0c» w x ∧ OT.timely "지체 없이" "L001242.A15.P1" "지체 없이 그 결정(배상결정)에 대한 동의서를 첨부하여" w x }

/-- L001242.A15.P2 N2 · role=delegation · to_class=rulemaker · obj=배상금 지급(proceeding) · tgt=배상금 지급에 관한 절차, 지급기관, 지급시기, 그 밖에 필요한 사항(proceeding)
    축(role/class)은 Lean 의미에 들어가지 않음 — 색인·검수용 메타데이터. -/
def A15.P2.N2 : Delegated Pred :=
  { src := "L001242.A15.P2", instrument := "-", what := "배상금 지급에 관한 절차, 지급기관, 지급시기, 그 밖에 필요한 사항을 정한다" }

/-- L001242.A15.P3 N3 · role=procedure · to_class=none · obj=배상결정(proceeding) · tgt=배상결정(proceeding)
    축(role/class)은 Lean 의미에 들어가지 않음 — 색인·검수용 메타데이터. -/
def A15.P3.N3 : Norm :=
  { src := "L001242.A15.P3"
    kind := .deeming
    subject := «-»
    cond := fun w x => «배상결정을받은신청인이배상금지급을청구하지아니하면» w x ∨ «지방자치단체가대통령령으로정하는기간내에배상금을지급하지아니하면» w x
    act := fun w x => «배상결정을받은신청인이배상금지급을청구하지아니하거나지방자치단체_de9b23» w x ∧ OT.timely "대통령령으로 정하는 기간 내" "L001242.A15.P3" "배상결정을 받은 신청인이 배상금 지급을 청구하지 아니하" w x }

/-! ## L001242.A10 -/
/-- L001242.A10.P1 N1 · role=establishment · to_class=none · obj=배상심의회(body) · tgt=본부심의회(body)
    축(role/class)은 Lean 의미에 들어가지 않음 — 색인·검수용 메타데이터. -/
def A10.P1.N1 : Norm :=
  { src := "L001242.A10.P1"
    kind := .constitutive
    subject := «-»
    cond := fun _ _ => True
    act := «배상신청사건을심의하기위하여법무부에본부심의회를둔다»
    exc := fun w x => «군인이나군무원이타인에게입힌손해에대한배상신청사건을심의하기위하_b31172» w x }

/-- L001242.A10.P2 N2 · role=establishment · to_class=none · obj=배상심의회(body) · tgt=지구심의회(body)
    축(role/class)은 Lean 의미에 들어가지 않음 — 색인·검수용 메타데이터. -/
def A10.P2.N2 : Norm :=
  { src := "L001242.A10.P2"
    kind := .constitutive
    subject := «-»
    cond := fun _ _ => True
    act := «대통령령으로정하는바에따라지구심의회를둔다» }

/-- L001242.A10.P3 N3 · role=composition · to_class=designated · obj=배상심의회(body) · tgt=법무부장관(body)
    축(role/class)은 Lean 의미에 들어가지 않음 — 색인·검수용 메타데이터. -/
def A10.P3.N3 : Norm :=
  { src := "L001242.A10.P3"
    kind := .obligation
    subject := «본부심의회와특별심의회와지구심의회»
    cond := fun _ _ => True
    act := «법무부장관의지휘를받아야한다» }

/-- L001242.A10.P4 N4 · role=composition · to_class=none · obj=심의회(body) · tgt=위원장(person)
    축(role/class)은 Lean 의미에 들어가지 않음 — 색인·검수용 메타데이터. -/
def A10.P4.N4 : Norm :=
  { src := "L001242.A10.P4"
    kind := .constitutive
    subject := «-»
    cond := fun _ _ => True
    act := «각심의회에는위원장을둔다» }

/-- L001242.A10.P4 N5 · role=competence · to_class=designated · obj=심의회의 업무(act) · tgt=심의회의 업무(act)
    축(role/class)은 Lean 의미에 들어가지 않음 — 색인·검수용 메타데이터. -/
def A10.P4.N5 : Norm :=
  { src := "L001242.A10.P4"
    kind := .power
    subject := «위원장»
    cond := fun _ _ => True
    act := «심의회의업무를총괄하고» }

/-- L001242.A10.P4 N6 · role=competence · to_class=designated · obj=심의회(body) · tgt=심의회(body)
    축(role/class)은 Lean 의미에 들어가지 않음 — 색인·검수용 메타데이터. -/
def A10.P4.N6 : Norm :=
  { src := "L001242.A10.P4"
    kind := .power
    subject := «위원장»
    cond := fun _ _ => True
    act := «심의회를대표한다» }

/-- L001242.A10.P5 N7 · role=sanction_criminal · to_class=designated · obj=공무원(body) · tgt=공무원이 아닌 위원(person)
    축(role/class)은 Lean 의미에 들어가지 않음 — 색인·검수용 메타데이터. -/
def A10.P5.N7 : Norm :=
  { src := "L001242.A10.P5"
    kind := .deeming
    subject := «공무원이아닌위원»
    cond := fun _ _ => True
    act := «형법제127조및제129조부터제132조까지의규정을적용할때에는_4bd65a» }
-- refs (의미 연결 없음): L001692.A127, L001692.A129, L001692.A132

/-- L001242.A10.P6 N8 · role=delegation · to_class=none · obj=각 심의회의 관할·구성·운영과 그 밖에 필요한 사항(rule) · tgt=각 심의회의 관할·구성·운영과 그 밖에 필요한 사항(rule)
    축(role/class)은 Lean 의미에 들어가지 않음 — 색인·검수용 메타데이터. -/
def A10.P6.N8 : Delegated Pred :=
  { src := "L001242.A10.P6", instrument := "-", what := "관할·구성·운영과 그 밖에 필요한 사항은 대통령령으로 정한다" }

/-! ## L001242.A15_2 -/
/-- L001242.A15_2.P1 N1 · role=entitlement · to_class=individual · obj=재심신청(proceeding) · tgt=재심(proceeding)
    축(role/class)은 Lean 의미에 들어가지 않음 — 색인·검수용 메타데이터. -/
def A15_2.P1.N1 : Norm :=
  { src := "L001242.A15_2.P1"
    kind := .permission
    subject := «배상신청이기각또는각하된신청인»
    cond := fun w x => «배상신청이기각(일부기각된경우를포함한다)또는각하된» w x
    act := fun w x => «그심의회를거쳐본부심의회나특별심의회에재심을신청할수있다» w x ∧ OT.timely "결정정본이 송달된 날부터 2주일 이내" "L001242.A15_2.P1" "그 심의회를 거쳐 본부심의회나 특별심의회에 재심을 신청" w x }

/-- L001242.A15_2.P2 N2 · role=procedure · to_class=agency · obj=배상신청기록(record) · tgt=배상신청기록 일체(record)
    축(role/class)은 Lean 의미에 들어가지 않음 — 색인·검수용 메타데이터. -/
def A15_2.P2.N2 : Norm :=
  { src := "L001242.A15_2.P2"
    kind := .obligation
    subject := «재심신청을받은지구심의회»
    cond := fun _ _ => True
    act := fun w x => «배상신청기록일체를본부심의회나특별심의회에송부하여야한다» w x ∧ OT.timely "1주일 이내" "L001242.A15_2.P2" "배상신청기록 일체를 본부심의회나 특별심의회에 송부하여야" w x }

/-- L001242.A15_2.P3 N3 · role=procedure · to_class=agency · obj=재심신청에 대한 배상결정(proceeding) · tgt=배상결정(proceeding)
    축(role/class)은 Lean 의미에 들어가지 않음 — 색인·검수용 메타데이터. -/
def A15_2.P3.N3 : Norm :=
  { src := "L001242.A15_2.P3"
    kind := .obligation
    subject := «본부심의회나특별심의회»
    cond := fun w x => «제1항의신청에대하여» w x
    act := fun w x => «제1항의신청에대하여심의를거쳐4주일이내에다시배상결정을하여야한_e3d89d» w x ∧ OT.timely "4주일 이내" "L001242.A15_2.P3" "제1항의 신청에 대하여 심의를 거쳐 4주일 이내에 다시" w x }

/-- L001242.A15_2.P4 N4 · role=procedure · to_class=agency · obj=법령 위반 시 환송(proceeding) · tgt=사건(proceeding)
    축(role/class)은 Lean 의미에 들어가지 않음 — 색인·검수용 메타데이터. -/
def A15_2.P4.N4 : Norm :=
  { src := "L001242.A15_2.P4"
    kind := .power
    subject := «본부심의회나특별심의회»
    cond := fun w x => «배상신청을각하한지구심의회의결정이법령에위반되면» w x
    act := «배상신청을각하한지구심의회의결정이법령에위반되면사건을그지구심의_1b82d0» }

/-- L001242.A15_2.P5 N5 · role=procedure · to_class=agency · obj=보정 후 재심신청 시 환송(proceeding) · tgt=사건(proceeding)
    축(role/class)은 Lean 의미에 들어가지 않음 — 색인·검수용 메타데이터. -/
def A15_2.P5.N5 : Norm :=
  { src := "L001242.A15_2.P5"
    kind := .power
    subject := «본부심의회나특별심의회»
    cond := fun w x => «배상신청이각하된신청인이잘못된부분을보정하여재심신청을하면» w x
    act := «배상신청이각하된신청인이잘못된부분을보정하여재심신청을하면사건을_3eac32» }

/- L001242.A15_2.P6 N6 · role=procedure · to_class=none · obj=재심신청사건의 배상결정(proceeding) · tgt=제14조·제15조(rule)
    축(role/class)은 Lean 의미에 들어가지 않음 — 색인·검수용 메타데이터. -/
-- TODO kind=mutatis: Core.lean 에 대응 구조 없음 (원문: 재심신청사건에 대한 본부심의회나 특별심의회의 배상결정에는 제14조와 제15조를 준용한다)

/-! ## L001242.A3 -/
/-- L001242.A3.P1.I1 N1 · role=liability · to_class=state · obj=사망 손해(money) · tgt=유족배상(money)
    축(role/class)은 Lean 의미에 들어가지 않음 — 색인·검수용 메타데이터. -/
def A3.P1.I1.N1 : Norm :=
  { src := "L001242.A3.P1.I1"
    kind := .obligation
    subject := «국가·지방자치단체»
    cond := fun w x => «타인을사망하게한경우» w x
    act := «유족배상» }
-- refs (의미 연결 없음): L001242.A2.P1

/-- L001242.A3.P1.I2 N2 · role=liability · to_class=state · obj=사망 손해(money) · tgt=장례비(money)
    축(role/class)은 Lean 의미에 들어가지 않음 — 색인·검수용 메타데이터. -/
def A3.P1.I2.N2 : Norm :=
  { src := "L001242.A3.P1.I2"
    kind := .obligation
    subject := «국가·지방자치단체»
    cond := fun w x => «타인을사망하게한경우» w x
    act := «장례비배상» }
-- refs (의미 연결 없음): L001242.A2.P1

/-- L001242.A3.P2.I1 N3 · role=liability · to_class=state · obj=신체 손해(money) · tgt=요양비(money)
    축(role/class)은 Lean 의미에 들어가지 않음 — 색인·검수용 메타데이터. -/
def A3.P2.I1.N3 : Norm :=
  { src := "L001242.A3.P2.I1"
    kind := .obligation
    subject := «국가·지방자치단체»
    cond := fun w x => «타인의신체에해를입힌경우» w x
    act := «요양비배상» }
-- refs (의미 연결 없음): L001242.A2.P1

/-- L001242.A3.P2.I2 N4 · role=liability · to_class=state · obj=신체 손해(money) · tgt=휴업배상(money)
    축(role/class)은 Lean 의미에 들어가지 않음 — 색인·검수용 메타데이터. -/
def A3.P2.I2.N4 : Norm :=
  { src := "L001242.A3.P2.I2"
    kind := .obligation
    subject := «국가·지방자치단체»
    cond := fun w x => «요양으로인하여수입에손실이있는경우» w x
    act := «휴업배상» }
-- refs (의미 연결 없음): L001242.A3.P2.I1

/-- L001242.A3.P2.I3 N5 · role=liability · to_class=state · obj=신체 손해(money) · tgt=장해배상(money)
    축(role/class)은 Lean 의미에 들어가지 않음 — 색인·검수용 메타데이터. -/
def A3.P2.I3.N5 : Norm :=
  { src := "L001242.A3.P2.I3"
    kind := .obligation
    subject := «국가·지방자치단체»
    cond := fun w x => «피해자가완치후신체에장해가있는경우» w x
    act := «장해배상» }
-- refs (의미 연결 없음): L001242.A2.P1

/-- L001242.A3.P3.I1 N6 · role=liability · to_class=state · obj=물건 손해(money) · tgt=교환가액·수리비(money)
    축(role/class)은 Lean 의미에 들어가지 않음 — 색인·검수용 메타데이터. -/
def A3.P3.I1.N6 : Norm :=
  { src := "L001242.A3.P3.I1"
    kind := .obligation
    subject := «국가·지방자치단체»
    cond := fun w x => «타인의물건을멸실·훼손한경우» w x
    act := «교환가액·수리비배상» }
-- refs (의미 연결 없음): L001242.A2.P1

/-- L001242.A3.P3.I2 N7 · role=liability · to_class=state · obj=물건 손해(money) · tgt=휴업배상(money)
    축(role/class)은 Lean 의미에 들어가지 않음 — 색인·검수용 메타데이터. -/
def A3.P3.I2.N7 : Norm :=
  { src := "L001242.A3.P3.I2"
    kind := .obligation
    subject := «국가·지방자치단체»
    cond := fun w x => «수리로인하여수입에손실이있는경우» w x
    act := «휴업배상» }
-- refs (의미 연결 없음): L001242.A3.P3.I1

/-- L001242.A3.P4 N8 · role=liability · to_class=state · obj=손해(money) · tgt=손해(money)
    축(role/class)은 Lean 의미에 들어가지 않음 — 색인·검수용 메타데이터. -/
def A3.P4.N8 : Norm :=
  { src := "L001242.A3.P4"
    kind := .obligation
    subject := «국가·지방자치단체»
    cond := fun w x => «불법행위와상당한인과관계가있는범위» w x
    act := «배상» }

/-- L001242.A3.P5 N9 · role=liability · to_class=state · obj=정신적 고통(money) · tgt=위자료(money)
    축(role/class)은 Lean 의미에 들어가지 않음 — 색인·검수용 메타데이터. -/
def A3.P5.N9 : Norm :=
  { src := "L001242.A3.P5"
    kind := .obligation
    subject := «국가·지방자치단체»
    cond := fun w x => «사망하거나신체의해를입은피해자의직계존속·직계비속및배우자» w x ∨ «신체의해나그밖의해를입은피해자» w x
    act := «정신적고통에대한위자료를배상» }

/-- L001242.A3.P6 N10 · role=delegation · to_class=rulemaker · obj=취업가능기간·장해의 등급 및 노동력 상실률(rule) · tgt=취업가능기간·장해의 등급 및 노동력 상실률(rule)
    축(role/class)은 Lean 의미에 들어가지 않음 — 색인·검수용 메타데이터. -/
def A3.P6.N10 : Delegated Pred :=
  { src := "L001242.A3.P6", instrument := "대통령", what := "취업가능기간·장해의 등급 및 노동력 상실률을 정함" }

/-- L001242.A3.P7 N11 · role=liability · to_class=state · obj=월급액·월실수입액·평균임금(money) · tgt=증명(record)
    축(role/class)은 Lean 의미에 들어가지 않음 — 색인·검수용 메타데이터. -/
def A3.P7.N11 : Norm :=
  { src := "L001242.A3.P7"
    kind := .obligation
    subject := «국가·지방자치단체»
    cond := fun _ _ => True
    act := «증명이나그밖의공신력있는증명에의함» }
-- refs (의미 연결 없음): L001242.A3.P1, L001242.A3.P3

/-- L001242.A3.P7 N12 · role=liability · to_class=state · obj=월급액·월실수입액·평균임금(money) · tgt=대통령령(rule)
    축(role/class)은 Lean 의미에 들어가지 않음 — 색인·검수용 메타데이터. -/
def A3.P7.N12 : Norm :=
  { src := "L001242.A3.P7"
    kind := .obligation
    subject := «국가·지방자치단체»
    cond := fun w x => «이를증명할수없을때» w x
    act := «대통령령으로정하는바에따름» }
-- refs (의미 연결 없음): L001242.A3.P1, L001242.A3.P3

/-! ## L001242.A13 -/
/-- L001242.A13.P1 N1 · role=procedure · to_class=agency · obj=배상신청(proceeding) · tgt=배상결정(proceeding)
    축(role/class)은 Lean 의미에 들어가지 않음 — 색인·검수용 메타데이터. -/
def A13.P1.N1 : Norm :=
  { src := "L001242.A13.P1"
    kind := .obligation
    subject := «지구심의회»
    cond := fun w x => «배상신청을받으면» w x
    act := fun w x => «배상신청을받으면지체없이증거조사후심의를거쳐4주일이내에배상결정_4f6133» w x ∧ OT.timely "지체 없이, 4주일 이내" "L001242.A13.P1" "배상신청을 받으면 지체 없이 증거조사 후 심의를 거쳐 " w x }

/-- L001242.A13.P2 N2 · role=procedure · to_class=agency · obj=장례비·요양비 및 수리비(money) · tgt=사전 지급 결정(measure)
    축(role/class)은 Lean 의미에 들어가지 않음 — 색인·검수용 메타데이터. -/
def A13.P2.N2 : Norm :=
  { src := "L001242.A13.P2"
    kind := .power
    subject := «지구심의회»
    cond := fun w x => «긴급한사유가있다고인정할때» w x
    act := «긴급한사유가있다고인정할때에는장례비·요양비및수리비의일부를사전_238a23» }
-- refs (의미 연결 없음): L001242.A3.P1.I2, L001242.A3.P2.I1, L001242.A3.P3.I1

/-- L001242.A13.P2 N3 · role=procedure · to_class=agency · obj=배상금(money) · tgt=사전 지급 금액(money)
    축(role/class)은 Lean 의미에 들어가지 않음 — 색인·검수용 메타데이터. -/
def A13.P2.N3 : Norm :=
  { src := "L001242.A13.P2"
    kind := .obligation
    subject := «지구심의회»
    cond := fun w x => «사전지급을한경우» w x
    act := «배상결정후배상금을지급할때에그금액(사전지급금액)을빼야한다» }
-- refs (의미 연결 없음): L001242.A13.P2

/-- L001242.A13.P3 N4 · role=delegation · to_class=rulemaker · obj=사전 지급의 기준·방법 및 절차(proceeding) · tgt=사전 지급의 기준·방법 및 절차(proceeding)
    축(role/class)은 Lean 의미에 들어가지 않음 — 색인·검수용 메타데이터. -/
def A13.P3.N4 : Delegated Pred :=
  { src := "L001242.A13.P3", instrument := "대통령령", what := "사전 지급의 기준·방법 및 절차 등에 관하여 필요한 사항을 정한다" }

/-- L001242.A13.P4 N5 · role=procedure · to_class=agency · obj=사전 지급(money) · tgt=사전 지급 결정(measure)
    축(role/class)은 Lean 의미에 들어가지 않음 — 색인·검수용 메타데이터. -/
def A13.P4.N5 : Norm :=
  { src := "L001242.A13.P4"
    kind := .power
    subject := «지구심의회위원장»
    cond := fun w x => «회의를소집할시간적여유가없거나그밖의부득이한사유가있으면» w x
    act := «직권으로사전지급을결정할수있다»
    overrides := ["L001242.A13.P2"] }

/-- L001242.A13.P4 N6 · role=procedure · to_class=agency · obj=직권 사전 지급 결정 사실(act) · tgt=그 사실(record)
    축(role/class)은 Lean 의미에 들어가지 않음 — 색인·검수용 메타데이터. -/
def A13.P4.N6 : Norm :=
  { src := "L001242.A13.P4"
    kind := .obligation
    subject := «지구심의회위원장»
    cond := fun w x => «이경우(사전지급을한경우)» w x
    act := «지구심의회에그사실(직권사전지급결정사실)을보고하고» }
-- refs (의미 연결 없음): L001242.A13.P4

/-- L001242.A13.P4 N7 · role=procedure · to_class=agency · obj=직권 사전 지급 결정(measure) · tgt=추인(proceeding)
    축(role/class)은 Lean 의미에 들어가지 않음 — 색인·검수용 메타데이터. -/
def A13.P4.N7 : Norm :=
  { src := "L001242.A13.P4"
    kind := .obligation
    subject := «지구심의회위원장»
    cond := fun w x => «이경우(사전지급을한경우)» w x
    act := «추인(追認)을받아야하며» }
-- refs (의미 연결 없음): L001242.A13.P4

/-- L001242.A13.P4 N8 · role=procedure · to_class=none · obj=직권 사전 지급 결정(measure) · tgt=그 결정(measure)
    축(role/class)은 Lean 의미에 들어가지 않음 — 색인·검수용 메타데이터. -/
def A13.P4.N8 : Norm :=
  { src := "L001242.A13.P4"
    kind := .constitutive
    subject := «그결정(직권사전지급결정)»
    cond := fun w x => «지구심의회추인을받지못하면» w x
    act := «지구심의회추인을받지못하면효력을잃는다» }

/-- L001242.A13.P5 N9 · role=procedure · to_class=agency · obj=배상금 지급(money) · tgt=배상금 지급(money)
    축(role/class)은 Lean 의미에 들어가지 않음 — 색인·검수용 메타데이터. -/
def A13.P5.N9 : Norm :=
  { src := "L001242.A13.P5"
    kind := .obligation
    subject := «심의회»
    cond := fun _ _ => True
    act := «제3조와제3조의2의기준에따라배상금지급을심의·결정하여야한다» }
-- refs (의미 연결 없음): L001242.A3, L001242.A3_2

/-- L001242.A13.P6 N10 · role=procedure · to_class=agency · obj=배상신청사건(proceeding) · tgt=사건기록(record)
    축(role/class)은 Lean 의미에 들어가지 않음 — 색인·검수용 메타데이터. -/
def A13.P6.N10 : Norm :=
  { src := "L001242.A13.P6"
    kind := .obligation
    subject := «지구심의회»
    cond := fun _ _ => True
    act := «사건이각호에해당하면지체없이사건기록에심의결과를첨부하여본부심의_431701» }

/-- L001242.A13.P7 N11 · role=procedure · to_class=agency · obj=배상신청사건(proceeding) · tgt=배상결정(proceeding)
    축(role/class)은 Lean 의미에 들어가지 않음 — 색인·검수용 메타데이터. -/
def A13.P7.N11 : Norm :=
  { src := "L001242.A13.P7"
    kind := .obligation
    subject := «본부심의회나특별심의회»
    cond := fun w x => «제6항에따라사건기록을송부받으면» w x
    act := fun w x => «사건기록을송부받으면4주일이내에배상결정을하여야한다» w x ∧ OT.timely "4주일 이내" "L001242.A13.P7" "사건기록을 송부받으면 4주일 이내에 배상결정을 하여야 " w x }

/-- L001242.A13.P8 N12 · role=procedure · to_class=agency · obj=배상신청(proceeding) · tgt=배상신청(proceeding)
    축(role/class)은 Lean 의미에 들어가지 않음 — 색인·검수용 메타데이터. -/
def A13.P8.N12 : Norm :=
  { src := "L001242.A13.P8"
    kind := .obligation
    subject := «심의회»
    cond := fun _ _ => True
    act := «각호에해당하면배상신청을각하한다»
    exc := fun w x => «기각결정을받은신청인이중요한증거가새로발견되었음을소명하는경우» w x }
-- refs (의미 연결 없음): L001242.A12.P3

end L001242

namespace L011357

/-! ### primitives (원문 구절 그대로, 사람 검토 대상) -/
opaque «살아있는개인에관한정보» : Pred  -- 살아 있는 개인에 관한 정보
opaque «정보» : Pred  -- 정보
opaque «개인정보의수집,생성,연계,연동,기록,저장,보유,가공,편집,_41cd4d» : Pred  -- 개인정보의 수집, 생성, 연계, 연동, 기록, 저장, 보유, 가공, 편집, 검색, 출력, 정정, 복구, 이용, 제공, 공개, 
opaque «행위» : Pred  -- 행위
opaque «이법» : Pred  -- 이 법
opaque «개인정보의처리및보호에관한사항을정함으로써개인의자유와권리를보호_c28d60» : Pred  -- 개인정보의 처리 및 보호에 관한 사항을 정함으로써 개인의 자유와 권리를 보호하고, 나아가 개인의 존엄과 가치를 구현함을 목적으
opaque «임면권자» : Pred  -- 임면권자
opaque «그의사에반하여면직또는해촉하지아니한다» : Pred  -- 그 의사에 반하여 면직 또는 해촉하지 아니한다
opaque «장기간심신장애로인하여직무를수행할수없게된경우» : Pred  -- 장기간 심신장애로 인하여 직무를 수행할 수 없게 된 경우
opaque «제7조의7의결격사유에해당하는경우» : Pred  -- 제7조의7의 결격사유에 해당하는 경우
opaque «이법또는그밖의다른법률에따른직무상의의무를위반한경우» : Pred  -- 이 법 또는 그 밖의 다른 법률에 따른 직무상의 의무를 위반한 경우
opaque «위원» : Pred  -- 위원
opaque «법률과양심에따라독립적으로직무를수행한다» : Pred  -- 법률과 양심에 따라 독립적으로 직무를 수행한다
opaque «-» : Pred  -- -
opaque «이법에서정하는바에따른다» : Pred  -- 이 법에서 정하는 바에 따른다
opaque «다른법률에특별한규정이있는경우» : Pred  -- 다른 법률에 특별한 규정이 있는 경우
opaque «이법의목적과원칙에맞도록하여야한다» : Pred  -- 이 법의 목적과 원칙에 맞도록 하여야 한다
opaque «개인정보의처리및보호에관한다른법률을제정하거나개정하는경우» : Pred  -- 개인정보의 처리 및 보호에 관한 다른 법률을 제정하거나 개정하는 경우
opaque «보호위원회의사무를처리하기위하여보호위원회에사무처를둔다» : Pred  -- 보호위원회의 사무를 처리하기 위하여 보호위원회에 사무처를 둔다
opaque «빈칸» : Pred  -- 
opaque «위원장» : Pred  -- 위원장
opaque «보호위원회를대표하고» : Pred  -- 보호위원회를 대표하고
opaque «보호위원회의회의를주재하며» : Pred  -- 보호위원회의 회의를 주재하며
opaque «소관사무를총괄한다» : Pred  -- 소관 사무를 총괄한다
opaque «부위원장» : Pred  -- 부위원장
opaque «그직무(위원장직무)를대행하고» : Pred  -- 그 직무(위원장 직무)를 대행하고
opaque «부득이한사유로직무를수행할수없을때» : Pred  -- 부득이한 사유로 직무를 수행할 수 없을 때
opaque «위원회가미리정하는위원» : Pred  -- 위원회가 미리 정하는 위원
opaque «위원장의직무를대행한다» : Pred  -- 위원장의 직무를 대행한다
opaque «위원장·부위원장이모두부득이한사유로직무를수행할수없을때» : Pred  -- 위원장·부위원장이 모두 부득이한 사유로 직무를 수행할 수 없을 때
opaque «국회에출석하여보호위원회의소관사무에관하여의견을진술할수있으며» : Pred  -- 국회에 출석하여 보호위원회의 소관 사무에 관하여 의견을 진술할 수 있으며
opaque «국회에서요구하면출석하여보고하거나답변하여야한다» : Pred  -- 국회에서 요구하면 출석하여 보고하거나 답변하여야 한다
opaque «국회에서요구하면» : Pred  -- 국회에서 요구하면
opaque «국무회의에출석하여발언할수있으며» : Pred  -- 국무회의에 출석하여 발언할 수 있으며
opaque «그소관사무(보호위원회의소관사무)에관하여국무총리에게의안제출을_c9188d» : Pred  -- 그 소관 사무(보호위원회의 소관 사무)에 관하여 국무총리에게 의안 제출을 건의할 수 있다
opaque «보호위원회» : Pred  -- 보호위원회
opaque «개인정보의보호와관련된법령의개선에관한사항(소관사무)을수행» : Pred  -- 개인정보의 보호와 관련된 법령의 개선에 관한 사항(소관 사무)을 수행
opaque «개인정보보호와관련된정책·제도·계획수립·집행에관한사항(소관사_7d6b6b» : Pred  -- 개인정보 보호와 관련된 정책·제도·계획 수립·집행에 관한 사항(소관 사무)을 수행
opaque «정보주체의권리침해에대한조사및이에따른처분에관한사항(소관사무)_4ed94e» : Pred  -- 정보주체의 권리침해에 대한 조사 및 이에 따른 처분에 관한 사항(소관 사무)을 수행
opaque «개인정보의처리와관련한고충처리·권리구제및개인정보에관한분쟁의조_e810fd» : Pred  -- 개인정보의 처리와 관련한 고충처리·권리구제 및 개인정보에 관한 분쟁의 조정(소관 사무)을 수행
opaque «개인정보보호를위한국제기구및외국의개인정보보호기구와의교류·협력_1a4ca7» : Pred  -- 개인정보 보호를 위한 국제기구 및 외국의 개인정보 보호기구와의 교류·협력(소관 사무)을 수행
opaque «개인정보보호에관한법령·정책·제도·실태등의조사·연구,교육및홍_fff0ca» : Pred  -- 개인정보 보호에 관한 법령·정책·제도·실태 등의 조사·연구, 교육 및 홍보에 관한 사항(소관 사무)을 수행
opaque «개인정보보호에관한기술개발의지원·보급,기술의표준화및전문인력의_c635b3» : Pred  -- 개인정보 보호에 관한 기술개발의 지원·보급, 기술의 표준화 및 전문인력의 양성에 관한 사항(소관 사무)을 수행
opaque «이법및다른법령에따라보호위원회의사무로규정된사항(소관사무)을수_68115b» : Pred  -- 이 법 및 다른 법령에 따라 보호위원회의 사무로 규정된 사항(소관 사무)을 수행
opaque «개인정보처리자» : Pred  -- 개인정보처리자
opaque «개인정보의처리목적을명확하게하고목적에필요한범위에서최소한의개인_45d3dd» : Pred  -- 개인정보의 처리 목적을 명확하게 하고 목적에 필요한 범위에서 최소한의 개인정보만을 적법하고 정당하게 수집
opaque «처리목적에필요한범위에서적합하게개인정보를처리» : Pred  -- 처리 목적에 필요한 범위에서 적합하게 개인정보를 처리
opaque «목적외의용도로활용하여서는아니된다» : Pred  -- 목적 외의 용도로 활용하여서는 아니 된다
opaque «정확성,완전성및최신성이보장되도록» : Pred  -- 정확성, 완전성 및 최신성이 보장되도록
opaque «권리침해가능성과위험정도를고려하여안전하게관리» : Pred  -- 권리 침해 가능성과 위험 정도를 고려하여 안전하게 관리
opaque «개인정보처리방침등처리에관한사항을공개» : Pred  -- 개인정보 처리방침 등 처리에 관한 사항을 공개
opaque «열람청구권등정보주체의권리를보장» : Pred  -- 열람청구권 등 정보주체의 권리를 보장
opaque «사생활침해를최소화하는방법으로개인정보를처리» : Pred  -- 사생활 침해를 최소화하는 방법으로 개인정보를 처리
opaque «익명또는가명으로처리될수있도록» : Pred  -- 익명 또는 가명으로 처리될 수 있도록
opaque «책임과의무를준수·실천함으로써정보주체의신뢰를얻기위하여노력» : Pred  -- 책임과 의무를 준수·실천함으로써 정보주체의 신뢰를 얻기 위하여 노력
opaque «다음각호의필요한시책을마련하여야한다» : Pred  -- 다음 각 호의 필요한 시책을 마련하여야 한다
opaque «심의ㆍ의결에서제척된다» : Pred  -- 심의ㆍ의결에서 제척된다
opaque «위원또는그배우자나배우자였던자가해당사안의당사자가되거나그사건에_b0a190» : Pred  -- 위원 또는 그 배우자나 배우자였던 자가 해당 사안의 당사자가 되거나 그 사건에 관하여 공동의 권리자 또는 의무자의 관계에 있는
opaque «위원이해당사안의당사자와친족이거나친족이었던경우» : Pred  -- 위원이 해당 사안의 당사자와 친족이거나 친족이었던 경우
opaque «위원이해당사안에관하여증언,감정,법률자문을한경우» : Pred  -- 위원이 해당 사안에 관하여 증언, 감정, 법률자문을 한 경우
opaque «위원이해당사안에관하여당사자의대리인으로서관여하거나관여하였던경_6ef1f5» : Pred  -- 위원이 해당 사안에 관하여 당사자의 대리인으로서 관여하거나 관여하였던 경우
opaque «위원이나위원이속한공공기관ㆍ법인또는단체등이조언등지원을하고있는_7a2cce» : Pred  -- 위원이나 위원이 속한 공공기관ㆍ법인 또는 단체 등이 조언 등 지원을 하고 있는 자와 이해관계가 있는 경우
opaque «당사자» : Pred  -- 당사자
opaque «기피신청을할수있다» : Pred  -- 기피 신청을 할 수 있다
opaque «위원에게심의ㆍ의결의공정을기대하기어려운사정이있는경우» : Pred  -- 위원에게 심의ㆍ의결의 공정을 기대하기 어려운 사정이 있는 경우
opaque «의결로이를(기피신청)결정한다» : Pred  -- 의결로 이를(기피 신청) 결정한다
opaque «해당사안에대하여회피할수있다» : Pred  -- 해당 사안에 대하여 회피할 수 있다
opaque «제1항또는제2항의사유가있는경우» : Pred  -- 제1항 또는 제2항의 사유가 있는 경우
opaque «3년마다개인정보보호기본계획을관계중앙행정기관의장과협의하여수립_5a2301» : Pred  -- 3년마다 개인정보 보호 기본계획을 관계 중앙행정기관의 장과 협의하여 수립한다
opaque «기본계획에개인정보보호의기본목표와추진방향을포함» : Pred  -- 기본계획에 개인정보 보호의 기본목표와 추진방향을 포함
opaque «기본계획에개인정보보호와관련된제도및법령의개선을포함» : Pred  -- 기본계획에 개인정보 보호와 관련된 제도 및 법령의 개선을 포함
opaque «기본계획에개인정보침해방지를위한대책을포함» : Pred  -- 기본계획에 개인정보 침해 방지를 위한 대책을 포함
opaque «기본계획에개인정보보호자율규제의활성화를포함» : Pred  -- 기본계획에 개인정보 보호 자율규제의 활성화를 포함
opaque «기본계획에개인정보보호교육ㆍ홍보의활성화를포함» : Pred  -- 기본계획에 개인정보 보호 교육ㆍ홍보의 활성화를 포함
opaque «기본계획에개인정보보호를위한전문인력의양성을포함» : Pred  -- 기본계획에 개인정보 보호를 위한 전문인력의 양성을 포함
opaque «기본계획에그밖에개인정보보호를위하여필요한사항을포함» : Pred  -- 기본계획에 그 밖에 개인정보 보호를 위하여 필요한 사항을 포함
opaque «국회,법원,헌법재판소,중앙선거관리위원회» : Pred  -- 국회, 법원, 헌법재판소, 중앙선거관리위원회
opaque «해당기관(그소속기관을포함한다)의개인정보보호를위한기본계획을수_a8b605» : Pred  -- 해당 기관(그 소속 기관을 포함한다)의 개인정보 보호를 위한 기본계획을 수립ㆍ시행할 수 있다
opaque «매년개인정보보호정책ㆍ업무의수행및이법에따른의무의준수여부등을평_fccfcd» : Pred  -- 매년 개인정보 보호 정책ㆍ업무의 수행 및 이 법에 따른 의무의 준수 여부 등을 평가하여야 한다
opaque «해당공공기관의장에게관련자료를제출하게할수있다» : Pred  -- 해당 공공기관의 장에게 관련 자료를 제출하게 할 수 있다
opaque «개인정보보호수준평가에필요한경우» : Pred  -- 개인정보 보호수준 평가에 필요한 경우
opaque «개인정보보호수준평가의결과를인터넷홈페이지등을통하여공개할수있다» : Pred  -- 개인정보 보호수준 평가의 결과를 인터넷 홈페이지 등을 통하여 공개할 수 있다
opaque «우수기관및그소속직원에대하여포상할수있고» : Pred  -- 우수기관 및 그 소속 직원에 대하여 포상할 수 있고
opaque «개인정보보호수준평가의결과에따라» : Pred  -- 개인정보 보호수준 평가의 결과에 따라
opaque «해당공공기관의장에게개선을권고할수있다» : Pred  -- 해당 공공기관의 장에게 개선을 권고할 수 있다
opaque «개인정보보호를위하여필요하다고인정하면» : Pred  -- 개인정보 보호를 위하여 필요하다고 인정하면
opaque «권고를받은공공기관의장» : Pred  -- 권고를 받은 공공기관의 장
opaque «이를(개선을)이행하기위하여성실하게노력하여야하며» : Pred  -- 이를(개선을) 이행하기 위하여 성실하게 노력하여야 하며
opaque «권고를받은경우» : Pred  -- 권고를 받은 경우
opaque «그조치결과를보호위원회에알려야한다» : Pred  -- 그 조치 결과를 보호위원회에 알려야 한다
opaque «수집출처를정보주체에게알려야한다» : Pred  -- 수집 출처를 정보주체에게 알려야 한다
opaque «정보주체이외로부터수집한개인정보를처리하는때» : Pred  -- 정보주체 이외로부터 수집한 개인정보를 처리하는 때
opaque «정보주체의요구가있으면» : Pred  -- 정보주체의 요구가 있으면
opaque «처리목적을정보주체에게알려야한다» : Pred  -- 처리 목적을 정보주체에게 알려야 한다
opaque «처리정지요구·동의철회권리가있다는사실을정보주체에게알려야한다» : Pred  -- 처리 정지 요구·동의 철회 권리가 있다는 사실을 정보주체에게 알려야 한다
opaque «제1항각호의모든사항을정보주체에게알려야한다» : Pred  -- 제1항 각 호의 모든 사항을 정보주체에게 알려야 한다
opaque «수집한정보에연락처등정보주체에게알릴수있는개인정보가포함되지아니_0f9145» : Pred  -- 수집한 정보에 연락처 등 정보주체에게 알릴 수 있는 개인정보가 포함되지 아니한 경우
opaque «제17조제1항제1호에따라정보주체이외로부터개인정보를수집하여처_edfe30» : Pred  -- 제17조제1항제1호에 따라 정보주체 이외로부터 개인정보를 수집하여 처리하는 때
opaque «적용하지아니한다» : Pred  -- 적용하지 아니한다
opaque «이법에따른정보주체의권리보다명백히우선하는경우에한한다» : Pred  -- 이 법에 따른 정보주체의 권리보다 명백히 우선하는 경우에 한한다
opaque «통지를요구하는대상이되는개인정보가제32조제2항각호의어느하나에_da232c» : Pred  -- 통지를 요구하는 대상이 되는 개인정보가 제32조제2항 각 호의 어느 하나에 해당하는 개인정보파일에 포함되어 있는 경우
opaque «통지로인하여다른사람의생명ㆍ신체를해할우려가있거나다른사람의재산_f32312» : Pred  -- 통지로 인하여 다른 사람의 생명ㆍ신체를 해할 우려가 있거나 다른 사람의 재산과 그 밖의 이익을 부당하게 침해할 우려가 있는 경
opaque «고유식별정보를처리할수없다» : Pred  -- 고유식별정보를 처리할 수 없다
opaque «정보주체에게제15조제2항각호또는제17조제2항각호의사항을알리_137ced» : Pred  -- 정보주체에게 제15조제2항 각 호 또는 제17조제2항 각 호의 사항을 알리고 다른 개인정보의 처리에 대한 동의와 별도로 동의를
opaque «법령에서구체적으로고유식별정보의처리를요구하거나허용하는경우» : Pred  -- 법령에서 구체적으로 고유식별정보의 처리를 요구하거나 허용하는 경우
opaque «고유식별정보를처리하는경우암호화등안전성확보에필요한조치를하여야_5d689c» : Pred  -- 고유식별정보를 처리하는 경우 암호화 등 안전성 확보에 필요한 조치를 하여야 한다
opaque «제1항각호에따라고유식별정보를처리하는경우» : Pred  -- 제1항 각 호에 따라 고유식별정보를 처리하는 경우
opaque «대통령령으로정하는기준에해당하는개인정보처리자가안전성확보조치를_7ade5e» : Pred  -- 대통령령으로 정하는 기준에 해당하는 개인정보처리자가 안전성 확보 조치를 하였는지 정기적으로 조사하여야 한다
opaque «대통령령으로정하는기준에해당하는개인정보처리자» : Pred  -- 대통령령으로 정하는 기준에 해당하는 개인정보처리자
opaque «전문기관으로하여금제4항에따른조사를수행하게할수있다» : Pred  -- 전문기관으로 하여금 제4항에 따른 조사를 수행하게 할 수 있다
opaque «미리다음각호의사항을대통령령으로정하는방법에따라해당정보주체에게_48e9d2» : Pred  -- 미리 다음 각 호의 사항을 대통령령으로 정하는 방법에 따라 해당 정보주체에게 알려야 한다
opaque «영업의전부또는일부의양도ㆍ합병등으로개인정보를다른사람에게이전하_7add90» : Pred  -- 영업의 전부 또는 일부의 양도ㆍ합병 등으로 개인정보를 다른 사람에게 이전하는 경우
opaque «영업양수자등» : Pred  -- 영업양수자등
opaque «지체없이그사실을대통령령으로정하는방법에따라정보주체에게알려야한_f3207b» : Pred  -- 지체 없이 그 사실을 대통령령으로 정하는 방법에 따라 정보주체에게 알려야 한다
opaque «개인정보처리자가제1항에따라그이전사실을이미알린경우» : Pred  -- 개인정보처리자가 제1항에 따라 그 이전 사실을 이미 알린 경우
opaque «개인정보를이전받았을때» : Pred  -- 개인정보를 이전받았을 때
opaque «이전당시의본래목적으로만개인정보를이용하거나제3자에게제공할수있_27f8f0» : Pred  -- 이전 당시의 본래 목적으로만 개인정보를 이용하거나 제3자에게 제공할 수 있다
opaque «영업의양도ㆍ합병등으로개인정보를이전받은경우» : Pred  -- 영업의 양도ㆍ합병 등으로 개인정보를 이전받은 경우
opaque «개인정보처리자로본다» : Pred  -- 개인정보처리자로 본다
opaque «개인정보를수집할수있다» : Pred  -- 개인정보를 수집할 수 있다
opaque «정보주체의동의를받은경우» : Pred  -- 정보주체의 동의를 받은 경우
opaque «법률에특별한규정이있거나법령상의무를준수하기위하여불가피한경우» : Pred  -- 법률에 특별한 규정이 있거나 법령상 의무를 준수하기 위하여 불가피한 경우
opaque «공공기관이법령등에서정하는소관업무의수행을위하여불가피한경우» : Pred  -- 공공기관이 법령 등에서 정하는 소관 업무의 수행을 위하여 불가피한 경우
opaque «정보주체와체결한계약을이행하거나계약을체결하는과정에서정보주체의_5c5cab» : Pred  -- 정보주체와 체결한 계약을 이행하거나 계약을 체결하는 과정에서 정보주체의 요청에 따른 조치를 이행하기 위하여 필요한 경우
opaque «명백히정보주체또는제3자의급박한생명,신체,재산의이익을위하여필_c31b1e» : Pred  -- 명백히 정보주체 또는 제3자의 급박한 생명, 신체, 재산의 이익을 위하여 필요하다고 인정되는 경우
opaque «개인정보처리자의정당한이익을달성하기위하여필요한경우로서명백하게_53ae34» : Pred  -- 개인정보처리자의 정당한 이익을 달성하기 위하여 필요한 경우로서 명백하게 정보주체의 권리보다 우선하는 경우. 이 경우 개인정보처
opaque «공중위생등공공의안전과안녕을위하여긴급히필요한경우» : Pred  -- 공중위생 등 공공의 안전과 안녕을 위하여 긴급히 필요한 경우
opaque «그수집목적의범위에서이용할수있다» : Pred  -- 그 수집 목적의 범위에서 이용할 수 있다
opaque «수집목적의범위에서» : Pred  -- 수집 목적의 범위에서
opaque «이를알리고동의를받아야한다» : Pred  -- 이를 알리고 동의를 받아야 한다
opaque «다음각호의어느하나의사항을변경하는경우» : Pred  -- 다음 각 호의 어느 하나의 사항을 변경하는 경우
opaque «알아야한다:개인정보의수집ㆍ이용목적» : Pred  -- 알아야 한다: 개인정보의 수집ㆍ이용 목적
opaque «알아야한다:수집하려는개인정보의항목» : Pred  -- 알아야 한다: 수집하려는 개인정보의 항목
opaque «알아야한다:개인정보의보유및이용기간» : Pred  -- 알아야 한다: 개인정보의 보유 및 이용 기간
opaque «알아야한다:동의거부권리및불이익내용» : Pred  -- 알아야 한다: 동의 거부 권리 및 불이익 내용
opaque «대통령령으로정하는바에따라정보주체의동의없이개인정보를이용할수있_3c4216» : Pred  -- 대통령령으로 정하는 바에 따라 정보주체의 동의 없이 개인정보를 이용할 수 있다
opaque «당초수집목적과합리적으로관련된범위에서» : Pred  -- 당초 수집 목적과 합리적으로 관련된 범위에서
opaque «제28조의2또는제28조의3에따라처리된가명정보는…35조의2,_f4fa70» : Pred  -- 제28조의2 또는 제28조의3에 따라 처리된 가명정보는 …35조의2, 제36조 및 제37조를 적용하지 아니한다
opaque «각각의동의사항을구분하여정보주체가이를명확하게인지할수있도록알리_ceadc1» : Pred  -- 각각의 동의 사항을 구분하여 정보주체가 이를 명확하게 인지할 수 있도록 알리고 동의를 받아야 한다
opaque «동의사항을구분하여각각동의를받아야한다» : Pred  -- 동의 사항을 구분하여 각각 동의를 받아야 한다
opaque «제15조제1항제1호에따라동의를받는경우» : Pred  -- 제15조제1항제1호에 따라 동의를 받는 경우
opaque «제17조제1항제1호에따라동의를받는경우» : Pred  -- 제17조제1항제1호에 따라 동의를 받는 경우
opaque «제18조제2항제1호에따라동의를받는경우» : Pred  -- 제18조제2항제1호에 따라 동의를 받는 경우
opaque «제19조제1호에따라동의를받는경우» : Pred  -- 제19조제1호에 따라 동의를 받는 경우
opaque «제23조제1항제1호에따라동의를받는경우» : Pred  -- 제23조제1항제1호에 따라 동의를 받는 경우
opaque «제24조제1항제1호에따라동의를받는경우» : Pred  -- 제24조제1항제1호에 따라 동의를 받는 경우
opaque «재화나서비스를홍보하거나판매를권유하기위하여개인정보의처리에대한_2c4a2d» : Pred  -- 재화나 서비스를 홍보하거나 판매를 권유하기 위하여 개인정보의 처리에 대한 동의를 받으려는 경우
opaque «그밖에정보주체를보호하기위하여동의사항을구분하여동의를받아야할필_51324c» : Pred  -- 그 밖에 정보주체를 보호하기 위하여 동의 사항을 구분하여 동의를 받아야 할 필요가 있는 경우로서 대통령령으로 정하는 경우
opaque «수집·이용목적,항목등중요한내용을명확히표시하여알아보기쉽게하여_08c24b» : Pred  -- 수집·이용 목적, 항목 등 중요한 내용을 명확히 표시하여 알아보기 쉽게 하여야 한다
opaque «제1항의동의를서면으로받을때» : Pred  -- 제1항의 동의를 서면으로 받을 때
opaque «그항목과처리의법적근거를구분하여공개하거나정보주체에게알려야한다» : Pred  -- 그 항목과 처리의 법적 근거를 구분하여 공개하거나 정보주체에게 알려야 한다
opaque «동의없이처리할수있는개인정보라는입증책임은부담한다» : Pred  -- 동의 없이 처리할 수 있는 개인정보라는 입증책임은 부담한다
opaque «재화또는서비스의제공을거부하여서는아니된다» : Pred  -- 재화 또는 서비스의 제공을 거부하여서는 아니 된다
opaque «정보주체가선택적으로동의할수있는사항을동의하지아니하거나제1항제_07cdbb» : Pred  -- 정보주체가 선택적으로 동의할 수 있는 사항을 동의하지 아니하거나 제1항제3호 및 제7호에 따른 동의를 하지 아니한다는 이유
opaque «이동형영상정보처리기기를운영하려는자» : Pred  -- 이동형 영상정보처리기기를 운영하려는 자
opaque «공개된장소에서이동형영상정보처리기기로사람또는그사람과관련된사물_4e58f1» : Pred  -- 공개된 장소에서 이동형 영상정보처리기기로 사람 또는 그 사람과 관련된 사물의 영상(개인정보에 해당하는 경우로 한정)을 촬영하여
opaque «제15조제1항각호의어느하나에해당하는경우» : Pred  -- 제15조제1항 각 호의 어느 하나에 해당하는 경우
opaque «촬영사실을명확히표시하여정보주체가촬영사실을알수있도록하였음에도_7494cf» : Pred  -- 촬영 사실을 명확히 표시하여 정보주체가 촬영 사실을 알 수 있도록 하였음에도 불구하고 촬영 거부 의사를 밝히지 아니한 경우. 
opaque «그밖에제1호및제2호에준하는경우로서대통령령으로정하는경우» : Pred  -- 그 밖에 제1호 및 제2호에 준하는 경우로서 대통령령으로 정하는 경우
opaque «누구든지» : Pred  -- 누구든지
opaque «이동형영상정보처리기기로사람또는그사람과관련된사물의영상을촬영하_9ee2e1» : Pred  -- 이동형 영상정보처리기기로 사람 또는 그 사람과 관련된 사물의 영상을 촬영하여서는 아니 된다
opaque «인명의구조·구급등을위하여필요한경우로서대통령령으로정하는경우» : Pred  -- 인명의 구조·구급 등을 위하여 필요한 경우로서 대통령령으로 정하는 경우
opaque «(제1항각호에해당하여촬영하는자)» : Pred  -- (제1항 각 호에 해당하여 촬영하는 자)
opaque «불빛,소리,안내판등대통령령으로정하는바에따라촬영사실을표시하고_d4bd1a» : Pred  -- 불빛, 소리, 안내판 등 대통령령으로 정하는 바에 따라 촬영 사실을 표시하고 알려야 한다
opaque «전문기관» : Pred  -- 전문기관
opaque «서로다른개인정보처리자간의가명정보의결합을수행한다» : Pred  -- 서로 다른 개인정보처리자 간의 가명정보의 결합을 수행한다
opaque «통계작성,과학적연구,공익적기록보존등을위한» : Pred  -- 통계작성, 과학적 연구, 공익적 기록보존 등을 위한
opaque «서로다른개인정보처리자간의» : Pred  -- 서로 다른 개인정보처리자 간의
opaque «결합된정보를반출하려면가명정보또는제58조의2에해당하는정보로처_616e83» : Pred  -- 결합된 정보를 반출하려면 가명정보 또는 제58조의2에 해당하는 정보로 처리한 뒤 전문기관의 장의 승인을 받아야 한다
opaque «개인정보의국외이전을중지할것을명할수있다» : Pred  -- 개인정보의 국외 이전을 중지할 것을 명할 수 있다
opaque «국외이전이계속되고있거나추가적인국외이전이예상되는경우» : Pred  -- 국외 이전이 계속되고 있거나 추가적인 국외 이전이 예상되는 경우
opaque «제28조의8제1항,제4항또는제5항을위반한경우» : Pred  -- 제28조의8제1항, 제4항 또는 제5항을 위반한 경우
opaque «개인정보를이전받는자나개인정보가이전되는국가또는국제기구가이법에_d1923c» : Pred  -- 개인정보를 이전받는 자나 개인정보가 이전되는 국가 또는 국제기구가 이 법에 따른 개인정보 보호 수준에 비하여 개인정보를 적정하
opaque «국외이전중지명령에대해이의를제기할수있다» : Pred  -- 국외 이전 중지 명령에 대해 이의를 제기할 수 있다
opaque «제1항에따른국외이전중지명령을받은경우» : Pred  -- 제1항에 따른 국외 이전 중지 명령을 받은 경우
opaque «제28조의12에따라개인정보를이용하는경우그범위에서보호위원회의_e117f9» : Pred  -- 제28조의12에 따라 개인정보를 이용하는 경우 그 범위에서 보호위원회의 심의ㆍ의결을 거쳐 특정 조항을 적용하지 아니할 수 있다
opaque «제28조의12에따라개인정보를이용하는경우» : Pred  -- 제28조의12에 따라 개인정보를 이용하는 경우
opaque «개인정보의처리방침(이하"개인정보처리방침"이라한다)을정하여야_25a9fa» : Pred  -- 개인정보의 처리 방침(이하 "개인정보 처리방침"이라 한다)을 정하여야 한다
opaque «공공기관» : Pred  -- 공공기관
opaque «제32조에따라등록대상이되는개인정보파일에대하여개인정보처리방침_411d69» : Pred  -- 제32조에 따라 등록대상이 되는 개인정보파일에 대하여 개인정보 처리방침을 정한다
opaque «개인정보처리방침을수립하거나변경하는경우정보주체가쉽게확인할수있_6fd83c» : Pred  -- 개인정보 처리방침을 수립하거나 변경하는 경우 정보주체가 쉽게 확인할 수 있도록 대통령령으로 정하는 방법에 따라 공개하여야 한다
opaque «개인정보처리방침을수립하거나변경하는경우» : Pred  -- 개인정보 처리방침을 수립하거나 변경하는 경우
opaque «개인정보처리방침의내용과계약의내용이다른경우정보주체에게유리한것_47e5f3» : Pred  -- 개인정보 처리방침의 내용과 계약의 내용이 다른 경우 정보주체에게 유리한 것을 적용한다
opaque «개인정보처리방침의내용과계약의내용이다른경우» : Pred  -- 개인정보 처리방침의 내용과 계약의 내용이 다른 경우
opaque «개인정보처리방침의작성지침을정하여개인정보처리자에게그준수를권장_9a9019» : Pred  -- 개인정보 처리방침의 작성지침을 정하여 개인정보처리자에게 그 준수를 권장할 수 있다
opaque «정보주체» : Pred  -- 정보주체
opaque «그개인정보의정정또는삭제를요구할수있다» : Pred  -- 그 개인정보의 정정 또는 삭제를 요구할 수 있다
opaque «다른법령에서그개인정보가수집대상으로명시되어있는경우» : Pred  -- 다른 법령에서 그 개인정보가 수집 대상으로 명시되어 있는 경우
opaque «지체없이그개인정보를조사하여정정·삭제등필요한조치를한후그결과를_217a56» : Pred  -- 지체 없이 그 개인정보를 조사하여 정정·삭제 등 필요한 조치를 한 후 그 결과를 정보주체에게 알려야 한다
opaque «다른법령에특별한절차가규정되어있는경우» : Pred  -- 다른 법령에 특별한 절차가 규정되어 있는 경우
opaque «제1항에따른정보주체의요구를받았을때» : Pred  -- 제1항에 따른 정보주체의 요구를 받았을 때
opaque «복구또는재생되지아니하도록조치하여야한다» : Pred  -- 복구 또는 재생되지 아니하도록 조치하여야 한다
opaque «제2항에따라개인정보를삭제할때» : Pred  -- 제2항에 따라 개인정보를 삭제할 때
opaque «지체없이그내용을정보주체에게알려야한다» : Pred  -- 지체 없이 그 내용을 정보주체에게 알려야 한다
opaque «정보주체의요구가제1항단서에해당될때» : Pred  -- 정보주체의 요구가 제1항 단서에 해당될 때
opaque «증거자료를제출하게할수있다» : Pred  -- 증거자료를 제출하게 할 수 있다
opaque «제2항에따른조사를할때필요하면» : Pred  -- 제2항에 따른 조사를 할 때 필요하면
opaque «적법하게수집한개인정보를당초수집한목적외로이용할수있다» : Pred  -- 적법하게 수집한 개인정보를 당초 수집한 목적 외로 이용할 수 있다
opaque «영상,음성,이미지,부호및문자등처리되는정보의특성,인공지능기술_c97404» : Pred  -- 영상, 음성, 이미지, 부호 및 문자 등 처리되는 정보의 특성, 인공지능기술 개발과의 관련성 등을 고려하였을 때 익명 또는 가
opaque «개인정보의안전한처리를위한기술적ㆍ관리적ㆍ물리적조치가된환경에서_5147cd» : Pred  -- 개인정보의 안전한 처리를 위한 기술적ㆍ관리적ㆍ물리적 조치가 된 환경에서 처리하거나 클라우드 환경 등 개별 상황에 따른 추가적 
opaque «인공지능기술개발의목적이다음각목의어느하나를포함하고있는경우로서_5c1093» : Pred  -- 인공지능기술 개발의 목적이 다음 각 목의 어느 하나를 포함하고 있는 경우로서 정보주체 또는 제3자의 이익을 부당하게 침해할 우
opaque «제2항에따른보호위원회의심의ㆍ의결을거친경우» : Pred  -- 제2항에 따른 보호위원회의 심의ㆍ의결을 거친 경우
opaque «제1항각호의요건갖추었는지여부에대하여보호위원회의심의ㆍ의결을받_1e5fe0» : Pred  -- 제1항 각 호의 요건 갖추었는지 여부에 대하여 보호위원회의 심의ㆍ의결을 받아야 한다
opaque «제1항에따라개인정보를이용하려는경우» : Pred  -- 제1항에 따라 개인정보를 이용하려는 경우
opaque «정보주체의권리보장및개인정보의안전한처리를위하여필요한범위에서조_ccc71e» : Pred  -- 정보주체의 권리 보장 및 개인정보의 안전한 처리를 위하여 필요한 범위에서 조건을 붙일 수 있다
opaque «제2항에따른심의ㆍ의결을하는경우» : Pred  -- 제2항에 따른 심의ㆍ의결을 하는 경우
opaque «위험요인평가를하고그결과를제출하도록하여야한다» : Pred  -- 위험요인평가를 하고 그 결과를 제출하도록 하여야 한다
opaque «민감정보ㆍ고유식별정보등의처리여부,정보주체의권리또는이익에미치_bc335d» : Pred  -- 민감정보ㆍ고유식별정보 등의 처리 여부, 정보주체의 권리 또는 이익에 미치는 영향 및 위험의 정도 등을 고려하여 대통령령으로 정
opaque «보호위원회가정하여고시하는방법에따라심의ㆍ의결절차를간소화할수있_fa09f1» : Pred  -- 보호위원회가 정하여 고시하는 방법에 따라 심의ㆍ의결 절차를 간소화할 수 있다
opaque «제2항에따른심의ㆍ의결을요청한내용이종전에심의ㆍ의결을거친인공지_04acd0» : Pred  -- 제2항에 따른 심의ㆍ의결을 요청한 내용이 종전에 심의ㆍ의결을 거친 인공지능 기술ㆍ서비스의 내용ㆍ방식ㆍ형태 등과 실질적으로 동일
opaque «개인정보를이용하는목적과유형을개인정보처리방침에포함하여야한다» : Pred  -- 개인정보를 이용하는 목적과 유형을 개인정보 처리방침에 포함하여야 한다
opaque «제1항및제2항에따라보호위원회의심의ㆍ의결을받아개인정보를이용하_9076de» : Pred  -- 제1항 및 제2항에 따라 보호위원회의 심의ㆍ의결을 받아 개인정보를 이용하려는 경우
opaque «심의ㆍ의결을요청한자와그주요내용을공개하여야한다» : Pred  -- 심의ㆍ의결을 요청한 자와 그 주요 내용을 공개하여야 한다
opaque «제2항에따라심의ㆍ의결한때» : Pred  -- 제2항에 따라 심의ㆍ의결한 때
opaque «위험요인평가결과를요약한내용을공개하여야한다» : Pred  -- 위험요인평가 결과를 요약한 내용을 공개하여야 한다
opaque «개인정보처리자의개인정보처리및보호와관련한일련의조치가이법에부합_81385a» : Pred  -- 개인정보처리자의 개인정보 처리 및 보호와 관련한 일련의 조치가 이 법에 부합하는지 등에 관하여 인증할 수 있다
opaque «매출액,개인정보의처리규모등을고려하여대통령령으로정하는기준에해_da781b» : Pred  -- 매출액, 개인정보의 처리 규모 등을 고려하여 대통령령으로 정하는 기준에 해당하는 개인정보처리자는 인증을 받아야 한다
opaque «제1항에따른인증의유효기간은3년으로한다» : Pred  -- 제1항에 따른 인증의 유효기간은 3년으로 한다
opaque «대통령령으로정하는바에따라제1항에따른인증을취소할수있다» : Pred  -- 대통령령으로 정하는 바에 따라 제1항에 따른 인증을 취소할 수 있다
opaque «제1호에해당하는경우에는취소하여야한다» : Pred  -- 제1호에 해당하는 경우에는 취소하여야 한다
opaque «거짓이나그밖의부정한방법으로개인정보보호인증을받은경우» : Pred  -- 거짓이나 그 밖의 부정한 방법으로 개인정보 보호 인증을 받은 경우
opaque «제4항에따른사후관리를거부또는방해한경우» : Pred  -- 제4항에 따른 사후관리를 거부 또는 방해한 경우
opaque «제8항에따른인증기준에미달하게된경우» : Pred  -- 제8항에 따른 인증기준에 미달하게 된 경우
opaque «개인정보보호관련법령을위반하고그위반사유가중대한경우» : Pred  -- 개인정보 보호 관련 법령을 위반하고 그 위반사유가 중대한 경우
opaque «개인정보보호인증의실효성유지를위하여연1회이상사후관리를실시하여_98df44» : Pred  -- 개인정보 보호 인증의 실효성 유지를 위하여 연 1회 이상 사후관리를 실시하여야 한다
opaque «대통령령으로정하는전문기관으로하여금제1항에따른인증,제3항에따_cfb3e1» : Pred  -- 대통령령으로 정하는 전문기관으로 하여금 제1항에 따른 인증, 제3항에 따른 인증 취소, 제4항에 따른 사후관리 및 제7항에 따
opaque «제1항에따른인증을받은자» : Pred  -- 제1항에 따른 인증을 받은 자
opaque «대통령령으로정하는바에따라인증의내용을표시하거나홍보할수있다» : Pred  -- 대통령령으로 정하는 바에 따라 인증의 내용을 표시하거나 홍보할 수 있다
opaque «전송할것을요구할수있다» : Pred  -- 전송할 것을 요구할 수 있다
opaque «정보주체가전송을요구하는개인정보가정보주체본인에관한개인정보로서_51e5b4» : Pred  -- 정보주체가 전송을 요구하는 개인정보가 정보주체 본인에 관한 개인정보로서 다음 각 목의 어느 하나에 해당하는 정보일 것 가. 제
opaque «전송을요구하는개인정보가개인정보처리자가수집한개인정보를기초로분_7d6690» : Pred  -- 전송을 요구하는 개인정보가 개인정보처리자가 수집한 개인정보를 기초로 분석ㆍ가공하여 별도로 생성한 정보가 아닐 것
opaque «전송을요구하는개인정보가컴퓨터등정보처리장치로처리되는개인정보일_83706a» : Pred  -- 전송을 요구하는 개인정보가 컴퓨터 등 정보처리장치로 처리되는 개인정보일 것
opaque «전송하여야한다» : Pred  -- 전송하여야 한다
opaque «제1항및제2항에따른전송요구를받은경우» : Pred  -- 제1항 및 제2항에 따른 전송 요구를 받은 경우
opaque «전송요구를철회할수있다» : Pred  -- 전송 요구를 철회할 수 있다
opaque «전송요구를거절하거나전송을중단할수있다» : Pred  -- 전송 요구를 거절하거나 전송을 중단할 수 있다
opaque «본인여부가확인되지아니하는경우등대통령령으로정하는경우» : Pred  -- 본인 여부가 확인되지 아니하는 경우 등 대통령령으로 정하는 경우
opaque «타인의권리나정당한이익을침해하여서는아니된다» : Pred  -- 타인의 권리나 정당한 이익을 침해하여서는 아니 된다
opaque «범위를초과하여이용하거나범위를초과하여제3자에게제공하여서는아니_8b31d9» : Pred  -- 범위를 초과하여 이용하거나 범위를 초과하여 제3자에게 제공하여서는 아니 된다
opaque «목적외의용도로이용하거나이를제3자에게제공할수있다» : Pred  -- 목적 외의 용도로 이용하거나 이를 제3자에게 제공할 수 있다
opaque «정보주체또는제3자의이익을부당하게침해할우려가있을때» : Pred  -- 정보주체 또는 제3자의 이익을 부당하게 침해할 우려가 있을 때
opaque «제5호부터제9호까지에따른경우는공공기관의경우로한정» : Pred  -- 제5호부터 제9호까지에 따른 경우는 공공기관의 경우로 한정
opaque «정보주체로부터별도의동의를받은경우» : Pred  -- 정보주체로부터 별도의 동의를 받은 경우
opaque «개인정보를목적외의용도로이용하거나이를제3자에게제공하지아니하면_a461eb» : Pred  -- 개인정보를 목적 외의 용도로 이용하거나 이를 제3자에게 제공하지 아니하면 다른 법률에서 정하는 소관 업무를 수행할 수 없는 경
opaque «조약,그밖의국제협정의이행을위하여외국정부또는국제기구에제공하기_934e17» : Pred  -- 조약, 그 밖의 국제협정의 이행을 위하여 외국정부 또는 국제기구에 제공하기 위하여 필요한 경우
opaque «범죄의수사와공소의제기및유지를위하여필요한경우» : Pred  -- 범죄의 수사와 공소의 제기 및 유지를 위하여 필요한 경우
opaque «법원의재판업무수행을위하여필요한경우» : Pred  -- 법원의 재판업무 수행을 위하여 필요한 경우
opaque «형(刑)및감호,보호처분의집행을위하여필요한경우» : Pred  -- 형(刑) 및 감호, 보호처분의 집행을 위하여 필요한 경우
opaque «알리고동의를받아야한다» : Pred  -- 알리고 동의를 받아야 한다
opaque «제2항제1호에따른동의를받을때» : Pred  -- 제2항제1호에 따른 동의를 받을 때
opaque «알릴사항:개인정보를제공받는자» : Pred  -- 알릴 사항: 개인정보를 제공받는 자
opaque «알릴사항:개인정보의이용목적» : Pred  -- 알릴 사항: 개인정보의 이용 목적
opaque «알릴사항:이용또는제공하는개인정보의항목» : Pred  -- 알릴 사항: 이용 또는 제공하는 개인정보의 항목
opaque «알릴사항:개인정보의보유및이용기간» : Pred  -- 알릴 사항: 개인정보의 보유 및 이용 기간
opaque «알릴사항:동의거부권리및불이익내용» : Pred  -- 알릴 사항: 동의 거부 권리 및 불이익 내용
opaque «관보또는인터넷홈페이지등에게재하여야한다» : Pred  -- 관보 또는 인터넷 홈페이지 등에 게재하여야 한다
opaque «제2항제2호부터제6호까지,제8호부터제10호까지에따라목적외이_c65ae1» : Pred  -- 제2항제2호부터 제6호까지, 제8호부터 제10호까지에 따라 목적 외 이용·제공하는 경우
opaque «제한을하거나필요한조치를마련하도록요청하여야한다» : Pred  -- 제한을 하거나 필요한 조치를 마련하도록 요청하여야 한다
opaque «제2항각호의어느하나의경우에해당하여목적외의용도로제3자에게제공_c69b65» : Pred  -- 제2항 각 호의 어느 하나의 경우에 해당하여 목적 외의 용도로 제3자에게 제공하는 경우
opaque «요청을받은자» : Pred  -- 요청을 받은 자
opaque «안전성확보를위하여필요한조치를하여야한다» : Pred  -- 안전성 확보를 위하여 필요한 조치를 하여야 한다
opaque «요청을받은경우» : Pred  -- 요청을 받은 경우
opaque «해당결정을거부할수있는권리를가진다» : Pred  -- 해당 결정을 거부할 수 있는 권리를 가진다
opaque «자동화된결정이제15조제1항제1호·제2호및제4호에따라이루어지_baf78c» : Pred  -- 자동화된 결정이 제15조제1항제1호·제2호 및 제4호에 따라 이루어지는 경우
opaque «완전히자동화된시스템으로개인정보를처리하여이루어지는결정이자신의_cdff28» : Pred  -- 완전히 자동화된 시스템으로 개인정보를 처리하여 이루어지는 결정이 자신의 권리 또는 의무에 중대한 영향을 미치는 경우
opaque «그결정에대하여설명등을요구할수있다» : Pred  -- 그 결정에 대하여 설명 등을 요구할 수 있다
opaque «개인정보처리자가자동화된결정을한경우» : Pred  -- 개인정보처리자가 자동화된 결정을 한 경우
opaque «자동화된결정을적용하지아니하거나인적개입에의한재처리·설명등필요_94aecd» : Pred  -- 자동화된 결정을 적용하지 아니하거나 인적 개입에 의한 재처리·설명 등 필요한 조치를 하여야 한다
opaque «정보주체가자동화된결정을거부하거나이에대한설명등을요구한경우» : Pred  -- 정보주체가 자동화된 결정을 거부하거나 이에 대한 설명 등을 요구한 경우
opaque «정당한사유가없는한» : Pred  -- 정당한 사유가 없는 한
opaque «자동화된결정의기준과절차,개인정보가처리되는방식등을정보주체가쉽_df47da» : Pred  -- 자동화된 결정의 기준과 절차, 개인정보가 처리되는 방식 등을 정보주체가 쉽게 확인할 수 있도록 공개하여야 한다
opaque «300만원이하의범위에서상당한금액을손해액으로하여배상을청구할수_0e2f5b» : Pred  -- 300만원 이하의 범위에서 상당한 금액을 손해액으로 하여 배상을 청구할 수 있다
opaque «개인정보처리자의고의또는과실로인하여개인정보가유출등이된경우» : Pred  -- 개인정보처리자의 고의 또는 과실로 인하여 개인정보가 유출등이 된 경우
opaque «해당개인정보처리자» : Pred  -- 해당 개인정보처리자
opaque «고의또는과실이없음을입증하지아니하면책임을면할수없다» : Pred  -- 고의 또는 과실이 없음을 입증하지 아니하면 책임을 면할 수 없다
opaque «법원» : Pred  -- 법원
opaque «변론전체의취지와증거조사의결과를고려하여제1항의범위에서상당한손_b72e70» : Pred  -- 변론 전체의 취지와 증거조사의 결과를 고려하여 제1항의 범위에서 상당한 손해액을 인정할 수 있다
opaque «제1항에따른청구가있는경우» : Pred  -- 제1항에 따른 청구가 있는 경우
opaque «사실심의변론이종결되기전까지그청구를제1항에따른청구로변경할수있_7b3664» : Pred  -- 사실심의 변론이 종결되기 전까지 그 청구를 제1항에 따른 청구로 변경할 수 있다
opaque «유출등이된개인정보의항목을알려야한다» : Pred  -- 유출등이 된 개인정보의 항목을 알려야 한다
opaque «개인정보가유출등이되었음을알게되었을때» : Pred  -- 개인정보가 유출등이 되었음을 알게 되었을 때
opaque «유출등이된시점과그경위를알려야한다» : Pred  -- 유출등이 된 시점과 그 경위를 알려야 한다
opaque «정보주체가할수있는방법등에관한구체적인정보를알려야한다» : Pred  -- 정보주체가 할 수 있는 방법 등에 관한 구체적인 정보를 알려야 한다
opaque «개인정보처리자의대응조치및피해구제절차를알려야한다» : Pred  -- 개인정보처리자의 대응조치 및 피해 구제절차를 알려야 한다
opaque «신고등을접수할수있는담당부서및연락처를알려야한다» : Pred  -- 신고 등을 접수할 수 있는 담당부서 및 연락처를 알려야 한다
opaque «정보주체의법적권리와그행사방법등에관한정보를알려야한다» : Pred  -- 정보주체의 법적 권리와 그 행사 방법 등에 관한 정보를 알려야 한다
opaque «정보주체의보호를위하여대통령령으로정하는사항을알려야한다» : Pred  -- 정보주체의 보호를 위하여 대통령령으로 정하는 사항을 알려야 한다
opaque «유출등의가능성이있음을알게되었을때지체없이정보를알려야한다» : Pred  -- 유출등의 가능성이 있음을 알게 되었을 때 지체 없이 정보를 알려야 한다
opaque «유출등의가능성이있음을알게되었을때» : Pred  -- 유출등의 가능성이 있음을 알게 되었을 때
opaque «피해를최소화하기위한대책을마련하고필요한조치를하여야한다» : Pred  -- 피해를 최소화하기 위한 대책을 마련하고 필요한 조치를 하여야 한다
opaque «개인정보가유출등이된경우» : Pred  -- 개인정보가 유출등이 된 경우
opaque «제1항각호의사항을신고하여야한다» : Pred  -- 제1항 각 호의 사항을 신고하여야 한다
opaque «개인정보의유출등이있음을알게되었을때» : Pred  -- 개인정보의 유출등이 있음을 알게 되었을 때
opaque «보호위원회또는전문기관» : Pred  -- 보호위원회 또는 전문기관
opaque «피해확산방지,피해복구등을위한기술을지원할수있다» : Pred  -- 피해 확산방지, 피해 복구 등을 위한 기술을 지원할 수 있다
opaque «유출등의신고가있는경우» : Pred  -- 유출등의 신고가 있는 경우
opaque «개인정보보호책임자를지정» : Pred  -- 개인정보 보호책임자를 지정
opaque «종업원수,매출액등이대통령령으로정하는기준에해당하는경우» : Pred  -- 종업원 수, 매출액 등이 대통령령으로 정하는 기준에 해당하는 경우
opaque «사업주또는대표자» : Pred  -- 사업주 또는 대표자
opaque «개인정보보호책임자가된다» : Pred  -- 개인정보 보호책임자가 된다
opaque «제1항단서에따라지정하지아니하는경우» : Pred  -- 제1항 단서에 따라 지정하지 아니하는 경우
opaque «이사회(법인인경우로한정)의의결을거칠것» : Pred  -- 이사회(법인인 경우로 한정)의 의결을 거칠 것
opaque «매출액,개인정보의보유규모등을고려하여대통령령으로정하는기준에해_13f9aa» : Pred  -- 매출액, 개인정보의 보유 규모 등을 고려하여 대통령령으로 정하는 기준에 해당하는 경우
opaque «보호위원회에지정·변경·해제에관한사항을신고» : Pred  -- 보호위원회에 지정·변경·해제에 관한 사항을 신고
opaque «개인정보보호책임자» : Pred  -- 개인정보 보호책임자
opaque «개인정보보호계획의수립및시행» : Pred  -- 개인정보 보호 계획의 수립 및 시행
opaque «전문인력의관리및예산의확보» : Pred  -- 전문 인력의 관리 및 예산의 확보
opaque «이사회에대한개인정보보호현황및주요사항의보고» : Pred  -- 이사회에 대한 개인정보 보호 현황 및 주요 사항의 보고
opaque «실태와관행에대한정기적인조사및개선» : Pred  -- 실태와 관행에 대한 정기적인 조사 및 개선
opaque «불만의처리및피해구제» : Pred  -- 불만의 처리 및 피해 구제
opaque «내부통제시스템의구축» : Pred  -- 내부통제시스템의 구축
opaque «개인정보보호교육계획의수립및시행» : Pred  -- 개인정보 보호 교육 계획의 수립 및 시행
opaque «개인정보파일의보호및관리·감독» : Pred  -- 개인정보파일의 보호 및 관리·감독
opaque «대통령령으로정한업무수행» : Pred  -- 대통령령으로 정한 업무 수행
opaque «조사하거나관계당사자로부터보고를받을수있다» : Pred  -- 조사하거나 관계 당사자로부터 보고를 받을 수 있다
opaque «제4항각호의업무를수행함에있어서필요한경우» : Pred  -- 제4항 각 호의 업무를 수행함에 있어서 필요한 경우
opaque «즉시개선조치를하여야하며» : Pred  -- 즉시 개선조치를 하여야 하며
opaque «위반사실을알게된경우» : Pred  -- 위반 사실을 알게 된 경우
opaque «소속기관또는단체의장에게개선조치를보고» : Pred  -- 소속 기관 또는 단체의 장에게 개선조치를 보고
opaque «필요하면» : Pred  -- 필요하면
opaque «정당한이유없이불이익을주거나받게하여서는아니되며» : Pred  -- 정당한 이유 없이 불이익을 주거나 받게 하여서는 아니 되며
opaque «정당한이유없이» : Pred  -- 정당한 이유 없이
opaque «업무를독립적으로수행할수있도록보장» : Pred  -- 업무를 독립적으로 수행할 수 있도록 보장
opaque «개인정보보호책임자협의회를구성·운영할수있다» : Pred  -- 개인정보 보호책임자 협의회를 구성·운영할 수 있다
opaque «협의회의활동에필요한지원을할수있다» : Pred  -- 협의회의 활동에 필요한 지원을 할 수 있다
opaque «비밀유지명령을신청한자또는비밀유지명령을받은자» : Pred  -- 비밀유지명령을 신청한 자 또는 비밀유지명령을 받은 자
opaque «비밀유지명령의취소를신청할수있다» : Pred  -- 비밀유지명령의 취소를 신청할 수 있다
opaque «제39조의4제2항각호의사유에부합하지아니하는사실이나사정이있는_944f86» : Pred  -- 제39조의4제2항 각 호의 사유에 부합하지 아니하는 사실이나 사정이 있는 경우
opaque «결정서를그신청을한자및상대방에게송달하여야한다» : Pred  -- 결정서를 그 신청을 한 자 및 상대방에게 송달하여야 한다
opaque «비밀유지명령의취소신청에대한재판이있는경우» : Pred  -- 비밀유지명령의 취소신청에 대한 재판이 있는 경우
opaque «비밀유지명령의취소신청에대한재판에대해서는즉시항고를할수있다» : Pred  -- 비밀유지명령의 취소신청에 대한 재판에 대해서는 즉시항고를 할 수 있다
opaque «비밀유지명령을취소하는재판» : Pred  -- 비밀유지명령을 취소하는 재판
opaque «확정되어야효력이발생한다» : Pred  -- 확정되어야 효력이 발생한다
opaque «확정되어야» : Pred  -- 확정되어야
opaque «비밀유지명령을취소하는재판을한법원» : Pred  -- 비밀유지명령을 취소하는 재판을 한 법원
opaque «비밀유지명령의취소재판을한사실을알려야한다» : Pred  -- 비밀유지명령의 취소 재판을 한 사실을 알려야 한다
opaque «비밀유지명령의취소신청을한자또는상대방외에해당영업비밀에관한비밀_de045b» : Pred  -- 비밀유지명령의 취소신청을 한 자 또는 상대방 외에 해당 영업비밀에 관한 비밀유지명령을 받은 자가 있는 경우
opaque «분쟁조정위원회에신청된것» : Pred  -- 분쟁조정위원회에 신청된 것
opaque «이조에서한정» : Pred  -- 이 조에서 한정
opaque «분쟁조정사건» : Pred  -- 분쟁조정사건
opaque «분쟁조정위원회의위원» : Pred  -- 분쟁조정위원회의 위원
opaque «사건(분쟁조정위원회에신청된분쟁조정사건)의심의ㆍ의결에서제척된_cc5269» : Pred  -- 사건(분쟁조정위원회에 신청된 분쟁조정사건)의 심의ㆍ의결에서 제척된다
opaque «위원또는그배우자나배우자였던자가그사건의당사자가되거나그사건에관_939a37» : Pred  -- 위원 또는 그 배우자나 배우자였던 자가 그 사건의 당사자가 되거나 그 사건에 관하여 공동의 권리자 또는 의무자의 관계에 있는 
opaque «위원이그사건의당사자와친족이거나친족이었던경우» : Pred  -- 위원이 그 사건의 당사자와 친족이거나 친족이었던 경우
opaque «위원이그사건에관하여증언,감정,법률자문을한경우» : Pred  -- 위원이 그 사건에 관하여 증언, 감정, 법률자문을 한 경우
opaque «위원이그사건에관하여당사자의대리인으로서관여하거나관여하였던경우» : Pred  -- 위원이 그 사건에 관하여 당사자의 대리인으로서 관여하거나 관여하였던 경우
opaque «위원장에게기피신청을할수있다» : Pred  -- 위원장에게 기피신청을 할 수 있다
opaque «공정한심의ㆍ의결을기대하기어려운사정이있으면» : Pred  -- 공정한 심의ㆍ의결을 기대하기 어려운 사정이 있으면
opaque «기피신청에대하여분쟁조정위원회의의결을거치지아니하고결정한다» : Pred  -- 기피신청에 대하여 분쟁조정위원회의 의결을 거치지 아니하고 결정한다
opaque «당사자가기피신청을한경우» : Pred  -- 당사자가 기피신청을 한 경우
opaque «스스로그사건(사건)의심의ㆍ의결에서회피할수있다» : Pred  -- 스스로 그 사건(사건)의 심의ㆍ의결에서 회피할 수 있다
opaque «제1항또는제2항의사유에해당하는경우» : Pred  -- 제1항 또는 제2항의 사유에 해당하는 경우
opaque «권리침해행위의금지ㆍ중지를구하는소송» : Pred  -- 권리침해 행위의 금지ㆍ중지를 구하는 소송
opaque «소송» : Pred  -- 소송
opaque «다음각호의어느하나에해당하는단체» : Pred  -- 다음 각 호의 어느 하나에 해당하는 단체
opaque «법원에권리침해행위의금지ㆍ중지를구하는소송(단체소송)을제기할수_d59934» : Pred  -- 법원에 권리침해 행위의 금지ㆍ중지를 구하는 소송(단체소송)을 제기할 수 있다
opaque «개인정보처리자가제49조에따른집단분쟁조정을거부하거나집단분쟁조_b06135» : Pred  -- 개인정보처리자가 제49조에 따른 집단분쟁조정을 거부하거나 집단분쟁조정의 결과를 수락하지 아니한 경우
opaque «「소비자기본법」제29조에따라공정거래위원회에등록한소비자단체로_c21462» : Pred  -- 「소비자기본법」 제29조에 따라 공정거래위원회에 등록한 소비자단체로서 다음 각 목의 요건을 모두 갖춘 단체 가. 정관에 따라 
opaque «「비영리민간단체지원법」제2조에따른비영리민간단체로서다음각목의_daa918» : Pred  -- 「비영리민간단체 지원법」 제2조에 따른 비영리민간단체로서 다음 각 목의 요건을 모두 갖춘 단체 가. 법률상 또는 사실상 동일한
opaque «시간·비용·기술등을합리적으로고려할때다른정보를사용하여도더이상_8528c1» : Pred  -- 시간·비용·기술 등을 합리적으로 고려할 때 다른 정보를 사용하여도 더 이상 개인을 알아볼 수 없는 정보
opaque «단체소송을제기하는단체» : Pred  -- 단체소송을 제기하는 단체
opaque «소장과함께다음각호의사항을기재한소송허가신청서를법원에제출» : Pred  -- 소장과 함께 다음 각 호의 사항을 기재한 소송허가신청서를 법원에 제출
opaque «소송허가신청서에는다음각호의자료를첨부» : Pred  -- 소송허가신청서에는 다음 각 호의 자료를 첨부
opaque «제51조에따른다른단체» : Pred  -- 제51조에 따른 다른 단체
opaque «단체소송을제기할수없다» : Pred  -- 단체소송을 제기할 수 없다
opaque «판결이확정된후그사안과관련하여국가ㆍ지방자치단체또는국가ㆍ지방자_542fce» : Pred  -- 판결이 확정된 후 그 사안과 관련하여 국가ㆍ지방자치단체 또는 국가ㆍ지방자치단체가 설립한 기관에 의하여 새로운 증거가 나타난 경
opaque «기각판결이원고의고의로인한것임이밝혀진경우» : Pred  -- 기각판결이 원고의 고의로 인한 것임이 밝혀진 경우
opaque «원고의청구를기각하는판결이확정된경우» : Pred  -- 원고의 청구를 기각하는 판결이 확정된 경우
opaque «분쟁조정위원회» : Pred  -- 분쟁조정위원회
opaque «다음각호의어느하나의사항을포함하여조정안을작성할수있다» : Pred  -- 다음 각 호의 어느 하나의 사항을 포함하여 조정안을 작성할 수 있다
opaque «조정안을작성하면지체없이각당사자에게제시하여야한다» : Pred  -- 조정안을 작성하면 지체 없이 각 당사자에게 제시하여야 한다
opaque «제시받은날부터15일이내에수락여부를알리지아니하면조정을수락한것_d07939» : Pred  -- 제시받은 날부터 15일 이내에 수락 여부를 알리지 아니하면 조정을 수락한 것으로 본다
opaque «조정서를작성하고» : Pred  -- 조정서를 작성하고
opaque «조정서정본을지체없이각당사자또는그대리인에게송달하여야한다» : Pred  -- 조정서 정본을 지체 없이 각 당사자 또는 그 대리인에게 송달하여야 한다
opaque «조정의내용» : Pred  -- 조정의 내용
opaque «재판상화해와동일한효력을갖는다» : Pred  -- 재판상 화해와 동일한 효력을 갖는다
opaque «해당분쟁의조정을위하여필요한자료를분쟁당사자에게요청할수있다» : Pred  -- 해당 분쟁의 조정을 위하여 필요한 자료를 분쟁당사자에게 요청할 수 있다
opaque «분쟁조정신청을받았을때» : Pred  -- 분쟁조정 신청을 받았을 때
opaque «분쟁당사자» : Pred  -- 분쟁당사자
opaque «정당한사유가없으면요청에따라야한다» : Pred  -- 정당한 사유가 없으면 요청에 따라야 한다
opaque «정당한사유가없으면» : Pred  -- 정당한 사유가 없으면
opaque «사건과관련된장소에출입하여관련자료를조사하거나열람하게할수있다» : Pred  -- 사건과 관련된 장소에 출입하여 관련 자료를 조사하거나 열람하게 할 수 있다
opaque «분쟁의조정을위하여사실확인이필요한경우» : Pred  -- 분쟁의 조정을 위하여 사실 확인이 필요한 경우
opaque «정당한사유를소명하고조사ㆍ열람에따르지아니할수있다» : Pred  -- 정당한 사유를 소명하고 조사ㆍ열람에 따르지 아니할 수 있다
opaque «거부할정당한사유가있을때» : Pred  -- 거부할 정당한 사유가 있을 때
opaque «조사ㆍ열람을하는위원또는공무원» : Pred  -- 조사ㆍ열람을 하는 위원 또는 공무원
opaque «권한을표시하는증표를지니고이를관계인에게내보여야한다» : Pred  -- 권한을 표시하는 증표를 지니고 이를 관계인에게 내보여야 한다
opaque «관계기관등에자료또는의견의제출등필요한협조를요청할수있다» : Pred  -- 관계 기관 등에 자료 또는 의견의 제출 등 필요한 협조를 요청할 수 있다
opaque «분쟁의조정을위하여필요하다고인정하면» : Pred  -- 분쟁의 조정을 위하여 필요하다고 인정하면
opaque «분쟁당사자나참고인을위원회에출석하도록하여그의견을들을수있다» : Pred  -- 분쟁당사자나 참고인을 위원회에 출석하도록 하여 그 의견을 들을 수 있다
opaque «필요하다고인정하면» : Pred  -- 필요하다고 인정하면
opaque «개인정보에관한분쟁의조정을위하여…를둔다» : Pred  -- 개인정보에 관한 분쟁의 조정을 위하여 …를 둔다
opaque «위원장1명을포함한30명이내의위원으로구성하며» : Pred  -- 위원장 1명을 포함한 30명 이내의 위원으로 구성하며
opaque «위원은당연직위원과위촉위원으로구성한다» : Pred  -- 위원은 당연직위원과 위촉위원으로 구성한다
opaque «보호위원회위원장» : Pred  -- 보호위원회 위원장
opaque «나에해당하는사람중에서…위촉하고» : Pred  -- 나에 해당하는 사람 중에서 … 위촉하고
opaque «다음각호의어느하나에해당하는사람중에서» : Pred  -- 다음 각 호의 어느 하나에 해당하는 사람 중에서
opaque «대통령령으로정하는국가기관소속공무원은당연직위원이된다» : Pred  -- 대통령령으로 정하는 국가기관 소속 공무원은 당연직위원이 된다
opaque «공무원이아닌사람으로…위촉한다» : Pred  -- 공무원이 아닌 사람으로 … 위촉한다
opaque «임기는2년으로하되,1차에한하여연임할수있다» : Pred  -- 임기는 2년으로 하되, 1차에 한하여 연임할 수 있다
opaque «조정부를둘수있다» : Pred  -- 조정부를 둘 수 있다
opaque «분쟁조정업무를효율적으로수행하기위하여필요하면» : Pred  -- 분쟁조정 업무를 효율적으로 수행하기 위하여 필요하면
opaque «대통령령으로정하는바에따라» : Pred  -- 대통령령으로 정하는 바에 따라
opaque «조정부가…의결한사항은…의결한것으로본다» : Pred  -- 조정부가 … 의결한 사항은 … 의결한 것으로 본다
opaque «조정부가분쟁조정위원회에서위임받아의결한사항» : Pred  -- 조정부가 분쟁조정위원회에서 위임받아 의결한 사항
opaque «분쟁조정위원회또는조정부» : Pred  -- 분쟁조정위원회 또는 조정부
opaque «재적위원과반수의출석으로개의하며출석위원과반수의찬성으로의결한다» : Pred  -- 재적위원 과반수의 출석으로 개의하며 출석위원 과반수의 찬성으로 의결한다
opaque «분쟁조정에필요한사무를처리할수있다» : Pred  -- 분쟁조정에 필요한 사무를 처리할 수 있다
opaque «공무원이아닌위원및공무원이아닌직원» : Pred  -- 공무원이 아닌 위원 및 공무원이 아닌 직원
opaque «벌칙을적용할때에는공무원으로본다» : Pred  -- 벌칙을 적용할 때에는 공무원으로 본다
opaque «관계기관의임직원» : Pred  -- 관계 기관의 임직원
opaque «「형법」제129조부터제132조까지의규정을적용할때에는공무원으_7b98a2» : Pred  -- 「형법」 제129조부터 제132조까지의 규정을 적용할 때에는 공무원으로 본다
opaque «보호위원회또는관계중앙행정기관의장의권한을위탁한업무에종사하는» : Pred  -- 보호위원회 또는 관계 중앙행정기관의 장의 권한을 위탁한 업무에 종사하는
opaque «보고서를작성하여국회에제출하여야한다» : Pred  -- 보고서를 작성하여 국회에 제출하여야 한다
opaque «보고서에정보주체의권리침해및그구제현황을포함하여야한다» : Pred  -- 보고서에 정보주체의 권리침해 및 그 구제현황을 포함하여야 한다
opaque «보고서에개인정보처리에관한실태조사및개인정보보호수준평가등의결과_4cf254» : Pred  -- 보고서에 개인정보 처리에 관한 실태조사 및 개인정보 보호수준 평가 등의 결과를 포함하여야 한다
opaque «보고서에개인정보보호시책의추진현황및실적을포함하여야한다» : Pred  -- 보고서에 개인정보 보호시책의 추진현황 및 실적을 포함하여야 한다
opaque «보고서에개인정보관련해외의입법및정책동향을포함하여야한다» : Pred  -- 보고서에 개인정보 관련 해외의 입법 및 정책 동향을 포함하여야 한다
opaque «보고서에주민등록번호처리와관련된법률·대통령령·국회규칙·대법원_e2dc32» : Pred  -- 보고서에 주민등록번호 처리와 관련된 법률·대통령령·국회규칙·대법원규칙·헌법재판소규칙·중앙선거관리위원회규칙 및 감사원규칙의 제정
opaque «보고서에개인정보보호시책에관하여공개또는보고하여야할사항을포함하_e69b57» : Pred  -- 보고서에 개인정보 보호시책에 관하여 공개 또는 보고하여야 할 사항을 포함하여야 한다
opaque «필요하다고인정하면심의ㆍ의결을거쳐관계기관에의견을제시할수있다» : Pred  -- 필요하다고 인정하면 심의ㆍ의결을 거쳐 관계 기관에 의견을 제시할 수 있다
opaque «개인정보보호에영향을미치는내용이포함된법령이나조례에대하여필요하_a2255c» : Pred  -- 개인정보 보호에 영향을 미치는 내용이 포함된 법령이나 조례에 대하여 필요하다고 인정하면
opaque «개인정보보호를위하여필요하다고인정하면개인정보처리자에게개인정보_de0979» : Pred  -- 개인정보 보호를 위하여 필요하다고 인정하면 개인정보처리자에게 개인정보 처리 실태의 개선을 권고할 수 있다
opaque «권고를받은개인정보처리자» : Pred  -- 권고를 받은 개인정보처리자
opaque «이를(개인정보처리실태의개선을)이행하기위하여성실하게노력하여야_056ed1» : Pred  -- 이를(개인정보 처리 실태의 개선을) 이행하기 위하여 성실하게 노력하여야 한다
opaque «관계중앙행정기관의장» : Pred  -- 관계 중앙행정기관의 장
opaque «그조치결과를관계중앙행정기관의장에게알려야한다» : Pred  -- 그 조치 결과를 관계 중앙행정기관의 장에게 알려야 한다
opaque «중앙행정기관,지방자치단체,국회,법원,헌법재판소,중앙선거관리_b126c6» : Pred  -- 중앙행정기관, 지방자치단체, 국회, 법원, 헌법재판소, 중앙선거관리위원회
opaque «그소속기관및소관공공기관에대하여개인정보보호에관한의견을제시하거_5776f8» : Pred  -- 그 소속 기관 및 소관 공공기관에 대하여 개인정보 보호에 관한 의견을 제시하거나 지도ㆍ점검을 할 수 있다
opaque «국가및지방자치단체,개인정보보호단체및기관,정보주체,개인정보처_3f43e2» : Pred  -- 국가 및 지방자치단체, 개인정보 보호단체 및 기관, 정보주체, 개인정보처리자
opaque «집단분쟁조정을의뢰또는신청할수있다» : Pred  -- 집단분쟁조정을 의뢰 또는 신청할 수 있다
opaque «피해또는권리침해가다수의정보주체에게같거나비슷한유형으로발생하는_e4ce7c» : Pred  -- 피해 또는 권리침해가 다수의 정보주체에게 같거나 비슷한 유형으로 발생하는 경우
opaque «대통령령으로정하는사건» : Pred  -- 대통령령으로 정하는 사건
opaque «의결로써집단분쟁조정의절차를개시할수있다» : Pred  -- 의결로써 집단분쟁조정의 절차를 개시할 수 있다
opaque «제1항에따라집단분쟁조정을의뢰받거나신청받은경우» : Pred  -- 제1항에 따라 집단분쟁조정을 의뢰받거나 신청받은 경우
opaque «대통령령으로정하는기간동안그절차의개시를공고하여야한다» : Pred  -- 대통령령으로 정하는 기간 동안 그 절차의 개시를 공고하여야 한다
opaque «집단분쟁조정의절차를개시하는경우» : Pred  -- 집단분쟁조정의 절차를 개시하는 경우
opaque «당사자에추가로포함될수있도록하는신청을받을수있다» : Pred  -- 당사자에 추가로 포함될 수 있도록 하는 신청을 받을 수 있다
opaque «의결로써대표당사자를선임할수있다» : Pred  -- 의결로써 대표당사자를 선임할 수 있다
opaque «제1항및제3항에따른집단분쟁조정의당사자중에서공동의이익을대표하_d0251f» : Pred  -- 제1항 및 제3항에 따른 집단분쟁조정의 당사자 중에서 공동의 이익을 대표하기에 가장 적합한 1인 또는 수인
opaque «보상계획서를작성하여분쟁조정위원회에제출하도록권고할수있다» : Pred  -- 보상계획서를 작성하여 분쟁조정위원회에 제출하도록 권고할 수 있다
opaque «개인정보처리자가집단분쟁조정의내용을수락한경우» : Pred  -- 개인정보처리자가 집단분쟁조정의 내용을 수락한 경우
opaque «그절차를중지하지아니하고» : Pred  -- 그 절차를 중지하지 아니하고
opaque «당사자인다수의정보주체중일부의정보주체가법원에소를제기한경우» : Pred  -- 당사자인 다수의 정보주체 중 일부의 정보주체가 법원에 소를 제기한 경우
opaque «소를제기한일부의정보주체를그절차에서제외한다» : Pred  -- 소를 제기한 일부의 정보주체를 그 절차에서 제외한다
opaque «집단분쟁조정의기간은공고가종료된날의다음날부터60일이내로한다» : Pred  -- 집단분쟁조정의 기간은 공고가 종료된 날의 다음 날부터 60일 이내로 한다
opaque «관계물품ㆍ서류등자료를제출하게할수있다» : Pred  -- 관계 물품ㆍ서류 등 자료를 제출하게 할 수 있다
opaque «이법을위반하는사항을발견하거나혐의가있음을알게된경우» : Pred  -- 이 법을 위반하는 사항을 발견하거나 혐의가 있음을 알게 된 경우
opaque «이법위반에대한신고를받거나민원이접수된경우» : Pred  -- 이 법 위반에 대한 신고를 받거나 민원이 접수된 경우
opaque «그밖에정보주체의개인정보보호를위하여필요한경우로서대통령령으로정_f36481» : Pred  -- 그 밖에 정보주체의 개인정보 보호를 위하여 필요한 경우로서 대통령령으로 정하는 경우
opaque «소속공무원으로하여금…검사하게할수있다» : Pred  -- 소속 공무원으로 하여금 … 검사하게 할 수 있다
opaque «자료미제출또는위반사실인정» : Pred  -- 자료 미제출 또는 위반사실 인정
opaque «검사를하는공무원» : Pred  -- 검사를 하는 공무원
opaque «권한을나타내는증표를지니고이를관계인에게내보여야한다» : Pred  -- 권한을 나타내는 증표를 지니고 이를 관계인에게 내보여야 한다
opaque «관계기관의장에게협조를요청할수있다» : Pred  -- 관계 기관의 장에게 협조를 요청할 수 있다
opaque «중대한개인정보침해사고발생» : Pred  -- 중대한 개인정보 침해사고 발생
opaque «중앙행정기관» : Pred  -- 중앙행정기관
opaque «지방자치단체» : Pred  -- 지방자치단체
opaque «그밖에법령또는자치법규에따라행정권한을가지고있거나위임또는위탁받_e7db3c» : Pred  -- 그 밖에 법령 또는 자치법규에 따라 행정권한을 가지고 있거나 위임 또는 위탁받은 공공기관
opaque «관계기관의장» : Pred  -- 관계 기관의 장
opaque «특별한사정이없으면이에따라야한다» : Pred  -- 특별한 사정이 없으면 이에 따라야 한다
opaque «제3항에따라협조를요청받은경우» : Pred  -- 제3항에 따라 협조를 요청받은 경우
opaque «특별한사정이없으면» : Pred  -- 특별한 사정이 없으면
opaque «필요한사항은정하여고시할수있다» : Pred  -- 필요한 사항은 정하여 고시할 수 있다
opaque «제3자에게제공하거나일반에공개해서는아니된다» : Pred  -- 제3자에게 제공하거나 일반에 공개해서는 아니 된다
opaque «이법에따른경우를제외하고는» : Pred  -- 이 법에 따른 경우를 제외하고는
opaque «유출되지아니하도록제도적ㆍ기술적보완조치를하여야한다» : Pred  -- 유출되지 아니하도록 제도적ㆍ기술적 보완조치를 하여야 한다
opaque «자료의제출등을받거나수집한자료등을전자화한경우» : Pred  -- 자료의 제출 등을 받거나 수집한 자료 등을 전자화한 경우

/-! ## L011357.A1 -/
/-- 정의 L011357.A1: 개인정보 -/
def «정의:개인정보» : Pred := fun w x => «정보» w x ∧ («살아있는개인에관한정보» w x)

/-- 정의 L011357.A1: 처리 -/
def «정의:처리» : Pred := fun w x => «행위» w x ∧ («개인정보의수집,생성,연계,연동,기록,저장,보유,가공,편집,_41cd4d» w x)

/-- L011357.A1 N1 · role=purpose · to_class=none · obj=개인정보의 처리 및 보호(rule) · tgt=개인의 자유와 권리, 개인의 존엄과 가치(right)
    축(role/class)은 Lean 의미에 들어가지 않음 — 색인·검수용 메타데이터. -/
def A1.N1 : Norm :=
  { src := "L011357.A1"
    kind := .declaration
    subject := «이법»
    cond := fun _ _ => True
    act := «개인정보의처리및보호에관한사항을정함으로써개인의자유와권리를보호_c28d60» }
-- refs (의미 연결 없음): L011357.A2.I1, L011357.A2.I2

/-! ## L011357.A7_5 -/
/-- L011357.A7_5.P1 N1 · role=composition · to_class=state · obj=보호위원회(body) · tgt=위원(person)
    축(role/class)은 Lean 의미에 들어가지 않음 — 색인·검수용 메타데이터. -/
def A7_5.P1.N1 : Norm :=
  { src := "L011357.A7_5.P1"
    kind := .prohibition
    subject := «임면권자»
    cond := fun _ _ => True
    act := «그의사에반하여면직또는해촉하지아니한다»
    exc := fun w x => «장기간심신장애로인하여직무를수행할수없게된경우» w x ∨ «제7조의7의결격사유에해당하는경우» w x ∨ «이법또는그밖의다른법률에따른직무상의의무를위반한경우» w x }
-- refs (의미 연결 없음): L011357.A7_7

/-- L011357.A7_5.P2 N2 · role=composition · to_class=official · obj=보호위원회(body) · tgt=직무(act)
    축(role/class)은 Lean 의미에 들어가지 않음 — 색인·검수용 메타데이터. -/
def A7_5.P2.N2 : Norm :=
  { src := "L011357.A7_5.P2"
    kind := .declaration
    subject := «위원»
    cond := fun _ _ => True
    act := «법률과양심에따라독립적으로직무를수행한다» }

/-! ## L011357.A6 -/
/-- L011357.A6.P1 N1 · role=scope · to_class=none · obj=개인정보의 처리 및 보호(act) · tgt=이 법에서 정하는 바(rule)
    축(role/class)은 Lean 의미에 들어가지 않음 — 색인·검수용 메타데이터. -/
def A6.P1.N1 : Norm :=
  { src := "L011357.A6.P1"
    kind := .declaration
    subject := «-»
    cond := fun _ _ => True
    act := «이법에서정하는바에따른다»
    exc := fun w x => «다른법률에특별한규정이있는경우» w x }
-- refs (의미 연결 없음): L011357.A2.I1, L011357.A2.I2

/-- L011357.A6.P2 N2 · role=scope · to_class=none · obj=개인정보의 처리 및 보호에 관한 다른 법률(rule) · tgt=이 법의 목적과 원칙(rule)
    축(role/class)은 Lean 의미에 들어가지 않음 — 색인·검수용 메타데이터. -/
def A6.P2.N2 : Norm :=
  { src := "L011357.A6.P2"
    kind := .obligation
    subject := «-»
    cond := fun w x => «개인정보의처리및보호에관한다른법률을제정하거나개정하는경우» w x
    act := «이법의목적과원칙에맞도록하여야한다» }

/-! ## L011357.A7_13 -/
/-- L011357.A7_13 N1 · role=establishment · to_class=none · obj=보호위원회의 사무(act) · tgt=사무처(body)
    축(role/class)은 Lean 의미에 들어가지 않음 — 색인·검수용 메타데이터. -/
def A7_13.N1 : Norm :=
  { src := "L011357.A7_13"
    kind := .constitutive
    subject := «-»
    cond := fun _ _ => True
    act := «보호위원회의사무를처리하기위하여보호위원회에사무처를둔다» }
-- refs (의미 연결 없음): L011357.A7.P1

/-- L011357.A7_13 N2 · role=delegation · to_class=rulemaker · obj=보호위원회의 조직(body) · tgt=보호위원회의 조직에 관한 사항(body)
    축(role/class)은 Lean 의미에 들어가지 않음 — 색인·검수용 메타데이터. -/
def A7_13.N2 : Delegated Pred :=
  { src := "L011357.A7_13", instrument := "대통령", what := "보호위원회의 조직에 관한 사항은 대통령령으로 정한다" }

/-! ## L011357.A7_3 -/
/-- 정의 L011357.A7_3.P1: 보호위원회 -/
def «정의:보호위원회» : Pred := fun w x => «빈칸» w x ∧ (True)

/-- L011357.A7_3.P1 N1 · role=competence · to_class=official · obj=보호위원회의 소관 사무(body) · tgt=보호위원회(body)
    축(role/class)은 Lean 의미에 들어가지 않음 — 색인·검수용 메타데이터. -/
def A7_3.P1.N1 : Norm :=
  { src := "L011357.A7_3.P1"
    kind := .power
    subject := «위원장»
    cond := fun _ _ => True
    act := «보호위원회를대표하고» }

/-- L011357.A7_3.P1 N2 · role=competence · to_class=official · obj=보호위원회의 소관 사무(body) · tgt=보호위원회의 회의(proceeding)
    축(role/class)은 Lean 의미에 들어가지 않음 — 색인·검수용 메타데이터. -/
def A7_3.P1.N2 : Norm :=
  { src := "L011357.A7_3.P1"
    kind := .power
    subject := «위원장»
    cond := fun _ _ => True
    act := «보호위원회의회의를주재하며» }

/-- L011357.A7_3.P1 N3 · role=competence · to_class=official · obj=보호위원회의 소관 사무(body) · tgt=소관 사무(보호위원회의 소관 사무)(act)
    축(role/class)은 Lean 의미에 들어가지 않음 — 색인·검수용 메타데이터. -/
def A7_3.P1.N3 : Norm :=
  { src := "L011357.A7_3.P1"
    kind := .power
    subject := «위원장»
    cond := fun _ _ => True
    act := «소관사무를총괄한다» }

/-- L011357.A7_3.P2 N4 · role=composition · to_class=official · obj=위원장 직무(body) · tgt=그 직무(위원장 직무)(act)
    축(role/class)은 Lean 의미에 들어가지 않음 — 색인·검수용 메타데이터. -/
def A7_3.P2.N4 : Norm :=
  { src := "L011357.A7_3.P2"
    kind := .constitutive
    subject := «부위원장»
    cond := fun w x => «부득이한사유로직무를수행할수없을때» w x
    act := «그직무(위원장직무)를대행하고» }

/-- L011357.A7_3.P2 N5 · role=composition · to_class=official · obj=위원장 직무(body) · tgt=위원장 직무(act)
    축(role/class)은 Lean 의미에 들어가지 않음 — 색인·검수용 메타데이터. -/
def A7_3.P2.N5 : Norm :=
  { src := "L011357.A7_3.P2"
    kind := .constitutive
    subject := «위원회가미리정하는위원»
    cond := fun w x => «위원장·부위원장이모두부득이한사유로직무를수행할수없을때» w x
    act := «위원장의직무를대행한다» }

/-- L011357.A7_3.P3 N6 · role=competence · to_class=official · obj=보호위원회의 소관 사무(body) · tgt=의견(act)
    축(role/class)은 Lean 의미에 들어가지 않음 — 색인·검수용 메타데이터. -/
def A7_3.P3.N6 : Norm :=
  { src := "L011357.A7_3.P3"
    kind := .power
    subject := «위원장»
    cond := fun _ _ => True
    act := «국회에출석하여보호위원회의소관사무에관하여의견을진술할수있으며» }

/-- L011357.A7_3.P3 N7 · role=competence · to_class=official · obj=보호위원회의 소관 사무(body) · tgt=보고 또는 답변(act)
    축(role/class)은 Lean 의미에 들어가지 않음 — 색인·검수용 메타데이터. -/
def A7_3.P3.N7 : Norm :=
  { src := "L011357.A7_3.P3"
    kind := .obligation
    subject := «위원장»
    cond := fun w x => «국회에서요구하면» w x
    act := «국회에서요구하면출석하여보고하거나답변하여야한다» }

/-- L011357.A7_3.P4 N8 · role=competence · to_class=official · obj=보호위원회의 소관 사무(body) · tgt=발언(act)
    축(role/class)은 Lean 의미에 들어가지 않음 — 색인·검수용 메타데이터. -/
def A7_3.P4.N8 : Norm :=
  { src := "L011357.A7_3.P4"
    kind := .power
    subject := «위원장»
    cond := fun _ _ => True
    act := «국무회의에출석하여발언할수있으며» }

/-- L011357.A7_3.P4 N9 · role=competence · to_class=official · obj=보호위원회의 소관 사무(body) · tgt=의안 제출 건의(act)
    축(role/class)은 Lean 의미에 들어가지 않음 — 색인·검수용 메타데이터. -/
def A7_3.P4.N9 : Norm :=
  { src := "L011357.A7_3.P4"
    kind := .power
    subject := «위원장»
    cond := fun _ _ => True
    act := «그소관사무(보호위원회의소관사무)에관하여국무총리에게의안제출을_c9188d» }

/-! ## L011357.A7_8 -/
/-- L011357.A7_8.I1 N1 · role=competence · to_class=agency · obj=개인정보(personal_data) · tgt=법령의 개선에 관한 사항(rule)
    축(role/class)은 Lean 의미에 들어가지 않음 — 색인·검수용 메타데이터. -/
def A7_8.I1.N1 : Norm :=
  { src := "L011357.A7_8.I1"
    kind := .power
    subject := «보호위원회»
    cond := fun _ _ => True
    act := «개인정보의보호와관련된법령의개선에관한사항(소관사무)을수행» }

/-- L011357.A7_8.I2 N2 · role=competence · to_class=agency · obj=개인정보(personal_data) · tgt=정책·제도·계획 수립·집행에 관한 사항(act)
    축(role/class)은 Lean 의미에 들어가지 않음 — 색인·검수용 메타데이터. -/
def A7_8.I2.N2 : Norm :=
  { src := "L011357.A7_8.I2"
    kind := .power
    subject := «보호위원회»
    cond := fun _ _ => True
    act := «개인정보보호와관련된정책·제도·계획수립·집행에관한사항(소관사_7d6b6b» }

/-- L011357.A7_8.I3 N3 · role=supervision · to_class=agency · obj=정보주체의 권리침해(act) · tgt=조사 및 이에 따른 처분에 관한 사항(measure)
    축(role/class)은 Lean 의미에 들어가지 않음 — 색인·검수용 메타데이터. -/
def A7_8.I3.N3 : Norm :=
  { src := "L011357.A7_8.I3"
    kind := .power
    subject := «보호위원회»
    cond := fun _ _ => True
    act := «정보주체의권리침해에대한조사및이에따른처분에관한사항(소관사무)_4ed94e» }

/-- L011357.A7_8.I4 N4 · role=competence · to_class=agency · obj=개인정보(personal_data) · tgt=고충처리·권리구제 및 분쟁의 조정(proceeding)
    축(role/class)은 Lean 의미에 들어가지 않음 — 색인·검수용 메타데이터. -/
def A7_8.I4.N4 : Norm :=
  { src := "L011357.A7_8.I4"
    kind := .power
    subject := «보호위원회»
    cond := fun _ _ => True
    act := «개인정보의처리와관련한고충처리·권리구제및개인정보에관한분쟁의조_e810fd» }

/-- L011357.A7_8.I5 N5 · role=competence · to_class=agency · obj=개인정보(personal_data) · tgt=국제기구 및 외국의 개인정보 보호기구와의 교류·협력(body)
    축(role/class)은 Lean 의미에 들어가지 않음 — 색인·검수용 메타데이터. -/
def A7_8.I5.N5 : Norm :=
  { src := "L011357.A7_8.I5"
    kind := .power
    subject := «보호위원회»
    cond := fun _ _ => True
    act := «개인정보보호를위한국제기구및외국의개인정보보호기구와의교류·협력_1a4ca7» }

/-- L011357.A7_8.I6 N6 · role=competence · to_class=agency · obj=개인정보(personal_data) · tgt=조사·연구, 교육 및 홍보에 관한 사항(act)
    축(role/class)은 Lean 의미에 들어가지 않음 — 색인·검수용 메타데이터. -/
def A7_8.I6.N6 : Norm :=
  { src := "L011357.A7_8.I6"
    kind := .power
    subject := «보호위원회»
    cond := fun _ _ => True
    act := «개인정보보호에관한법령·정책·제도·실태등의조사·연구,교육및홍_fff0ca» }

/-- L011357.A7_8.I7 N7 · role=competence · to_class=agency · obj=개인정보(personal_data) · tgt=기술개발의 지원·보급, 표준화 및 전문인력의 양성에 관한 사항(act)
    축(role/class)은 Lean 의미에 들어가지 않음 — 색인·검수용 메타데이터. -/
def A7_8.I7.N7 : Norm :=
  { src := "L011357.A7_8.I7"
    kind := .power
    subject := «보호위원회»
    cond := fun _ _ => True
    act := «개인정보보호에관한기술개발의지원·보급,기술의표준화및전문인력의_c635b3» }

/-- L011357.A7_8.I8 N8 · role=competence · to_class=agency · obj=개인정보(personal_data) · tgt=이 법 및 다른 법령에 따라 보호위원회의 사무로 규정된 사항(rule)
    축(role/class)은 Lean 의미에 들어가지 않음 — 색인·검수용 메타데이터. -/
def A7_8.I8.N8 : Norm :=
  { src := "L011357.A7_8.I8"
    kind := .power
    subject := «보호위원회»
    cond := fun _ _ => True
    act := «이법및다른법령에따라보호위원회의사무로규정된사항(소관사무)을수_68115b» }

/-! ## L011357.A3 -/
/-- L011357.A3.P1 N1 · role=conduct · to_class=private_entity · obj=개인정보(personal_data) · tgt=개인정보(personal_data)
    축(role/class)은 Lean 의미에 들어가지 않음 — 색인·검수용 메타데이터. -/
def A3.P1.N1 : Norm :=
  { src := "L011357.A3.P1"
    kind := .obligation
    subject := «개인정보처리자»
    cond := fun _ _ => True
    act := «개인정보의처리목적을명확하게하고목적에필요한범위에서최소한의개인_45d3dd» }
-- refs (의미 연결 없음): L011357.A2.I1, L011357.A2.I5

/-- L011357.A3.P2 N2 · role=conduct · to_class=private_entity · obj=개인정보(personal_data) · tgt=개인정보(personal_data)
    축(role/class)은 Lean 의미에 들어가지 않음 — 색인·검수용 메타데이터. -/
def A3.P2.N2 : Norm :=
  { src := "L011357.A3.P2"
    kind := .obligation
    subject := «개인정보처리자»
    cond := fun _ _ => True
    act := «처리목적에필요한범위에서적합하게개인정보를처리» }
-- refs (의미 연결 없음): L011357.A2.I1, L011357.A2.I2, L011357.A2.I5

/-- L011357.A3.P2 N3 · role=conduct · to_class=private_entity · obj=개인정보(personal_data) · tgt=개인정보(personal_data)
    축(role/class)은 Lean 의미에 들어가지 않음 — 색인·검수용 메타데이터. -/
def A3.P2.N3 : Norm :=
  { src := "L011357.A3.P2"
    kind := .prohibition
    subject := «개인정보처리자»
    cond := fun _ _ => True
    act := «목적외의용도로활용하여서는아니된다» }
-- refs (의미 연결 없음): L011357.A2.I1, L011357.A2.I5

/-- L011357.A3.P3 N4 · role=conduct · to_class=private_entity · obj=개인정보(personal_data) · tgt=개인정보(personal_data)
    축(role/class)은 Lean 의미에 들어가지 않음 — 색인·검수용 메타데이터. -/
def A3.P3.N4 : Norm :=
  { src := "L011357.A3.P3"
    kind := .obligation
    subject := «개인정보처리자»
    cond := fun _ _ => True
    act := «정확성,완전성및최신성이보장되도록» }
-- refs (의미 연결 없음): L011357.A2.I1, L011357.A2.I5

/-- L011357.A3.P4 N5 · role=conduct · to_class=private_entity · obj=개인정보(personal_data) · tgt=개인정보(personal_data)
    축(role/class)은 Lean 의미에 들어가지 않음 — 색인·검수용 메타데이터. -/
def A3.P4.N5 : Norm :=
  { src := "L011357.A3.P4"
    kind := .obligation
    subject := «개인정보처리자»
    cond := fun _ _ => True
    act := «권리침해가능성과위험정도를고려하여안전하게관리» }
-- refs (의미 연결 없음): L011357.A2.I1, L011357.A2.I3, L011357.A2.I5

/-- L011357.A3.P5 N6 · role=conduct · to_class=private_entity · obj=개인정보 처리에 관한 사항(record) · tgt=개인정보 처리방침 등 사항(record)
    축(role/class)은 Lean 의미에 들어가지 않음 — 색인·검수용 메타데이터. -/
def A3.P5.N6 : Norm :=
  { src := "L011357.A3.P5"
    kind := .obligation
    subject := «개인정보처리자»
    cond := fun _ _ => True
    act := «개인정보처리방침등처리에관한사항을공개» }
-- refs (의미 연결 없음): L011357.A2.I5, L011357.A30

/-- L011357.A3.P5 N7 · role=conduct · to_class=private_entity · obj=정보주체의 권리(right) · tgt=정보주체의 권리(right)
    축(role/class)은 Lean 의미에 들어가지 않음 — 색인·검수용 메타데이터. -/
def A3.P5.N7 : Norm :=
  { src := "L011357.A3.P5"
    kind := .obligation
    subject := «개인정보처리자»
    cond := fun _ _ => True
    act := «열람청구권등정보주체의권리를보장» }
-- refs (의미 연결 없음): L011357.A2.I3, L011357.A2.I5

/-- L011357.A3.P6 N8 · role=conduct · to_class=private_entity · obj=개인정보(personal_data) · tgt=개인정보(personal_data)
    축(role/class)은 Lean 의미에 들어가지 않음 — 색인·검수용 메타데이터. -/
def A3.P6.N8 : Norm :=
  { src := "L011357.A3.P6"
    kind := .obligation
    subject := «개인정보처리자»
    cond := fun _ _ => True
    act := «사생활침해를최소화하는방법으로개인정보를처리» }
-- refs (의미 연결 없음): L011357.A2.I1, L011357.A2.I2, L011357.A2.I5

/-- L011357.A3.P7 N9 · role=conduct · to_class=private_entity · obj=개인정보(personal_data) · tgt=개인정보(personal_data)
    축(role/class)은 Lean 의미에 들어가지 않음 — 색인·검수용 메타데이터. -/
def A3.P7.N9 : Norm :=
  { src := "L011357.A3.P7"
    kind := .obligation
    subject := «개인정보처리자»
    cond := fun _ _ => True
    act := «익명또는가명으로처리될수있도록» }
-- refs (의미 연결 없음): L011357.A2.I1, L011357.A2.I5

/-- L011357.A3.P8 N10 · role=principle · to_class=private_entity · obj=정보주체의 신뢰(act) · tgt=정보주체의 신뢰(act)
    축(role/class)은 Lean 의미에 들어가지 않음 — 색인·검수용 메타데이터. -/
def A3.P8.N10 : Norm :=
  { src := "L011357.A3.P8"
    kind := .obligation
    subject := «개인정보처리자»
    cond := fun _ _ => True
    act := «책임과의무를준수·실천함으로써정보주체의신뢰를얻기위하여노력» }
-- refs (의미 연결 없음): L011357.A2.I3, L011357.A2.I5

/-! ## L011357.A13 -/
/-- L011357.A13 N1 · role=competence · to_class=agency · obj=자율규제 시책(measure) · tgt=시책(measure)
    축(role/class)은 Lean 의미에 들어가지 않음 — 색인·검수용 메타데이터. -/
def A13.N1 : Norm :=
  { src := "L011357.A13"
    kind := .obligation
    subject := «보호위원회»
    cond := fun _ _ => True
    act := «다음각호의필요한시책을마련하여야한다» }
-- refs (의미 연결 없음): L011357.A2.I1, L011357.A2.I5, L011357.A7.P1

/-! ## L011357.A7_11 -/
/-- L011357.A7_11.P1 N1 · role=procedure · to_class=official · obj=심의ㆍ의결(proceeding) · tgt=-(body)
    축(role/class)은 Lean 의미에 들어가지 않음 — 색인·검수용 메타데이터. -/
def A7_11.P1.N1 : Norm :=
  { src := "L011357.A7_11.P1"
    kind := .constitutive
    subject := «위원»
    cond := fun w x => «위원또는그배우자나배우자였던자가해당사안의당사자가되거나그사건에_b0a190» w x ∨ «위원이해당사안의당사자와친족이거나친족이었던경우» w x ∨ «위원이해당사안에관하여증언,감정,법률자문을한경우» w x ∨ «위원이해당사안에관하여당사자의대리인으로서관여하거나관여하였던경_6ef1f5» w x ∨ «위원이나위원이속한공공기관ㆍ법인또는단체등이조언등지원을하고있는_7a2cce» w x
    act := «심의ㆍ의결에서제척된다» }

/-- L011357.A7_11.P2 N2 · role=procedure · to_class=individual · obj=기피 신청(proceeding) · tgt=-(body)
    축(role/class)은 Lean 의미에 들어가지 않음 — 색인·검수용 메타데이터. -/
def A7_11.P2.N2 : Norm :=
  { src := "L011357.A7_11.P2"
    kind := .permission
    subject := «당사자»
    cond := fun w x => «위원에게심의ㆍ의결의공정을기대하기어려운사정이있는경우» w x
    act := «기피신청을할수있다» }

/-- L011357.A7_11.P2 N3 · role=procedure · to_class=agency · obj=기피 신청(proceeding) · tgt=기피 신청(proceeding)
    축(role/class)은 Lean 의미에 들어가지 않음 — 색인·검수용 메타데이터. -/
def A7_11.P2.N3 : Norm :=
  { src := "L011357.A7_11.P2"
    kind := .power
    subject := «보호위원회»
    cond := fun _ _ => True
    act := «의결로이를(기피신청)결정한다» }

/-- L011357.A7_11.P3 N4 · role=procedure · to_class=official · obj=해당 사안(proceeding) · tgt=-(body)
    축(role/class)은 Lean 의미에 들어가지 않음 — 색인·검수용 메타데이터. -/
def A7_11.P3.N4 : Norm :=
  { src := "L011357.A7_11.P3"
    kind := .permission
    subject := «위원»
    cond := fun w x => «제1항또는제2항의사유가있는경우» w x
    act := «해당사안에대하여회피할수있다» }

/-! ## L011357.A9 -/
/-- L011357.A9.P1 N1 · role=competence · to_class=agency · obj=기본계획(record) · tgt=기본계획(record)
    축(role/class)은 Lean 의미에 들어가지 않음 — 색인·검수용 메타데이터. -/
def A9.P1.N1 : Norm :=
  { src := "L011357.A9.P1"
    kind := .obligation
    subject := «보호위원회»
    cond := fun _ _ => True
    act := fun w x => «3년마다개인정보보호기본계획을관계중앙행정기관의장과협의하여수립_5a2301» w x ∧ OT.timely "3년마다" "L011357.A9.P1" "3년마다 개인정보 보호 기본계획을 관계 중앙행정기관의 " w x }

/-- L011357.A9.P2.I1 N2 · role=competence · to_class=agency · obj=기본계획(record) · tgt=개인정보 보호의 기본목표와 추진방향(record)
    축(role/class)은 Lean 의미에 들어가지 않음 — 색인·검수용 메타데이터. -/
def A9.P2.I1.N2 : Norm :=
  { src := "L011357.A9.P2.I1"
    kind := .obligation
    subject := «보호위원회»
    cond := fun _ _ => True
    act := «기본계획에개인정보보호의기본목표와추진방향을포함» }

/-- L011357.A9.P2.I2 N3 · role=competence · to_class=agency · obj=기본계획(record) · tgt=개인정보 보호와 관련된 제도 및 법령의 개선(record)
    축(role/class)은 Lean 의미에 들어가지 않음 — 색인·검수용 메타데이터. -/
def A9.P2.I2.N3 : Norm :=
  { src := "L011357.A9.P2.I2"
    kind := .obligation
    subject := «보호위원회»
    cond := fun _ _ => True
    act := «기본계획에개인정보보호와관련된제도및법령의개선을포함» }

/-- L011357.A9.P2.I3 N4 · role=competence · to_class=agency · obj=기본계획(record) · tgt=개인정보 침해 방지를 위한 대책(record)
    축(role/class)은 Lean 의미에 들어가지 않음 — 색인·검수용 메타데이터. -/
def A9.P2.I3.N4 : Norm :=
  { src := "L011357.A9.P2.I3"
    kind := .obligation
    subject := «보호위원회»
    cond := fun _ _ => True
    act := «기본계획에개인정보침해방지를위한대책을포함» }

/-- L011357.A9.P2.I4 N5 · role=competence · to_class=agency · obj=기본계획(record) · tgt=개인정보 보호 자율규제의 활성화(record)
    축(role/class)은 Lean 의미에 들어가지 않음 — 색인·검수용 메타데이터. -/
def A9.P2.I4.N5 : Norm :=
  { src := "L011357.A9.P2.I4"
    kind := .obligation
    subject := «보호위원회»
    cond := fun _ _ => True
    act := «기본계획에개인정보보호자율규제의활성화를포함» }

/-- L011357.A9.P2.I5 N6 · role=competence · to_class=agency · obj=기본계획(record) · tgt=개인정보 보호 교육ㆍ홍보의 활성화(record)
    축(role/class)은 Lean 의미에 들어가지 않음 — 색인·검수용 메타데이터. -/
def A9.P2.I5.N6 : Norm :=
  { src := "L011357.A9.P2.I5"
    kind := .obligation
    subject := «보호위원회»
    cond := fun _ _ => True
    act := «기본계획에개인정보보호교육ㆍ홍보의활성화를포함» }

/-- L011357.A9.P2.I6 N7 · role=competence · to_class=agency · obj=기본계획(record) · tgt=개인정보 보호를 위한 전문인력의 양성(act)
    축(role/class)은 Lean 의미에 들어가지 않음 — 색인·검수용 메타데이터. -/
def A9.P2.I6.N7 : Norm :=
  { src := "L011357.A9.P2.I6"
    kind := .obligation
    subject := «보호위원회»
    cond := fun _ _ => True
    act := «기본계획에개인정보보호를위한전문인력의양성을포함» }

/-- L011357.A9.P2.I7 N8 · role=competence · to_class=agency · obj=기본계획(record) · tgt=그 밖에 개인정보 보호를 위하여 필요한 사항(record)
    축(role/class)은 Lean 의미에 들어가지 않음 — 색인·검수용 메타데이터. -/
def A9.P2.I7.N8 : Norm :=
  { src := "L011357.A9.P2.I7"
    kind := .obligation
    subject := «보호위원회»
    cond := fun _ _ => True
    act := «기본계획에그밖에개인정보보호를위하여필요한사항을포함» }

/-- L011357.A9.P3 N9 · role=competence · to_class=mixed · obj=기본계획(record) · tgt=기본계획(record)
    축(role/class)은 Lean 의미에 들어가지 않음 — 색인·검수용 메타데이터. -/
def A9.P3.N9 : Norm :=
  { src := "L011357.A9.P3"
    kind := .permission
    subject := «국회,법원,헌법재판소,중앙선거관리위원회»
    cond := fun _ _ => True
    act := «해당기관(그소속기관을포함한다)의개인정보보호를위한기본계획을수_a8b605» }

/-! ## L011357.A11_2 -/
/-- L011357.A11_2.P1 N1 · role=supervision · to_class=agency · obj=개인정보 보호수준 평가(act) · tgt=중앙행정기관 및 그 소속기관, 지방자치단체, 그 밖에 대통령령으로 정하는 기관(body)
    축(role/class)은 Lean 의미에 들어가지 않음 — 색인·검수용 메타데이터. -/
def A11_2.P1.N1 : Norm :=
  { src := "L011357.A11_2.P1"
    kind := .obligation
    subject := «보호위원회»
    cond := fun _ _ => True
    act := fun w x => «매년개인정보보호정책ㆍ업무의수행및이법에따른의무의준수여부등을평_fccfcd» w x ∧ OT.timely "매년" "L011357.A11_2.P1" "매년 개인정보 보호 정책ㆍ업무의 수행 및 이 법에 따른" w x }

/-- L011357.A11_2.P2 N2 · role=supervision · to_class=agency · obj=개인정보 보호수준 평가(act) · tgt=관련 자료(record)
    축(role/class)은 Lean 의미에 들어가지 않음 — 색인·검수용 메타데이터. -/
def A11_2.P2.N2 : Norm :=
  { src := "L011357.A11_2.P2"
    kind := .power
    subject := «보호위원회»
    cond := fun w x => «개인정보보호수준평가에필요한경우» w x
    act := «해당공공기관의장에게관련자료를제출하게할수있다» }

/-- L011357.A11_2.P3 N3 · role=supervision · to_class=agency · obj=개인정보 보호수준 평가(act) · tgt=개인정보 보호수준 평가의 결과(record)
    축(role/class)은 Lean 의미에 들어가지 않음 — 색인·검수용 메타데이터. -/
def A11_2.P3.N3 : Norm :=
  { src := "L011357.A11_2.P3"
    kind := .power
    subject := «보호위원회»
    cond := fun _ _ => True
    act := «개인정보보호수준평가의결과를인터넷홈페이지등을통하여공개할수있다» }

/-- L011357.A11_2.P4 N4 · role=supervision · to_class=agency · obj=개인정보 보호수준 평가(act) · tgt=우수기관 및 그 소속 직원(person)
    축(role/class)은 Lean 의미에 들어가지 않음 — 색인·검수용 메타데이터. -/
def A11_2.P4.N4 : Norm :=
  { src := "L011357.A11_2.P4"
    kind := .power
    subject := «보호위원회»
    cond := fun w x => «개인정보보호수준평가의결과에따라» w x
    act := «우수기관및그소속직원에대하여포상할수있고» }

/-- L011357.A11_2.P4 N5 · role=supervision · to_class=agency · obj=개인정보 보호(act) · tgt=개선(act)
    축(role/class)은 Lean 의미에 들어가지 않음 — 색인·검수용 메타데이터. -/
def A11_2.P4.N5 : Norm :=
  { src := "L011357.A11_2.P4"
    kind := .power
    subject := «보호위원회»
    cond := fun w x => «개인정보보호를위하여필요하다고인정하면» w x
    act := «해당공공기관의장에게개선을권고할수있다» }

/-- L011357.A11_2.P4 N6 · role=supervision · to_class=agency · obj=개선 권고(act) · tgt=개선(act)
    축(role/class)은 Lean 의미에 들어가지 않음 — 색인·검수용 메타데이터. -/
def A11_2.P4.N6 : Norm :=
  { src := "L011357.A11_2.P4"
    kind := .obligation
    subject := «권고를받은공공기관의장»
    cond := fun w x => «권고를받은경우» w x
    act := «이를(개선을)이행하기위하여성실하게노력하여야하며» }

/-- L011357.A11_2.P4 N7 · role=procedure · to_class=agency · obj=개선 권고(act) · tgt=조치 결과(record)
    축(role/class)은 Lean 의미에 들어가지 않음 — 색인·검수용 메타데이터. -/
def A11_2.P4.N7 : Norm :=
  { src := "L011357.A11_2.P4"
    kind := .obligation
    subject := «권고를받은공공기관의장»
    cond := fun _ _ => True
    act := «그조치결과를보호위원회에알려야한다» }

/-- L011357.A11_2.P5 N8 · role=delegation · to_class=rulemaker · obj=개인정보 보호수준 평가의 기준ㆍ방법ㆍ절차 및 자료 제출의 범위(rule) · tgt=개인정보 보호수준 평가의 기준ㆍ방법ㆍ절차 및 제2항에 따른 자료 제출의 범위(rule)
    축(role/class)은 Lean 의미에 들어가지 않음 — 색인·검수용 메타데이터. -/
def A11_2.P5.N8 : Delegated Pred :=
  { src := "L011357.A11_2.P5", instrument := "대통령", what := "개인정보 보호수준 평가의 기준ㆍ방법ㆍ절차 및 제2항에 따른 자료 제출의 범위 등에 필요한 사항을 정한다" }

/-! ## L011357.A20 -/
/-- L011357.A20.P1.I1 N1 · role=conduct · to_class=private_entity · obj=개인정보(personal_data) · tgt=수집 출처(record)
    축(role/class)은 Lean 의미에 들어가지 않음 — 색인·검수용 메타데이터. -/
def A20.P1.I1.N1 : Norm :=
  { src := "L011357.A20.P1.I1"
    kind := .obligation
    subject := «개인정보처리자»
    cond := fun w x => «정보주체이외로부터수집한개인정보를처리하는때» w x ∧ «정보주체의요구가있으면» w x
    act := «수집출처를정보주체에게알려야한다» }
-- refs (의미 연결 없음): L011357.A20.P1

/-- L011357.A20.P1.I2 N2 · role=conduct · to_class=private_entity · obj=개인정보(personal_data) · tgt=처리 목적(record)
    축(role/class)은 Lean 의미에 들어가지 않음 — 색인·검수용 메타데이터. -/
def A20.P1.I2.N2 : Norm :=
  { src := "L011357.A20.P1.I2"
    kind := .obligation
    subject := «개인정보처리자»
    cond := fun w x => «정보주체이외로부터수집한개인정보를처리하는때» w x ∧ «정보주체의요구가있으면» w x
    act := «처리목적을정보주체에게알려야한다» }
-- refs (의미 연결 없음): L011357.A20.P1

/-- L011357.A20.P1.I3 N3 · role=conduct · to_class=private_entity · obj=개인정보(personal_data) · tgt=처리 정지 요구·동의 철회 권리가 있다는 사실(record)
    축(role/class)은 Lean 의미에 들어가지 않음 — 색인·검수용 메타데이터. -/
def A20.P1.I3.N3 : Norm :=
  { src := "L011357.A20.P1.I3"
    kind := .obligation
    subject := «개인정보처리자»
    cond := fun w x => «정보주체이외로부터수집한개인정보를처리하는때» w x ∧ «정보주체의요구가있으면» w x
    act := «처리정지요구·동의철회권리가있다는사실을정보주체에게알려야한다» }
-- refs (의미 연결 없음): L011357.A20.P1, L011357.A37

/-- L011357.A20.P2 N4 · role=conduct · to_class=private_entity · obj=개인정보(personal_data) · tgt=제1항 각 호의 모든 사항(record)
    축(role/class)은 Lean 의미에 들어가지 않음 — 색인·검수용 메타데이터. -/
def A20.P2.N4 : Norm :=
  { src := "L011357.A20.P2"
    kind := .obligation
    subject := «개인정보처리자»
    cond := fun w x => «제17조제1항제1호에따라정보주체이외로부터개인정보를수집하여처_edfe30» w x
    act := «제1항각호의모든사항을정보주체에게알려야한다»
    exc := fun w x => «수집한정보에연락처등정보주체에게알릴수있는개인정보가포함되지아니_0f9145» w x }
-- refs (의미 연결 없음): L011357.A20.P1, L011357.A17.P1.I1

/-- L011357.A20.P3 N5 · role=delegation · to_class=rulemaker · obj=알리는 시기·방법 및 절차(proceeding) · tgt=알리는 시기·방법 및 절차 등 필요한 사항(rule)
    축(role/class)은 Lean 의미에 들어가지 않음 — 색인·검수용 메타데이터. -/
def A20.P3.N5 : Delegated Pred :=
  { src := "L011357.A20.P3", instrument := "대통령", what := "알리는 시기·방법 및 절차 등 필요한 사항을 정한다" }

/-- L011357.A20.P4 N6 · role=scope · to_class=none · obj=제1항·제2항 본문(rule) · tgt=제1항·제2항 본문(rule)
    축(role/class)은 Lean 의미에 들어가지 않음 — 색인·검수용 메타데이터. -/
def A20.P4.N6 : Norm :=
  { src := "L011357.A20.P4"
    kind := .constitutive
    subject := «-»
    cond := fun w x => «통지를요구하는대상이되는개인정보가제32조제2항각호의어느하나에_da232c» w x ∨ «통지로인하여다른사람의생명ㆍ신체를해할우려가있거나다른사람의재산_f32312» w x
    act := «적용하지아니한다»
    exc := fun w x => «이법에따른정보주체의권리보다명백히우선하는경우에한한다» w x }
-- refs (의미 연결 없음): L011357.A20.P1, L011357.A20.P2, L011357.A32.P2

/-! ## L011357.A24 -/
/-- L011357.A24.P1 N1 · role=conduct · to_class=private_entity · obj=고유식별정보(personal_data) · tgt=고유식별정보(personal_data)
    축(role/class)은 Lean 의미에 들어가지 않음 — 색인·검수용 메타데이터. -/
def A24.P1.N1 : Norm :=
  { src := "L011357.A24.P1"
    kind := .prohibition
    subject := «개인정보처리자»
    cond := fun _ _ => True
    act := «고유식별정보를처리할수없다»
    exc := fun w x => «정보주체에게제15조제2항각호또는제17조제2항각호의사항을알리_137ced» w x ∨ «법령에서구체적으로고유식별정보의처리를요구하거나허용하는경우» w x }
-- refs (의미 연결 없음): L011357.A15.P2, L011357.A17.P2

/-- L011357.A24.P3 N2 · role=conduct · to_class=private_entity · obj=고유식별정보(personal_data) · tgt=안전성 확보에 필요한 조치(act)
    축(role/class)은 Lean 의미에 들어가지 않음 — 색인·검수용 메타데이터. -/
def A24.P3.N2 : Norm :=
  { src := "L011357.A24.P3"
    kind := .obligation
    subject := «개인정보처리자»
    cond := fun w x => «제1항각호에따라고유식별정보를처리하는경우» w x
    act := «고유식별정보를처리하는경우암호화등안전성확보에필요한조치를하여야_5d689c» }

/-- L011357.A24.P4 N3 · role=supervision · to_class=agency · obj=안전성 확보에 필요한 조치(act) · tgt=개인정보처리자(person)
    축(role/class)은 Lean 의미에 들어가지 않음 — 색인·검수용 메타데이터. -/
def A24.P4.N3 : Norm :=
  { src := "L011357.A24.P4"
    kind := .obligation
    subject := «보호위원회»
    cond := fun w x => «대통령령으로정하는기준에해당하는개인정보처리자» w x
    act := «대통령령으로정하는기준에해당하는개인정보처리자가안전성확보조치를_7ade5e» }

/-- L011357.A24.P5 N4 · role=supervision · to_class=agency · obj=조사(act) · tgt=전문기관(person)
    축(role/class)은 Lean 의미에 들어가지 않음 — 색인·검수용 메타데이터. -/
def A24.P5.N4 : Norm :=
  { src := "L011357.A24.P5"
    kind := .power
    subject := «보호위원회»
    cond := fun _ _ => True
    act := «전문기관으로하여금제4항에따른조사를수행하게할수있다» }

/-! ## L011357.A27 -/
/-- L011357.A27.P1 N1 · role=conduct · to_class=private_entity · obj=개인정보(personal_data) · tgt=다음 각 호의 사항(record)
    축(role/class)은 Lean 의미에 들어가지 않음 — 색인·검수용 메타데이터. -/
def A27.P1.N1 : Norm :=
  { src := "L011357.A27.P1"
    kind := .obligation
    subject := «개인정보처리자»
    cond := fun w x => «영업의전부또는일부의양도ㆍ합병등으로개인정보를다른사람에게이전하_7add90» w x
    act := «미리다음각호의사항을대통령령으로정하는방법에따라해당정보주체에게_48e9d2» }
-- refs (의미 연결 없음): L011357.A27.P1.I1, L011357.A27.P1.I2, L011357.A27.P1.I3

/-- L011357.A27.P2 N2 · role=conduct · to_class=private_entity · obj=개인정보(personal_data) · tgt=그 사실(개인정보를 이전받은 사실)(record)
    축(role/class)은 Lean 의미에 들어가지 않음 — 색인·검수용 메타데이터. -/
def A27.P2.N2 : Norm :=
  { src := "L011357.A27.P2"
    kind := .obligation
    subject := «영업양수자등»
    cond := fun w x => «개인정보를이전받았을때» w x
    act := «지체없이그사실을대통령령으로정하는방법에따라정보주체에게알려야한_f3207b»
    exc := fun w x => «개인정보처리자가제1항에따라그이전사실을이미알린경우» w x }
-- refs (의미 연결 없음): L011357.A27.P1

/-- L011357.A27.P3 N3 · role=conduct · to_class=private_entity · obj=개인정보(personal_data) · tgt=개인정보(personal_data)
    축(role/class)은 Lean 의미에 들어가지 않음 — 색인·검수용 메타데이터. -/
def A27.P3.N3 : Norm :=
  { src := "L011357.A27.P3"
    kind := .permission
    subject := «영업양수자등»
    cond := fun w x => «영업의양도ㆍ합병등으로개인정보를이전받은경우» w x
    act := «이전당시의본래목적으로만개인정보를이용하거나제3자에게제공할수있_27f8f0» }

/-- L011357.A27.P3 N4 · role=scope · to_class=private_entity · obj=영업양수자등(body) · tgt=영업양수자등(body)
    축(role/class)은 Lean 의미에 들어가지 않음 — 색인·검수용 메타데이터. -/
def A27.P3.N4 : Norm :=
  { src := "L011357.A27.P3"
    kind := .deeming
    subject := «영업양수자등»
    cond := fun w x => «영업의양도ㆍ합병등으로개인정보를이전받은경우» w x
    act := «개인정보처리자로본다» }

/-! ## L011357.A15 -/
/-- L011357.A15.P1 N1 · role=conduct · to_class=private_entity · obj=개인정보(personal_data) · tgt=개인정보(personal_data)
    축(role/class)은 Lean 의미에 들어가지 않음 — 색인·검수용 메타데이터. -/
def A15.P1.N1 : Norm :=
  { src := "L011357.A15.P1"
    kind := .permission
    subject := «개인정보처리자»
    cond := fun w x => «정보주체의동의를받은경우» w x ∨ «법률에특별한규정이있거나법령상의무를준수하기위하여불가피한경우» w x ∨ «공공기관이법령등에서정하는소관업무의수행을위하여불가피한경우» w x ∨ «정보주체와체결한계약을이행하거나계약을체결하는과정에서정보주체의_5c5cab» w x ∨ «명백히정보주체또는제3자의급박한생명,신체,재산의이익을위하여필_c31b1e» w x ∨ «개인정보처리자의정당한이익을달성하기위하여필요한경우로서명백하게_53ae34» w x ∨ «공중위생등공공의안전과안녕을위하여긴급히필요한경우» w x
    act := «개인정보를수집할수있다» }
-- refs (의미 연결 없음): L011357.A2.I1, L011357.A2.I5, L011357.A2.I3, L011357.A2.I6

/-- L011357.A15.P1 N2 · role=conduct · to_class=private_entity · obj=개인정보(personal_data) · tgt=개인정보(personal_data)
    축(role/class)은 Lean 의미에 들어가지 않음 — 색인·검수용 메타데이터. -/
def A15.P1.N2 : Norm :=
  { src := "L011357.A15.P1"
    kind := .permission
    subject := «개인정보처리자»
    cond := fun w x => «수집목적의범위에서» w x
    act := «그수집목적의범위에서이용할수있다» }

/-- L011357.A15.P2 N3 · role=procedure · to_class=private_entity · obj=동의(right) · tgt=동의(right)
    축(role/class)은 Lean 의미에 들어가지 않음 — 색인·검수용 메타데이터. -/
def A15.P2.N3 : Norm :=
  { src := "L011357.A15.P2"
    kind := .obligation
    subject := «개인정보처리자»
    cond := fun w x => «다음각호의어느하나의사항을변경하는경우» w x
    act := «이를알리고동의를받아야한다» }
-- refs (의미 연결 없음): L011357.A15.P1.I1

/-- L011357.A15.P2.I1 N4 · role=procedure · to_class=private_entity · obj=알릴 사항(record) · tgt=수집ㆍ이용 목적(record)
    축(role/class)은 Lean 의미에 들어가지 않음 — 색인·검수용 메타데이터. -/
def A15.P2.I1.N4 : Norm :=
  { src := "L011357.A15.P2.I1"
    kind := .obligation
    subject := «개인정보처리자»
    cond := fun _ _ => True
    act := «알아야한다:개인정보의수집ㆍ이용목적» }
-- refs (의미 연결 없음): L011357.A2.I1

/-- L011357.A15.P2.I2 N5 · role=procedure · to_class=private_entity · obj=알릴 사항(record) · tgt=수집하려는 개인정보의 항목(record)
    축(role/class)은 Lean 의미에 들어가지 않음 — 색인·검수용 메타데이터. -/
def A15.P2.I2.N5 : Norm :=
  { src := "L011357.A15.P2.I2"
    kind := .obligation
    subject := «개인정보처리자»
    cond := fun _ _ => True
    act := «알아야한다:수집하려는개인정보의항목» }
-- refs (의미 연결 없음): L011357.A2.I1

/-- L011357.A15.P2.I3 N6 · role=procedure · to_class=private_entity · obj=알릴 사항(record) · tgt=보유 및 이용 기간(record)
    축(role/class)은 Lean 의미에 들어가지 않음 — 색인·검수용 메타데이터. -/
def A15.P2.I3.N6 : Norm :=
  { src := "L011357.A15.P2.I3"
    kind := .obligation
    subject := «개인정보처리자»
    cond := fun _ _ => True
    act := «알아야한다:개인정보의보유및이용기간» }
-- refs (의미 연결 없음): L011357.A2.I1

/-- L011357.A15.P2.I4 N7 · role=procedure · to_class=private_entity · obj=알릴 사항(record) · tgt=동의 거부 권리·불이익 내용(record)
    축(role/class)은 Lean 의미에 들어가지 않음 — 색인·검수용 메타데이터. -/
def A15.P2.I4.N7 : Norm :=
  { src := "L011357.A15.P2.I4"
    kind := .obligation
    subject := «개인정보처리자»
    cond := fun _ _ => True
    act := «알아야한다:동의거부권리및불이익내용» }

/-- L011357.A15.P3 N8 · role=conduct · to_class=private_entity · obj=개인정보(personal_data) · tgt=개인정보(personal_data)
    축(role/class)은 Lean 의미에 들어가지 않음 — 색인·검수용 메타데이터. -/
def A15.P3.N8 : Norm :=
  { src := "L011357.A15.P3"
    kind := .permission
    subject := «개인정보처리자»
    cond := fun w x => «당초수집목적과합리적으로관련된범위에서» w x
    act := «대통령령으로정하는바에따라정보주체의동의없이개인정보를이용할수있_3c4216» }
-- refs (의미 연결 없음): L011357.A2.I1, L011357.A2.I5, L011357.A2.I3

/-! ## L011357.A28_7 -/
/-- L011357.A28_7 N1 · role=scope · to_class=none · obj=가명정보(personal_data) · tgt=제20조, 제20조의2, 제27조, 제34조제1항ㆍ제2항, 제35조, 제35조의2, 제36조 및 제37조(rule)
    축(role/class)은 Lean 의미에 들어가지 않음 — 색인·검수용 메타데이터. -/
def A28_7.N1 : Norm :=
  { src := "L011357.A28_7"
    kind := .constitutive
    subject := «-»
    cond := fun _ _ => True
    act := «제28조의2또는제28조의3에따라처리된가명정보는…35조의2,_f4fa70» }
-- refs (의미 연결 없음): L011357.A28_2, L011357.A28_3, L011357.A20, L011357.A20_2, L011357.A27, L011357.A34.P1, L011357.A34.P2, L011357.A35, L011357.A35_2, L011357.A36, L011357.A37

/-! ## L011357.A22 -/
/-- L011357.A22.P1 N1 · role=procedure · to_class=private_entity · obj=동의(right) · tgt=동의 사항(record)
    축(role/class)은 Lean 의미에 들어가지 않음 — 색인·검수용 메타데이터. -/
def A22.P1.N1 : Norm :=
  { src := "L011357.A22.P1"
    kind := .obligation
    subject := «개인정보처리자»
    cond := fun _ _ => True
    act := «각각의동의사항을구분하여정보주체가이를명확하게인지할수있도록알리_ceadc1» }
-- refs (의미 연결 없음): L011357.A22_2.P1

/-- L011357.A22.P1 N2 · role=procedure · to_class=private_entity · obj=동의(right) · tgt=동의 사항(record)
    축(role/class)은 Lean 의미에 들어가지 않음 — 색인·검수용 메타데이터. -/
def A22.P1.N2 : Norm :=
  { src := "L011357.A22.P1"
    kind := .obligation
    subject := «개인정보처리자»
    cond := fun w x => «제15조제1항제1호에따라동의를받는경우» w x ∨ «제17조제1항제1호에따라동의를받는경우» w x ∨ «제18조제2항제1호에따라동의를받는경우» w x ∨ «제19조제1호에따라동의를받는경우» w x ∨ «제23조제1항제1호에따라동의를받는경우» w x ∨ «제24조제1항제1호에따라동의를받는경우» w x ∨ «재화나서비스를홍보하거나판매를권유하기위하여개인정보의처리에대한_2c4a2d» w x ∨ «그밖에정보주체를보호하기위하여동의사항을구분하여동의를받아야할필_51324c» w x
    act := «동의사항을구분하여각각동의를받아야한다» }

/-- L011357.A22.P2 N3 · role=procedure · to_class=private_entity · obj=동의 내용(record) · tgt=수집·이용 목적, 수집·이용하려는 개인정보의 항목 등 중요한 내용(record)
    축(role/class)은 Lean 의미에 들어가지 않음 — 색인·검수용 메타데이터. -/
def A22.P2.N3 : Norm :=
  { src := "L011357.A22.P2"
    kind := .obligation
    subject := «개인정보처리자»
    cond := fun w x => «제1항의동의를서면으로받을때» w x
    act := «수집·이용목적,항목등중요한내용을명확히표시하여알아보기쉽게하여_08c24b» }
-- refs (의미 연결 없음): L002000.A2.I1

/-- L011357.A22.P3 N4 · role=procedure · to_class=private_entity · obj=동의 없이 처리할 수 있는 개인정보(personal_data) · tgt=그 항목과 처리의 법적 근거(record)
    축(role/class)은 Lean 의미에 들어가지 않음 — 색인·검수용 메타데이터. -/
def A22.P3.N4 : Norm :=
  { src := "L011357.A22.P3"
    kind := .obligation
    subject := «개인정보처리자»
    cond := fun _ _ => True
    act := «그항목과처리의법적근거를구분하여공개하거나정보주체에게알려야한다» }
-- refs (의미 연결 없음): L011357.A30.P2

/-- L011357.A22.P3 N5 · role=procedure · to_class=private_entity · obj=입증책임(proceeding) · tgt=동의 없이 처리할 수 있는 개인정보(personal_data)
    축(role/class)은 Lean 의미에 들어가지 않음 — 색인·검수용 메타데이터. -/
def A22.P3.N5 : Norm :=
  { src := "L011357.A22.P3"
    kind := .constitutive
    subject := «개인정보처리자»
    cond := fun _ _ => True
    act := «동의없이처리할수있는개인정보라는입증책임은부담한다» }

/-- L011357.A22.P5 N6 · role=conduct · to_class=private_entity · obj=재화 또는 서비스의 제공(act) · tgt=정보주체(person)
    축(role/class)은 Lean 의미에 들어가지 않음 — 색인·검수용 메타데이터. -/
def A22.P5.N6 : Norm :=
  { src := "L011357.A22.P5"
    kind := .prohibition
    subject := «개인정보처리자»
    cond := fun w x => «정보주체가선택적으로동의할수있는사항을동의하지아니하거나제1항제_07cdbb» w x
    act := «재화또는서비스의제공을거부하여서는아니된다» }

/-- L011357.A22.P7 N7 · role=delegation · to_class=none · obj=동의 받는 세부적인 방법(proceeding) · tgt=동의 받는 세부적인 방법에 관하여 필요한 사항(proceeding)
    축(role/class)은 Lean 의미에 들어가지 않음 — 색인·검수용 메타데이터. -/
def A22.P7.N7 : Delegated Pred :=
  { src := "L011357.A22.P7", instrument := "-", what := "개인정보의 동의를 받는 세부적인 방법에 관하여 필요한 사항은 대통령령으로 정한다" }

/-! ## L011357.A25_2 -/
/-- L011357.A25_2.P1 N1 · role=conduct · to_class=anyone · obj=이동형 영상정보처리기기 운영(act) · tgt=사람 또는 그 사람과 관련된 사물의 영상(personal_data)
    축(role/class)은 Lean 의미에 들어가지 않음 — 색인·검수용 메타데이터. -/
def A25_2.P1.N1 : Norm :=
  { src := "L011357.A25_2.P1"
    kind := .prohibition
    subject := «이동형영상정보처리기기를운영하려는자»
    cond := fun _ _ => True
    act := «공개된장소에서이동형영상정보처리기기로사람또는그사람과관련된사물_4e58f1»
    exc := fun w x => «제15조제1항각호의어느하나에해당하는경우» w x ∨ «촬영사실을명확히표시하여정보주체가촬영사실을알수있도록하였음에도_7494cf» w x ∨ «그밖에제1호및제2호에준하는경우로서대통령령으로정하는경우» w x }
-- refs (의미 연결 없음): L011357.A15.P1, L011357.A25_2.P1.I1, L011357.A25_2.P1.I2

/-- L011357.A25_2.P2 N2 · role=conduct · to_class=anyone · obj=이동형 영상정보처리기기 운영(act) · tgt=사람 또는 그 사람과 관련된 사물의 영상(personal_data)
    축(role/class)은 Lean 의미에 들어가지 않음 — 색인·검수용 메타데이터. -/
def A25_2.P2.N2 : Norm :=
  { src := "L011357.A25_2.P2"
    kind := .prohibition
    subject := «누구든지»
    cond := fun _ _ => True
    act := «이동형영상정보처리기기로사람또는그사람과관련된사물의영상을촬영하_9ee2e1»
    exc := fun w x => «인명의구조·구급등을위하여필요한경우로서대통령령으로정하는경우» w x }

/-- L011357.A25_2.P3 N3 · role=procedure · to_class=anyone · obj=이동형 영상정보처리기기 운영(act) · tgt=촬영 사실(record)
    축(role/class)은 Lean 의미에 들어가지 않음 — 색인·검수용 메타데이터. -/
def A25_2.P3.N3 : Norm :=
  { src := "L011357.A25_2.P3"
    kind := .obligation
    subject := «(제1항각호에해당하여촬영하는자)»
    cond := fun _ _ => True
    act := «불빛,소리,안내판등대통령령으로정하는바에따라촬영사실을표시하고_d4bd1a» }
-- refs (의미 연결 없음): L011357.A25_2.P1

/- L011357.A25_2.P4 N4 · role=scope · to_class=none · obj=이동형 영상정보처리기기 운영(act) · tgt=제25조제6항부터 제8항까지의 규정(rule)
    축(role/class)은 Lean 의미에 들어가지 않음 — 색인·검수용 메타데이터. -/
-- TODO kind=mutatis: Core.lean 에 대응 구조 없음 (원문: 이동형 영상정보처리기기의 운영에 관하여 제25조제6항부터 제8항까지의 규정을 준용한다)

/-! ## L011357.A28_3 -/
/-- L011357.A28_3.P1 N1 · role=competence · to_class=designated · obj=가명정보의 결합(act) · tgt=가명정보의 결합(act)
    축(role/class)은 Lean 의미에 들어가지 않음 — 색인·검수용 메타데이터. -/
def A28_3.P1.N1 : Norm :=
  { src := "L011357.A28_3.P1"
    kind := .power
    subject := «전문기관»
    cond := fun w x => «통계작성,과학적연구,공익적기록보존등을위한» w x ∧ «서로다른개인정보처리자간의» w x
    act := «서로다른개인정보처리자간의가명정보의결합을수행한다» }
-- refs (의미 연결 없음): L011357.A28_2

/-- L011357.A28_3.P2 N2 · role=procedure · to_class=private_entity · obj=결합된 정보의 반출(act) · tgt=결합된 정보(act)
    축(role/class)은 Lean 의미에 들어가지 않음 — 색인·검수용 메타데이터. -/
def A28_3.P2.N2 : Norm :=
  { src := "L011357.A28_3.P2"
    kind := .obligation
    subject := «개인정보처리자»
    cond := fun _ _ => True
    act := «결합된정보를반출하려면가명정보또는제58조의2에해당하는정보로처_616e83» }
-- refs (의미 연결 없음): L011357.A58_2

/-- L011357.A28_3.P3 N3 · role=delegation · to_class=rulemaker · obj=결합 절차·방법, 전문기관 지정·취소, 관리·감독, 반출 및 승인 기준·절차(rule) · tgt=결합 절차와 방법, 전문기관의 지정과 지정 취소 기준·절차, 관리·감독, 반출 및 승인 기준·절차 등 필요한 사항(rule)
    축(role/class)은 Lean 의미에 들어가지 않음 — 색인·검수용 메타데이터. -/
def A28_3.P3.N3 : Delegated Pred :=
  { src := "L011357.A28_3.P3", instrument := "-", what := "결합 절차와 방법, 전문기관의 지정과 지정 취소 기준·절차, 관리·감독, 반출 및 승인 기준·절차 등 필요한 사항을 대통령령으로 정한다" }

/-! ## L011357.A28_9 -/
/-- L011357.A28_9.P1 N1 · role=supervision · to_class=private_entity · obj=개인정보의 국외 이전(act) · tgt=개인정보의 국외 이전(act)
    축(role/class)은 Lean 의미에 들어가지 않음 — 색인·검수용 메타데이터. -/
def A28_9.P1.N1 : Norm :=
  { src := "L011357.A28_9.P1"
    kind := .power
    subject := «보호위원회»
    cond := fun w x => «국외이전이계속되고있거나추가적인국외이전이예상되는경우» w x ∧ («제28조의8제1항,제4항또는제5항을위반한경우» w x ∨ «개인정보를이전받는자나개인정보가이전되는국가또는국제기구가이법에_d1923c» w x)
    act := «개인정보의국외이전을중지할것을명할수있다» }
-- refs (의미 연결 없음): L011357.A28_8.P1, L011357.A28_8.P4, L011357.A28_8.P5

/-- L011357.A28_9.P2 N2 · role=procedure · to_class=private_entity · obj=국외 이전 중지 명령(measure) · tgt=이의(proceeding)
    축(role/class)은 Lean 의미에 들어가지 않음 — 색인·검수용 메타데이터. -/
def A28_9.P2.N2 : Norm :=
  { src := "L011357.A28_9.P2"
    kind := .permission
    subject := «개인정보처리자»
    cond := fun w x => «제1항에따른국외이전중지명령을받은경우» w x
    act := fun w x => «국외이전중지명령에대해이의를제기할수있다» w x ∧ OT.timely "명령을 받은 날부터 7일 이내" "L011357.A28_9.P2" "국외 이전 중지 명령에 대해 이의를 제기할 수 있다" w x }

/-- L011357.A28_9.P3 N3 · role=delegation · to_class=rulemaker · obj=중지 명령의 기준·불복 절차 등(rule) · tgt=중지 명령의 기준, 불복 절차 등 필요한 사항(rule)
    축(role/class)은 Lean 의미에 들어가지 않음 — 색인·검수용 메타데이터. -/
def A28_9.P3.N3 : Delegated Pred :=
  { src := "L011357.A28_9.P3", instrument := "대통령령", what := "중지 명령의 기준, 불복 절차 등에 필요한 사항을 정한다" }

/-! ## L011357.A28_15 -/
/-- L011357.A28_15 N1 · role=scope · to_class=none · obj=특정 조항의 적용(rule) · tgt=제18조부터 제20조까지, 제20조의2, 제23조, 제24조, 제24조의2, 제25조, 제25조의2 및 제28조의8(rule)
    축(role/class)은 Lean 의미에 들어가지 않음 — 색인·검수용 메타데이터. -/
def A28_15.N1 : Norm :=
  { src := "L011357.A28_15"
    kind := .permission
    subject := «-»
    cond := fun w x => «제28조의12에따라개인정보를이용하는경우» w x
    act := «제28조의12에따라개인정보를이용하는경우그범위에서보호위원회의_e117f9» }
-- refs (의미 연결 없음): L011357.A28_12, L011357.A18, L011357.A20, L011357.A20_2, L011357.A23, L011357.A24, L011357.A24_2, L011357.A25, L011357.A25_2, L011357.A28_8

/-! ## L011357.A30 -/
/-- L011357.A30.P1 N1 · role=conduct · to_class=private_entity · obj=개인정보 처리방침(record) · tgt=개인정보 처리방침(record)
    축(role/class)은 Lean 의미에 들어가지 않음 — 색인·검수용 메타데이터. -/
def A30.P1.N1 : Norm :=
  { src := "L011357.A30.P1"
    kind := .obligation
    subject := «개인정보처리자»
    cond := fun _ _ => True
    act := «개인정보의처리방침(이하"개인정보처리방침"이라한다)을정하여야_25a9fa» }
-- refs (의미 연결 없음): L011357.A32, L011357.A21.P1, L011357.A23.P3, L011357.A28_2, L011357.A28_3, L011357.A31

/-- L011357.A30.P1 N2 · role=conduct · to_class=state · obj=개인정보 처리방침(record) · tgt=개인정보 처리방침(record)
    축(role/class)은 Lean 의미에 들어가지 않음 — 색인·검수용 메타데이터. -/
def A30.P1.N2 : Norm :=
  { src := "L011357.A30.P1"
    kind := .obligation
    subject := «공공기관»
    cond := fun _ _ => True
    act := «제32조에따라등록대상이되는개인정보파일에대하여개인정보처리방침_411d69» }
-- refs (의미 연결 없음): L011357.A32

/-- L011357.A30.P2 N3 · role=procedure · to_class=private_entity · obj=개인정보 처리방침(record) · tgt=개인정보 처리방침(record)
    축(role/class)은 Lean 의미에 들어가지 않음 — 색인·검수용 메타데이터. -/
def A30.P2.N3 : Norm :=
  { src := "L011357.A30.P2"
    kind := .obligation
    subject := «개인정보처리자»
    cond := fun w x => «개인정보처리방침을수립하거나변경하는경우» w x
    act := «개인정보처리방침을수립하거나변경하는경우정보주체가쉽게확인할수있_6fd83c» }

/-- L011357.A30.P3 N4 · role=scope · to_class=none · obj=개인정보 처리방침의 내용과 계약의 내용(record) · tgt=정보주체에게 유리한 것(record)
    축(role/class)은 Lean 의미에 들어가지 않음 — 색인·검수용 메타데이터. -/
def A30.P3.N4 : Norm :=
  { src := "L011357.A30.P3"
    kind := .constitutive
    subject := «-»
    cond := fun w x => «개인정보처리방침의내용과계약의내용이다른경우» w x
    act := «개인정보처리방침의내용과계약의내용이다른경우정보주체에게유리한것_47e5f3» }

/-- L011357.A30.P4 N5 · role=supervision · to_class=agency · obj=개인정보 처리방침의 작성지침(record) · tgt=개인정보 처리방침의 작성지침(record)
    축(role/class)은 Lean 의미에 들어가지 않음 — 색인·검수용 메타데이터. -/
def A30.P4.N5 : Norm :=
  { src := "L011357.A30.P4"
    kind := .power
    subject := «보호위원회»
    cond := fun _ _ => True
    act := «개인정보처리방침의작성지침을정하여개인정보처리자에게그준수를권장_9a9019» }

/-! ## L011357.A36 -/
/-- L011357.A36.P1 N1 · role=entitlement · to_class=individual · obj=개인정보의 정정·삭제(act) · tgt=개인정보의 정정 또는 삭제(act)
    축(role/class)은 Lean 의미에 들어가지 않음 — 색인·검수용 메타데이터. -/
def A36.P1.N1 : Norm :=
  { src := "L011357.A36.P1"
    kind := .permission
    subject := «정보주체»
    cond := fun _ _ => True
    act := «그개인정보의정정또는삭제를요구할수있다»
    exc := fun w x => «다른법령에서그개인정보가수집대상으로명시되어있는경우» w x }
-- refs (의미 연결 없음): L011357.A35

/-- L011357.A36.P2 N2 · role=procedure · to_class=private_entity · obj=개인정보의 정정·삭제(act) · tgt=개인정보(personal_data)
    축(role/class)은 Lean 의미에 들어가지 않음 — 색인·검수용 메타데이터. -/
def A36.P2.N2 : Norm :=
  { src := "L011357.A36.P2"
    kind := .obligation
    subject := «개인정보처리자»
    cond := fun w x => «제1항에따른정보주체의요구를받았을때» w x
    act := «지체없이그개인정보를조사하여정정·삭제등필요한조치를한후그결과를_217a56»
    exc := fun w x => «다른법령에특별한절차가규정되어있는경우» w x }
-- refs (의미 연결 없음): L011357.A36.P1

/-- L011357.A36.P3 N3 · role=procedure · to_class=private_entity · obj=개인정보의 삭제(act) · tgt=개인정보(personal_data)
    축(role/class)은 Lean 의미에 들어가지 않음 — 색인·검수용 메타데이터. -/
def A36.P3.N3 : Norm :=
  { src := "L011357.A36.P3"
    kind := .obligation
    subject := «개인정보처리자»
    cond := fun w x => «제2항에따라개인정보를삭제할때» w x
    act := «복구또는재생되지아니하도록조치하여야한다» }

/-- L011357.A36.P4 N4 · role=procedure · to_class=private_entity · obj=정정·삭제 요구가 단서에 해당한다는 내용(record) · tgt=그 내용(요구가 제1항 단서에 해당한다는 내용)(record)
    축(role/class)은 Lean 의미에 들어가지 않음 — 색인·검수용 메타데이터. -/
def A36.P4.N4 : Norm :=
  { src := "L011357.A36.P4"
    kind := .obligation
    subject := «개인정보처리자»
    cond := fun w x => «정보주체의요구가제1항단서에해당될때» w x
    act := «지체없이그내용을정보주체에게알려야한다» }

/-- L011357.A36.P5 N5 · role=procedure · to_class=private_entity · obj=정정·삭제 요구사항의 확인에 필요한 증거자료(record) · tgt=증거자료(record)
    축(role/class)은 Lean 의미에 들어가지 않음 — 색인·검수용 메타데이터. -/
def A36.P5.N5 : Norm :=
  { src := "L011357.A36.P5"
    kind := .permission
    subject := «개인정보처리자»
    cond := fun w x => «제2항에따른조사를할때필요하면» w x
    act := «증거자료를제출하게할수있다» }

/-- L011357.A36.P6 N6 · role=delegation · to_class=rulemaker · obj=정정·삭제 요구, 통지 방법 및 절차 등(proceeding) · tgt=정정 또는 삭제 요구, 통지 방법 및 절차 등에 필요한 사항(proceeding)
    축(role/class)은 Lean 의미에 들어가지 않음 — 색인·검수용 메타데이터. -/
def A36.P6.N6 : Delegated Pred :=
  { src := "L011357.A36.P6", instrument := "-", what := "정정·삭제 요구, 통지 방법 및 절차 등에 필요한 사항은 대통령령으로 정한다" }

/-! ## L011357.A28_12 -/
/-- L011357.A28_12.P1 N1 · role=conduct · to_class=private_entity · obj=개인정보(personal_data) · tgt=개인정보(personal_data)
    축(role/class)은 Lean 의미에 들어가지 않음 — 색인·검수용 메타데이터. -/
def A28_12.P1.N1 : Norm :=
  { src := "L011357.A28_12.P1"
    kind := .permission
    subject := «개인정보처리자»
    cond := fun w x => «영상,음성,이미지,부호및문자등처리되는정보의특성,인공지능기술_c97404» w x ∧ «개인정보의안전한처리를위한기술적ㆍ관리적ㆍ물리적조치가된환경에서_5147cd» w x ∧ «인공지능기술개발의목적이다음각목의어느하나를포함하고있는경우로서_5c1093» w x ∧ «제2항에따른보호위원회의심의ㆍ의결을거친경우» w x
    act := fun w x => «적법하게수집한개인정보를당초수집한목적외로이용할수있다» w x ∧ OT.timely "당초 수집한 목적 외" "L011357.A28_12.P1" "적법하게 수집한 개인정보를 당초 수집한 목적 외로 이용" w x }
-- refs (의미 연결 없음): L011357.A28_12.P2

/-- L011357.A28_12.P2 N2 · role=procedure · to_class=private_entity · obj=개인정보의 목적 외 이용(act) · tgt=보호위원회의 심의ㆍ의결(proceeding)
    축(role/class)은 Lean 의미에 들어가지 않음 — 색인·검수용 메타데이터. -/
def A28_12.P2.N2 : Norm :=
  { src := "L011357.A28_12.P2"
    kind := .obligation
    subject := «개인정보처리자»
    cond := fun w x => «제1항에따라개인정보를이용하려는경우» w x
    act := «제1항각호의요건갖추었는지여부에대하여보호위원회의심의ㆍ의결을받_1e5fe0» }
-- refs (의미 연결 없음): L011357.A28_12.P1

/-- L011357.A28_12.P2 N3 · role=procedure · to_class=agency · obj=조건(act) · tgt=조건(act)
    축(role/class)은 Lean 의미에 들어가지 않음 — 색인·검수용 메타데이터. -/
def A28_12.P2.N3 : Norm :=
  { src := "L011357.A28_12.P2"
    kind := .power
    subject := «보호위원회»
    cond := fun w x => «제2항에따른심의ㆍ의결을하는경우» w x
    act := «정보주체의권리보장및개인정보의안전한처리를위하여필요한범위에서조_ccc71e» }
-- refs (의미 연결 없음): L011357.A28_12.P2

/-- L011357.A28_12.P3 N4 · role=procedure · to_class=agency · obj=위험요인평가(proceeding) · tgt=위험요인평가(proceeding)
    축(role/class)은 Lean 의미에 들어가지 않음 — 색인·검수용 메타데이터. -/
def A28_12.P3.N4 : Norm :=
  { src := "L011357.A28_12.P3"
    kind := .obligation
    subject := «보호위원회»
    cond := fun w x => «민감정보ㆍ고유식별정보등의처리여부,정보주체의권리또는이익에미치_bc335d» w x
    act := «위험요인평가를하고그결과를제출하도록하여야한다» }
-- refs (의미 연결 없음): L011357.A28_12.P2

/-- L011357.A28_12.P4 N5 · role=procedure · to_class=agency · obj=심의ㆍ의결 절차(proceeding) · tgt=심의ㆍ의결 절차(proceeding)
    축(role/class)은 Lean 의미에 들어가지 않음 — 색인·검수용 메타데이터. -/
def A28_12.P4.N5 : Norm :=
  { src := "L011357.A28_12.P4"
    kind := .power
    subject := «보호위원회»
    cond := fun w x => «제2항에따른심의ㆍ의결을요청한내용이종전에심의ㆍ의결을거친인공지_04acd0» w x
    act := «보호위원회가정하여고시하는방법에따라심의ㆍ의결절차를간소화할수있_fa09f1» }
-- refs (의미 연결 없음): L011357.A28_12.P2

/-- L011357.A28_12.P5 N6 · role=procedure · to_class=private_entity · obj=개인정보 처리방침(record) · tgt=개인정보를 이용하는 목적과 유형(record)
    축(role/class)은 Lean 의미에 들어가지 않음 — 색인·검수용 메타데이터. -/
def A28_12.P5.N6 : Norm :=
  { src := "L011357.A28_12.P5"
    kind := .obligation
    subject := «개인정보처리자»
    cond := fun w x => «제1항및제2항에따라보호위원회의심의ㆍ의결을받아개인정보를이용하_9076de» w x
    act := «개인정보를이용하는목적과유형을개인정보처리방침에포함하여야한다» }
-- refs (의미 연결 없음): L011357.A30, L011357.A28_12.P1, L011357.A28_12.P2

/-- L011357.A28_12.P6.I1 N7 · role=procedure · to_class=agency · obj=심의ㆍ의결 공개 사항(record) · tgt=심의ㆍ의결을 요청한 자와 그 주요 내용(record)
    축(role/class)은 Lean 의미에 들어가지 않음 — 색인·검수용 메타데이터. -/
def A28_12.P6.I1.N7 : Norm :=
  { src := "L011357.A28_12.P6.I1"
    kind := .obligation
    subject := «보호위원회»
    cond := fun w x => «제2항에따라심의ㆍ의결한때» w x
    act := «심의ㆍ의결을요청한자와그주요내용을공개하여야한다» }
-- refs (의미 연결 없음): L011357.A28_12.P2

/-- L011357.A28_12.P6.I2 N8 · role=procedure · to_class=agency · obj=심의ㆍ의결 공개 사항(record) · tgt=위험요인평가 결과를 요약한 내용(record)
    축(role/class)은 Lean 의미에 들어가지 않음 — 색인·검수용 메타데이터. -/
def A28_12.P6.I2.N8 : Norm :=
  { src := "L011357.A28_12.P6.I2"
    kind := .obligation
    subject := «보호위원회»
    cond := fun w x => «제2항에따라심의ㆍ의결한때» w x
    act := «위험요인평가결과를요약한내용을공개하여야한다» }
-- refs (의미 연결 없음): L011357.A28_12.P2

/-- L011357.A28_12.P7 N9 · role=delegation · to_class=rulemaker · obj=심의ㆍ의결 요청 방법, 조건, 세부 심의 기준 및 절차, 위험요인평가 등(rule) · tgt=심의ㆍ의결 요청 방법, 조건, 세부 심의 기준 및 절차, 위험요인평가 등(rule)
    축(role/class)은 Lean 의미에 들어가지 않음 — 색인·검수용 메타데이터. -/
def A28_12.P7.N9 : Delegated Pred :=
  { src := "L011357.A28_12.P7", instrument := "-", what := "심의ㆍ의결 요청 방법, 조건, 세부 심의 기준 및 절차, 위험요인평가 등에 필요한 사항은 대통령령으로 정한다" }

/-! ## L011357.A32_2 -/
/-- L011357.A32_2.P1 N1 · role=competence · to_class=agency · obj=개인정보 보호 인증(act) · tgt=일련의 조치(act)
    축(role/class)은 Lean 의미에 들어가지 않음 — 색인·검수용 메타데이터. -/
def A32_2.P1.N1 : Norm :=
  { src := "L011357.A32_2.P1"
    kind := .power
    subject := «보호위원회»
    cond := fun _ _ => True
    act := fun w x => «개인정보처리자의개인정보처리및보호와관련한일련의조치가이법에부합_81385a» w x ∧ OT.timely "연 1회 이상" "L011357.A32_2.P1" "개인정보처리자의 개인정보 처리 및 보호와 관련한 일련의" w x
    exc := fun w x => «매출액,개인정보의처리규모등을고려하여대통령령으로정하는기준에해_da781b» w x }
-- refs (의미 연결 없음): L011357.A2.I1, L011357.A2.I5

/-- L011357.A32_2.P2 N2 · role=procedure · to_class=none · obj=인증의 유효기간(act) · tgt=인증(act)
    축(role/class)은 Lean 의미에 들어가지 않음 — 색인·검수용 메타데이터. -/
def A32_2.P2.N2 : Norm :=
  { src := "L011357.A32_2.P2"
    kind := .constitutive
    subject := «-»
    cond := fun _ _ => True
    act := fun w x => «제1항에따른인증의유효기간은3년으로한다» w x ∧ OT.timely "3년" "L011357.A32_2.P2" "제1항에 따른 인증의 유효기간은 3년으로 한다" w x }

/-- L011357.A32_2.P3 N3 · role=supervision · to_class=agency · obj=개인정보 보호 인증(act) · tgt=인증(act)
    축(role/class)은 Lean 의미에 들어가지 않음 — 색인·검수용 메타데이터. -/
def A32_2.P3.N3 : Norm :=
  { src := "L011357.A32_2.P3"
    kind := .power
    subject := «보호위원회»
    cond := fun w x => «거짓이나그밖의부정한방법으로개인정보보호인증을받은경우» w x ∨ «제4항에따른사후관리를거부또는방해한경우» w x ∨ «제8항에따른인증기준에미달하게된경우» w x ∨ «개인정보보호관련법령을위반하고그위반사유가중대한경우» w x
    act := «대통령령으로정하는바에따라제1항에따른인증을취소할수있다»
    exc := fun w x => «제1호에해당하는경우에는취소하여야한다» w x }
-- refs (의미 연결 없음): L011357.A32_2.P1, L011357.A32_2.P3.I1, L011357.A32_2.P3.I2, L011357.A32_2.P3.I3, L011357.A32_2.P3.I4

/-- L011357.A32_2.P4 N4 · role=supervision · to_class=agency · obj=사후관리(act) · tgt=사후관리(act)
    축(role/class)은 Lean 의미에 들어가지 않음 — 색인·검수용 메타데이터. -/
def A32_2.P4.N4 : Norm :=
  { src := "L011357.A32_2.P4"
    kind := .obligation
    subject := «보호위원회»
    cond := fun _ _ => True
    act := fun w x => «개인정보보호인증의실효성유지를위하여연1회이상사후관리를실시하여_98df44» w x ∧ OT.timely "연 1회 이상" "L011357.A32_2.P4" "개인정보 보호 인증의 실효성 유지를 위하여 연 1회 이" w x }

/-- L011357.A32_2.P5 N5 · role=competence · to_class=agency · obj=인증·취소·사후관리·심사원 관리 업무(act) · tgt=전문기관(body)
    축(role/class)은 Lean 의미에 들어가지 않음 — 색인·검수용 메타데이터. -/
def A32_2.P5.N5 : Norm :=
  { src := "L011357.A32_2.P5"
    kind := .power
    subject := «보호위원회»
    cond := fun _ _ => True
    act := «대통령령으로정하는전문기관으로하여금제1항에따른인증,제3항에따_cfb3e1» }
-- refs (의미 연결 없음): L011357.A32_2.P1, L011357.A32_2.P3, L011357.A32_2.P4, L011357.A32_2.P7

/-- L011357.A32_2.P6 N6 · role=entitlement · to_class=private_entity · obj=인증의 내용(record) · tgt=인증의 내용(record)
    축(role/class)은 Lean 의미에 들어가지 않음 — 색인·검수용 메타데이터. -/
def A32_2.P6.N6 : Norm :=
  { src := "L011357.A32_2.P6"
    kind := .permission
    subject := «제1항에따른인증을받은자»
    cond := fun _ _ => True
    act := «대통령령으로정하는바에따라인증의내용을표시하거나홍보할수있다» }

/-- L011357.A32_2.P7 N7 · role=delegation · to_class=rulemaker · obj=심사원의 자격 및 자격 취소 요건(body) · tgt=심사원의 자격 및 자격 취소 요건(body)
    축(role/class)은 Lean 의미에 들어가지 않음 — 색인·검수용 메타데이터. -/
def A32_2.P7.N7 : Delegated Pred :=
  { src := "L011357.A32_2.P7", instrument := "대통령", what := "심사원의 자격 및 자격 취소 요건 등에 관하여 그 밖에 필요한 사항을 고려하여 대통령령으로 정한다" }

/-- L011357.A32_2.P8 N8 · role=delegation · to_class=rulemaker · obj=인증의 기준·방법·절차(proceeding) · tgt=인증의 기준·방법·절차(proceeding)
    축(role/class)은 Lean 의미에 들어가지 않음 — 색인·검수용 메타데이터. -/
def A32_2.P8.N8 : Delegated Pred :=
  { src := "L011357.A32_2.P8", instrument := "대통령", what := "인증의 기준·방법·절차 등 필요한 사항을 대통령령으로 정한다" }

/-! ## L011357.A35_2 -/
/-- L011357.A35_2.P1 N1 · role=entitlement · to_class=individual · obj=개인정보(personal_data) · tgt=전송 요구(act)
    축(role/class)은 Lean 의미에 들어가지 않음 — 색인·검수용 메타데이터. -/
def A35_2.P1.N1 : Norm :=
  { src := "L011357.A35_2.P1"
    kind := .permission
    subject := «정보주체»
    cond := fun w x => «대통령령으로정하는기준에해당하는개인정보처리자» w x ∧ «정보주체가전송을요구하는개인정보가정보주체본인에관한개인정보로서_51e5b4» w x ∧ «전송을요구하는개인정보가개인정보처리자가수집한개인정보를기초로분_7d6690» w x ∧ «전송을요구하는개인정보가컴퓨터등정보처리장치로처리되는개인정보일_83706a» w x
    act := «전송할것을요구할수있다» }
-- refs (의미 연결 없음): L011357.A15.P1.I1, L011357.A23.P1.I1, L011357.A24.P1.I1, L011357.A15.P1.I4, L011357.A15.P1.I2, L011357.A15.P1.I3, L011357.A23.P1.I2, L011357.A24.P1.I2

/-- L011357.A35_2.P2 N2 · role=entitlement · to_class=individual · obj=전송 요구 대상인 개인정보(personal_data) · tgt=전송 요구(act)
    축(role/class)은 Lean 의미에 들어가지 않음 — 색인·검수용 메타데이터. -/
def A35_2.P2.N2 : Norm :=
  { src := "L011357.A35_2.P2"
    kind := .permission
    subject := «정보주체»
    cond := fun w x => «대통령령으로정하는기준에해당하는개인정보처리자» w x
    act := «전송할것을요구할수있다» }
-- refs (의미 연결 없음): L011357.A35_2.P1, L011357.A35_3.P1, L011357.A29

/-- L011357.A35_2.P3 N3 · role=conduct · to_class=private_entity · obj=전송 요구를 받은 개인정보(personal_data) · tgt=해당 정보(act)
    축(role/class)은 Lean 의미에 들어가지 않음 — 색인·검수용 메타데이터. -/
def A35_2.P3.N3 : Norm :=
  { src := "L011357.A35_2.P3"
    kind := .obligation
    subject := «개인정보처리자»
    cond := fun w x => «제1항및제2항에따른전송요구를받은경우» w x
    act := «전송하여야한다» }
-- refs (의미 연결 없음): L011357.A35_2.P1, L011357.A35_2.P2

/-- L011357.A35_2.P4 N4 · role=conduct · to_class=private_entity · obj=개인정보(personal_data) · tgt=개인정보(act)
    축(role/class)은 Lean 의미에 들어가지 않음 — 색인·검수용 메타데이터. -/
def A35_2.P4.N4 : Norm :=
  { src := "L011357.A35_2.P4"
    kind := .obligation
    subject := «개인정보처리자»
    cond := fun w x => «제1항및제2항에따른전송요구를받은경우» w x
    act := «전송하여야한다»
    overrides := ["L001586.A81_13", "L011177.A86"] }

/-- L011357.A35_2.P5 N5 · role=entitlement · to_class=individual · obj=전송 요구(act) · tgt=전송 요구(act)
    축(role/class)은 Lean 의미에 들어가지 않음 — 색인·검수용 메타데이터. -/
def A35_2.P5.N5 : Norm :=
  { src := "L011357.A35_2.P5"
    kind := .permission
    subject := «정보주체»
    cond := fun _ _ => True
    act := «전송요구를철회할수있다» }

/-- L011357.A35_2.P6 N6 · role=conduct · to_class=private_entity · obj=전송 요구(act) · tgt=전송 요구(act)
    축(role/class)은 Lean 의미에 들어가지 않음 — 색인·검수용 메타데이터. -/
def A35_2.P6.N6 : Norm :=
  { src := "L011357.A35_2.P6"
    kind := .permission
    subject := «개인정보처리자»
    cond := fun w x => «본인여부가확인되지아니하는경우등대통령령으로정하는경우» w x
    act := «전송요구를거절하거나전송을중단할수있다» }

/-- L011357.A35_2.P7 N7 · role=conduct · to_class=individual · obj=타인의 권리나 정당한 이익(right) · tgt=타인의 권리나 정당한 이익(right)
    축(role/class)은 Lean 의미에 들어가지 않음 — 색인·검수용 메타데이터. -/
def A35_2.P7.N7 : Norm :=
  { src := "L011357.A35_2.P7"
    kind := .prohibition
    subject := «정보주체»
    cond := fun _ _ => True
    act := «타인의권리나정당한이익을침해하여서는아니된다» }

/-- L011357.A35_2.P8 N8 · role=delegation · to_class=rulemaker · obj=전송 요구의 대상 정보 범위·방법·기한 등(proceeding) · tgt=전송 요구의 대상이 되는 정보의 범위, 전송 요구의 방법, 전송의 기한 및 방법, 전송 요구 철회의 방법, 전송 요구의 거절 및 전송 중단의 방법(proceeding)
    축(role/class)은 Lean 의미에 들어가지 않음 — 색인·검수용 메타데이터. -/
def A35_2.P8.N8 : Delegated Pred :=
  { src := "L011357.A35_2.P8", instrument := "-", what := "대통령령으로 정한다" }

/-! ## L011357.A18 -/
/-- L011357.A18.P1 N1 · role=conduct · to_class=private_entity · obj=개인정보(personal_data) · tgt=개인정보(personal_data)
    축(role/class)은 Lean 의미에 들어가지 않음 — 색인·검수용 메타데이터. -/
def A18.P1.N1 : Norm :=
  { src := "L011357.A18.P1"
    kind := .prohibition
    subject := «개인정보처리자»
    cond := fun _ _ => True
    act := «범위를초과하여이용하거나범위를초과하여제3자에게제공하여서는아니_8b31d9» }
-- refs (의미 연결 없음): L011357.A15.P1, L011357.A17.P1, L011357.A28_8.P1

/-- L011357.A18.P2 N2 · role=conduct · to_class=private_entity · obj=개인정보(personal_data) · tgt=개인정보(personal_data)
    축(role/class)은 Lean 의미에 들어가지 않음 — 색인·검수용 메타데이터. -/
def A18.P2.N2 : Norm :=
  { src := "L011357.A18.P2"
    kind := .permission
    subject := «개인정보처리자»
    cond := fun w x => «정보주체로부터별도의동의를받은경우» w x ∨ «다른법률에특별한규정이있는경우» w x ∨ «명백히정보주체또는제3자의급박한생명,신체,재산의이익을위하여필_c31b1e» w x ∨ «개인정보를목적외의용도로이용하거나이를제3자에게제공하지아니하면_a461eb» w x ∨ «조약,그밖의국제협정의이행을위하여외국정부또는국제기구에제공하기_934e17» w x ∨ «범죄의수사와공소의제기및유지를위하여필요한경우» w x ∨ «법원의재판업무수행을위하여필요한경우» w x ∨ «형(刑)및감호,보호처분의집행을위하여필요한경우» w x ∨ «공중위생등공공의안전과안녕을위하여긴급히필요한경우» w x
    act := «목적외의용도로이용하거나이를제3자에게제공할수있다»
    exc := fun w x => «정보주체또는제3자의이익을부당하게침해할우려가있을때» w x ∨ «제5호부터제9호까지에따른경우는공공기관의경우로한정» w x }
-- refs (의미 연결 없음): L011357.A18.P1

/-- L011357.A18.P3 N3 · role=procedure · to_class=private_entity · obj=알릴 사항(record) · tgt=알릴 사항(record)
    축(role/class)은 Lean 의미에 들어가지 않음 — 색인·검수용 메타데이터. -/
def A18.P3.N3 : Norm :=
  { src := "L011357.A18.P3"
    kind := .obligation
    subject := «개인정보처리자»
    cond := fun w x => «제2항제1호에따른동의를받을때» w x ∧ «다음각호의어느하나의사항을변경하는경우» w x
    act := «알리고동의를받아야한다» }
-- refs (의미 연결 없음): L011357.A18.P2.I1

/-- L011357.A18.P3.I1 N4 · role=procedure · to_class=private_entity · obj=알릴 사항(record) · tgt=개인정보를 제공받는 자(record)
    축(role/class)은 Lean 의미에 들어가지 않음 — 색인·검수용 메타데이터. -/
def A18.P3.I1.N4 : Norm :=
  { src := "L011357.A18.P3.I1"
    kind := .obligation
    subject := «개인정보처리자»
    cond := fun _ _ => True
    act := «알릴사항:개인정보를제공받는자» }

/-- L011357.A18.P3.I2 N5 · role=procedure · to_class=private_entity · obj=알릴 사항(record) · tgt=개인정보의 이용 목적(record)
    축(role/class)은 Lean 의미에 들어가지 않음 — 색인·검수용 메타데이터. -/
def A18.P3.I2.N5 : Norm :=
  { src := "L011357.A18.P3.I2"
    kind := .obligation
    subject := «개인정보처리자»
    cond := fun _ _ => True
    act := «알릴사항:개인정보의이용목적» }

/-- L011357.A18.P3.I3 N6 · role=procedure · to_class=private_entity · obj=알릴 사항(record) · tgt=이용 또는 제공하는 개인정보의 항목(record)
    축(role/class)은 Lean 의미에 들어가지 않음 — 색인·검수용 메타데이터. -/
def A18.P3.I3.N6 : Norm :=
  { src := "L011357.A18.P3.I3"
    kind := .obligation
    subject := «개인정보처리자»
    cond := fun _ _ => True
    act := «알릴사항:이용또는제공하는개인정보의항목» }

/-- L011357.A18.P3.I4 N7 · role=procedure · to_class=private_entity · obj=알릴 사항(record) · tgt=개인정보의 보유 및 이용 기간(record)
    축(role/class)은 Lean 의미에 들어가지 않음 — 색인·검수용 메타데이터. -/
def A18.P3.I4.N7 : Norm :=
  { src := "L011357.A18.P3.I4"
    kind := .obligation
    subject := «개인정보처리자»
    cond := fun _ _ => True
    act := «알릴사항:개인정보의보유및이용기간» }

/-- L011357.A18.P3.I5 N8 · role=procedure · to_class=private_entity · obj=알릴 사항(record) · tgt=동의 거부할 권리가 있다는 사실 및 불이익의 내용(record)
    축(role/class)은 Lean 의미에 들어가지 않음 — 색인·검수용 메타데이터. -/
def A18.P3.I5.N8 : Norm :=
  { src := "L011357.A18.P3.I5"
    kind := .obligation
    subject := «개인정보처리자»
    cond := fun _ _ => True
    act := «알릴사항:동의거부권리및불이익내용» }

/-- L011357.A18.P4 N9 · role=procedure · to_class=state · obj=목적 외 이용·제공의 법적 근거·목적·범위(record) · tgt=관보 또는 인터넷 홈페이지(record)
    축(role/class)은 Lean 의미에 들어가지 않음 — 색인·검수용 메타데이터. -/
def A18.P4.N9 : Norm :=
  { src := "L011357.A18.P4"
    kind := .obligation
    subject := «공공기관»
    cond := fun w x => «제2항제2호부터제6호까지,제8호부터제10호까지에따라목적외이_c65ae1» w x
    act := «관보또는인터넷홈페이지등에게재하여야한다» }
-- refs (의미 연결 없음): L011357.A18.P2.I2, L011357.A18.P2.I6, L011357.A18.P2.I8, L011357.A18.P2.I10

/-- L011357.A18.P5 N10 · role=conduct · to_class=private_entity · obj=개인정보의 목적 외 제공(personal_data) · tgt=개인정보를 제공받는 자(person)
    축(role/class)은 Lean 의미에 들어가지 않음 — 색인·검수용 메타데이터. -/
def A18.P5.N10 : Norm :=
  { src := "L011357.A18.P5"
    kind := .obligation
    subject := «개인정보처리자»
    cond := fun w x => «제2항각호의어느하나의경우에해당하여목적외의용도로제3자에게제공_c69b65» w x
    act := «제한을하거나필요한조치를마련하도록요청하여야한다» }
-- refs (의미 연결 없음): L011357.A18.P2

/-- L011357.A18.P5 N11 · role=conduct · to_class=private_entity · obj=개인정보의 안전성 확보(personal_data) · tgt=필요한 조치(act)
    축(role/class)은 Lean 의미에 들어가지 않음 — 색인·검수용 메타데이터. -/
def A18.P5.N11 : Norm :=
  { src := "L011357.A18.P5"
    kind := .obligation
    subject := «요청을받은자»
    cond := fun w x => «요청을받은경우» w x
    act := «안전성확보를위하여필요한조치를하여야한다» }

/-! ## L011357.A37_2 -/
/-- L011357.A37_2.P1 N1 · role=entitlement · to_class=individual · obj=자동화된 결정(act) · tgt=해당 결정(act)
    축(role/class)은 Lean 의미에 들어가지 않음 — 색인·검수용 메타데이터. -/
def A37_2.P1.N1 : Norm :=
  { src := "L011357.A37_2.P1"
    kind := .right
    subject := «정보주체»
    cond := fun w x => «완전히자동화된시스템으로개인정보를처리하여이루어지는결정이자신의_cdff28» w x
    act := «해당결정을거부할수있는권리를가진다»
    exc := fun w x => «자동화된결정이제15조제1항제1호·제2호및제4호에따라이루어지_baf78c» w x }
-- refs (의미 연결 없음): L014041.A20, L011357.A15.P1.I1, L011357.A15.P1.I2, L011357.A15.P1.I4

/-- L011357.A37_2.P2 N2 · role=entitlement · to_class=individual · obj=자동화된 결정(act) · tgt=설명 등(act)
    축(role/class)은 Lean 의미에 들어가지 않음 — 색인·검수용 메타데이터. -/
def A37_2.P2.N2 : Norm :=
  { src := "L011357.A37_2.P2"
    kind := .permission
    subject := «정보주체»
    cond := fun w x => «개인정보처리자가자동화된결정을한경우» w x
    act := «그결정에대하여설명등을요구할수있다» }
-- refs (의미 연결 없음): L011357.A37_2.P1

/-- L011357.A37_2.P3 N3 · role=conduct · to_class=private_entity · obj=자동화된 결정(act) · tgt=자동화된 결정·인적 개입에 의한 재처리·설명 등 필요한 조치(act)
    축(role/class)은 Lean 의미에 들어가지 않음 — 색인·검수용 메타데이터. -/
def A37_2.P3.N3 : Norm :=
  { src := "L011357.A37_2.P3"
    kind := .obligation
    subject := «개인정보처리자»
    cond := fun w x => «정보주체가자동화된결정을거부하거나이에대한설명등을요구한경우» w x ∧ «정당한사유가없는한» w x
    act := «자동화된결정을적용하지아니하거나인적개입에의한재처리·설명등필요_94aecd» }
-- refs (의미 연결 없음): L011357.A37_2.P1, L011357.A37_2.P2

/-- L011357.A37_2.P4 N4 · role=conduct · to_class=private_entity · obj=자동화된 결정의 기준·절차, 개인정보 처리 방식(record) · tgt=자동화된 결정의 기준과 절차, 개인정보가 처리되는 방식 등(record)
    축(role/class)은 Lean 의미에 들어가지 않음 — 색인·검수용 메타데이터. -/
def A37_2.P4.N4 : Norm :=
  { src := "L011357.A37_2.P4"
    kind := .obligation
    subject := «개인정보처리자»
    cond := fun _ _ => True
    act := «자동화된결정의기준과절차,개인정보가처리되는방식등을정보주체가쉽_df47da» }

/-- L011357.A37_2.P5 N5 · role=delegation · to_class=rulemaker · obj=자동화된 결정의 거부·설명 등의 절차 및 방법, 필요한 조치, 공개 등(proceeding) · tgt=자동화된 결정의 거부·설명 등을 요구하는 절차 및 방법, 거부·설명 등의 요구에 따른 필요한 조치, 자동화된 결정의 기준·절차 및 개인정보가 처리되는 방식의 공개(proceeding)
    축(role/class)은 Lean 의미에 들어가지 않음 — 색인·검수용 메타데이터. -/
def A37_2.P5.N5 : Delegated Pred :=
  { src := "L011357.A37_2.P5", instrument := "-", what := "자동화된 결정의 거부·설명 등에 필요한 사항은 대통령령으로 정한다" }

/-! ## L011357.A39_2 -/
/-- L011357.A39_2.P1 N1 · role=liability · to_class=individual · obj=손해배상(money) · tgt=배상(money)
    축(role/class)은 Lean 의미에 들어가지 않음 — 색인·검수용 메타데이터. -/
def A39_2.P1.N1 : Norm :=
  { src := "L011357.A39_2.P1"
    kind := .permission
    subject := «정보주체»
    cond := fun w x => «개인정보처리자의고의또는과실로인하여개인정보가유출등이된경우» w x
    act := «300만원이하의범위에서상당한금액을손해액으로하여배상을청구할수_0e2f5b»
    overrides := ["L011357.A39.P1"] }
-- refs (의미 연결 없음): L011357.A39.P1

/-- L011357.A39_2.P1 N2 · role=liability · to_class=private_entity · obj=책임(money) · tgt=고의 또는 과실이 없음(act)
    축(role/class)은 Lean 의미에 들어가지 않음 — 색인·검수용 메타데이터. -/
def A39_2.P1.N2 : Norm :=
  { src := "L011357.A39_2.P1"
    kind := .presumption
    subject := «해당개인정보처리자»
    cond := fun _ _ => True
    act := «고의또는과실이없음을입증하지아니하면책임을면할수없다» }
-- refs (의미 연결 없음): L011357.A39.P1

/-- L011357.A39_2.P2 N3 · role=liability · to_class=court · obj=손해액(money) · tgt=손해액(money)
    축(role/class)은 Lean 의미에 들어가지 않음 — 색인·검수용 메타데이터. -/
def A39_2.P2.N3 : Norm :=
  { src := "L011357.A39_2.P2"
    kind := .power
    subject := «법원»
    cond := fun w x => «제1항에따른청구가있는경우» w x
    act := «변론전체의취지와증거조사의결과를고려하여제1항의범위에서상당한손_b72e70» }
-- refs (의미 연결 없음): L011357.A39_2.P1

/-- L011357.A39_2.P3 N4 · role=procedure · to_class=individual · obj=청구(proceeding) · tgt=청구(proceeding)
    축(role/class)은 Lean 의미에 들어가지 않음 — 색인·검수용 메타데이터. -/
def A39_2.P3.N4 : Norm :=
  { src := "L011357.A39_2.P3"
    kind := .permission
    subject := «정보주체»
    cond := fun _ _ => True
    act := fun w x => «사실심의변론이종결되기전까지그청구를제1항에따른청구로변경할수있_7b3664» w x ∧ OT.timely "사실심의 변론이 종결되기 전까지" "L011357.A39_2.P3" "사실심의 변론이 종결되기 전까지 그 청구를 제1항에 따" w x }

/-! ## L011357.A34 -/
/-- L011357.A34.P1.I1 N1 · role=conduct · to_class=private_entity · obj=개인정보(personal_data) · tgt=유출등이 된 개인정보의 항목(record)
    축(role/class)은 Lean 의미에 들어가지 않음 — 색인·검수용 메타데이터. -/
def A34.P1.I1.N1 : Norm :=
  { src := "L011357.A34.P1.I1"
    kind := .obligation
    subject := «개인정보처리자»
    cond := fun w x => «개인정보가유출등이되었음을알게되었을때» w x
    act := fun w x => «유출등이된개인정보의항목을알려야한다» w x ∧ OT.timely "지체 없이" "L011357.A34.P1.I1" "유출등이 된 개인정보의 항목을 알려야 한다" w x }

/-- L011357.A34.P1.I2 N2 · role=conduct · to_class=private_entity · obj=개인정보(personal_data) · tgt=유출등이 된 시점과 그 경위(record)
    축(role/class)은 Lean 의미에 들어가지 않음 — 색인·검수용 메타데이터. -/
def A34.P1.I2.N2 : Norm :=
  { src := "L011357.A34.P1.I2"
    kind := .obligation
    subject := «개인정보처리자»
    cond := fun w x => «개인정보가유출등이되었음을알게되었을때» w x
    act := fun w x => «유출등이된시점과그경위를알려야한다» w x ∧ OT.timely "지체 없이" "L011357.A34.P1.I2" "유출등이 된 시점과 그 경위를 알려야 한다" w x }

/-- L011357.A34.P1.I3 N3 · role=conduct · to_class=private_entity · obj=개인정보(personal_data) · tgt=정보주체가 할 수 있는 방법 등에 관한 구체적인 정보(record)
    축(role/class)은 Lean 의미에 들어가지 않음 — 색인·검수용 메타데이터. -/
def A34.P1.I3.N3 : Norm :=
  { src := "L011357.A34.P1.I3"
    kind := .obligation
    subject := «개인정보처리자»
    cond := fun w x => «개인정보가유출등이되었음을알게되었을때» w x
    act := fun w x => «정보주체가할수있는방법등에관한구체적인정보를알려야한다» w x ∧ OT.timely "지체 없이" "L011357.A34.P1.I3" "정보주체가 할 수 있는 방법 등에 관한 구체적인 정보를" w x }

/-- L011357.A34.P1.I4 N4 · role=conduct · to_class=private_entity · obj=개인정보(personal_data) · tgt=대응조치 및 피해 구제절차(record)
    축(role/class)은 Lean 의미에 들어가지 않음 — 색인·검수용 메타데이터. -/
def A34.P1.I4.N4 : Norm :=
  { src := "L011357.A34.P1.I4"
    kind := .obligation
    subject := «개인정보처리자»
    cond := fun w x => «개인정보가유출등이되었음을알게되었을때» w x
    act := fun w x => «개인정보처리자의대응조치및피해구제절차를알려야한다» w x ∧ OT.timely "지체 없이" "L011357.A34.P1.I4" "개인정보처리자의 대응조치 및 피해 구제절차를 알려야 한" w x }

/-- L011357.A34.P1.I5 N5 · role=conduct · to_class=private_entity · obj=개인정보(personal_data) · tgt=담당부서 및 연락처(record)
    축(role/class)은 Lean 의미에 들어가지 않음 — 색인·검수용 메타데이터. -/
def A34.P1.I5.N5 : Norm :=
  { src := "L011357.A34.P1.I5"
    kind := .obligation
    subject := «개인정보처리자»
    cond := fun w x => «개인정보가유출등이되었음을알게되었을때» w x
    act := fun w x => «신고등을접수할수있는담당부서및연락처를알려야한다» w x ∧ OT.timely "지체 없이" "L011357.A34.P1.I5" "신고 등을 접수할 수 있는 담당부서 및 연락처를 알려야" w x }

/-- L011357.A34.P1.I6 N6 · role=conduct · to_class=private_entity · obj=개인정보(personal_data) · tgt=법적 권리와 그 행사 방법 등에 관한 정보(record)
    축(role/class)은 Lean 의미에 들어가지 않음 — 색인·검수용 메타데이터. -/
def A34.P1.I6.N6 : Norm :=
  { src := "L011357.A34.P1.I6"
    kind := .obligation
    subject := «개인정보처리자»
    cond := fun w x => «개인정보가유출등이되었음을알게되었을때» w x
    act := fun w x => «정보주체의법적권리와그행사방법등에관한정보를알려야한다» w x ∧ OT.timely "지체 없이" "L011357.A34.P1.I6" "정보주체의 법적 권리와 그 행사 방법 등에 관한 정보를" w x }

/-- L011357.A34.P1.I7 N7 · role=conduct · to_class=private_entity · obj=개인정보(personal_data) · tgt=대통령령으로 정하는 사항(record)
    축(role/class)은 Lean 의미에 들어가지 않음 — 색인·검수용 메타데이터. -/
def A34.P1.I7.N7 : Norm :=
  { src := "L011357.A34.P1.I7"
    kind := .obligation
    subject := «개인정보처리자»
    cond := fun w x => «개인정보가유출등이되었음을알게되었을때» w x
    act := fun w x => «정보주체의보호를위하여대통령령으로정하는사항을알려야한다» w x ∧ OT.timely "지체 없이" "L011357.A34.P1.I7" "정보주체의 보호를 위하여 대통령령으로 정하는 사항을 알" w x }

/-- L011357.A34.P2 N8 · role=conduct · to_class=private_entity · obj=개인정보(personal_data) · tgt=대통령령으로 정하는 사항(record)
    축(role/class)은 Lean 의미에 들어가지 않음 — 색인·검수용 메타데이터. -/
def A34.P2.N8 : Norm :=
  { src := "L011357.A34.P2"
    kind := .obligation
    subject := «개인정보처리자»
    cond := fun w x => «유출등의가능성이있음을알게되었을때» w x
    act := fun w x => «유출등의가능성이있음을알게되었을때지체없이정보를알려야한다» w x ∧ OT.timely "지체 없이" "L011357.A34.P2" "유출등의 가능성이 있음을 알게 되었을 때 지체 없이 정" w x }

/-- L011357.A34.P3 N9 · role=conduct · to_class=private_entity · obj=개인정보(personal_data) · tgt=대책 및 필요한 조치(act)
    축(role/class)은 Lean 의미에 들어가지 않음 — 색인·검수용 메타데이터. -/
def A34.P3.N9 : Norm :=
  { src := "L011357.A34.P3"
    kind := .obligation
    subject := «개인정보처리자»
    cond := fun w x => «개인정보가유출등이된경우» w x
    act := «피해를최소화하기위한대책을마련하고필요한조치를하여야한다» }

/-- L011357.A34.P4 N10 · role=conduct · to_class=private_entity · obj=개인정보(personal_data) · tgt=제1항 각 호의 사항(record)
    축(role/class)은 Lean 의미에 들어가지 않음 — 색인·검수용 메타데이터. -/
def A34.P4.N10 : Norm :=
  { src := "L011357.A34.P4"
    kind := .obligation
    subject := «개인정보처리자»
    cond := fun w x => «개인정보의유출등이있음을알게되었을때» w x
    act := fun w x => «제1항각호의사항을신고하여야한다» w x ∧ OT.timely "지체 없이" "L011357.A34.P4" "제1항 각 호의 사항을 신고하여야 한다" w x }

/-- L011357.A34.P4 N11 · role=other · to_class=agency · obj=피해 확산방지, 피해 복구(act) · tgt=기술(act)
    축(role/class)은 Lean 의미에 들어가지 않음 — 색인·검수용 메타데이터. -/
def A34.P4.N11 : Norm :=
  { src := "L011357.A34.P4"
    kind := .permission
    subject := «보호위원회또는전문기관»
    cond := fun w x => «유출등의신고가있는경우» w x
    act := «피해확산방지,피해복구등을위한기술을지원할수있다» }

/-- L011357.A34.P5 N12 · role=delegation · to_class=rulemaker · obj=통지 및 신고의 시기·방법·절차(proceeding) · tgt=시기, 방법, 절차 등에 필요한 사항(proceeding)
    축(role/class)은 Lean 의미에 들어가지 않음 — 색인·검수용 메타데이터. -/
def A34.P5.N12 : Delegated Pred :=
  { src := "L011357.A34.P5", instrument := "-", what := "통지 및 신고의 시기, 방법, 절차 등에 필요한 사항은 대통령령으로 정한다" }

/-! ## L011357.A31 -/
/-- L011357.A31.P1 N1 · role=composition · to_class=private_entity · obj=개인정보 보호책임자(body) · tgt=개인정보 보호책임자(body)
    축(role/class)은 Lean 의미에 들어가지 않음 — 색인·검수용 메타데이터. -/
def A31.P1.N1 : Norm :=
  { src := "L011357.A31.P1"
    kind := .obligation
    subject := «개인정보처리자»
    cond := fun _ _ => True
    act := «개인정보보호책임자를지정»
    exc := fun w x => «종업원수,매출액등이대통령령으로정하는기준에해당하는경우» w x }
-- refs (의미 연결 없음): L011357.A2.I5

/-- L011357.A31.P2 N2 · role=composition · to_class=none · obj=개인정보 보호책임자(body) · tgt=개인정보 보호책임자(body)
    축(role/class)은 Lean 의미에 들어가지 않음 — 색인·검수용 메타데이터. -/
def A31.P2.N2 : Norm :=
  { src := "L011357.A31.P2"
    kind := .constitutive
    subject := «사업주또는대표자»
    cond := fun w x => «제1항단서에따라지정하지아니하는경우» w x
    act := «개인정보보호책임자가된다» }

/-- L011357.A31.P3.I1 N3 · role=procedure · to_class=private_entity · obj=개인정보 보호책임자 지정·변경·해제(act) · tgt=의결(act)
    축(role/class)은 Lean 의미에 들어가지 않음 — 색인·검수용 메타데이터. -/
def A31.P3.I1.N3 : Norm :=
  { src := "L011357.A31.P3.I1"
    kind := .obligation
    subject := «개인정보처리자»
    cond := fun w x => «매출액,개인정보의보유규모등을고려하여대통령령으로정하는기준에해_13f9aa» w x
    act := «이사회(법인인경우로한정)의의결을거칠것» }

/-- L011357.A31.P3.I2 N4 · role=procedure · to_class=private_entity · obj=지정·변경·해제에 관한 사항(record) · tgt=사항(record)
    축(role/class)은 Lean 의미에 들어가지 않음 — 색인·검수용 메타데이터. -/
def A31.P3.I2.N4 : Norm :=
  { src := "L011357.A31.P3.I2"
    kind := .obligation
    subject := «개인정보처리자»
    cond := fun w x => «매출액,개인정보의보유규모등을고려하여대통령령으로정하는기준에해_13f9aa» w x
    act := «보호위원회에지정·변경·해제에관한사항을신고» }

/-- L011357.A31.P4.I1 N5 · role=competence · to_class=private_entity · obj=개인정보 보호 계획(record) · tgt=계획(record)
    축(role/class)은 Lean 의미에 들어가지 않음 — 색인·검수용 메타데이터. -/
def A31.P4.I1.N5 : Norm :=
  { src := "L011357.A31.P4.I1"
    kind := .power
    subject := «개인정보보호책임자»
    cond := fun _ _ => True
    act := «개인정보보호계획의수립및시행» }

/-- L011357.A31.P4.I2 N6 · role=competence · to_class=private_entity · obj=전문 인력·예산(act) · tgt=인력·예산(act)
    축(role/class)은 Lean 의미에 들어가지 않음 — 색인·검수용 메타데이터. -/
def A31.P4.I2.N6 : Norm :=
  { src := "L011357.A31.P4.I2"
    kind := .power
    subject := «개인정보보호책임자»
    cond := fun _ _ => True
    act := «전문인력의관리및예산의확보» }

/-- L011357.A31.P4.I3 N7 · role=competence · to_class=private_entity · obj=개인정보 보호 현황 및 주요 사항(record) · tgt=보고(act)
    축(role/class)은 Lean 의미에 들어가지 않음 — 색인·검수용 메타데이터. -/
def A31.P4.I3.N7 : Norm :=
  { src := "L011357.A31.P4.I3"
    kind := .power
    subject := «개인정보보호책임자»
    cond := fun _ _ => True
    act := «이사회에대한개인정보보호현황및주요사항의보고» }

/-- L011357.A31.P4.I4 N8 · role=competence · to_class=private_entity · obj=개인정보 처리 및 보호의 실태와 관행(act) · tgt=조사 및 개선(act)
    축(role/class)은 Lean 의미에 들어가지 않음 — 색인·검수용 메타데이터. -/
def A31.P4.I4.N8 : Norm :=
  { src := "L011357.A31.P4.I4"
    kind := .power
    subject := «개인정보보호책임자»
    cond := fun _ _ => True
    act := «실태와관행에대한정기적인조사및개선» }

/-- L011357.A31.P4.I5 N9 · role=competence · to_class=private_entity · obj=불만·피해 구제(act) · tgt=불만·피해 구제(act)
    축(role/class)은 Lean 의미에 들어가지 않음 — 색인·검수용 메타데이터. -/
def A31.P4.I5.N9 : Norm :=
  { src := "L011357.A31.P4.I5"
    kind := .power
    subject := «개인정보보호책임자»
    cond := fun _ _ => True
    act := «불만의처리및피해구제» }

/-- L011357.A31.P4.I6 N10 · role=competence · to_class=private_entity · obj=내부통제시스템(body) · tgt=내부통제시스템(body)
    축(role/class)은 Lean 의미에 들어가지 않음 — 색인·검수용 메타데이터. -/
def A31.P4.I6.N10 : Norm :=
  { src := "L011357.A31.P4.I6"
    kind := .power
    subject := «개인정보보호책임자»
    cond := fun _ _ => True
    act := «내부통제시스템의구축» }

/-- L011357.A31.P4.I7 N11 · role=competence · to_class=private_entity · obj=교육 계획(record) · tgt=계획(record)
    축(role/class)은 Lean 의미에 들어가지 않음 — 색인·검수용 메타데이터. -/
def A31.P4.I7.N11 : Norm :=
  { src := "L011357.A31.P4.I7"
    kind := .power
    subject := «개인정보보호책임자»
    cond := fun _ _ => True
    act := «개인정보보호교육계획의수립및시행» }

/-- L011357.A31.P4.I8 N12 · role=competence · to_class=private_entity · obj=개인정보파일(personal_data) · tgt=개인정보파일(personal_data)
    축(role/class)은 Lean 의미에 들어가지 않음 — 색인·검수용 메타데이터. -/
def A31.P4.I8.N12 : Norm :=
  { src := "L011357.A31.P4.I8"
    kind := .power
    subject := «개인정보보호책임자»
    cond := fun _ _ => True
    act := «개인정보파일의보호및관리·감독» }
-- refs (의미 연결 없음): L011357.A2.I4

/-- L011357.A31.P4.I9 N13 · role=competence · to_class=private_entity · obj=대통령령으로 정한 업무(act) · tgt=업무(act)
    축(role/class)은 Lean 의미에 들어가지 않음 — 색인·검수용 메타데이터. -/
def A31.P4.I9.N13 : Norm :=
  { src := "L011357.A31.P4.I9"
    kind := .power
    subject := «개인정보보호책임자»
    cond := fun _ _ => True
    act := «대통령령으로정한업무수행» }

/-- L011357.A31.P5 N14 · role=supervision · to_class=private_entity · obj=개인정보의 처리 현황, 처리 체계 등(act) · tgt=조사·보고(act)
    축(role/class)은 Lean 의미에 들어가지 않음 — 색인·검수용 메타데이터. -/
def A31.P5.N14 : Norm :=
  { src := "L011357.A31.P5"
    kind := .power
    subject := «개인정보보호책임자»
    cond := fun w x => «제4항각호의업무를수행함에있어서필요한경우» w x
    act := «조사하거나관계당사자로부터보고를받을수있다» }

/-- L011357.A31.P6 N15 · role=conduct · to_class=private_entity · obj=이 법 및 다른 관계 법령의 위반 사실(act) · tgt=개선조치(measure)
    축(role/class)은 Lean 의미에 들어가지 않음 — 색인·검수용 메타데이터. -/
def A31.P6.N15 : Norm :=
  { src := "L011357.A31.P6"
    kind := .obligation
    subject := «개인정보보호책임자»
    cond := fun w x => «위반사실을알게된경우» w x
    act := «즉시개선조치를하여야하며» }

/-- L011357.A31.P6 N16 · role=conduct · to_class=private_entity · obj=개선조치(measure) · tgt=개선조치(measure)
    축(role/class)은 Lean 의미에 들어가지 않음 — 색인·검수용 메타데이터. -/
def A31.P6.N16 : Norm :=
  { src := "L011357.A31.P6"
    kind := .obligation
    subject := «개인정보보호책임자»
    cond := fun w x => «위반사실을알게된경우» w x ∧ «필요하면» w x
    act := «소속기관또는단체의장에게개선조치를보고» }

/-- L011357.A31.P7 N17 · role=composition · to_class=private_entity · obj=개인정보 보호책임자(body) · tgt=개인정보 보호책임자(person)
    축(role/class)은 Lean 의미에 들어가지 않음 — 색인·검수용 메타데이터. -/
def A31.P7.N17 : Norm :=
  { src := "L011357.A31.P7"
    kind := .prohibition
    subject := «개인정보처리자»
    cond := fun _ _ => True
    act := «정당한이유없이불이익을주거나받게하여서는아니되며»
    exc := fun w x => «정당한이유없이» w x }

/-- L011357.A31.P7 N18 · role=composition · to_class=private_entity · obj=개인정보 보호책임자의 업무 독립성(act) · tgt=보장(act)
    축(role/class)은 Lean 의미에 들어가지 않음 — 색인·검수용 메타데이터. -/
def A31.P7.N18 : Norm :=
  { src := "L011357.A31.P7"
    kind := .obligation
    subject := «개인정보처리자»
    cond := fun _ _ => True
    act := «업무를독립적으로수행할수있도록보장» }

/-- L011357.A31.P8 N19 · role=establishment · to_class=private_entity · obj=개인정보 보호책임자 협의회(body) · tgt=협의회(body)
    축(role/class)은 Lean 의미에 들어가지 않음 — 색인·검수용 메타데이터. -/
def A31.P8.N19 : Norm :=
  { src := "L011357.A31.P8"
    kind := .permission
    subject := «개인정보처리자»
    cond := fun _ _ => True
    act := «개인정보보호책임자협의회를구성·운영할수있다» }

/-- L011357.A31.P9 N20 · role=competence · to_class=agency · obj=협의회 활동 지원(act) · tgt=지원(act)
    축(role/class)은 Lean 의미에 들어가지 않음 — 색인·검수용 메타데이터. -/
def A31.P9.N20 : Norm :=
  { src := "L011357.A31.P9"
    kind := .power
    subject := «보호위원회»
    cond := fun _ _ => True
    act := «협의회의활동에필요한지원을할수있다» }
-- refs (의미 연결 없음): L011357.A31.P8

/-- L011357.A31.P10 N21 · role=delegation · to_class=rulemaker · obj=자격요건·신고 방법 및 절차·업무·독립성 보장 등(rule) · tgt=자격요건·신고 방법 및 절차·업무·독립성 보장(rule)
    축(role/class)은 Lean 의미에 들어가지 않음 — 색인·검수용 메타데이터. -/
def A31.P10.N21 : Delegated Pred :=
  { src := "L011357.A31.P10", instrument := "대통령", what := "대통령령으로 정한다" }

/-! ## L011357.A39_5 -/
/-- L011357.A39_5.P1 N1 · role=procedure · to_class=individual · obj=비밀유지명령(measure) · tgt=비밀유지명령의 취소(proceeding)
    축(role/class)은 Lean 의미에 들어가지 않음 — 색인·검수용 메타데이터. -/
def A39_5.P1.N1 : Norm :=
  { src := "L011357.A39_5.P1"
    kind := .permission
    subject := «비밀유지명령을신청한자또는비밀유지명령을받은자»
    cond := fun w x => «제39조의4제2항각호의사유에부합하지아니하는사실이나사정이있는_944f86» w x
    act := «비밀유지명령의취소를신청할수있다» }
-- refs (의미 연결 없음): L011357.A39_4.P2

/-- L011357.A39_5.P2 N2 · role=procedure · to_class=court · obj=비밀유지명령의 취소신청에 대한 재판의 결정서(record) · tgt=결정서(record)
    축(role/class)은 Lean 의미에 들어가지 않음 — 색인·검수용 메타데이터. -/
def A39_5.P2.N2 : Norm :=
  { src := "L011357.A39_5.P2"
    kind := .obligation
    subject := «법원»
    cond := fun w x => «비밀유지명령의취소신청에대한재판이있는경우» w x
    act := «결정서를그신청을한자및상대방에게송달하여야한다» }

/-- L011357.A39_5.P3 N3 · role=procedure · to_class=none · obj=비밀유지명령의 취소신청에 대한 재판(proceeding) · tgt=즉시항고(proceeding)
    축(role/class)은 Lean 의미에 들어가지 않음 — 색인·검수용 메타데이터. -/
def A39_5.P3.N3 : Norm :=
  { src := "L011357.A39_5.P3"
    kind := .permission
    subject := «-»
    cond := fun _ _ => True
    act := «비밀유지명령의취소신청에대한재판에대해서는즉시항고를할수있다» }

/-- L011357.A39_5.P4 N4 · role=procedure · to_class=none · obj=비밀유지명령의 취소 재판(proceeding) · tgt=비밀유지명령을 취소하는 재판(proceeding)
    축(role/class)은 Lean 의미에 들어가지 않음 — 색인·검수용 메타데이터. -/
def A39_5.P4.N4 : Norm :=
  { src := "L011357.A39_5.P4"
    kind := .constitutive
    subject := «비밀유지명령을취소하는재판»
    cond := fun w x => «확정되어야» w x
    act := «확정되어야효력이발생한다» }

/-- L011357.A39_5.P5 N5 · role=procedure · to_class=court · obj=비밀유지명령의 취소 재판 사실(record) · tgt=비밀유지명령의 취소 재판을 한 사실(record)
    축(role/class)은 Lean 의미에 들어가지 않음 — 색인·검수용 메타데이터. -/
def A39_5.P5.N5 : Norm :=
  { src := "L011357.A39_5.P5"
    kind := .obligation
    subject := «비밀유지명령을취소하는재판을한법원»
    cond := fun w x => «비밀유지명령의취소신청을한자또는상대방외에해당영업비밀에관한비밀_de045b» w x
    act := «비밀유지명령의취소재판을한사실을알려야한다» }
-- refs (의미 연결 없음): L011357.A39_3.P3

/-! ## L011357.A42 -/
/-- 정의 L011357.A42.P1: 사건 -/
def «정의:사건» : Pred := fun w x => «분쟁조정사건» w x ∧ («분쟁조정위원회에신청된것» w x ∧ «이조에서한정» w x)

/-- L011357.A42.P1 N1 · role=procedure · to_class=none · obj=사건(분쟁조정위원회에 신청된 분쟁조정사건)의 심의ㆍ의결(proceeding) · tgt=-(record)
    축(role/class)은 Lean 의미에 들어가지 않음 — 색인·검수용 메타데이터. -/
def A42.P1.N1 : Norm :=
  { src := "L011357.A42.P1"
    kind := .constitutive
    subject := «분쟁조정위원회의위원»
    cond := fun w x => «위원또는그배우자나배우자였던자가그사건의당사자가되거나그사건에관_939a37» w x ∨ «위원이그사건의당사자와친족이거나친족이었던경우» w x ∨ «위원이그사건에관하여증언,감정,법률자문을한경우» w x ∨ «위원이그사건에관하여당사자의대리인으로서관여하거나관여하였던경우» w x
    act := «사건(분쟁조정위원회에신청된분쟁조정사건)의심의ㆍ의결에서제척된_cc5269» }
-- refs (의미 연결 없음): L011357.A43.P1

/-- L011357.A42.P2 N2 · role=procedure · to_class=individual · obj=기피신청(proceeding) · tgt=-(record)
    축(role/class)은 Lean 의미에 들어가지 않음 — 색인·검수용 메타데이터. -/
def A42.P2.N2 : Norm :=
  { src := "L011357.A42.P2"
    kind := .permission
    subject := «당사자»
    cond := fun w x => «공정한심의ㆍ의결을기대하기어려운사정이있으면» w x
    act := «위원장에게기피신청을할수있다» }

/-- L011357.A42.P2 N3 · role=procedure · to_class=agency · obj=기피신청(proceeding) · tgt=기피신청(proceeding)
    축(role/class)은 Lean 의미에 들어가지 않음 — 색인·검수용 메타데이터. -/
def A42.P2.N3 : Norm :=
  { src := "L011357.A42.P2"
    kind := .power
    subject := «위원장»
    cond := fun w x => «당사자가기피신청을한경우» w x
    act := «기피신청에대하여분쟁조정위원회의의결을거치지아니하고결정한다» }

/-- L011357.A42.P3 N4 · role=procedure · to_class=agency · obj=사건(사건)의 심의ㆍ의결(proceeding) · tgt=-(record)
    축(role/class)은 Lean 의미에 들어가지 않음 — 색인·검수용 메타데이터. -/
def A42.P3.N4 : Norm :=
  { src := "L011357.A42.P3"
    kind := .permission
    subject := «위원»
    cond := fun w x => «제1항또는제2항의사유에해당하는경우» w x
    act := «스스로그사건(사건)의심의ㆍ의결에서회피할수있다» }
-- refs (의미 연결 없음): L011357.A42.P1, L011357.A42.P2

/-! ## L011357.A51 -/
/-- 정의 L011357.A51: 단체소송 -/
def «정의:단체소송» : Pred := fun w x => «소송» w x ∧ («권리침해행위의금지ㆍ중지를구하는소송» w x)

/-- L011357.A51 N1 · role=entitlement · to_class=private_entity · obj=권리침해 행위의 금지ㆍ중지(act) · tgt=소송(proceeding)
    축(role/class)은 Lean 의미에 들어가지 않음 — 색인·검수용 메타데이터. -/
def A51.N1 : Norm :=
  { src := "L011357.A51"
    kind := .permission
    subject := «다음각호의어느하나에해당하는단체»
    cond := fun w x => «개인정보처리자가제49조에따른집단분쟁조정을거부하거나집단분쟁조_b06135» w x ∧ («「소비자기본법」제29조에따라공정거래위원회에등록한소비자단체로_c21462» w x ∨ «「비영리민간단체지원법」제2조에따른비영리민간단체로서다음각목의_daa918» w x)
    act := «법원에권리침해행위의금지ㆍ중지를구하는소송(단체소송)을제기할수_d59934» }
-- refs (의미 연결 없음): L011357.A49, L001589.A29, L002031.A2

/-! ## L011357.A58_2 -/
/-- L011357.A58_2 N1 · role=scope · to_class=none · obj=더 이상 개인을 알아볼 수 없는 정보(personal_data) · tgt=-(rule)
    축(role/class)은 Lean 의미에 들어가지 않음 — 색인·검수용 메타데이터. -/
def A58_2.N1 : Norm :=
  { src := "L011357.A58_2"
    kind := .constitutive
    subject := «이법»
    cond := fun w x => «시간·비용·기술등을합리적으로고려할때다른정보를사용하여도더이상_8528c1» w x
    act := «적용하지아니한다» }
-- refs (의미 연결 없음): L011357.A58_2

/-! ## L011357.A54 -/
/-- L011357.A54.P1 N1 · role=procedure · to_class=private_entity · obj=소송허가신청(record) · tgt=소송허가신청서(record)
    축(role/class)은 Lean 의미에 들어가지 않음 — 색인·검수용 메타데이터. -/
def A54.P1.N1 : Norm :=
  { src := "L011357.A54.P1"
    kind := .obligation
    subject := «단체소송을제기하는단체»
    cond := fun _ _ => True
    act := «소장과함께다음각호의사항을기재한소송허가신청서를법원에제출» }
-- refs (의미 연결 없음): L011357.A51

/-- L011357.A54.P2 N2 · role=procedure · to_class=none · obj=소송허가신청서(record) · tgt=다음 각 호의 자료(record)
    축(role/class)은 Lean 의미에 들어가지 않음 — 색인·검수용 메타데이터. -/
def A54.P2.N2 : Norm :=
  { src := "L011357.A54.P2"
    kind := .obligation
    subject := «-»
    cond := fun _ _ => True
    act := «소송허가신청서에는다음각호의자료를첨부» }
-- refs (의미 연결 없음): L011357.A51, L011357.A54.P1

/-! ## L011357.A56 -/
/-- 정의 L011357.A56: 단체소송 -/
def «정의:단체소송'» : Pred := fun w x => «빈칸» w x ∧ (True)

/-- L011357.A56 N1 · role=scope · to_class=private_entity · obj=단체소송(proceeding) · tgt=단체소송(proceeding)
    축(role/class)은 Lean 의미에 들어가지 않음 — 색인·검수용 메타데이터. -/
def A56.N1 : Norm :=
  { src := "L011357.A56"
    kind := .prohibition
    subject := «제51조에따른다른단체»
    cond := fun w x => «원고의청구를기각하는판결이확정된경우» w x
    act := «단체소송을제기할수없다»
    exc := fun w x => «판결이확정된후그사안과관련하여국가ㆍ지방자치단체또는국가ㆍ지방자_542fce» w x ∨ «기각판결이원고의고의로인한것임이밝혀진경우» w x }
-- refs (의미 연결 없음): L011357.A51

/-! ## L011357.A47 -/
/-- L011357.A47.P1 N1 · role=procedure · to_class=agency · obj=조정안(record) · tgt=조정안(record)
    축(role/class)은 Lean 의미에 들어가지 않음 — 색인·검수용 메타데이터. -/
def A47.P1.N1 : Norm :=
  { src := "L011357.A47.P1"
    kind := .power
    subject := «분쟁조정위원회»
    cond := fun _ _ => True
    act := «다음각호의어느하나의사항을포함하여조정안을작성할수있다» }
-- refs (의미 연결 없음): L011357.A47.P1.I1, L011357.A47.P1.I2, L011357.A47.P1.I3

/-- L011357.A47.P2 N2 · role=procedure · to_class=agency · obj=조정안(record) · tgt=조정안(record)
    축(role/class)은 Lean 의미에 들어가지 않음 — 색인·검수용 메타데이터. -/
def A47.P2.N2 : Norm :=
  { src := "L011357.A47.P2"
    kind := .obligation
    subject := «분쟁조정위원회»
    cond := fun _ _ => True
    act := fun w x => «조정안을작성하면지체없이각당사자에게제시하여야한다» w x ∧ OT.timely "지체 없이" "L011357.A47.P2" "조정안을 작성하면 지체 없이 각 당사자에게 제시하여야 " w x }

/-- L011357.A47.P3 N3 · role=procedure · to_class=individual · obj=조정(proceeding) · tgt=조정(proceeding)
    축(role/class)은 Lean 의미에 들어가지 않음 — 색인·검수용 메타데이터. -/
def A47.P3.N3 : Norm :=
  { src := "L011357.A47.P3"
    kind := .deeming
    subject := «당사자»
    cond := fun _ _ => True
    act := fun w x => «제시받은날부터15일이내에수락여부를알리지아니하면조정을수락한것_d07939» w x ∧ OT.timely "제시받은 날부터 15일 이내" "L011357.A47.P3" "제시받은 날부터 15일 이내에 수락 여부를 알리지 아니" w x }

/-- L011357.A47.P4 N4 · role=procedure · to_class=agency · obj=조정서(record) · tgt=조정서(record)
    축(role/class)은 Lean 의미에 들어가지 않음 — 색인·검수용 메타데이터. -/
def A47.P4.N4 : Norm :=
  { src := "L011357.A47.P4"
    kind := .obligation
    subject := «분쟁조정위원회»
    cond := fun _ _ => True
    act := «조정서를작성하고» }

/-- L011357.A47.P4 N5 · role=procedure · to_class=agency · obj=조정서 정본(record) · tgt=조정서 정본(record)
    축(role/class)은 Lean 의미에 들어가지 않음 — 색인·검수용 메타데이터. -/
def A47.P4.N5 : Norm :=
  { src := "L011357.A47.P4"
    kind := .obligation
    subject := «분쟁조정위원회»
    cond := fun _ _ => True
    act := fun w x => «조정서정본을지체없이각당사자또는그대리인에게송달하여야한다» w x ∧ OT.timely "지체 없이" "L011357.A47.P4" "조정서 정본을 지체 없이 각 당사자 또는 그 대리인에게" w x }

/-- L011357.A47.P5 N6 · role=procedure · to_class=none · obj=조정(proceeding) · tgt=조정(proceeding)
    축(role/class)은 Lean 의미에 들어가지 않음 — 색인·검수용 메타데이터. -/
def A47.P5.N6 : Norm :=
  { src := "L011357.A47.P5"
    kind := .constitutive
    subject := «조정의내용»
    cond := fun _ _ => True
    act := «재판상화해와동일한효력을갖는다» }

/-! ## L011357.A45 -/
/-- L011357.A45.P1 N1 · role=supervision · to_class=agency · obj=분쟁조정(proceeding) · tgt=필요한 자료(record)
    축(role/class)은 Lean 의미에 들어가지 않음 — 색인·검수용 메타데이터. -/
def A45.P1.N1 : Norm :=
  { src := "L011357.A45.P1"
    kind := .power
    subject := «분쟁조정위원회»
    cond := fun w x => «분쟁조정신청을받았을때» w x
    act := «해당분쟁의조정을위하여필요한자료를분쟁당사자에게요청할수있다» }
-- refs (의미 연결 없음): L011357.A43.P1

/-- L011357.A45.P1 N2 · role=supervision · to_class=individual · obj=요청(act) · tgt=요청(act)
    축(role/class)은 Lean 의미에 들어가지 않음 — 색인·검수용 메타데이터. -/
def A45.P1.N2 : Norm :=
  { src := "L011357.A45.P1"
    kind := .obligation
    subject := «분쟁당사자»
    cond := fun w x => «정당한사유가없으면» w x
    act := «정당한사유가없으면요청에따라야한다» }

/-- L011357.A45.P2 N3 · role=supervision · to_class=agency · obj=분쟁의 조정(proceeding) · tgt=관련 자료(record)
    축(role/class)은 Lean 의미에 들어가지 않음 — 색인·검수용 메타데이터. -/
def A45.P2.N3 : Norm :=
  { src := "L011357.A45.P2"
    kind := .power
    subject := «분쟁조정위원회»
    cond := fun w x => «분쟁의조정을위하여사실확인이필요한경우» w x
    act := «사건과관련된장소에출입하여관련자료를조사하거나열람하게할수있다» }

/-- L011357.A45.P2 N4 · role=supervision · to_class=individual · obj=조사ㆍ열람(act) · tgt=조사ㆍ열람(act)
    축(role/class)은 Lean 의미에 들어가지 않음 — 색인·검수용 메타데이터. -/
def A45.P2.N4 : Norm :=
  { src := "L011357.A45.P2"
    kind := .permission
    subject := «분쟁당사자»
    cond := fun w x => «거부할정당한사유가있을때» w x
    act := «정당한사유를소명하고조사ㆍ열람에따르지아니할수있다» }

/-- L011357.A45.P3 N5 · role=procedure · to_class=official · obj=조사ㆍ열람(act) · tgt=증표(record)
    축(role/class)은 Lean 의미에 들어가지 않음 — 색인·검수용 메타데이터. -/
def A45.P3.N5 : Norm :=
  { src := "L011357.A45.P3"
    kind := .obligation
    subject := «조사ㆍ열람을하는위원또는공무원»
    cond := fun _ _ => True
    act := «권한을표시하는증표를지니고이를관계인에게내보여야한다» }

/-- L011357.A45.P4 N6 · role=supervision · to_class=agency · obj=분쟁의 조정(proceeding) · tgt=필요한 협조(act)
    축(role/class)은 Lean 의미에 들어가지 않음 — 색인·검수용 메타데이터. -/
def A45.P4.N6 : Norm :=
  { src := "L011357.A45.P4"
    kind := .power
    subject := «분쟁조정위원회»
    cond := fun w x => «분쟁의조정을위하여필요하다고인정하면» w x
    act := «관계기관등에자료또는의견의제출등필요한협조를요청할수있다» }

/-- L011357.A45.P5 N7 · role=supervision · to_class=agency · obj=분쟁의 조정(proceeding) · tgt=의견(act)
    축(role/class)은 Lean 의미에 들어가지 않음 — 색인·검수용 메타데이터. -/
def A45.P5.N7 : Norm :=
  { src := "L011357.A45.P5"
    kind := .power
    subject := «분쟁조정위원회»
    cond := fun w x => «필요하다고인정하면» w x
    act := «분쟁당사자나참고인을위원회에출석하도록하여그의견을들을수있다» }

/-! ## L011357.A40 -/
/-- L011357.A40.P1 N1 · role=establishment · to_class=none · obj=분쟁조정위원회(body) · tgt=분쟁조정위원회(body)
    축(role/class)은 Lean 의미에 들어가지 않음 — 색인·검수용 메타데이터. -/
def A40.P1.N1 : Norm :=
  { src := "L011357.A40.P1"
    kind := .constitutive
    subject := «-»
    cond := fun _ _ => True
    act := «개인정보에관한분쟁의조정을위하여…를둔다» }
-- refs (의미 연결 없음): L011357.A2.I1

/-- L011357.A40.P2 N2 · role=composition · to_class=agency · obj=분쟁조정위원회(body) · tgt=위원장 1명을 포함한 30명 이내의 위원(body)
    축(role/class)은 Lean 의미에 들어가지 않음 — 색인·검수용 메타데이터. -/
def A40.P2.N2 : Norm :=
  { src := "L011357.A40.P2"
    kind := .constitutive
    subject := «분쟁조정위원회»
    cond := fun _ _ => True
    act := «위원장1명을포함한30명이내의위원으로구성하며» }

/-- L011357.A40.P2 N3 · role=composition · to_class=agency · obj=분쟁조정위원회(body) · tgt=당연직위원과 위촉위원(body)
    축(role/class)은 Lean 의미에 들어가지 않음 — 색인·검수용 메타데이터. -/
def A40.P2.N3 : Norm :=
  { src := "L011357.A40.P2"
    kind := .constitutive
    subject := «분쟁조정위원회»
    cond := fun _ _ => True
    act := «위원은당연직위원과위촉위원으로구성한다» }

/-- L011357.A40.P3 N4 · role=composition · to_class=agency · obj=위촉위원(body) · tgt=위촉위원(body)
    축(role/class)은 Lean 의미에 들어가지 않음 — 색인·검수용 메타데이터. -/
def A40.P3.N4 : Norm :=
  { src := "L011357.A40.P3"
    kind := .power
    subject := «보호위원회위원장»
    cond := fun w x => «다음각호의어느하나에해당하는사람중에서» w x
    act := «나에해당하는사람중에서…위촉하고» }

/-- L011357.A40.P3 N5 · role=composition · to_class=none · obj=당연직위원(body) · tgt=당연직위원(body)
    축(role/class)은 Lean 의미에 들어가지 않음 — 색인·검수용 메타데이터. -/
def A40.P3.N5 : Norm :=
  { src := "L011357.A40.P3"
    kind := .constitutive
    subject := «-»
    cond := fun _ _ => True
    act := «대통령령으로정하는국가기관소속공무원은당연직위원이된다» }
-- refs (의미 연결 없음): L011468

/-- L011357.A40.P4 N6 · role=composition · to_class=agency · obj=위원장(body) · tgt=공무원이 아닌 사람(body)
    축(role/class)은 Lean 의미에 들어가지 않음 — 색인·검수용 메타데이터. -/
def A40.P4.N6 : Norm :=
  { src := "L011357.A40.P4"
    kind := .power
    subject := «보호위원회위원장»
    cond := fun _ _ => True
    act := «공무원이아닌사람으로…위촉한다» }

/-- L011357.A40.P5 N7 · role=composition · to_class=none · obj=위원장·위촉위원의 임기(body) · tgt=위원장·위촉위원(body)
    축(role/class)은 Lean 의미에 들어가지 않음 — 색인·검수용 메타데이터. -/
def A40.P5.N7 : Norm :=
  { src := "L011357.A40.P5"
    kind := .constitutive
    subject := «-»
    cond := fun _ _ => True
    act := fun w x => «임기는2년으로하되,1차에한하여연임할수있다» w x ∧ OT.timely "임기 2년, 1차에 한하여 연임" "L011357.A40.P5" "임기는 2년으로 하되, 1차에 한하여 연임할 수 있다" w x }

/-- L011357.A40.P6 N8 · role=establishment · to_class=agency · obj=조정부(body) · tgt=조정부(body)
    축(role/class)은 Lean 의미에 들어가지 않음 — 색인·검수용 메타데이터. -/
def A40.P6.N8 : Norm :=
  { src := "L011357.A40.P6"
    kind := .power
    subject := «분쟁조정위원회»
    cond := fun w x => «분쟁조정업무를효율적으로수행하기위하여필요하면» w x ∧ «대통령령으로정하는바에따라» w x
    act := «조정부를둘수있다» }

/-- L011357.A40.P6 N9 · role=composition · to_class=none · obj=조정부의 의결(proceeding) · tgt=조정부가 위임받아 의결한 사항(proceeding)
    축(role/class)은 Lean 의미에 들어가지 않음 — 색인·검수용 메타데이터. -/
def A40.P6.N9 : Norm :=
  { src := "L011357.A40.P6"
    kind := .deeming
    subject := «-»
    cond := fun w x => «조정부가분쟁조정위원회에서위임받아의결한사항» w x
    act := «조정부가…의결한사항은…의결한것으로본다» }

/-- L011357.A40.P7 N10 · role=composition · to_class=agency · obj=의결(proceeding) · tgt=의결(proceeding)
    축(role/class)은 Lean 의미에 들어가지 않음 — 색인·검수용 메타데이터. -/
def A40.P7.N10 : Norm :=
  { src := "L011357.A40.P7"
    kind := .constitutive
    subject := «분쟁조정위원회또는조정부»
    cond := fun _ _ => True
    act := «재적위원과반수의출석으로개의하며출석위원과반수의찬성으로의결한다» }

/-- L011357.A40.P8 N11 · role=competence · to_class=agency · obj=분쟁조정 사무(proceeding) · tgt=분쟁조정 접수, 사실 확인 등 분쟁조정에 필요한 사무(proceeding)
    축(role/class)은 Lean 의미에 들어가지 않음 — 색인·검수용 메타데이터. -/
def A40.P8.N11 : Norm :=
  { src := "L011357.A40.P8"
    kind := .power
    subject := «보호위원회»
    cond := fun _ _ => True
    act := «분쟁조정에필요한사무를처리할수있다» }

/-- L011357.A40.P9 N12 · role=delegation · to_class=none · obj=분쟁조정위원회 운영에 필요한 사항(rule) · tgt=분쟁조정위원회 운영에 필요한 사항(rule)
    축(role/class)은 Lean 의미에 들어가지 않음 — 색인·검수용 메타데이터. -/
def A40.P9.N12 : Delegated Pred :=
  { src := "L011357.A40.P9", instrument := "-", what := "분쟁조정위원회 운영에 필요한 사항은 대통령령으로 정한다" }

/-! ## L011357.A69 -/
/-- L011357.A69.P1 N1 · role=sanction_criminal · to_class=none · obj=공무원(body) · tgt=공무원이 아닌 위원 및 공무원이 아닌 직원(person)
    축(role/class)은 Lean 의미에 들어가지 않음 — 색인·검수용 메타데이터. -/
def A69.P1.N1 : Norm :=
  { src := "L011357.A69.P1"
    kind := .deeming
    subject := «공무원이아닌위원및공무원이아닌직원»
    cond := fun _ _ => True
    act := «벌칙을적용할때에는공무원으로본다» }
-- refs (의미 연결 없음): L001692

/-- L011357.A69.P2 N2 · role=sanction_criminal · to_class=none · obj=공무원(body) · tgt=관계 기관의 임직원(person)
    축(role/class)은 Lean 의미에 들어가지 않음 — 색인·검수용 메타데이터. -/
def A69.P2.N2 : Norm :=
  { src := "L011357.A69.P2"
    kind := .deeming
    subject := «관계기관의임직원»
    cond := fun w x => «보호위원회또는관계중앙행정기관의장의권한을위탁한업무에종사하는» w x
    act := «「형법」제129조부터제132조까지의규정을적용할때에는공무원으_7b98a2» }
-- refs (의미 연결 없음): L001692.A129, L001692.A132

/-! ## L011357.A74_2 -/
/-- L011357.A74_2 N1 · role=sanction_criminal · to_class=none · obj=몰수(measure) · tgt=해당 위반행위와 관련하여 취득한 금품이나 그 밖의 이익(money)
    축(role/class)은 Lean 의미에 들어가지 않음 — 색인·검수용 메타데이터. -/
def A74_2.N1 : Sanction :=
  { src := "L011357.A74_2", penalty := "해당 위반행위와 관련하여 취득한 금품이나 그 밖의 이익은 몰수할 수 있으며",
    forViolationOf := [] }
-- 조건 1개는 위반 사실의 문장일 뿐, 위 Uid 의 Norm.violatedBy 와 연결되지 않음

/-- L011357.A74_2 N2 · role=sanction_criminal · to_class=none · obj=추징(measure) · tgt=그 가액(money)
    축(role/class)은 Lean 의미에 들어가지 않음 — 색인·검수용 메타데이터. -/
def A74_2.N2 : Sanction :=
  { src := "L011357.A74_2", penalty := "몰수할 수 없을 때에는 그 가액을 추징할 수 있다",
    forViolationOf := [] }
-- 조건 2개는 위반 사실의 문장일 뿐, 위 Uid 의 Norm.violatedBy 와 연결되지 않음

/-- L011357.A74_2 N3 · role=sanction_criminal · to_class=none · obj=몰수 또는 추징(measure) · tgt=다른 벌칙(rule)
    축(role/class)은 Lean 의미에 들어가지 않음 — 색인·검수용 메타데이터. -/
def A74_2.N3 : Sanction :=
  { src := "L011357.A74_2", penalty := "몰수 또는 추징은 다른 벌칙에 부가하여 과할 수 있다",
    forViolationOf := [] }
-- 조건 0개는 위반 사실의 문장일 뿐, 위 Uid 의 Norm.violatedBy 와 연결되지 않음

/-! ## L011357.A72 -/
/-- L011357.A72.I1 N1 · role=sanction_criminal · to_class=anyone · obj=고정형 영상정보처리기기(body) · tgt=-(act)
    축(role/class)은 Lean 의미에 들어가지 않음 — 색인·검수용 메타데이터. -/
def A72.I1.N1 : Sanction :=
  { src := "L011357.A72.I1", penalty := "제25조제5항을 위반하여 설치 목적과 다른 목적으로 고정형 영상정보처리기기를 임의로 조작하거나 다른 곳을 비추거나 녹음기능을 사용한 자",
    forViolationOf := [] }
-- 조건 0개는 위반 사실의 문장일 뿐, 위 Uid 의 Norm.violatedBy 와 연결되지 않음

/-- L011357.A72.I2 N2 · role=sanction_criminal · to_class=anyone · obj=개인정보(personal_data) · tgt=-(act)
    축(role/class)은 Lean 의미에 들어가지 않음 — 색인·검수용 메타데이터. -/
def A72.I2.N2 : Sanction :=
  { src := "L011357.A72.I2", penalty := "제59조제1호를 위반하여 거짓이나 그 밖의 부정한 수단이나 방법으로 개인정보를 취득하거나 동의를 받는 행위, 및 그 사정을 알면서도 영리 또는 부정한 목적으로 개인정보를 제공받은 자",
    forViolationOf := [] }
-- 조건 0개는 위반 사실의 문장일 뿐, 위 Uid 의 Norm.violatedBy 와 연결되지 않음

/-- L011357.A72.I3 N3 · role=sanction_criminal · to_class=anyone · obj=직무상 알게 된 비밀(record) · tgt=-(act)
    축(role/class)은 Lean 의미에 들어가지 않음 — 색인·검수용 메타데이터. -/
def A72.I3.N3 : Sanction :=
  { src := "L011357.A72.I3", penalty := "제60조를 위반하여 직무상 알게 된 비밀을 누설하거나 직무상 목적 외에 이용한 자",
    forViolationOf := [] }
-- 조건 0개는 위반 사실의 문장일 뿐, 위 Uid 의 Norm.violatedBy 와 연결되지 않음

/-! ## L011357.A67 -/
/-- 정의 L011357.A67.P2.I1: 정보주체 -/
def «정의:정보주체» : Pred := fun w x => «빈칸» w x ∧ (True)

/-- 정의 L011357.A67.P2.I2: 개인정보 -/
def «정의:개인정보'» : Pred := fun w x => «빈칸» w x ∧ (True)

/-- 정의 L011357.A67.P2.I2: 개인정보 보호수준 평가 -/
def «정의:개인정보보호수준평가» : Pred := fun w x => «빈칸» w x ∧ (True)

/-- 정의 L011357.A67.P1: 보호위원회 -/
def «정의:보호위원회'» : Pred := fun w x => «빈칸» w x ∧ (True)

/-- L011357.A67.P1 N1 · role=competence · to_class=agency · obj=개인정보 보호시책의 수립 및 시행에 관한 보고서(record) · tgt=보고서(record)
    축(role/class)은 Lean 의미에 들어가지 않음 — 색인·검수용 메타데이터. -/
def A67.P1.N1 : Norm :=
  { src := "L011357.A67.P1"
    kind := .obligation
    subject := «보호위원회»
    cond := fun _ _ => True
    act := fun w x => «보고서를작성하여국회에제출하여야한다» w x ∧ OT.timely "매년, 정기국회 개회 전까지" "L011357.A67.P1" "보고서를 작성하여 국회에 제출하여야 한다" w x }

/-- L011357.A67.P2.I1 N2 · role=competence · to_class=agency · obj=보고서(record) · tgt=정보주체의 권리침해 및 그 구제현황(record)
    축(role/class)은 Lean 의미에 들어가지 않음 — 색인·검수용 메타데이터. -/
def A67.P2.I1.N2 : Norm :=
  { src := "L011357.A67.P2.I1"
    kind := .obligation
    subject := «보호위원회»
    cond := fun _ _ => True
    act := «보고서에정보주체의권리침해및그구제현황을포함하여야한다» }

/-- L011357.A67.P2.I2 N3 · role=competence · to_class=agency · obj=보고서(record) · tgt=개인정보 처리에 관한 실태조사 및 개인정보 보호수준 평가 등의 결과(record)
    축(role/class)은 Lean 의미에 들어가지 않음 — 색인·검수용 메타데이터. -/
def A67.P2.I2.N3 : Norm :=
  { src := "L011357.A67.P2.I2"
    kind := .obligation
    subject := «보호위원회»
    cond := fun _ _ => True
    act := «보고서에개인정보처리에관한실태조사및개인정보보호수준평가등의결과_4cf254» }

/-- L011357.A67.P2.I3 N4 · role=competence · to_class=agency · obj=보고서(record) · tgt=개인정보 보호시책의 추진현황 및 실적(record)
    축(role/class)은 Lean 의미에 들어가지 않음 — 색인·검수용 메타데이터. -/
def A67.P2.I3.N4 : Norm :=
  { src := "L011357.A67.P2.I3"
    kind := .obligation
    subject := «보호위원회»
    cond := fun _ _ => True
    act := «보고서에개인정보보호시책의추진현황및실적을포함하여야한다» }

/-- L011357.A67.P2.I4 N5 · role=competence · to_class=agency · obj=보고서(record) · tgt=개인정보 관련 해외의 입법 및 정책 동향(record)
    축(role/class)은 Lean 의미에 들어가지 않음 — 색인·검수용 메타데이터. -/
def A67.P2.I4.N5 : Norm :=
  { src := "L011357.A67.P2.I4"
    kind := .obligation
    subject := «보호위원회»
    cond := fun _ _ => True
    act := «보고서에개인정보관련해외의입법및정책동향을포함하여야한다» }

/-- L011357.A67.P2.I5 N6 · role=competence · to_class=agency · obj=보고서(record) · tgt=주민등록번호 처리와 관련된 법률·대통령령·국회규칙·대법원규칙·헌법재판소규칙·중앙선거관리위원회규칙 및 감사원규칙의 제정·개정 현황(record)
    축(role/class)은 Lean 의미에 들어가지 않음 — 색인·검수용 메타데이터. -/
def A67.P2.I5.N6 : Norm :=
  { src := "L011357.A67.P2.I5"
    kind := .obligation
    subject := «보호위원회»
    cond := fun _ _ => True
    act := «보고서에주민등록번호처리와관련된법률·대통령령·국회규칙·대법원_e2dc32» }

/-- L011357.A67.P2.I6 N7 · role=competence · to_class=agency · obj=보고서(record) · tgt=개인정보 보호시책에 관하여 공개 또는 보고하여야 할 사항(record)
    축(role/class)은 Lean 의미에 들어가지 않음 — 색인·검수용 메타데이터. -/
def A67.P2.I6.N7 : Norm :=
  { src := "L011357.A67.P2.I6"
    kind := .obligation
    subject := «보호위원회»
    cond := fun _ _ => True
    act := «보고서에개인정보보호시책에관하여공개또는보고하여야할사항을포함하_e69b57» }

/-! ## L011357.A61 -/
/-- L011357.A61.P1 N1 · role=supervision · to_class=agency · obj=개인정보 보호에 영향을 미치는 내용이 포함된 법령이나 조례(rule) · tgt=의견(act)
    축(role/class)은 Lean 의미에 들어가지 않음 — 색인·검수용 메타데이터. -/
def A61.P1.N1 : Norm :=
  { src := "L011357.A61.P1"
    kind := .power
    subject := «보호위원회»
    cond := fun w x => «개인정보보호에영향을미치는내용이포함된법령이나조례에대하여필요하_a2255c» w x
    act := «필요하다고인정하면심의ㆍ의결을거쳐관계기관에의견을제시할수있다» }
-- refs (의미 연결 없음): L011357.A2.I1

/-- L011357.A61.P2 N2 · role=supervision · to_class=agency · obj=개인정보 처리 실태의 개선(act) · tgt=개인정보처리자(person)
    축(role/class)은 Lean 의미에 들어가지 않음 — 색인·검수용 메타데이터. -/
def A61.P2.N2 : Norm :=
  { src := "L011357.A61.P2"
    kind := .power
    subject := «보호위원회»
    cond := fun w x => «개인정보보호를위하여필요하다고인정하면» w x
    act := «개인정보보호를위하여필요하다고인정하면개인정보처리자에게개인정보_de0979» }

/-- L011357.A61.P2 N3 · role=conduct · to_class=private_entity · obj=개인정보 처리 실태의 개선(act) · tgt=-(act)
    축(role/class)은 Lean 의미에 들어가지 않음 — 색인·검수용 메타데이터. -/
def A61.P2.N3 : Norm :=
  { src := "L011357.A61.P2"
    kind := .obligation
    subject := «권고를받은개인정보처리자»
    cond := fun w x => «권고를받은경우» w x
    act := «이를(개인정보처리실태의개선을)이행하기위하여성실하게노력하여야_056ed1» }

/-- L011357.A61.P2 N4 · role=procedure · to_class=private_entity · obj=조치 결과(record) · tgt=조치 결과(record)
    축(role/class)은 Lean 의미에 들어가지 않음 — 색인·검수용 메타데이터. -/
def A61.P2.N4 : Norm :=
  { src := "L011357.A61.P2"
    kind := .obligation
    subject := «권고를받은개인정보처리자»
    cond := fun w x => «권고를받은경우» w x
    act := «그조치결과를보호위원회에알려야한다» }

/-- L011357.A61.P3 N5 · role=supervision · to_class=agency · obj=개인정보 처리 실태의 개선(act) · tgt=개인정보처리자(person)
    축(role/class)은 Lean 의미에 들어가지 않음 — 색인·검수용 메타데이터. -/
def A61.P3.N5 : Norm :=
  { src := "L011357.A61.P3"
    kind := .power
    subject := «관계중앙행정기관의장»
    cond := fun w x => «개인정보보호를위하여필요하다고인정하면» w x
    act := «개인정보보호를위하여필요하다고인정하면개인정보처리자에게개인정보_de0979» }

/-- L011357.A61.P3 N6 · role=conduct · to_class=private_entity · obj=개인정보 처리 실태의 개선(act) · tgt=-(act)
    축(role/class)은 Lean 의미에 들어가지 않음 — 색인·검수용 메타데이터. -/
def A61.P3.N6 : Norm :=
  { src := "L011357.A61.P3"
    kind := .obligation
    subject := «권고를받은개인정보처리자»
    cond := fun w x => «권고를받은경우» w x
    act := «이를(개인정보처리실태의개선을)이행하기위하여성실하게노력하여야_056ed1» }

/-- L011357.A61.P3 N7 · role=procedure · to_class=private_entity · obj=조치 결과(record) · tgt=조치 결과(record)
    축(role/class)은 Lean 의미에 들어가지 않음 — 색인·검수용 메타데이터. -/
def A61.P3.N7 : Norm :=
  { src := "L011357.A61.P3"
    kind := .obligation
    subject := «권고를받은개인정보처리자»
    cond := fun w x => «권고를받은경우» w x
    act := «그조치결과를관계중앙행정기관의장에게알려야한다» }

/-- L011357.A61.P4 N8 · role=supervision · to_class=mixed · obj=개인정보 보호(act) · tgt=의견, 지도ㆍ점검(act)
    축(role/class)은 Lean 의미에 들어가지 않음 — 색인·검수용 메타데이터. -/
def A61.P4.N8 : Norm :=
  { src := "L011357.A61.P4"
    kind := .power
    subject := «중앙행정기관,지방자치단체,국회,법원,헌법재판소,중앙선거관리_b126c6»
    cond := fun _ _ => True
    act := «그소속기관및소관공공기관에대하여개인정보보호에관한의견을제시하거_5776f8» }

/-! ## L011357.A49 -/
/-- L011357.A49.P1 N1 · role=entitlement · to_class=mixed · obj=집단분쟁조정(proceeding) · tgt=집단분쟁조정(proceeding)
    축(role/class)은 Lean 의미에 들어가지 않음 — 색인·검수용 메타데이터. -/
def A49.P1.N1 : Norm :=
  { src := "L011357.A49.P1"
    kind := .permission
    subject := «국가및지방자치단체,개인정보보호단체및기관,정보주체,개인정보처_3f43e2»
    cond := fun w x => «피해또는권리침해가다수의정보주체에게같거나비슷한유형으로발생하는_e4ce7c» w x ∧ «대통령령으로정하는사건» w x
    act := «집단분쟁조정을의뢰또는신청할수있다» }
-- refs (의미 연결 없음): L011357.A49.P1

/-- L011357.A49.P2 N2 · role=procedure · to_class=agency · obj=집단분쟁조정(proceeding) · tgt=집단분쟁조정의 절차(proceeding)
    축(role/class)은 Lean 의미에 들어가지 않음 — 색인·검수용 메타데이터. -/
def A49.P2.N2 : Norm :=
  { src := "L011357.A49.P2"
    kind := .power
    subject := «분쟁조정위원회»
    cond := fun w x => «제1항에따라집단분쟁조정을의뢰받거나신청받은경우» w x
    act := «의결로써집단분쟁조정의절차를개시할수있다» }
-- refs (의미 연결 없음): L011357.A49.P1, L011357.A49.P3, L011357.A49.P7

/-- L011357.A49.P2 N3 · role=procedure · to_class=agency · obj=집단분쟁조정의 절차 개시(act) · tgt=그 절차의 개시(act)
    축(role/class)은 Lean 의미에 들어가지 않음 — 색인·검수용 메타데이터. -/
def A49.P2.N3 : Norm :=
  { src := "L011357.A49.P2"
    kind := .obligation
    subject := «분쟁조정위원회»
    cond := fun w x => «집단분쟁조정의절차를개시하는경우» w x
    act := fun w x => «대통령령으로정하는기간동안그절차의개시를공고하여야한다» w x ∧ OT.timely "대통령령으로 정하는 기간" "L011357.A49.P2" "대통령령으로 정하는 기간 동안 그 절차의 개시를 공고하" w x }

/-- L011357.A49.P3 N4 · role=procedure · to_class=agency · obj=집단분쟁조정(proceeding) · tgt=신청(proceeding)
    축(role/class)은 Lean 의미에 들어가지 않음 — 색인·검수용 메타데이터. -/
def A49.P3.N4 : Norm :=
  { src := "L011357.A49.P3"
    kind := .power
    subject := «분쟁조정위원회»
    cond := fun _ _ => True
    act := «당사자에추가로포함될수있도록하는신청을받을수있다» }

/-- L011357.A49.P4 N5 · role=procedure · to_class=agency · obj=집단분쟁조정(proceeding) · tgt=대표당사자(person)
    축(role/class)은 Lean 의미에 들어가지 않음 — 색인·검수용 메타데이터. -/
def A49.P4.N5 : Norm :=
  { src := "L011357.A49.P4"
    kind := .power
    subject := «분쟁조정위원회»
    cond := fun w x => «제1항및제3항에따른집단분쟁조정의당사자중에서공동의이익을대표하_d0251f» w x
    act := «의결로써대표당사자를선임할수있다» }
-- refs (의미 연결 없음): L011357.A49.P1, L011357.A49.P3

/-- L011357.A49.P5 N6 · role=procedure · to_class=agency · obj=집단분쟁조정(proceeding) · tgt=보상계획서(record)
    축(role/class)은 Lean 의미에 들어가지 않음 — 색인·검수용 메타데이터. -/
def A49.P5.N6 : Norm :=
  { src := "L011357.A49.P5"
    kind := .power
    subject := «분쟁조정위원회»
    cond := fun w x => «개인정보처리자가집단분쟁조정의내용을수락한경우» w x
    act := «보상계획서를작성하여분쟁조정위원회에제출하도록권고할수있다» }

/-- L011357.A49.P6 N7 · role=procedure · to_class=agency · obj=집단분쟁조정의 절차(proceeding) · tgt=그 절차(proceeding)
    축(role/class)은 Lean 의미에 들어가지 않음 — 색인·검수용 메타데이터. -/
def A49.P6.N7 : Norm :=
  { src := "L011357.A49.P6"
    kind := .constitutive
    subject := «분쟁조정위원회»
    cond := fun w x => «당사자인다수의정보주체중일부의정보주체가법원에소를제기한경우» w x
    act := «그절차를중지하지아니하고»
    overrides := ["L011357.A48.P2"] }
-- refs (의미 연결 없음): L011357.A48.P2

/-- L011357.A49.P6 N8 · role=procedure · to_class=agency · obj=집단분쟁조정의 절차(proceeding) · tgt=소를 제기한 일부의 정보주체(person)
    축(role/class)은 Lean 의미에 들어가지 않음 — 색인·검수용 메타데이터. -/
def A49.P6.N8 : Norm :=
  { src := "L011357.A49.P6"
    kind := .declaration
    subject := «분쟁조정위원회»
    cond := fun w x => «당사자인다수의정보주체중일부의정보주체가법원에소를제기한경우» w x
    act := «소를제기한일부의정보주체를그절차에서제외한다»
    overrides := ["L011357.A48.P2"] }
-- refs (의미 연결 없음): L011357.A48.P2

/-- L011357.A49.P7 N9 · role=procedure · to_class=none · obj=집단분쟁조정(proceeding) · tgt=집단분쟁조정의 기간(proceeding)
    축(role/class)은 Lean 의미에 들어가지 않음 — 색인·검수용 메타데이터. -/
def A49.P7.N9 : Norm :=
  { src := "L011357.A49.P7"
    kind := .constitutive
    subject := «-»
    cond := fun _ _ => True
    act := fun w x => «집단분쟁조정의기간은공고가종료된날의다음날부터60일이내로한다» w x ∧ OT.timely "공고가 종료된 날의 다음 날부터 60일 이내" "L011357.A49.P7" "집단분쟁조정의 기간은 공고가 종료된 날의 다음 날부터 " w x }

/-- L011357.A49.P8 N10 · role=delegation · to_class=rulemaker · obj=집단분쟁조정의 절차 등 필요한 사항(rule) · tgt=집단분쟁조정의 절차 등에 관하여 필요한 사항(rule)
    축(role/class)은 Lean 의미에 들어가지 않음 — 색인·검수용 메타데이터. -/
def A49.P8.N10 : Delegated Pred :=
  { src := "L011357.A49.P8", instrument := "-", what := "집단분쟁조정의 절차 등에 관하여 필요한 사항은 대통령령으로 정한다" }

/-! ## L011357.A63 -/
/-- L011357.A63.P1 N1 · role=supervision · to_class=agency · obj=자료 제출 요구(act) · tgt=자료(record)
    축(role/class)은 Lean 의미에 들어가지 않음 — 색인·검수용 메타데이터. -/
def A63.P1.N1 : Norm :=
  { src := "L011357.A63.P1"
    kind := .power
    subject := «보호위원회»
    cond := fun w x => «이법을위반하는사항을발견하거나혐의가있음을알게된경우» w x ∨ «이법위반에대한신고를받거나민원이접수된경우» w x ∨ «그밖에정보주체의개인정보보호를위하여필요한경우로서대통령령으로정_f36481» w x
    act := «관계물품ㆍ서류등자료를제출하게할수있다» }
-- refs (의미 연결 없음): L011357.A63.P1.I1, L011357.A63.P1.I2, L011357.A63.P1.I3

/-- L011357.A63.P2 N2 · role=supervision · to_class=agency · obj=검사(act) · tgt=사무소나 사업장(body)
    축(role/class)은 Lean 의미에 들어가지 않음 — 색인·검수용 메타데이터. -/
def A63.P2.N2 : Norm :=
  { src := "L011357.A63.P2"
    kind := .power
    subject := «보호위원회»
    cond := fun w x => «자료미제출또는위반사실인정» w x
    act := «소속공무원으로하여금…검사하게할수있다» }
-- refs (의미 연결 없음): L011357.A63.P1

/-- L011357.A63.P2 N3 · role=procedure · to_class=official · obj=증표(record) · tgt=증표(record)
    축(role/class)은 Lean 의미에 들어가지 않음 — 색인·검수용 메타데이터. -/
def A63.P2.N3 : Norm :=
  { src := "L011357.A63.P2"
    kind := .obligation
    subject := «검사를하는공무원»
    cond := fun _ _ => True
    act := «권한을나타내는증표를지니고이를관계인에게내보여야한다» }

/-- L011357.A63.P3 N4 · role=supervision · to_class=agency · obj=협조 요청(act) · tgt=협조(act)
    축(role/class)은 Lean 의미에 들어가지 않음 — 색인·검수용 메타데이터. -/
def A63.P3.N4 : Norm :=
  { src := "L011357.A63.P3"
    kind := .power
    subject := «보호위원회»
    cond := fun w x => «중대한개인정보침해사고발생» w x ∧ («중앙행정기관» w x ∨ «지방자치단체» w x ∨ «그밖에법령또는자치법규에따라행정권한을가지고있거나위임또는위탁받_e7db3c» w x)
    act := «관계기관의장에게협조를요청할수있다» }
-- refs (의미 연결 없음): L011357.A63.P3.I1, L011357.A63.P3.I2, L011357.A63.P3.I3

/-- L011357.A63.P4 N5 · role=supervision · to_class=mixed · obj=협조(act) · tgt=협조 요청(act)
    축(role/class)은 Lean 의미에 들어가지 않음 — 색인·검수용 메타데이터. -/
def A63.P4.N5 : Norm :=
  { src := "L011357.A63.P4"
    kind := .obligation
    subject := «관계기관의장»
    cond := fun w x => «제3항에따라협조를요청받은경우» w x ∧ «특별한사정이없으면» w x
    act := «특별한사정이없으면이에따라야한다» }
-- refs (의미 연결 없음): L011357.A63.P3

/-- L011357.A63.P5 N6 · role=delegation · to_class=agency · obj=자료제출 요구·검사 절차 및 방법(proceeding) · tgt=필요한 사항(rule)
    축(role/class)은 Lean 의미에 들어가지 않음 — 색인·검수용 메타데이터. -/
def A63.P5.N6 : Norm :=
  { src := "L011357.A63.P5"
    kind := .power
    subject := «보호위원회»
    cond := fun _ _ => True
    act := «필요한사항은정하여고시할수있다» }

/-- L011357.A63.P6 N7 · role=supervision · to_class=agency · obj=제출·수집한 서류·자료(record) · tgt=서류·자료(record)
    축(role/class)은 Lean 의미에 들어가지 않음 — 색인·검수용 메타데이터. -/
def A63.P6.N7 : Norm :=
  { src := "L011357.A63.P6"
    kind := .prohibition
    subject := «보호위원회»
    cond := fun _ _ => True
    act := «제3자에게제공하거나일반에공개해서는아니된다»
    exc := fun w x => «이법에따른경우를제외하고는» w x }

/-- L011357.A63.P7 N8 · role=supervision · to_class=agency · obj=개인정보·영업비밀(personal_data) · tgt=보완조치(act)
    축(role/class)은 Lean 의미에 들어가지 않음 — 색인·검수용 메타데이터. -/
def A63.P7.N8 : Norm :=
  { src := "L011357.A63.P7"
    kind := .obligation
    subject := «보호위원회»
    cond := fun w x => «자료의제출등을받거나수집한자료등을전자화한경우» w x
    act := «유출되지아니하도록제도적ㆍ기술적보완조치를하여야한다» }

end L011357

namespace L011468

/-! ### primitives (원문 구절 그대로, 사람 검토 대상) -/
opaque «-» : Pred  -- -
opaque «이영은「개인정보보호법」에서위임된사항과그시행에필요한사항을규정_4de41f» : Pred  -- 이 영은 「개인정보 보호법」에서 위임된 사항과 그 시행에 필요한 사항을 규정함을 목적으로 한다
opaque «보호위원회의의사(議事)는공개한다» : Pred  -- 보호위원회의 의사(議事)는 공개한다
opaque «보호위원회위원장이필요하다고인정하는경우» : Pred  -- 보호위원회 위원장이 필요하다고 인정하는 경우
opaque «고정형영상정보처리기기를설치·운영하는자» : Pred  -- 고정형 영상정보처리기기를 설치·운영하는 자
opaque «개인정보처리자» : Pred  -- 개인정보처리자
opaque «고정형영상정보처리기기운영자» : Pred  -- 고정형영상정보처리기기운영자
opaque «다음각호의사항이포함된고정형영상정보처리기기운영ㆍ관리방침을마련_0a78ef» : Pred  -- 다음 각 호의 사항이 포함된 고정형 영상정보처리기기 운영ㆍ관리 방침을 마련해야 한다
opaque «이의를제기하려는자» : Pred  -- 이의를 제기하려는 자
opaque «이의신청서에이의신청사유를증명할수있는서류를첨부하여보호위원회에_f32cd0» : Pred  -- 이의신청서에 이의신청 사유를 증명할 수 있는 서류를 첨부하여 보호위원회에 제출해야 한다
opaque «국외이전중지명령을받은경우» : Pred  -- 국외 이전 중지 명령을 받은 경우
opaque «보호위원회» : Pred  -- 보호위원회
opaque «그처리결과를해당개인정보처리자에게문서로알려야한다» : Pred  -- 그 처리결과를 해당 개인정보처리자에게 문서로 알려야 한다
opaque «법정대리인의성명및연락처에관한정보» : Pred  -- 법정대리인의 성명 및 연락처에 관한 정보
opaque «법제22조의2제2항의정보» : Pred  -- 법 제22조의2제2항의 정보
opaque «법제22조의2제1항에따라법정대리인이동의했는지를확인하는경우,_09adc0» : Pred  -- 법 제22조의2제1항에 따라 법정대리인이 동의했는지를 확인하는 경우, 다음 각 호의 어느 하나에 해당하는 방법으로 해야 한다
opaque «법제22조의2제1항에따라법정대리인이동의했는지를확인하는경우» : Pred  -- 법 제22조의2제1항에 따라 법정대리인이 동의했는지를 확인하는 경우
opaque «동의내용을전부표시하기어려운경우,동의내용을확인할수있는방법을법_9ef5a6» : Pred  -- 동의 내용을 전부 표시하기 어려운 경우, 동의 내용을 확인할 수 있는 방법을 법정대리인에게 안내할 수 있다
opaque «개인정보수집매체의특성상동의내용을전부표시하기어려운경우» : Pred  -- 개인정보 수집 매체의 특성상 동의 내용을 전부 표시하기 어려운 경우
opaque «개인정보파일을운용하는공공기관의명칭» : Pred  -- 개인정보파일을 운용하는 공공기관의 명칭
opaque «개인정보파일로보유하고있는개인정보의정보주체수» : Pred  -- 개인정보파일로 보유하고 있는 개인정보의 정보주체 수
opaque «해당공공기관에서개인정보처리관련업무를담당하는부서» : Pred  -- 해당 공공기관에서 개인정보 처리 관련 업무를 담당하는 부서
opaque «제41조에따른개인정보의열람요구를접수·처리하는부서» : Pred  -- 제41조에 따른 개인정보의 열람 요구를 접수·처리하는 부서
opaque «개인정보파일의개인정보중법제35조제4항에따라열람을제한하거나거_0a4cfe» : Pred  -- 개인정보파일의 개인정보 중 법 제35조제4항에 따라 열람을 제한하거나 거절할 수 있는 개인정보의 범위 및 제한 또는 거절 사유
opaque «대통령령으로정하는사항» : Pred  -- 대통령령으로 정하는 사항
opaque «단순업무수행을위해운영되는개인정보파일로서지속적관리필요성이낮은_44882b» : Pred  -- 단순 업무 수행을 위해 운영되는 개인정보파일로서 지속적 관리 필요성이 낮은 개인정보파일
opaque «공중위생등공공의안전과안녕을위하여긴급히필요한경우로서일시적으로_c7a2e4» : Pred  -- 공중위생 등 공공의 안전과 안녕을 위하여 긴급히 필요한 경우로서 일시적으로 처리되는 개인정보파일
opaque «일회적업무처리만을위해수집된개인정보파일로서저장되거나기록되지않_ec0711» : Pred  -- 일회적 업무 처리만을 위해 수집된 개인정보파일로서 저장되거나 기록되지 않는 개인정보파일
opaque «개인정보파일» : Pred  -- 개인정보파일
opaque «인증기관» : Pred  -- 인증기관
opaque «인증심사원의자격을부여한다» : Pred  -- 인증심사원의 자격을 부여한다
opaque «법제32조의2제7항에따라» : Pred  -- 법 제32조의2제7항에 따라
opaque «전문지식을갖춘사람» : Pred  -- 전문지식을 갖춘 사람
opaque «인증심사에필요한전문교육과정을이수하고시험에합격한사람» : Pred  -- 인증심사에 필요한 전문 교육과정을 이수하고 시험에 합격한 사람
opaque «인증심사원의자격을취소할수있다» : Pred  -- 인증심사원의 자격을 취소할 수 있다
opaque «제1호에해당하는경우자격을취소하여야한다» : Pred  -- 제1호에 해당하는 경우 자격을 취소하여야 한다
opaque «거짓이나부정한방법으로인증심사원자격을취득한경우» : Pred  -- 거짓이나 부정한 방법으로 인증심사원 자격을 취득한 경우
opaque «개인정보보호인증심사와관련하여금전,금품,이익등을부당하게수수한_e26f99» : Pred  -- 개인정보 보호 인증 심사와 관련하여 금전, 금품, 이익 등을 부당하게 수수한 경우
opaque «개인정보보호인증심사과정에서취득한정보를누설하거나정당한사유없이_a82e5f» : Pred  -- 개인정보 보호 인증 심사 과정에서 취득한 정보를 누설하거나 정당한 사유 없이 업무상 목적 외의 용도로 사용한 경우
opaque «세부사항을정하여고시한다» : Pred  -- 세부 사항을 정하여 고시한다
opaque «평가계획을마련하여평가대상기관의장에게통보해야한다» : Pred  -- 평가계획을 마련하여 평가대상기관의 장에게 통보해야 한다
opaque «평가단을구성ㆍ운영할수있다» : Pred  -- 평가단을 구성ㆍ운영할 수 있다
opaque «다음각호의자료를제출하게할수있다» : Pred  -- 다음 각 호의 자료를 제출하게 할 수 있다
opaque «평가를진행하거나평가대상기관을방문하여평가할수있다» : Pred  -- 평가를 진행하거나 평가대상기관을 방문하여 평가할 수 있다
opaque «지원하도록요청할수있다» : Pred  -- 지원하도록 요청할 수 있다
opaque «요청을받은중앙행정기관의장또는지방자치단체의장» : Pred  -- 요청을 받은 중앙행정기관의 장 또는 지방자치단체의 장
opaque «요청에따른지원을하기위해노력해야한다» : Pred  -- 요청에 따른 지원을 하기 위해 노력해야 한다
opaque «세부사항은정하여고시한다» : Pred  -- 세부 사항은 정하여 고시한다
opaque «별표1의3에따른행위» : Pred  -- 별표 1의3에 따른 행위
opaque «법제35조의3제3항제2호의금지행위» : Pred  -- 법 제35조의3제3항제2호의 금지행위
opaque «다수의정보주체에게같거나비슷한유형으로발생하는피해또는권리침해에_fc2a8e» : Pred  -- 다수의 정보주체에게 같거나 비슷한 유형으로 발생하는 피해 또는 권리침해에 대한 일괄적인 분쟁조정
opaque «분쟁조정» : Pred  -- 분쟁조정
opaque «당사자가아닌정보주체또는개인정보처리자» : Pred  -- 당사자가 아닌 정보주체 또는 개인정보처리자
opaque «법제49조제2항후단의공고기간에문서로참가신청을하여야한다» : Pred  -- 법 제49조제2항 후단의 공고기간에 문서로 참가 신청을 하여야 한다
opaque «법제49조에따른집단분쟁조정의당사자가아닌정보주체또는개인정보처_5e05f8» : Pred  -- 법 제49조에 따른 집단분쟁조정의 당사자가 아닌 정보주체 또는 개인정보처리자인 경우
opaque «법제49조제3항에따라추가로집단분쟁조정의당사자로참가하려는경우» : Pred  -- 법 제49조제3항에 따라 추가로 집단분쟁조정의 당사자로 참가하려는 경우
opaque «분쟁조정위원회» : Pred  -- 분쟁조정위원회
opaque «참가신청을받으면신청기간이끝난후10일이내에참가인정여부를문서로_c2a658» : Pred  -- 참가 신청을 받으면 신청기간이 끝난 후 10일 이내에 참가 인정 여부를 문서로 알려야 한다
opaque «제1항에따라집단분쟁조정당사자참가신청을받은경우» : Pred  -- 제1항에 따라 집단분쟁조정 당사자 참가 신청을 받은 경우
opaque «자동화된결정이이루어진다는사실과그목적및대상이되는정보주체의범위_a00b61» : Pred  -- 자동화된 결정이 이루어진다는 사실과 그 목적 및 대상이 되는 정보주체의 범위를 공개
opaque «자동화된결정에사용되는주요개인정보의유형과자동화된결정의관계를공_a0368f» : Pred  -- 자동화된 결정에 사용되는 주요 개인정보의 유형과 자동화된 결정의 관계를 공개
opaque «자동화된결정과정에서의고려사항및주요개인정보가처리되는절차를공개» : Pred  -- 자동화된 결정 과정에서의 고려사항 및 주요 개인정보가 처리되는 절차를 공개
opaque «자동화된결정과정에서민감정보또는14세미만아동의개인정보를처리하_c97e75» : Pred  -- 자동화된 결정 과정에서 민감정보 또는 14세 미만 아동의 개인정보를 처리하는 경우 그 목적 및 처리하는 개인정보의 구체적인 항
opaque «자동화된결정과정에서민감정보또는14세미만아동의개인정보를처리하_7bb218» : Pred  -- 자동화된 결정 과정에서 민감정보 또는 14세 미만 아동의 개인정보를 처리하는 경우
opaque «자동화된결정에대하여정보주체가거부·설명등요구를할수있다는사실과_a0a829» : Pred  -- 자동화된 결정에 대하여 정보주체가 거부·설명등요구를 할 수 있다는 사실과 그 방법 및 절차를 공개
opaque «제1항각호의사항을공개할때표준화·체계화된용어를사용» : Pred  -- 제1항 각 호의 사항을 공개할 때 표준화·체계화된 용어를 사용
opaque «동영상·그림·도표등시각적인방법등을활용» : Pred  -- 동영상·그림·도표 등 시각적인 방법 등을 활용
opaque «빈칸» : Pred  -- 
opaque «제39조의2제2항각호의사항을같은조제1항각호의구분에따른때부터_f57056» : Pred  -- 제39조의2제2항 각 호의 사항을 같은 조 제1항 각 호의 구분에 따른 때부터 72시간 이내에 서면등의 방법으로 통지해야 한다
opaque «천재지변이나그밖에부득이한사유로기한내에통지하기곤란한경우» : Pred  -- 천재지변이나 그 밖에 부득이한 사유로 기한 내에 통지하기 곤란한 경우
opaque «해당사유가해소된후즉시통지해야한다» : Pred  -- 해당 사유가 해소된 후 즉시 통지해야 한다
opaque «법제34조제2항에따라제39조의2제2항각호의사항을통지하려는경_9628c0» : Pred  -- 법 제34조제2항에 따라 제39조의2제2항 각 호의 사항을 통지하려는 경우
opaque «기한내에개인정보가실제로유출등이된사실을확인한경우법제34조제2_3fbd3c» : Pred  -- 기한 내에 개인정보가 실제로 유출등이 된 사실을 확인한 경우 법 제34조제2항에 따른 통지에 갈음하여 같은 조 제1항에 따른 
opaque «제1항에따른기한내에개인정보가실제로유출등이된사실을확인한경우» : Pred  -- 제1항에 따른 기한 내에 개인정보가 실제로 유출등이 된 사실을 확인한 경우
opaque «법제34조제2항에따른통지를한후실제로유출등이되지않은사실을확인_b63e1b» : Pred  -- 법 제34조제2항에 따른 통지를 한 후 실제로 유출등이 되지 않은 사실을 확인한 경우 즉시 정보주체에게 그 사실을 통지해야 한
opaque «법제34조제2항에따른통지를한개인정보처리자» : Pred  -- 법 제34조제2항에 따른 통지를 한 개인정보처리자
opaque «개인정보가실제로유출등이되지않은사실을확인한경우» : Pred  -- 개인정보가 실제로 유출등이 되지 않은 사실을 확인한 경우
opaque «정당한사유가있는경우통지를갈음할수있다» : Pred  -- 정당한 사유가 있는 경우 통지를 갈음할 수 있다
opaque «인터넷홈페이지를운영하지않는개인정보처리자의경우사업장등의보기쉬_329c72» : Pred  -- 인터넷 홈페이지를 운영하지 않는 개인정보처리자의 경우 사업장등의 보기 쉬운 장소에 30일 이상 게시
opaque «정보주체의연락처를알수없는경우등정당한사유가있는경우» : Pred  -- 정보주체의 연락처를 알 수 없는 경우 등 정당한 사유가 있는 경우
opaque «위반사실·부과금액·이의제기방법및이의제기기간등을서면으로명시하_3f88de» : Pred  -- 위반사실·부과금액·이의 제기 방법 및 이의 제기 기간 등을 서면으로 명시하여 과징금 부과대상자에게 통지해야 한다
opaque «법제64조의2제1항또는제2항에따라과징금을부과하려는경우» : Pred  -- 법 제64조의2제1항 또는 제2항에 따라 과징금을 부과하려는 경우
opaque «제1항에따라통지를받은자» : Pred  -- 제1항에 따라 통지를 받은 자
opaque «보호위원회가지정하는금융기관에과징금을납부해야한다» : Pred  -- 보호위원회가 지정하는 금융기관에 과징금을 납부해야 한다
opaque «금융기관» : Pred  -- 금융기관
opaque «과징금을납부한자에게영수증을발급해야한다» : Pred  -- 과징금을 납부한 자에게 영수증을 발급해야 한다
opaque «제2항에따라과징금의납부를받은» : Pred  -- 제2항에 따라 과징금의 납부를 받은
opaque «지체없이그사실(과징금수납사실)을보호위원회에통보해야한다» : Pred  -- 지체 없이 그 사실(과징금 수납 사실)을 보호위원회에 통보해야 한다
opaque «금융기관이제2항에따라과징금을수납한때» : Pred  -- 금융기관이 제2항에 따라 과징금을 수납한 때
opaque «분야별» : Pred  -- 분야별
opaque «분쟁조정위원회에두는것» : Pred  -- 분쟁조정위원회에 두는 것
opaque «전문위원회» : Pred  -- 전문위원회
opaque «분야별전문위원회(분쟁조정전문위원회)를둘수있다» : Pred  -- 분야별 전문위원회(분쟁조정전문위원회)를 둘 수 있다
opaque «개인정보에관한분쟁의조정과관련된사항의전문적인검토를위하여» : Pred  -- 개인정보에 관한 분쟁의 조정과 관련된 사항의 전문적인 검토를 위하여
opaque «분쟁조정전문위원회» : Pred  -- 분쟁조정전문위원회
opaque «위원장1명을포함한10명이내의위원으로구성한다» : Pred  -- 위원장 1명을 포함한 10명 이내의 위원으로 구성한다
opaque «분쟁조정위원회위원장» : Pred  -- 분쟁조정위원회 위원장
opaque «다음각호의사람중에서분쟁조정전문위원회위원을임명하거나위촉한다» : Pred  -- 다음 각 호의 사람 중에서 분쟁조정전문위원회 위원을 임명하거나 위촉한다
opaque «분쟁조정전문위원회위원중에서분쟁조정전문위원회위원장을지명한다» : Pred  -- 분쟁조정전문위원회 위원 중에서 분쟁조정전문위원회 위원장을 지명한다
opaque «분쟁조정위원회의의결을거쳐구성및운영등에필요한사항을정한다» : Pred  -- 분쟁조정위원회의 의결을 거쳐 구성 및 운영 등에 필요한 사항을 정한다
opaque «제1항부터제3항까지에서규정한사항외에» : Pred  -- 제1항부터 제3항까지에서 규정한 사항 외에
opaque «분쟁조정위원회의의결을거쳐» : Pred  -- 분쟁조정위원회의 의결을 거쳐
opaque «결합신청자» : Pred  -- 결합신청자
opaque «결합신청서에결합신청자관련서류(사업자등록증,법인등기부등본등)_fd3b67» : Pred  -- 결합신청서에 결합신청자 관련 서류(사업자등록증, 법인등기부등본 등)를 첨부하여 결합전문기관에 제출
opaque «결합전문기관에가명정보의결합을신청하려는경우» : Pred  -- 결합전문기관에 가명정보의 결합을 신청하려는 경우
opaque «결합전문기관에결합대상가명정보에관한서류를첨부하여제출» : Pred  -- 결합전문기관에 결합 대상 가명정보에 관한 서류를 첨부하여 제출
opaque «결합전문기관에결합목적을증명할수있는서류를첨부하여제출» : Pred  -- 결합전문기관에 결합 목적을 증명할 수 있는 서류를 첨부하여 제출
opaque «결합전문기관에가명정보의결합및반출에필요하다고보호위원회가정하여_db603c» : Pred  -- 결합전문기관에 가명정보의 결합 및 반출에 필요하다고 보호위원회가 정하여 고시하는 서류를 첨부하여 제출
opaque «결합전문기관» : Pred  -- 결합전문기관
opaque «가명정보를결합하는경우특정개인을알아볼수없도록해야한다» : Pred  -- 가명정보를 결합하는 경우 특정 개인을 알아볼 수 없도록 해야 한다
opaque «법제28조의3제1항에따라가명정보를결합하는경우» : Pred  -- 법 제28조의3제1항에 따라 가명정보를 결합하는 경우
opaque «한국인터넷진흥원또는지정기관으로하여금특정개인을알아볼수없도록하_8bf1d0» : Pred  -- 한국인터넷진흥원 또는 지정 기관으로 하여금 특정 개인을 알아볼 수 없도록 하는 데에 필요한 업무를 지원하도록 할 수 있다
opaque «필요하면» : Pred  -- 필요하면
opaque «결합된정보를가명정보또는법제58조의2에해당하는정보로처리한뒤결_f23729» : Pred  -- 결합된 정보를 가명정보 또는 법 제58조의2에 해당하는 정보로 처리한 뒤 결합전문기관의 승인을 받아야 한다
opaque «결합전문기관이결합한정보를결합전문기관외부로반출하려는경우» : Pred  -- 결합전문기관이 결합한 정보를 결합전문기관 외부로 반출하려는 경우
opaque «법제28조의3제2항에따른반출을승인해야한다» : Pred  -- 법 제28조의3제2항에 따른 반출을 승인해야 한다
opaque «결합목적과반출정보가관련성이있을것» : Pred  -- 결합 목적과 반출 정보가 관련성이 있을 것
opaque «특정개인을알아볼가능성이없을것» : Pred  -- 특정 개인을 알아볼 가능성이 없을 것
opaque «반출정보에대한안전조치계획이있을것» : Pred  -- 반출 정보에 대한 안전조치 계획이 있을 것
opaque «반출을승인하기위하여반출심사위원회를구성해야한다» : Pred  -- 반출을 승인하기 위하여 반출심사위원회를 구성해야 한다
opaque «결합된정보의반출을승인하기위하여» : Pred  -- 결합된 정보의 반출을 승인하기 위하여
opaque «결합및반출등에필요한비용을결합신청자에게청구할수있다» : Pred  -- 결합 및 반출 등에 필요한 비용을 결합신청자에게 청구할 수 있다
opaque «가명정보의결합절차와방법,반출및승인등에필요한사항을정하여고시한_cfeada» : Pred  -- 가명정보의 결합 절차와 방법, 반출 및 승인 등에 필요한 사항을 정하여 고시한다
opaque «법제35조의2제1항에따른전송요구» : Pred  -- 법 제35조의2제1항에 따른 전송 요구
opaque «전송요구» : Pred  -- 전송 요구
opaque «법제35조의3제1항제3호에따른업무» : Pred  -- 법 제35조의3제1항제3호에 따른 업무
opaque «통합조회·맞춤형서비스·연구·교육등을위하여정보전송자로부터전송_b69686» : Pred  -- 통합조회·맞춤형 서비스·연구·교육 등을 위하여 정보전송자로부터 전송받은 개인정보(보건의료전송정보는 제외한다)를 관리·분석하는 
opaque «전문기관» : Pred  -- 전문기관
opaque «통합조회·맞춤형서비스·연구·교육등을위하여정보전송자로부터전송_715d84» : Pred  -- 통합조회·맞춤형 서비스·연구·교육 등을 위하여 정보전송자로부터 전송받은 보건의료전송정보를 관리·분석하는 업무를 수행하는 자
opaque «정보주체» : Pred  -- 정보주체
opaque «전송요구(본인전송요구)를하는경우전송요구목적및전송을요구하는개_c9a7c1» : Pred  -- 전송 요구(본인전송요구)를 하는 경우 전송 요구 목적 및 전송을 요구하는 개인정보를 특정해야 한다
opaque «전송요구(본인전송요구)를하는경우» : Pred  -- 전송 요구(본인전송요구)를 하는 경우
opaque «본인대상정보전송자» : Pred  -- 본인대상정보전송자
opaque «정당한사유없이거절해서는안된다» : Pred  -- 정당한 사유 없이 거절해서는 안 된다
opaque «대리인이사전에협의한방식으로전송하도록요구하는경우» : Pred  -- 대리인이 사전에 협의한 방식으로 전송하도록 요구하는 경우
opaque «제3자전송요구를하는경우전송요구목적을특정해야한다» : Pred  -- 제3자전송요구를 하는 경우 전송 요구 목적을 특정해야 한다
opaque «제3자전송요구를하는경우» : Pred  -- 제3자전송요구를 하는 경우
opaque «제3자전송요구를하는경우전송요구를받는자를특정해야한다» : Pred  -- 제3자전송요구를 하는 경우 전송 요구를 받는 자를 특정해야 한다
opaque «제3자전송요구를하는경우개인정보를전송받는자를특정해야한다» : Pred  -- 제3자전송요구를 하는 경우 개인정보를 전송받는 자를 특정해야 한다
opaque «제3자전송요구를하는경우전송을요구하는개인정보를특정해야한다» : Pred  -- 제3자전송요구를 하는 경우 전송을 요구하는 개인정보를 특정해야 한다
opaque «제3자전송요구를하는경우정기적전송요구여부및주기를특정해야한다» : Pred  -- 제3자전송요구를 하는 경우 정기적 전송 요구 여부 및 주기를 특정해야 한다
opaque «제3자대상정보전송자에게일반전문기관및특수전문기관에대한제3자전_5c0dcb» : Pred  -- 제3자대상정보전송자에게 일반전문기관 및 특수전문기관에 대한 제3자전송요구를 하는 경우에만 정기적 전송 요구 여부 및 주기를 특
opaque «제3자전송요구를하는경우전송요구의종료시점을특정해야한다» : Pred  -- 제3자전송요구를 하는 경우 전송 요구의 종료시점을 특정해야 한다
opaque «제3자전송요구를하는경우전송을요구하는개인정보의보유및이용기간을_074ab0» : Pred  -- 제3자전송요구를 하는 경우 전송을 요구하는 개인정보의 보유 및 이용기간을 특정해야 한다
opaque «제3자대상정보전송자에게제3자전송요구를할수있다» : Pred  -- 제3자대상정보전송자에게 제3자전송요구를 할 수 있다
opaque «개인정보관리전문기관또는일반수신자를통하여» : Pred  -- 개인정보관리 전문기관 또는 일반수신자를 통하여
opaque «개인정보관리전문기관또는일반수신자» : Pred  -- 개인정보관리 전문기관 또는 일반수신자
opaque «제3자전송요구를할수있도록미리알려야한다» : Pred  -- 제3자전송요구를 할 수 있도록 미리 알려야 한다
opaque «정보주체가제3자대상정보전송자에게제3자전송요구를하는경우» : Pred  -- 정보주체가 제3자대상정보전송자에게 제3자전송요구를 하는 경우
opaque «같은내역의개인정보를정기적으로전송할것을요구할수있다» : Pred  -- 같은 내역의 개인정보를 정기적으로 전송할 것을 요구할 수 있다
opaque «제3자대상정보전송자에게일반전문기관및특수전문기관에대한제3자전_e7dd23» : Pred  -- 제3자대상정보전송자에게 일반전문기관 및 특수전문기관에 대한 제3자전송요구를 하는 경우
opaque «전송요구를변경하거나철회할수있다» : Pred  -- 전송 요구를 변경하거나 철회할 수 있다
opaque «본인대상정보전송자,제3자대상정보전송자,개인정보관리전문기관및_70c20b» : Pred  -- 본인대상정보전송자, 제3자대상정보전송자, 개인정보관리 전문기관 및 일반수신자
opaque «전송요구변경및철회의방법·절차가전송요구당시의방법·절차보다어렵_135190» : Pred  -- 전송 요구 변경 및 철회의 방법·절차가 전송 요구 당시의 방법·절차보다 어렵지 않도록 해야 한다
opaque «전송요구의변경또는철회가있는경우» : Pred  -- 전송 요구의 변경 또는 철회가 있는 경우

/-! ## L011468.A1 -/
/-- L011468.A1 N1 · role=purpose · to_class=none · obj=개인정보 보호법(rule) · tgt=-(rule)
    축(role/class)은 Lean 의미에 들어가지 않음 — 색인·검수용 메타데이터. -/
def A1.N1 : Norm :=
  { src := "L011468.A1"
    kind := .declaration
    subject := «-»
    cond := fun _ _ => True
    act := «이영은「개인정보보호법」에서위임된사항과그시행에필요한사항을규정_4de41f» }
-- refs (의미 연결 없음): L011357

/-! ## L011468.A6 -/
/-- L011468.A6 N1 · role=procedure · to_class=none · obj=보호위원회의 의사(議事)(proceeding) · tgt=-(act)
    축(role/class)은 Lean 의미에 들어가지 않음 — 색인·검수용 메타데이터. -/
def A6.N1 : Norm :=
  { src := "L011468.A6"
    kind := .obligation
    subject := «-»
    cond := fun _ _ => True
    act := «보호위원회의의사(議事)는공개한다»
    exc := fun w x => «보호위원회위원장이필요하다고인정하는경우» w x }

/-! ## L011468.A25 -/
/-- 정의 L011468.A25.P1: 고정형영상정보처리기기운영자 -/
def «정의:고정형영상정보처리기기운영자» : Pred := fun w x => «개인정보처리자» w x ∧ («고정형영상정보처리기기를설치·운영하는자» w x)

/-- L011468.A25.P1 N1 · role=conduct · to_class=private_entity · obj=고정형영상정보처리기기 운영ㆍ관리 방침(record) · tgt=고정형 영상정보처리기기 운영ㆍ관리 방침(record)
    축(role/class)은 Lean 의미에 들어가지 않음 — 색인·검수용 메타데이터. -/
def A25.P1.N1 : Norm :=
  { src := "L011468.A25.P1"
    kind := .obligation
    subject := «고정형영상정보처리기기운영자»
    cond := fun _ _ => True
    act := «다음각호의사항이포함된고정형영상정보처리기기운영ㆍ관리방침을마련_0a78ef» }
-- refs (의미 연결 없음): L011357.A25.P7

/- L011468.A25.P2 N2 · role=procedure · to_class=none · obj=고정형 영상정보처리기기 운영ㆍ관리 방침의 공개(proceeding) · tgt=-(rule)
    축(role/class)은 Lean 의미에 들어가지 않음 — 색인·검수용 메타데이터. -/
-- TODO kind=mutatis: Core.lean 에 대응 구조 없음 (원문: 공개에 관하여는 제31조제2항 및 제3항을 준용한다)

/-! ## L011468.A29_12 -/
/-- L011468.A29_12.P1 N1 · role=procedure · to_class=individual · obj=이의 제기(proceeding) · tgt=이의신청서·서류(record)
    축(role/class)은 Lean 의미에 들어가지 않음 — 색인·검수용 메타데이터. -/
def A29_12.P1.N1 : Norm :=
  { src := "L011468.A29_12.P1"
    kind := .obligation
    subject := «이의를제기하려는자»
    cond := fun w x => «국외이전중지명령을받은경우» w x
    act := fun w x => «이의신청서에이의신청사유를증명할수있는서류를첨부하여보호위원회에_f32cd0» w x ∧ OT.timely "명령을 받은 날부터 7일 이내" "L011468.A29_12.P1" "이의신청서에 이의신청 사유를 증명할 수 있는 서류를 첨" w x }

/-- L011468.A29_12.P2 N2 · role=procedure · to_class=agency · obj=이의신청 처리결과(record) · tgt=처리결과(record)
    축(role/class)은 Lean 의미에 들어가지 않음 — 색인·검수용 메타데이터. -/
def A29_12.P2.N2 : Norm :=
  { src := "L011468.A29_12.P2"
    kind := .obligation
    subject := «보호위원회»
    cond := fun _ _ => True
    act := fun w x => «그처리결과를해당개인정보처리자에게문서로알려야한다» w x ∧ OT.timely "이의신청서를 제출받은 날부터 30일 이내" "L011468.A29_12.P2" "그 처리결과를 해당 개인정보처리자에게 문서로 알려야 한" w x }

/-- L011468.A29_12.P3 N3 · role=delegation · to_class=agency · obj=이의 제기의 절차 등(proceeding) · tgt=필요한 사항(rule)
    축(role/class)은 Lean 의미에 들어가지 않음 — 색인·검수용 메타데이터. -/
def A29_12.P3.N3 : Delegated Pred :=
  { src := "L011468.A29_12.P3", instrument := "보호위원회", what := "이의 제기의 절차 등에 관하여 필요한 사항은 정하여 고시한다" }

/-! ## L011468.A17_2 -/
/-- 정의 L011468.A17_2.P2: 대통령령으로 정하는 정보 -/
def «정의:대통령령으로정하는정보» : Pred := fun w x => «법제22조의2제2항의정보» w x ∧ («법정대리인의성명및연락처에관한정보» w x)

/-- L011468.A17_2.P1 N1 · role=procedure · to_class=private_entity · obj=법정대리인 동의 확인(act) · tgt=다음 각 호의 어느 하나에 해당하는 방법(act)
    축(role/class)은 Lean 의미에 들어가지 않음 — 색인·검수용 메타데이터. -/
def A17_2.P1.N1 : Norm :=
  { src := "L011468.A17_2.P1"
    kind := .obligation
    subject := «개인정보처리자»
    cond := fun w x => «법제22조의2제1항에따라법정대리인이동의했는지를확인하는경우» w x
    act := «법제22조의2제1항에따라법정대리인이동의했는지를확인하는경우,_09adc0» }
-- refs (의미 연결 없음): L011357.A22_2.P1, L011468.A17_2.P1.I1, L011468.A17_2.P1.I2, L011468.A17_2.P1.I3, L011468.A17_2.P1.I4, L011468.A17_2.P1.I5, L011468.A17_2.P1.I6, L011468.A17_2.P1.I7

/- L011468.A17_2.P2 N2 · role=definition · to_class=none · obj=법 제22조의2제2항의 "대통령령으로 정하는 정보"(record) · tgt=법정대리인의 성명 및 연락처에 관한 정보(record)
    축(role/class)은 Lean 의미에 들어가지 않음 — 색인·검수용 메타데이터. -/
-- TODO kind=definition: Core.lean 에 대응 구조 없음 (원문: 법 제22조의2제2항에서 "대통령령으로 정하는 정보"란 법정대리인의 성명 및 연락처에 관한 정보를 말한다)

/-- L011468.A17_2.P3 N3 · role=procedure · to_class=private_entity · obj=동의 내용을 확인할 수 있는 방법 안내(act) · tgt=동의 내용을 확인할 수 있는 방법(act)
    축(role/class)은 Lean 의미에 들어가지 않음 — 색인·검수용 메타데이터. -/
def A17_2.P3.N3 : Norm :=
  { src := "L011468.A17_2.P3"
    kind := .permission
    subject := «개인정보처리자»
    cond := fun w x => «개인정보수집매체의특성상동의내용을전부표시하기어려운경우» w x
    act := «동의내용을전부표시하기어려운경우,동의내용을확인할수있는방법을법_9ef5a6» }

/-! ## L011468.A33 -/
/-- 정의 L011468.A33.P1: 법 제32조제1항제7호의 "대통령령으로 정하는 사항" -/
def «정의:법제32조제1항제7호의"대통령령으로정하는사항"» : Pred := fun w x => «대통령령으로정하는사항» w x ∧ («개인정보파일을운용하는공공기관의명칭» w x ∧ «개인정보파일로보유하고있는개인정보의정보주체수» w x ∧ «해당공공기관에서개인정보처리관련업무를담당하는부서» w x ∧ «제41조에따른개인정보의열람요구를접수·처리하는부서» w x ∧ «개인정보파일의개인정보중법제35조제4항에따라열람을제한하거나거_0a4cfe» w x)

/-- 정의 L011468.A33.P2: 법 제32조제2항제4호의 "대통령령으로 정하는 개인정보파일" -/
def «정의:법제32조제2항제4호의"대통령령으로정하는개인정보파일"» : Pred := fun w x => «개인정보파일» w x ∧ («단순업무수행을위해운영되는개인정보파일로서지속적관리필요성이낮은_44882b» w x ∧ «공중위생등공공의안전과안녕을위하여긴급히필요한경우로서일시적으로_c7a2e4» w x ∧ «일회적업무처리만을위해수집된개인정보파일로서저장되거나기록되지않_ec0711» w x)

/- L011468.A33.P1 N1 · role=delegation · to_class=none · obj=법 제32조제1항제7호의 "대통령령으로 정하는 사항"(rule) · tgt=다음 각 호의 사항(record)
    축(role/class)은 Lean 의미에 들어가지 않음 — 색인·검수용 메타데이터. -/
-- TODO kind=definition: Core.lean 에 대응 구조 없음 (원문: 법 제32조제1항제7호에서 "대통령령으로 정하는 사항"이란 다음 각 호의 사항을 말한다)

/- L011468.A33.P2 N2 · role=delegation · to_class=none · obj=법 제32조제2항제4호의 "대통령령으로 정하는 개인정보파일"(rule) · tgt=다음 각 호의 어느 하나에 해당하는 개인정보파일(record)
    축(role/class)은 Lean 의미에 들어가지 않음 — 색인·검수용 메타데이터. -/
-- TODO kind=definition: Core.lean 에 대응 구조 없음 (원문: 법 제32조제2항제4호에서 "대통령령으로 정하는 개인정보파일"이란 다음 각 호의 어느 하나에 해당하는 개인정)

/-! ## L011468.A34_8 -/
/-- L011468.A34_8.P1 N1 · role=composition · to_class=designated · obj=인증심사원(body) · tgt=인증심사원(person)
    축(role/class)은 Lean 의미에 들어가지 않음 — 색인·검수용 메타데이터. -/
def A34_8.P1.N1 : Norm :=
  { src := "L011468.A34_8.P1"
    kind := .power
    subject := «인증기관»
    cond := fun w x => «법제32조의2제7항에따라» w x ∧ «전문지식을갖춘사람» w x ∧ «인증심사에필요한전문교육과정을이수하고시험에합격한사람» w x
    act := «인증심사원의자격을부여한다» }
-- refs (의미 연결 없음): L011357.A32_2.P7

/-- L011468.A34_8.P2 N2 · role=composition · to_class=designated · obj=인증심사원(body) · tgt=인증심사원(person)
    축(role/class)은 Lean 의미에 들어가지 않음 — 색인·검수용 메타데이터. -/
def A34_8.P2.N2 : Norm :=
  { src := "L011468.A34_8.P2"
    kind := .power
    subject := «인증기관»
    cond := fun w x => «법제32조의2제7항에따라» w x ∧ («거짓이나부정한방법으로인증심사원자격을취득한경우» w x ∨ «개인정보보호인증심사와관련하여금전,금품,이익등을부당하게수수한_e26f99» w x ∨ «개인정보보호인증심사과정에서취득한정보를누설하거나정당한사유없이_a82e5f» w x)
    act := «인증심사원의자격을취소할수있다»
    exc := fun w x => «제1호에해당하는경우자격을취소하여야한다» w x }
-- refs (의미 연결 없음): L011357.A32_2.P7, L011468.A34_8.P2.I1

/-- L011468.A34_8.P3 N3 · role=delegation · to_class=designated · obj=전문 교육과정의 이수·자격의 부여 및 취소 등에 관한 세부 사항(rule) · tgt=세부 사항(rule)
    축(role/class)은 Lean 의미에 들어가지 않음 — 색인·검수용 메타데이터. -/
def A34_8.P3.N3 : Norm :=
  { src := "L011468.A34_8.P3"
    kind := .power
    subject := «보호위원회»
    cond := fun _ _ => True
    act := «세부사항을정하여고시한다» }
-- refs (의미 연결 없음): L011468.A34_8.P1, L011468.A34_8.P2

/-! ## L011468.A13_2 -/
/- L011468.A13_2.P1 N1 · role=definition · to_class=none · obj=법 제11조의2제1항의 "대통령령으로 정하는 기관"(body) · tgt=-(body)
    축(role/class)은 Lean 의미에 들어가지 않음 — 색인·검수용 메타데이터. -/
-- TODO kind=definition: Core.lean 에 대응 구조 없음 (원문: "대통령령으로 정하는 기관"이란 다음 각 호의 기관을 말한다)

/-- L011468.A13_2.P3 N2 · role=procedure · to_class=agency · obj=개인정보 보호수준 평가(proceeding) · tgt=평가계획(record)
    축(role/class)은 Lean 의미에 들어가지 않음 — 색인·검수용 메타데이터. -/
def A13_2.P3.N2 : Norm :=
  { src := "L011468.A13_2.P3"
    kind := .obligation
    subject := «보호위원회»
    cond := fun _ _ => True
    act := «평가계획을마련하여평가대상기관의장에게통보해야한다» }
-- refs (의미 연결 없음): L011357.A11_2.P1

/-- L011468.A13_2.P4 N3 · role=procedure · to_class=agency · obj=개인정보 보호수준 평가(proceeding) · tgt=평가단(body)
    축(role/class)은 Lean 의미에 들어가지 않음 — 색인·검수용 메타데이터. -/
def A13_2.P4.N3 : Norm :=
  { src := "L011468.A13_2.P4"
    kind := .power
    subject := «보호위원회»
    cond := fun _ _ => True
    act := «평가단을구성ㆍ운영할수있다» }

/-- L011468.A13_2.P5 N4 · role=supervision · to_class=agency · obj=개인정보 보호수준 평가(proceeding) · tgt=자료(record)
    축(role/class)은 Lean 의미에 들어가지 않음 — 색인·검수용 메타데이터. -/
def A13_2.P5.N4 : Norm :=
  { src := "L011468.A13_2.P5"
    kind := .power
    subject := «보호위원회»
    cond := fun _ _ => True
    act := «다음각호의자료를제출하게할수있다» }
-- refs (의미 연결 없음): L011357.A11_2.P2

/-- L011468.A13_2.P6 N5 · role=supervision · to_class=agency · obj=개인정보 보호수준 평가(proceeding) · tgt=평가대상기관(body)
    축(role/class)은 Lean 의미에 들어가지 않음 — 색인·검수용 메타데이터. -/
def A13_2.P6.N5 : Norm :=
  { src := "L011468.A13_2.P6"
    kind := .power
    subject := «보호위원회»
    cond := fun _ _ => True
    act := «평가를진행하거나평가대상기관을방문하여평가할수있다» }
-- refs (의미 연결 없음): L011468.A13_2.P5

/-- L011468.A13_2.P7 N6 · role=supervision · to_class=agency · obj=개인정보 보호 조치(act) · tgt=중앙행정기관의 장 또는 지방자치단체의 장(body)
    축(role/class)은 Lean 의미에 들어가지 않음 — 색인·검수용 메타데이터. -/
def A13_2.P7.N6 : Norm :=
  { src := "L011468.A13_2.P7"
    kind := .power
    subject := «보호위원회»
    cond := fun _ _ => True
    act := «지원하도록요청할수있다» }

/-- L011468.A13_2.P7 N7 · role=supervision · to_class=state · obj=개인정보 보호 조치(act) · tgt=-(body)
    축(role/class)은 Lean 의미에 들어가지 않음 — 색인·검수용 메타데이터. -/
def A13_2.P7.N7 : Norm :=
  { src := "L011468.A13_2.P7"
    kind := .obligation
    subject := «요청을받은중앙행정기관의장또는지방자치단체의장»
    cond := fun _ _ => True
    act := «요청에따른지원을하기위해노력해야한다» }

/-- L011468.A13_2.P8 N8 · role=delegation · to_class=agency · obj=개인정보 보호수준 평가(proceeding) · tgt=세부 사항(rule)
    축(role/class)은 Lean 의미에 들어가지 않음 — 색인·검수용 메타데이터. -/
def A13_2.P8.N8 : Norm :=
  { src := "L011468.A13_2.P8"
    kind := .power
    subject := «보호위원회»
    cond := fun _ _ => True
    act := «세부사항은정하여고시한다» }
-- refs (의미 연결 없음): L011468.A13_2.P1, L011468.A13_2.P7

/-! ## L011468.A42_13 -/
/-- 정의 L011468.A42_13: 대통령령으로 정하는 행위 -/
def «정의:대통령령으로정하는행위» : Pred := fun w x => «법제35조의3제3항제2호의금지행위» w x ∧ («별표1의3에따른행위» w x)

/- L011468.A42_13 N1 · role=definition · to_class=none · obj=대통령령으로 정하는 행위(rule) · tgt=별표 1의3에 따른 행위(rule)
    축(role/class)은 Lean 의미에 들어가지 않음 — 색인·검수용 메타데이터. -/
-- TODO kind=definition: Core.lean 에 대응 구조 없음 (원문: 별표 1의3에 따른 행위)

/-! ## L011468.A54 -/
/-- 정의 L011468.A54.P1: 집단분쟁조정 -/
def «정의:집단분쟁조정» : Pred := fun w x => «분쟁조정» w x ∧ («다수의정보주체에게같거나비슷한유형으로발생하는피해또는권리침해에_fc2a8e» w x)

/-- L011468.A54.P1 N1 · role=procedure · to_class=mixed · obj=집단분쟁조정 당사자 참가(proceeding) · tgt=참가 신청(proceeding)
    축(role/class)은 Lean 의미에 들어가지 않음 — 색인·검수용 메타데이터. -/
def A54.P1.N1 : Norm :=
  { src := "L011468.A54.P1"
    kind := .obligation
    subject := «당사자가아닌정보주체또는개인정보처리자»
    cond := fun w x => «법제49조에따른집단분쟁조정의당사자가아닌정보주체또는개인정보처_5e05f8» w x ∧ «법제49조제3항에따라추가로집단분쟁조정의당사자로참가하려는경우» w x
    act := fun w x => «법제49조제2항후단의공고기간에문서로참가신청을하여야한다» w x ∧ OT.timely "법 제49조제2항 후단의 공고기간" "L011468.A54.P1" "법 제49조제2항 후단의 공고기간에 문서로 참가 신청을" w x }
-- refs (의미 연결 없음): L011357.A49, L011357.A49.P3, L011357.A49.P2

/-- L011468.A54.P2 N2 · role=procedure · to_class=agency · obj=집단분쟁조정 당사자 참가 신청(proceeding) · tgt=참가 인정 여부(proceeding)
    축(role/class)은 Lean 의미에 들어가지 않음 — 색인·검수용 메타데이터. -/
def A54.P2.N2 : Norm :=
  { src := "L011468.A54.P2"
    kind := .obligation
    subject := «분쟁조정위원회»
    cond := fun w x => «제1항에따라집단분쟁조정당사자참가신청을받은경우» w x
    act := fun w x => «참가신청을받으면신청기간이끝난후10일이내에참가인정여부를문서로_c2a658» w x ∧ OT.timely "신청기간이 끝난 후 10일 이내" "L011468.A54.P2" "참가 신청을 받으면 신청기간이 끝난 후 10일 이내에 " w x }
-- refs (의미 연결 없음): L011468.A54.P1

/-! ## L011468.A44_4 -/
/-- L011468.A44_4.P1.I1 N1 · role=procedure · to_class=private_entity · obj=자동화된 결정(act) · tgt=자동화된 결정이 이루어진다는 사실과 그 목적 및 대상이 되는 정보주체의 범위(record)
    축(role/class)은 Lean 의미에 들어가지 않음 — 색인·검수용 메타데이터. -/
def A44_4.P1.I1.N1 : Norm :=
  { src := "L011468.A44_4.P1.I1"
    kind := .obligation
    subject := «개인정보처리자»
    cond := fun _ _ => True
    act := «자동화된결정이이루어진다는사실과그목적및대상이되는정보주체의범위_a00b61» }
-- refs (의미 연결 없음): L011357.A37_2.P4

/-- L011468.A44_4.P1.I2 N2 · role=procedure · to_class=private_entity · obj=자동화된 결정(act) · tgt=주요 개인정보의 유형과 자동화된 결정의 관계(record)
    축(role/class)은 Lean 의미에 들어가지 않음 — 색인·검수용 메타데이터. -/
def A44_4.P1.I2.N2 : Norm :=
  { src := "L011468.A44_4.P1.I2"
    kind := .obligation
    subject := «개인정보처리자»
    cond := fun _ _ => True
    act := «자동화된결정에사용되는주요개인정보의유형과자동화된결정의관계를공_a0368f» }

/-- L011468.A44_4.P1.I3 N3 · role=procedure · to_class=private_entity · obj=자동화된 결정(act) · tgt=자동화된 결정 과정에서의 고려사항 및 주요 개인정보가 처리되는 절차(record)
    축(role/class)은 Lean 의미에 들어가지 않음 — 색인·검수용 메타데이터. -/
def A44_4.P1.I3.N3 : Norm :=
  { src := "L011468.A44_4.P1.I3"
    kind := .obligation
    subject := «개인정보처리자»
    cond := fun _ _ => True
    act := «자동화된결정과정에서의고려사항및주요개인정보가처리되는절차를공개» }

/-- L011468.A44_4.P1.I4 N4 · role=procedure · to_class=private_entity · obj=자동화된 결정(act) · tgt=그 목적 및 처리하는 개인정보의 구체적인 항목(record)
    축(role/class)은 Lean 의미에 들어가지 않음 — 색인·검수용 메타데이터. -/
def A44_4.P1.I4.N4 : Norm :=
  { src := "L011468.A44_4.P1.I4"
    kind := .obligation
    subject := «개인정보처리자»
    cond := fun w x => «자동화된결정과정에서민감정보또는14세미만아동의개인정보를처리하_7bb218» w x
    act := «자동화된결정과정에서민감정보또는14세미만아동의개인정보를처리하_c97e75» }

/-- L011468.A44_4.P1.I5 N5 · role=procedure · to_class=private_entity · obj=자동화된 결정(act) · tgt=거부·설명등요구를 할 수 있다는 사실과 그 방법 및 절차(record)
    축(role/class)은 Lean 의미에 들어가지 않음 — 색인·검수용 메타데이터. -/
def A44_4.P1.I5.N5 : Norm :=
  { src := "L011468.A44_4.P1.I5"
    kind := .obligation
    subject := «개인정보처리자»
    cond := fun _ _ => True
    act := «자동화된결정에대하여정보주체가거부·설명등요구를할수있다는사실과_a0a829» }

/-- L011468.A44_4.P2 N6 · role=procedure · to_class=private_entity · obj=자동화된 결정(act) · tgt=제1항 각 호의 사항(record)
    축(role/class)은 Lean 의미에 들어가지 않음 — 색인·검수용 메타데이터. -/
def A44_4.P2.N6 : Norm :=
  { src := "L011468.A44_4.P2"
    kind := .obligation
    subject := «개인정보처리자»
    cond := fun _ _ => True
    act := «제1항각호의사항을공개할때표준화·체계화된용어를사용» }
-- refs (의미 연결 없음): L011468.A44_4.P1

/-- L011468.A44_4.P2 N7 · role=procedure · to_class=private_entity · obj=자동화된 결정(act) · tgt=시각적인 방법 등(record)
    축(role/class)은 Lean 의미에 들어가지 않음 — 색인·검수용 메타데이터. -/
def A44_4.P2.N7 : Norm :=
  { src := "L011468.A44_4.P2"
    kind := .permission
    subject := «개인정보처리자»
    cond := fun _ _ => True
    act := «동영상·그림·도표등시각적인방법등을활용» }

/-! ## L011468.A39_3 -/
/-- 정의 L011468.A39_3.P1: 서면등의 방법 -/
def «정의:서면등의방법» : Pred := fun w x => «빈칸» w x ∧ (True)

/-- 정의 L011468.A39_3.P1: 유출등 -/
def «정의:유출등» : Pred := fun w x => «빈칸» w x ∧ (True)

/-- 정의 L011468.A39_3.P4: 사업장등 -/
def «정의:사업장등» : Pred := fun w x => «빈칸» w x ∧ (True)

/-- L011468.A39_3.P1 N1 · role=procedure · to_class=private_entity · obj=유출등의 가능성 통지(act) · tgt=제39조의2제2항 각 호의 사항(record)
    축(role/class)은 Lean 의미에 들어가지 않음 — 색인·검수용 메타데이터. -/
def A39_3.P1.N1 : Norm :=
  { src := "L011468.A39_3.P1"
    kind := .obligation
    subject := «개인정보처리자»
    cond := fun w x => «법제34조제2항에따라제39조의2제2항각호의사항을통지하려는경_9628c0» w x
    act := fun w x => «제39조의2제2항각호의사항을같은조제1항각호의구분에따른때부터_f57056» w x ∧ OT.timely "72시간 이내" "L011468.A39_3.P1" "제39조의2제2항 각 호의 사항을 같은 조 제1항 각 " w x
    exc := fun w x => «천재지변이나그밖에부득이한사유로기한내에통지하기곤란한경우» w x ∨ «해당사유가해소된후즉시통지해야한다» w x }
-- refs (의미 연결 없음): L011357.A34.P2, L011468.A39_2.P2, L011468.A39_2.P1

/-- L011468.A39_3.P2 N2 · role=procedure · to_class=private_entity · obj=유출등 확정 통지(act) · tgt=같은 조 제1항에 따른 통지(act)
    축(role/class)은 Lean 의미에 들어가지 않음 — 색인·검수용 메타데이터. -/
def A39_3.P2.N2 : Norm :=
  { src := "L011468.A39_3.P2"
    kind := .obligation
    subject := «개인정보처리자»
    cond := fun w x => «제1항에따른기한내에개인정보가실제로유출등이된사실을확인한경우» w x
    act := «기한내에개인정보가실제로유출등이된사실을확인한경우법제34조제2_3fbd3c» }
-- refs (의미 연결 없음): L011357.A34.P2, L011357.A34.P1

/-- L011468.A39_3.P3 N3 · role=procedure · to_class=private_entity · obj=유출등 미발생 통지(act) · tgt=유출등이 되지 않은 사실(record)
    축(role/class)은 Lean 의미에 들어가지 않음 — 색인·검수용 메타데이터. -/
def A39_3.P3.N3 : Norm :=
  { src := "L011468.A39_3.P3"
    kind := .obligation
    subject := «개인정보처리자»
    cond := fun w x => «법제34조제2항에따른통지를한개인정보처리자» w x ∧ «개인정보가실제로유출등이되지않은사실을확인한경우» w x
    act := fun w x => «법제34조제2항에따른통지를한후실제로유출등이되지않은사실을확인_b63e1b» w x ∧ OT.timely "즉시" "L011468.A39_3.P3" "법 제34조제2항에 따른 통지를 한 후 실제로 유출등이" w x }
-- refs (의미 연결 없음): L011357.A34.P2

/-- L011468.A39_3.P4 N4 · role=procedure · to_class=private_entity · obj=통지 갈음(act) · tgt=법 제34조제2항 및 이 조 제3항의 통지(act)
    축(role/class)은 Lean 의미에 들어가지 않음 — 색인·검수용 메타데이터. -/
def A39_3.P4.N4 : Norm :=
  { src := "L011468.A39_3.P4"
    kind := .permission
    subject := «개인정보처리자»
    cond := fun w x => «정보주체의연락처를알수없는경우등정당한사유가있는경우» w x
    act := fun w x => «정당한사유가있는경우통지를갈음할수있다» w x ∧ OT.timely "30일 이상" "L011468.A39_3.P4" "정당한 사유가 있는 경우 통지를 갈음할 수 있다" w x
    exc := fun w x => «인터넷홈페이지를운영하지않는개인정보처리자의경우사업장등의보기쉬_329c72» w x }
-- refs (의미 연결 없음): L011357.A34.P2, L011468.A39_3.P3

/-! ## L011468.A60_3 -/
/-- L011468.A60_3.P1 N1 · role=procedure · to_class=agency · obj=과징금 부과(money) · tgt=과징금 부과대상자(person)
    축(role/class)은 Lean 의미에 들어가지 않음 — 색인·검수용 메타데이터. -/
def A60_3.P1.N1 : Norm :=
  { src := "L011468.A60_3.P1"
    kind := .obligation
    subject := «보호위원회»
    cond := fun w x => «법제64조의2제1항또는제2항에따라과징금을부과하려는경우» w x
    act := fun w x => «위반사실·부과금액·이의제기방법및이의제기기간등을서면으로명시하_3f88de» w x ∧ OT.timely "해당 위반행위를 조사·확인한 후" "L011468.A60_3.P1" "위반사실·부과금액·이의 제기 방법 및 이의 제기 기간 " w x }
-- refs (의미 연결 없음): L011357.A64_2.P1, L011357.A64_2.P2

/-- L011468.A60_3.P2 N2 · role=procedure · to_class=private_entity · obj=과징금(money) · tgt=금융기관(body)
    축(role/class)은 Lean 의미에 들어가지 않음 — 색인·검수용 메타데이터. -/
def A60_3.P2.N2 : Norm :=
  { src := "L011468.A60_3.P2"
    kind := .obligation
    subject := «제1항에따라통지를받은자»
    cond := fun w x => «제1항에따라통지를받은자» w x
    act := fun w x => «보호위원회가지정하는금융기관에과징금을납부해야한다» w x ∧ OT.timely "통지를 받은 날부터 30일 이내" "L011468.A60_3.P2" "보호위원회가 지정하는 금융기관에 과징금을 납부해야 한다" w x }
-- refs (의미 연결 없음): L011468.A60_3.P1

/-- L011468.A60_3.P3 N3 · role=procedure · to_class=private_entity · obj=영수증 발급(record) · tgt=과징금을 납부한 자(person)
    축(role/class)은 Lean 의미에 들어가지 않음 — 색인·검수용 메타데이터. -/
def A60_3.P3.N3 : Norm :=
  { src := "L011468.A60_3.P3"
    kind := .obligation
    subject := «금융기관»
    cond := fun w x => «제2항에따라과징금의납부를받은» w x
    act := «과징금을납부한자에게영수증을발급해야한다» }
-- refs (의미 연결 없음): L011468.A60_3.P2

/-- L011468.A60_3.P4 N4 · role=procedure · to_class=private_entity · obj=과징금 수납 사실(record) · tgt=보호위원회(body)
    축(role/class)은 Lean 의미에 들어가지 않음 — 색인·검수용 메타데이터. -/
def A60_3.P4.N4 : Norm :=
  { src := "L011468.A60_3.P4"
    kind := .obligation
    subject := «금융기관»
    cond := fun w x => «금융기관이제2항에따라과징금을수납한때» w x
    act := fun w x => «지체없이그사실(과징금수납사실)을보호위원회에통보해야한다» w x ∧ OT.timely "지체 없이" "L011468.A60_3.P4" "지체 없이 그 사실(과징금 수납 사실)을 보호위원회에 " w x }
-- refs (의미 연결 없음): L011468.A60_3.P2

/-! ## L011468.A49_2 -/
/-- 정의 L011468.A49_2.P1: 분쟁조정전문위원회 -/
def «정의:분쟁조정전문위원회» : Pred := fun w x => «전문위원회» w x ∧ («분야별» w x ∧ «분쟁조정위원회에두는것» w x)

/-- L011468.A49_2.P1 N1 · role=establishment · to_class=agency · obj=분쟁조정전문위원회(body) · tgt=분야별 전문위원회(분쟁조정전문위원회)(body)
    축(role/class)은 Lean 의미에 들어가지 않음 — 색인·검수용 메타데이터. -/
def A49_2.P1.N1 : Norm :=
  { src := "L011468.A49_2.P1"
    kind := .power
    subject := «분쟁조정위원회»
    cond := fun w x => «개인정보에관한분쟁의조정과관련된사항의전문적인검토를위하여» w x
    act := «분야별전문위원회(분쟁조정전문위원회)를둘수있다» }
-- refs (의미 연결 없음): L011468.A4_2.I2

/-- L011468.A49_2.P2 N2 · role=composition · to_class=agency · obj=분쟁조정전문위원회(body) · tgt=위원장 1명 포함 10명 이내의 위원(person)
    축(role/class)은 Lean 의미에 들어가지 않음 — 색인·검수용 메타데이터. -/
def A49_2.P2.N2 : Norm :=
  { src := "L011468.A49_2.P2"
    kind := .constitutive
    subject := «분쟁조정전문위원회»
    cond := fun _ _ => True
    act := «위원장1명을포함한10명이내의위원으로구성한다» }

/-- L011468.A49_2.P3 N3 · role=composition · to_class=agency · obj=분쟁조정전문위원회 위원(personal_data) · tgt=다음 각 호의 사람(person)
    축(role/class)은 Lean 의미에 들어가지 않음 — 색인·검수용 메타데이터. -/
def A49_2.P3.N3 : Norm :=
  { src := "L011468.A49_2.P3"
    kind := .constitutive
    subject := «분쟁조정위원회위원장»
    cond := fun _ _ => True
    act := «다음각호의사람중에서분쟁조정전문위원회위원을임명하거나위촉한다» }
-- refs (의미 연결 없음): L011468.A4_2.I2

/-- L011468.A49_2.P3 N4 · role=composition · to_class=agency · obj=분쟁조정전문위원회 위원장(personal_data) · tgt=분쟁조정전문위원회 위원(person)
    축(role/class)은 Lean 의미에 들어가지 않음 — 색인·검수용 메타데이터. -/
def A49_2.P3.N4 : Norm :=
  { src := "L011468.A49_2.P3"
    kind := .constitutive
    subject := «분쟁조정위원회위원장»
    cond := fun _ _ => True
    act := «분쟁조정전문위원회위원중에서분쟁조정전문위원회위원장을지명한다» }
-- refs (의미 연결 없음): L011468.A4_2.I2

/-- L011468.A49_2.P4 N5 · role=composition · to_class=agency · obj=분쟁조정전문위원회의 구성 및 운영(rule) · tgt=필요한 사항(rule)
    축(role/class)은 Lean 의미에 들어가지 않음 — 색인·검수용 메타데이터. -/
def A49_2.P4.N5 : Norm :=
  { src := "L011468.A49_2.P4"
    kind := .power
    subject := «분쟁조정위원회위원장»
    cond := fun w x => «제1항부터제3항까지에서규정한사항외에» w x ∧ «분쟁조정위원회의의결을거쳐» w x
    act := «분쟁조정위원회의의결을거쳐구성및운영등에필요한사항을정한다» }
-- refs (의미 연결 없음): L011468.A49_2.P1, L011468.A49_2.P3, L011468.A4_2.I2

/-! ## L011468.A29_3 -/
/-- L011468.A29_3.P1.I1 N1 · role=procedure · to_class=private_entity · obj=결합신청서 첨부 서류(record) · tgt=결합신청자 관련 서류(record)
    축(role/class)은 Lean 의미에 들어가지 않음 — 색인·검수용 메타데이터. -/
def A29_3.P1.I1.N1 : Norm :=
  { src := "L011468.A29_3.P1.I1"
    kind := .obligation
    subject := «결합신청자»
    cond := fun w x => «결합전문기관에가명정보의결합을신청하려는경우» w x
    act := «결합신청서에결합신청자관련서류(사업자등록증,법인등기부등본등)_fd3b67» }
-- refs (의미 연결 없음): L011357.A28_3.P1

/-- L011468.A29_3.P1.I2 N2 · role=procedure · to_class=private_entity · obj=결합신청서 첨부 서류(record) · tgt=결합 대상 가명정보에 관한 서류(record)
    축(role/class)은 Lean 의미에 들어가지 않음 — 색인·검수용 메타데이터. -/
def A29_3.P1.I2.N2 : Norm :=
  { src := "L011468.A29_3.P1.I2"
    kind := .obligation
    subject := «결합신청자»
    cond := fun w x => «결합전문기관에가명정보의결합을신청하려는경우» w x
    act := «결합전문기관에결합대상가명정보에관한서류를첨부하여제출» }
-- refs (의미 연결 없음): L011357.A28_3.P1

/-- L011468.A29_3.P1.I3 N3 · role=procedure · to_class=private_entity · obj=결합신청서 첨부 서류(record) · tgt=결합 목적을 증명할 수 있는 서류(record)
    축(role/class)은 Lean 의미에 들어가지 않음 — 색인·검수용 메타데이터. -/
def A29_3.P1.I3.N3 : Norm :=
  { src := "L011468.A29_3.P1.I3"
    kind := .obligation
    subject := «결합신청자»
    cond := fun w x => «결합전문기관에가명정보의결합을신청하려는경우» w x
    act := «결합전문기관에결합목적을증명할수있는서류를첨부하여제출» }
-- refs (의미 연결 없음): L011357.A28_3.P1

/-- L011468.A29_3.P1.I4 N4 · role=procedure · to_class=private_entity · obj=결합신청서 첨부 서류(record) · tgt=가명정보의 결합 및 반출에 필요하다고 보호위원회가 정하여 고시하는 서류(record)
    축(role/class)은 Lean 의미에 들어가지 않음 — 색인·검수용 메타데이터. -/
def A29_3.P1.I4.N4 : Norm :=
  { src := "L011468.A29_3.P1.I4"
    kind := .obligation
    subject := «결합신청자»
    cond := fun w x => «결합전문기관에가명정보의결합을신청하려는경우» w x
    act := «결합전문기관에가명정보의결합및반출에필요하다고보호위원회가정하여_db603c» }
-- refs (의미 연결 없음): L011357.A28_3.P1

/-- L011468.A29_3.P2 N5 · role=conduct · to_class=designated · obj=가명정보 결합(act) · tgt=특정 개인(person)
    축(role/class)은 Lean 의미에 들어가지 않음 — 색인·검수용 메타데이터. -/
def A29_3.P2.N5 : Norm :=
  { src := "L011468.A29_3.P2"
    kind := .obligation
    subject := «결합전문기관»
    cond := fun w x => «법제28조의3제1항에따라가명정보를결합하는경우» w x
    act := «가명정보를결합하는경우특정개인을알아볼수없도록해야한다» }
-- refs (의미 연결 없음): L011357.A28_3.P1

/-- L011468.A29_3.P2 N6 · role=competence · to_class=agency · obj=특정 개인을 알아볼 수 없도록 하는 업무 지원(act) · tgt=한국인터넷진흥원 또는 지정 기관(body)
    축(role/class)은 Lean 의미에 들어가지 않음 — 색인·검수용 메타데이터. -/
def A29_3.P2.N6 : Norm :=
  { src := "L011468.A29_3.P2"
    kind := .power
    subject := «보호위원회»
    cond := fun w x => «필요하면» w x
    act := «한국인터넷진흥원또는지정기관으로하여금특정개인을알아볼수없도록하_8bf1d0» }
-- refs (의미 연결 없음): L011357.A28_3.P1

/-- L011468.A29_3.P3 N7 · role=procedure · to_class=private_entity · obj=결합 정보의 반출(act) · tgt=결합된 정보(personal_data)
    축(role/class)은 Lean 의미에 들어가지 않음 — 색인·검수용 메타데이터. -/
def A29_3.P3.N7 : Norm :=
  { src := "L011468.A29_3.P3"
    kind := .obligation
    subject := «결합신청자»
    cond := fun w x => «결합전문기관이결합한정보를결합전문기관외부로반출하려는경우» w x
    act := «결합된정보를가명정보또는법제58조의2에해당하는정보로처리한뒤결_f23729» }
-- refs (의미 연결 없음): L011357.A28_3.P2, L011357.A58_2, L011468.A29_3.P2

/-- L011468.A29_3.P4 N8 · role=procedure · to_class=designated · obj=반출(act) · tgt=반출(act)
    축(role/class)은 Lean 의미에 들어가지 않음 — 색인·검수용 메타데이터. -/
def A29_3.P4.N8 : Norm :=
  { src := "L011468.A29_3.P4"
    kind := .obligation
    subject := «결합전문기관»
    cond := fun w x => «결합목적과반출정보가관련성이있을것» w x ∧ «특정개인을알아볼가능성이없을것» w x ∧ «반출정보에대한안전조치계획이있을것» w x
    act := «법제28조의3제2항에따른반출을승인해야한다» }
-- refs (의미 연결 없음): L011357.A28_3.P2

/-- L011468.A29_3.P4 N9 · role=composition · to_class=designated · obj=반출심사위원회(body) · tgt=반출심사위원회(body)
    축(role/class)은 Lean 의미에 들어가지 않음 — 색인·검수용 메타데이터. -/
def A29_3.P4.N9 : Norm :=
  { src := "L011468.A29_3.P4"
    kind := .obligation
    subject := «결합전문기관»
    cond := fun w x => «결합된정보의반출을승인하기위하여» w x
    act := «반출을승인하기위하여반출심사위원회를구성해야한다» }
-- refs (의미 연결 없음): L011357.A28_3.P2

/-- L011468.A29_3.P5 N10 · role=procedure · to_class=designated · obj=비용(money) · tgt=비용(money)
    축(role/class)은 Lean 의미에 들어가지 않음 — 색인·검수용 메타데이터. -/
def A29_3.P5.N10 : Norm :=
  { src := "L011468.A29_3.P5"
    kind := .permission
    subject := «결합전문기관»
    cond := fun _ _ => True
    act := «결합및반출등에필요한비용을결합신청자에게청구할수있다» }
-- refs (의미 연결 없음): L011357.A28_3.P1

/-- L011468.A29_3.P6 N11 · role=delegation · to_class=agency · obj=가명정보의 결합 절차와 방법, 반출 및 승인 등(rule) · tgt=가명정보의 결합 절차와 방법, 반출 및 승인 등에 필요한 사항(rule)
    축(role/class)은 Lean 의미에 들어가지 않음 — 색인·검수용 메타데이터. -/
def A29_3.P6.N11 : Norm :=
  { src := "L011468.A29_3.P6"
    kind := .power
    subject := «보호위원회»
    cond := fun _ _ => True
    act := «가명정보의결합절차와방법,반출및승인등에필요한사항을정하여고시한_cfeada» }
-- refs (의미 연결 없음): L011468.A29_3.P1, L011468.A29_3.P2, L011468.A29_3.P3, L011468.A29_3.P4, L011468.A29_3.P5

/-! ## L011468.A42_5 -/
/-- 정의 L011468.A42_5.P1: 본인전송요구 -/
def «정의:본인전송요구» : Pred := fun w x => «전송요구» w x ∧ («법제35조의2제1항에따른전송요구» w x)

/-- 정의 L011468.A42_5.P3.I5: 일반전문기관 -/
def «정의:일반전문기관» : Pred := fun w x => «전문기관» w x ∧ («법제35조의3제1항제3호에따른업무» w x ∧ «통합조회·맞춤형서비스·연구·교육등을위하여정보전송자로부터전송_b69686» w x)

/-- 정의 L011468.A42_5.P3.I5: 특수전문기관 -/
def «정의:특수전문기관» : Pred := fun w x => «전문기관» w x ∧ («법제35조의3제1항제3호에따른업무» w x ∧ «통합조회·맞춤형서비스·연구·교육등을위하여정보전송자로부터전송_715d84» w x)

/-- L011468.A42_5.P1 N1 · role=procedure · to_class=individual · obj=전송 요구(proceeding) · tgt=전송 요구 목적 및 전송을 요구하는 개인정보(personal_data)
    축(role/class)은 Lean 의미에 들어가지 않음 — 색인·검수용 메타데이터. -/
def A42_5.P1.N1 : Norm :=
  { src := "L011468.A42_5.P1"
    kind := .obligation
    subject := «정보주체»
    cond := fun w x => «전송요구(본인전송요구)를하는경우» w x
    act := «전송요구(본인전송요구)를하는경우전송요구목적및전송을요구하는개_c9a7c1» }
-- refs (의미 연결 없음): L011357.A35_2.P1

/-- L011468.A42_5.P2 N2 · role=conduct · to_class=private_entity · obj=본인전송요구(proceeding) · tgt=본인전송요구(proceeding)
    축(role/class)은 Lean 의미에 들어가지 않음 — 색인·검수용 메타데이터. -/
def A42_5.P2.N2 : Norm :=
  { src := "L011468.A42_5.P2"
    kind := .prohibition
    subject := «본인대상정보전송자»
    cond := fun w x => «대리인이사전에협의한방식으로전송하도록요구하는경우» w x
    act := «정당한사유없이거절해서는안된다» }
-- refs (의미 연결 없음): L011357.A38.P1, L011468.A42_6.P3.I1.S2

/-- L011468.A42_5.P3.I1 N3 · role=procedure · to_class=individual · obj=제3자전송요구(proceeding) · tgt=전송 요구 목적(act)
    축(role/class)은 Lean 의미에 들어가지 않음 — 색인·검수용 메타데이터. -/
def A42_5.P3.I1.N3 : Norm :=
  { src := "L011468.A42_5.P3.I1"
    kind := .obligation
    subject := «정보주체»
    cond := fun w x => «제3자전송요구를하는경우» w x
    act := «제3자전송요구를하는경우전송요구목적을특정해야한다» }

/-- L011468.A42_5.P3.I2 N4 · role=procedure · to_class=individual · obj=제3자전송요구(proceeding) · tgt=전송 요구를 받는 자(body)
    축(role/class)은 Lean 의미에 들어가지 않음 — 색인·검수용 메타데이터. -/
def A42_5.P3.I2.N4 : Norm :=
  { src := "L011468.A42_5.P3.I2"
    kind := .obligation
    subject := «정보주체»
    cond := fun w x => «제3자전송요구를하는경우» w x
    act := «제3자전송요구를하는경우전송요구를받는자를특정해야한다» }

/-- L011468.A42_5.P3.I3 N5 · role=procedure · to_class=individual · obj=제3자전송요구(proceeding) · tgt=개인정보를 전송받는 자(body)
    축(role/class)은 Lean 의미에 들어가지 않음 — 색인·검수용 메타데이터. -/
def A42_5.P3.I3.N5 : Norm :=
  { src := "L011468.A42_5.P3.I3"
    kind := .obligation
    subject := «정보주체»
    cond := fun w x => «제3자전송요구를하는경우» w x
    act := «제3자전송요구를하는경우개인정보를전송받는자를특정해야한다» }

/-- L011468.A42_5.P3.I4 N6 · role=procedure · to_class=individual · obj=제3자전송요구(proceeding) · tgt=전송을 요구하는 개인정보(personal_data)
    축(role/class)은 Lean 의미에 들어가지 않음 — 색인·검수용 메타데이터. -/
def A42_5.P3.I4.N6 : Norm :=
  { src := "L011468.A42_5.P3.I4"
    kind := .obligation
    subject := «정보주체»
    cond := fun w x => «제3자전송요구를하는경우» w x
    act := «제3자전송요구를하는경우전송을요구하는개인정보를특정해야한다» }

/-- L011468.A42_5.P3.I5 N7 · role=procedure · to_class=individual · obj=제3자전송요구(proceeding) · tgt=정기적 전송 요구 여부 및 주기(act)
    축(role/class)은 Lean 의미에 들어가지 않음 — 색인·검수용 메타데이터. -/
def A42_5.P3.I5.N7 : Norm :=
  { src := "L011468.A42_5.P3.I5"
    kind := .obligation
    subject := «정보주체»
    cond := fun w x => «제3자전송요구를하는경우» w x
    act := «제3자전송요구를하는경우정기적전송요구여부및주기를특정해야한다»
    exc := fun w x => «제3자대상정보전송자에게일반전문기관및특수전문기관에대한제3자전_5c0dcb» w x }
-- refs (의미 연결 없음): L011468.A42_5.P5, L011468.A42_9.P1.I2, L011468.A42_9.P1.I3

/-- L011468.A42_5.P3.I6 N8 · role=procedure · to_class=individual · obj=제3자전송요구(proceeding) · tgt=전송 요구의 종료시점(act)
    축(role/class)은 Lean 의미에 들어가지 않음 — 색인·검수용 메타데이터. -/
def A42_5.P3.I6.N8 : Norm :=
  { src := "L011468.A42_5.P3.I6"
    kind := .obligation
    subject := «정보주체»
    cond := fun w x => «제3자전송요구를하는경우» w x
    act := «제3자전송요구를하는경우전송요구의종료시점을특정해야한다» }

/-- L011468.A42_5.P3.I7 N9 · role=procedure · to_class=individual · obj=제3자전송요구(proceeding) · tgt=전송을 요구하는 개인정보의 보유 및 이용기간(act)
    축(role/class)은 Lean 의미에 들어가지 않음 — 색인·검수용 메타데이터. -/
def A42_5.P3.I7.N9 : Norm :=
  { src := "L011468.A42_5.P3.I7"
    kind := .obligation
    subject := «정보주체»
    cond := fun w x => «제3자전송요구를하는경우» w x
    act := «제3자전송요구를하는경우전송을요구하는개인정보의보유및이용기간을_074ab0» }

/-- L011468.A42_5.P4 N10 · role=entitlement · to_class=individual · obj=제3자전송요구(proceeding) · tgt=제3자전송요구(proceeding)
    축(role/class)은 Lean 의미에 들어가지 않음 — 색인·검수용 메타데이터. -/
def A42_5.P4.N10 : Norm :=
  { src := "L011468.A42_5.P4"
    kind := .permission
    subject := «정보주체»
    cond := fun w x => «개인정보관리전문기관또는일반수신자를통하여» w x
    act := «제3자대상정보전송자에게제3자전송요구를할수있다» }

/-- L011468.A42_5.P4 N11 · role=procedure · to_class=designated · obj=제3항 각 호의 사항(record) · tgt=제3항 각 호의 사항(record)
    축(role/class)은 Lean 의미에 들어가지 않음 — 색인·검수용 메타데이터. -/
def A42_5.P4.N11 : Norm :=
  { src := "L011468.A42_5.P4"
    kind := .obligation
    subject := «개인정보관리전문기관또는일반수신자»
    cond := fun w x => «정보주체가제3자대상정보전송자에게제3자전송요구를하는경우» w x
    act := «제3자전송요구를할수있도록미리알려야한다» }
-- refs (의미 연결 없음): L011468.A42_5.P3

/-- L011468.A42_5.P5 N12 · role=entitlement · to_class=individual · obj=제3자전송요구(proceeding) · tgt=정기적 전송(act)
    축(role/class)은 Lean 의미에 들어가지 않음 — 색인·검수용 메타데이터. -/
def A42_5.P5.N12 : Norm :=
  { src := "L011468.A42_5.P5"
    kind := .permission
    subject := «정보주체»
    cond := fun w x => «제3자대상정보전송자에게일반전문기관및특수전문기관에대한제3자전_e7dd23» w x
    act := «같은내역의개인정보를정기적으로전송할것을요구할수있다» }
-- refs (의미 연결 없음): L011468.A42_9.P1.I2, L011468.A42_9.P1.I3

/-- L011468.A42_5.P6 N13 · role=entitlement · to_class=individual · obj=전송 요구(proceeding) · tgt=전송 요구(proceeding)
    축(role/class)은 Lean 의미에 들어가지 않음 — 색인·검수용 메타데이터. -/
def A42_5.P6.N13 : Norm :=
  { src := "L011468.A42_5.P6"
    kind := .permission
    subject := «정보주체»
    cond := fun _ _ => True
    act := «전송요구를변경하거나철회할수있다» }
-- refs (의미 연결 없음): L011468.A42_5.P1

/-- L011468.A42_5.P6 N14 · role=procedure · to_class=mixed · obj=전송 요구 변경 및 철회(proceeding) · tgt=전송 요구 변경 및 철회의 방법·절차(proceeding)
    축(role/class)은 Lean 의미에 들어가지 않음 — 색인·검수용 메타데이터. -/
def A42_5.P6.N14 : Norm :=
  { src := "L011468.A42_5.P6"
    kind := .obligation
    subject := «본인대상정보전송자,제3자대상정보전송자,개인정보관리전문기관및_70c20b»
    cond := fun w x => «전송요구의변경또는철회가있는경우» w x
    act := «전송요구변경및철회의방법·절차가전송요구당시의방법·절차보다어렵_135190» }

end L011468

end Lawlean.QwenIR
