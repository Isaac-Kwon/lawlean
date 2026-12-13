-- SPDX-License-Identifier: Apache-2.0
import Lawlean.Legal
import Lawlean.Constitution.Basic

/-!
# 대한민국헌법 제2장 국민의 권리와 의무 (제10조 ~ 제39조) — hand-written

Source: legalize-kr `kr/대한민국헌법/헌법.md` (L001444, MST 61603) at the pinned commit; every `src` is checked
against it by `tests/lean/test_foundation_sources.py`.

Recorded for every paragraph: the verbatim text (`src`) and the sentence forms (`chapter2`).

Formalised with definitions and theorems:
* 제12조제3항 (warrant requirement and its 단서) and 제16조 제2문 (home search), with the contested question
  whether the 단서 reaches home searches as a named reading (`HomeSearchReading`);
* 제12조제7항 as a procedural consequence (`Consequence`, `EffectKind.procedural`) of 제12조제2항;
* 제13조제1항 전단 (no prosecution without a crime under the law at the time of the act), over the dated
  norms of `Lawlean.Legal` (`VNorm`, `inForceAt`);
* 제27조제4항 (presumption of innocence) as a `Presumption` rebutted only by a final conviction;
* 제29조제1항·제2항 as defeasible rules: 제2항 overrides 제1항 for the listed groups;
* 제37조제2항 (general limitation clause) with the reading of "법률로써" as a named `FormReading`, and
  제21조제2항 (no licensing or censorship of expression) as an outright bar on top of it;
* 제11조제1항 제2문 (grounds of discrimination) with "exhaustive" and "illustrative" readings;
* 제10조: an example `HolderReading` that extends the clause to foreigners.

Judgments the text leaves open ("필요한 경우", "본질적인 내용", "현행범인", "도피 또는 증거인멸의 염려") stay opaque
predicates or fields; nothing here decides them.
-/

namespace Lawlean.Constitution

open Lawlean Lawlean.Foundation Lawlean.Base

/-! ### 제10조 -/
def A10.src : Source := ⟨"L001444.A10", "모든 국민은 인간으로서의 존엄과 가치를 가지며, 행복을 추구할 권리를 가진다. 국가는 개인이 가지는 불가침의 기본적 인권을 확인하고 이를 보장할 의무를 진다."⟩

/-! ### 제11조 -/
def A11.P1.src : Source := ⟨"L001444.A11.P1", "모든 국민은 법 앞에 평등하다. 누구든지 성별ㆍ종교 또는 사회적 신분에 의하여 정치적ㆍ경제적ㆍ사회적ㆍ문화적 생활의 모든 영역에 있어서 차별을 받지 아니한다."⟩
def A11.P2.src : Source := ⟨"L001444.A11.P2", "사회적 특수계급의 제도는 인정되지 아니하며, 어떠한 형태로도 이를 창설할 수 없다."⟩
def A11.P3.src : Source := ⟨"L001444.A11.P3", "훈장등의 영전은 이를 받은 자에게만 효력이 있고, 어떠한 특권도 이에 따르지 아니한다."⟩

/-! ### 제12조 -/
def A12.P1.src : Source := ⟨"L001444.A12.P1", "모든 국민은 신체의 자유를 가진다. 누구든지 법률에 의하지 아니하고는 체포ㆍ구속ㆍ압수ㆍ수색 또는 심문을 받지 아니하며, 법률과 적법한 절차에 의하지 아니하고는 처벌ㆍ보안처분 또는 강제노역을 받지 아니한다."⟩
def A12.P2.src : Source := ⟨"L001444.A12.P2", "모든 국민은 고문을 받지 아니하며, 형사상 자기에게 불리한 진술을 강요당하지 아니한다."⟩
def A12.P3.src : Source := ⟨"L001444.A12.P3", "체포ㆍ구속ㆍ압수 또는 수색을 할 때에는 적법한 절차에 따라 검사의 신청에 의하여 법관이 발부한 영장을 제시하여야 한다. 다만, 현행범인인 경우와 장기 3년 이상의 형에 해당하는 죄를 범하고 도피 또는 증거인멸의 염려가 있을 때에는 사후에 영장을 청구할 수 있다."⟩
def A12.P4.src : Source := ⟨"L001444.A12.P4", "누구든지 체포 또는 구속을 당한 때에는 즉시 변호인의 조력을 받을 권리를 가진다. 다만, 형사피고인이 스스로 변호인을 구할 수 없을 때에는 법률이 정하는 바에 의하여 국가가 변호인을 붙인다."⟩
def A12.P5.src : Source := ⟨"L001444.A12.P5", "누구든지 체포 또는 구속의 이유와 변호인의 조력을 받을 권리가 있음을 고지받지 아니하고는 체포 또는 구속을 당하지 아니한다. 체포 또는 구속을 당한 자의 가족등 법률이 정하는 자에게는 그 이유와 일시ㆍ장소가 지체없이 통지되어야 한다."⟩
def A12.P6.src : Source := ⟨"L001444.A12.P6", "누구든지 체포 또는 구속을 당한 때에는 적부의 심사를 법원에 청구할 권리를 가진다."⟩
def A12.P7.src : Source := ⟨"L001444.A12.P7", "피고인의 자백이 고문ㆍ폭행ㆍ협박ㆍ구속의 부당한 장기화 또는 기망 기타의 방법에 의하여 자의로 진술된 것이 아니라고 인정될 때 또는 정식재판에 있어서 피고인의 자백이 그에게 불리한 유일한 증거일 때에는 이를 유죄의 증거로 삼거나 이를 이유로 처벌할 수 없다."⟩

/-! ### 제13조 -/
def A13.P1.src : Source := ⟨"L001444.A13.P1", "모든 국민은 행위시의 법률에 의하여 범죄를 구성하지 아니하는 행위로 소추되지 아니하며, 동일한 범죄에 대하여 거듭 처벌받지 아니한다."⟩
def A13.P2.src : Source := ⟨"L001444.A13.P2", "모든 국민은 소급입법에 의하여 참정권의 제한을 받거나 재산권을 박탈당하지 아니한다."⟩
def A13.P3.src : Source := ⟨"L001444.A13.P3", "모든 국민은 자기의 행위가 아닌 친족의 행위로 인하여 불이익한 처우를 받지 아니한다."⟩

/-! ### 제14조 ~ 제19조 -/
def A14.src : Source := ⟨"L001444.A14", "모든 국민은 거주ㆍ이전의 자유를 가진다."⟩
def A15.src : Source := ⟨"L001444.A15", "모든 국민은 직업선택의 자유를 가진다."⟩
def A16.src : Source := ⟨"L001444.A16", "모든 국민은 주거의 자유를 침해받지 아니한다. 주거에 대한 압수나 수색을 할 때에는 검사의 신청에 의하여 법관이 발부한 영장을 제시하여야 한다."⟩
def A17.src : Source := ⟨"L001444.A17", "모든 국민은 사생활의 비밀과 자유를 침해받지 아니한다."⟩
def A18.src : Source := ⟨"L001444.A18", "모든 국민은 통신의 비밀을 침해받지 아니한다."⟩
def A19.src : Source := ⟨"L001444.A19", "모든 국민은 양심의 자유를 가진다."⟩

/-! ### 제20조 ~ 제23조 -/
def A20.P1.src : Source := ⟨"L001444.A20.P1", "모든 국민은 종교의 자유를 가진다."⟩
def A20.P2.src : Source := ⟨"L001444.A20.P2", "국교는 인정되지 아니하며, 종교와 정치는 분리된다."⟩
def A21.P1.src : Source := ⟨"L001444.A21.P1", "모든 국민은 언론ㆍ출판의 자유와 집회ㆍ결사의 자유를 가진다."⟩
def A21.P2.src : Source := ⟨"L001444.A21.P2", "언론ㆍ출판에 대한 허가나 검열과 집회ㆍ결사에 대한 허가는 인정되지 아니한다."⟩
def A21.P3.src : Source := ⟨"L001444.A21.P3", "통신ㆍ방송의 시설기준과 신문의 기능을 보장하기 위하여 필요한 사항은 법률로 정한다."⟩
def A21.P4.src : Source := ⟨"L001444.A21.P4", "언론ㆍ출판은 타인의 명예나 권리 또는 공중도덕이나 사회윤리를 침해하여서는 아니된다. 언론ㆍ출판이 타인의 명예나 권리를 침해한 때에는 피해자는 이에 대한 피해의 배상을 청구할 수 있다."⟩
def A22.P1.src : Source := ⟨"L001444.A22.P1", "모든 국민은 학문과 예술의 자유를 가진다."⟩
def A22.P2.src : Source := ⟨"L001444.A22.P2", "저작자ㆍ발명가ㆍ과학기술자와 예술가의 권리는 법률로써 보호한다."⟩
def A23.P1.src : Source := ⟨"L001444.A23.P1", "모든 국민의 재산권은 보장된다. 그 내용과 한계는 법률로 정한다."⟩
def A23.P2.src : Source := ⟨"L001444.A23.P2", "재산권의 행사는 공공복리에 적합하도록 하여야 한다."⟩
def A23.P3.src : Source := ⟨"L001444.A23.P3", "공공필요에 의한 재산권의 수용ㆍ사용 또는 제한 및 그에 대한 보상은 법률로써 하되, 정당한 보상을 지급하여야 한다."⟩

/-! ### 제24조 ~ 제30조 -/
def A24.src : Source := ⟨"L001444.A24", "모든 국민은 법률이 정하는 바에 의하여 선거권을 가진다."⟩
def A25.src : Source := ⟨"L001444.A25", "모든 국민은 법률이 정하는 바에 의하여 공무담임권을 가진다."⟩
def A26.P1.src : Source := ⟨"L001444.A26.P1", "모든 국민은 법률이 정하는 바에 의하여 국가기관에 문서로 청원할 권리를 가진다."⟩
def A26.P2.src : Source := ⟨"L001444.A26.P2", "국가는 청원에 대하여 심사할 의무를 진다."⟩
def A27.P1.src : Source := ⟨"L001444.A27.P1", "모든 국민은 헌법과 법률이 정한 법관에 의하여 법률에 의한 재판을 받을 권리를 가진다."⟩
def A27.P2.src : Source := ⟨"L001444.A27.P2", "군인 또는 군무원이 아닌 국민은 대한민국의 영역 안에서는 중대한 군사상 기밀ㆍ초병ㆍ초소ㆍ유독음식물공급ㆍ포로ㆍ군용물에 관한 죄중 법률이 정한 경우와 비상계엄이 선포된 경우를 제외하고는 군사법원의 재판을 받지 아니한다."⟩
def A27.P3.src : Source := ⟨"L001444.A27.P3", "모든 국민은 신속한 재판을 받을 권리를 가진다. 형사피고인은 상당한 이유가 없는 한 지체없이 공개재판을 받을 권리를 가진다."⟩
def A27.P4.src : Source := ⟨"L001444.A27.P4", "형사피고인은 유죄의 판결이 확정될 때까지는 무죄로 추정된다."⟩
def A27.P5.src : Source := ⟨"L001444.A27.P5", "형사피해자는 법률이 정하는 바에 의하여 당해 사건의 재판절차에서 진술할 수 있다."⟩
def A28.src : Source := ⟨"L001444.A28", "형사피의자 또는 형사피고인으로서 구금되었던 자가 법률이 정하는 불기소처분을 받거나 무죄판결을 받은 때에는 법률이 정하는 바에 의하여 국가에 정당한 보상을 청구할 수 있다."⟩
def A29.P1.src : Source := ⟨"L001444.A29.P1", "공무원의 직무상 불법행위로 손해를 받은 국민은 법률이 정하는 바에 의하여 국가 또는 공공단체에 정당한 배상을 청구할 수 있다. 이 경우 공무원 자신의 책임은 면제되지 아니한다."⟩
def A29.P2.src : Source := ⟨"L001444.A29.P2", "군인ㆍ군무원ㆍ경찰공무원 기타 법률이 정하는 자가 전투ㆍ훈련등 직무집행과 관련하여 받은 손해에 대하여는 법률이 정하는 보상 외에 국가 또는 공공단체에 공무원의 직무상 불법행위로 인한 배상은 청구할 수 없다."⟩
def A30.src : Source := ⟨"L001444.A30", "타인의 범죄행위로 인하여 생명ㆍ신체에 대한 피해를 받은 국민은 법률이 정하는 바에 의하여 국가로부터 구조를 받을 수 있다."⟩

/-! ### 제31조 ~ 제36조 -/
def A31.P1.src : Source := ⟨"L001444.A31.P1", "모든 국민은 능력에 따라 균등하게 교육을 받을 권리를 가진다."⟩
def A31.P2.src : Source := ⟨"L001444.A31.P2", "모든 국민은 그 보호하는 자녀에게 적어도 초등교육과 법률이 정하는 교육을 받게 할 의무를 진다."⟩
def A31.P3.src : Source := ⟨"L001444.A31.P3", "의무교육은 무상으로 한다."⟩
def A31.P4.src : Source := ⟨"L001444.A31.P4", "교육의 자주성ㆍ전문성ㆍ정치적 중립성 및 대학의 자율성은 법률이 정하는 바에 의하여 보장된다."⟩
def A31.P5.src : Source := ⟨"L001444.A31.P5", "국가는 평생교육을 진흥하여야 한다."⟩
def A31.P6.src : Source := ⟨"L001444.A31.P6", "학교교육 및 평생교육을 포함한 교육제도와 그 운영, 교육재정 및 교원의 지위에 관한 기본적인 사항은 법률로 정한다."⟩
def A32.P1.src : Source := ⟨"L001444.A32.P1", "모든 국민은 근로의 권리를 가진다. 국가는 사회적ㆍ경제적 방법으로 근로자의 고용의 증진과 적정임금의 보장에 노력하여야 하며, 법률이 정하는 바에 의하여 최저임금제를 시행하여야 한다."⟩
def A32.P2.src : Source := ⟨"L001444.A32.P2", "모든 국민은 근로의 의무를 진다. 국가는 근로의 의무의 내용과 조건을 민주주의원칙에 따라 법률로 정한다."⟩
def A32.P3.src : Source := ⟨"L001444.A32.P3", "근로조건의 기준은 인간의 존엄성을 보장하도록 법률로 정한다."⟩
def A32.P4.src : Source := ⟨"L001444.A32.P4", "여자의 근로는 특별한 보호를 받으며, 고용ㆍ임금 및 근로조건에 있어서 부당한 차별을 받지 아니한다."⟩
def A32.P5.src : Source := ⟨"L001444.A32.P5", "연소자의 근로는 특별한 보호를 받는다."⟩
def A32.P6.src : Source := ⟨"L001444.A32.P6", "국가유공자ㆍ상이군경 및 전몰군경의 유가족은 법률이 정하는 바에 의하여 우선적으로 근로의 기회를 부여받는다."⟩
def A33.P1.src : Source := ⟨"L001444.A33.P1", "근로자는 근로조건의 향상을 위하여 자주적인 단결권ㆍ단체교섭권 및 단체행동권을 가진다."⟩
def A33.P2.src : Source := ⟨"L001444.A33.P2", "공무원인 근로자는 법률이 정하는 자에 한하여 단결권ㆍ단체교섭권 및 단체행동권을 가진다."⟩
def A33.P3.src : Source := ⟨"L001444.A33.P3", "법률이 정하는 주요방위산업체에 종사하는 근로자의 단체행동권은 법률이 정하는 바에 의하여 이를 제한하거나 인정하지 아니할 수 있다."⟩
def A34.P1.src : Source := ⟨"L001444.A34.P1", "모든 국민은 인간다운 생활을 할 권리를 가진다."⟩
def A34.P2.src : Source := ⟨"L001444.A34.P2", "국가는 사회보장ㆍ사회복지의 증진에 노력할 의무를 진다."⟩
def A34.P3.src : Source := ⟨"L001444.A34.P3", "국가는 여자의 복지와 권익의 향상을 위하여 노력하여야 한다."⟩
def A34.P4.src : Source := ⟨"L001444.A34.P4", "국가는 노인과 청소년의 복지향상을 위한 정책을 실시할 의무를 진다."⟩
def A34.P5.src : Source := ⟨"L001444.A34.P5", "신체장애자 및 질병ㆍ노령 기타의 사유로 생활능력이 없는 국민은 법률이 정하는 바에 의하여 국가의 보호를 받는다."⟩
def A34.P6.src : Source := ⟨"L001444.A34.P6", "국가는 재해를 예방하고 그 위험으로부터 국민을 보호하기 위하여 노력하여야 한다."⟩
def A35.P1.src : Source := ⟨"L001444.A35.P1", "모든 국민은 건강하고 쾌적한 환경에서 생활할 권리를 가지며, 국가와 국민은 환경보전을 위하여 노력하여야 한다."⟩
def A35.P2.src : Source := ⟨"L001444.A35.P2", "환경권의 내용과 행사에 관하여는 법률로 정한다."⟩
def A35.P3.src : Source := ⟨"L001444.A35.P3", "국가는 주택개발정책등을 통하여 모든 국민이 쾌적한 주거생활을 할 수 있도록 노력하여야 한다."⟩
def A36.P1.src : Source := ⟨"L001444.A36.P1", "혼인과 가족생활은 개인의 존엄과 양성의 평등을 기초로 성립되고 유지되어야 하며, 국가는 이를 보장한다."⟩
def A36.P2.src : Source := ⟨"L001444.A36.P2", "국가는 모성의 보호를 위하여 노력하여야 한다."⟩
def A36.P3.src : Source := ⟨"L001444.A36.P3", "모든 국민은 보건에 관하여 국가의 보호를 받는다."⟩

/-! ### 제37조 ~ 제39조 -/
def A37.P1.src : Source := ⟨"L001444.A37.P1", "국민의 자유와 권리는 헌법에 열거되지 아니한 이유로 경시되지 아니한다."⟩
def A37.P2.src : Source := ⟨"L001444.A37.P2", "국민의 모든 자유와 권리는 국가안전보장ㆍ질서유지 또는 공공복리를 위하여 필요한 경우에 한하여 법률로써 제한할 수 있으며, 제한하는 경우에도 자유와 권리의 본질적인 내용을 침해할 수 없다."⟩
def A38.src : Source := ⟨"L001444.A38", "모든 국민은 법률이 정하는 바에 의하여 납세의 의무를 진다."⟩
def A39.P1.src : Source := ⟨"L001444.A39.P1", "모든 국민은 법률이 정하는 바에 의하여 국방의 의무를 진다."⟩
def A39.P2.src : Source := ⟨"L001444.A39.P2", "누구든지 병역의무의 이행으로 인하여 불이익한 처우를 받지 아니한다."⟩

/-- All paragraphs of chapter 2. -/
def chapter2Sources : List Source :=
  [A10.src, A11.P1.src, A11.P2.src, A11.P3.src, A12.P1.src, A12.P2.src, A12.P3.src, A12.P4.src, A12.P5.src,
   A12.P6.src, A12.P7.src, A13.P1.src, A13.P2.src, A13.P3.src, A14.src, A15.src, A16.src, A17.src, A18.src,
   A19.src, A20.P1.src, A20.P2.src, A21.P1.src, A21.P2.src, A21.P3.src, A21.P4.src, A22.P1.src, A22.P2.src,
   A23.P1.src, A23.P2.src, A23.P3.src, A24.src, A25.src, A26.P1.src, A26.P2.src, A27.P1.src, A27.P2.src,
   A27.P3.src, A27.P4.src, A27.P5.src, A28.src, A29.P1.src, A29.P2.src, A30.src, A31.P1.src, A31.P2.src,
   A31.P3.src, A31.P4.src, A31.P5.src, A31.P6.src, A32.P1.src, A32.P2.src, A32.P3.src, A32.P4.src,
   A32.P5.src, A32.P6.src, A33.P1.src, A33.P2.src, A33.P3.src, A34.P1.src, A34.P2.src, A34.P3.src,
   A34.P4.src, A34.P5.src, A34.P6.src, A35.P1.src, A35.P2.src, A35.P3.src, A36.P1.src, A36.P2.src,
   A36.P3.src, A37.P1.src, A37.P2.src, A38.src, A39.P1.src, A39.P2.src]

/-- Sentence forms of chapter 2. "모든 국민" ↦ `national`, "누구든지" ↦ `person`. -/
def chapter2 : List Clause := [
  { uid := "L001444.A10", part := 1, kind := .right, holder := some .national },
  { uid := "L001444.A10", part := 2, kind := .stateDuty },
  { uid := "L001444.A11.P1", part := 1, kind := .right, holder := some .national },
  { uid := "L001444.A11.P1", part := 2, kind := .protection, holder := some .person },
  { uid := "L001444.A11.P2", kind := .prohibition },
  { uid := "L001444.A11.P3", kind := .effect },
  { uid := "L001444.A12.P1", part := 1, kind := .right, holder := some .national },
  { uid := "L001444.A12.P1", part := 2, kind := .protection, holder := some .person, reservation := .byStatute },
  { uid := "L001444.A12.P1", part := 3, kind := .protection, holder := some .person, reservation := .byStatute },
  { uid := "L001444.A12.P2", part := 1, kind := .protection, holder := some .national },
  { uid := "L001444.A12.P2", part := 2, kind := .protection, holder := some .national },
  { uid := "L001444.A12.P3", part := 1, kind := .stateDuty },
  { uid := "L001444.A12.P3", part := 2, kind := .power },
  { uid := "L001444.A12.P4", part := 1, kind := .right, holder := some .person },
  { uid := "L001444.A12.P4", part := 2, kind := .stateDuty, reservation := .asStatuteProvides },
  { uid := "L001444.A12.P5", part := 1, kind := .protection, holder := some .person },
  { uid := "L001444.A12.P5", part := 2, kind := .stateDuty, reservation := .asStatuteProvides },
  { uid := "L001444.A12.P6", kind := .right, holder := some .person },
  { uid := "L001444.A12.P7", kind := .prohibition },
  { uid := "L001444.A13.P1", part := 1, kind := .protection, holder := some .national },
  { uid := "L001444.A13.P1", part := 2, kind := .protection, holder := some .national },
  { uid := "L001444.A13.P2", kind := .protection, holder := some .national },
  { uid := "L001444.A13.P3", kind := .protection, holder := some .national },
  { uid := "L001444.A14", kind := .right, holder := some .national },
  { uid := "L001444.A15", kind := .right, holder := some .national },
  { uid := "L001444.A16", part := 1, kind := .protection, holder := some .national },
  { uid := "L001444.A16", part := 2, kind := .stateDuty },
  { uid := "L001444.A17", kind := .protection, holder := some .national },
  { uid := "L001444.A18", kind := .protection, holder := some .national },
  { uid := "L001444.A19", kind := .right, holder := some .national },
  { uid := "L001444.A20.P1", kind := .right, holder := some .national },
  { uid := "L001444.A20.P2", part := 1, kind := .prohibition },
  { uid := "L001444.A20.P2", part := 2, kind := .declaration },
  { uid := "L001444.A21.P1", kind := .right, holder := some .national },
  { uid := "L001444.A21.P2", kind := .prohibition },
  { uid := "L001444.A21.P3", kind := .delegation, reservation := .byStatute },
  { uid := "L001444.A21.P4", part := 1, kind := .limitation },
  { uid := "L001444.A21.P4", part := 2, kind := .right, holder := some .legalSubject },
  { uid := "L001444.A22.P1", kind := .right, holder := some .national },
  { uid := "L001444.A22.P2", kind := .guarantee, reservation := .byStatute },
  { uid := "L001444.A23.P1", part := 1, kind := .guarantee, holder := some .national },
  { uid := "L001444.A23.P1", part := 2, kind := .delegation, reservation := .byStatute },
  { uid := "L001444.A23.P2", kind := .limitation },
  { uid := "L001444.A23.P3", part := 1, kind := .limitation, reservation := .byStatute },
  { uid := "L001444.A23.P3", part := 2, kind := .stateDuty },
  { uid := "L001444.A24", kind := .right, holder := some .national, reservation := .asStatuteProvides },
  { uid := "L001444.A25", kind := .right, holder := some .national, reservation := .asStatuteProvides },
  { uid := "L001444.A26.P1", kind := .right, holder := some .national, reservation := .asStatuteProvides },
  { uid := "L001444.A26.P2", kind := .stateDuty },
  { uid := "L001444.A27.P1", kind := .right, holder := some .national },
  { uid := "L001444.A27.P2", kind := .protection, holder := some .nonMilitaryNational,
    reservation := .asStatuteProvides },
  { uid := "L001444.A27.P3", part := 1, kind := .right, holder := some .national },
  { uid := "L001444.A27.P3", part := 2, kind := .right, holder := some .criminalDefendant },
  { uid := "L001444.A27.P4", kind := .protection, holder := some .criminalDefendant },
  { uid := "L001444.A27.P5", kind := .right, holder := some .crimeVictim, reservation := .asStatuteProvides },
  { uid := "L001444.A28", kind := .right, holder := some .arrestee, reservation := .asStatuteProvides },
  { uid := "L001444.A29.P1", part := 1, kind := .right, holder := some .national,
    reservation := .asStatuteProvides },
  { uid := "L001444.A29.P1", part := 2, kind := .effect },
  { uid := "L001444.A29.P2", kind := .limitation, reservation := .asStatuteProvides },
  { uid := "L001444.A30", kind := .right, holder := some .national, reservation := .asStatuteProvides },
  { uid := "L001444.A31.P1", kind := .right, holder := some .national },
  { uid := "L001444.A31.P2", kind := .personDuty, holder := some .national, reservation := .asStatuteProvides },
  { uid := "L001444.A31.P3", kind := .guarantee },
  { uid := "L001444.A31.P4", kind := .guarantee, reservation := .asStatuteProvides },
  { uid := "L001444.A31.P5", kind := .stateDuty },
  { uid := "L001444.A31.P6", kind := .delegation, reservation := .byStatute },
  { uid := "L001444.A32.P1", part := 1, kind := .right, holder := some .national },
  { uid := "L001444.A32.P1", part := 2, kind := .endeavour },
  { uid := "L001444.A32.P1", part := 3, kind := .stateDuty, reservation := .asStatuteProvides },
  { uid := "L001444.A32.P2", part := 1, kind := .personDuty, holder := some .national },
  { uid := "L001444.A32.P2", part := 2, kind := .delegation, reservation := .byStatute },
  { uid := "L001444.A32.P3", kind := .delegation, reservation := .byStatute },
  { uid := "L001444.A32.P4", part := 1, kind := .guarantee },
  { uid := "L001444.A32.P4", part := 2, kind := .protection },
  { uid := "L001444.A32.P5", kind := .guarantee },
  { uid := "L001444.A32.P6", kind := .guarantee, reservation := .asStatuteProvides },
  { uid := "L001444.A33.P1", kind := .right, holder := some .worker },
  { uid := "L001444.A33.P2", kind := .right, holder := some .publicOfficialWorker,
    reservation := .asStatuteProvides },
  { uid := "L001444.A33.P3", kind := .limitation, holder := some .defenseIndustryWorker,
    reservation := .asStatuteProvides },
  { uid := "L001444.A34.P1", kind := .right, holder := some .national },
  { uid := "L001444.A34.P2", kind := .endeavour },
  { uid := "L001444.A34.P3", kind := .endeavour },
  { uid := "L001444.A34.P4", kind := .stateDuty },
  { uid := "L001444.A34.P5", kind := .guarantee, holder := some .national, reservation := .asStatuteProvides },
  { uid := "L001444.A34.P6", kind := .endeavour },
  { uid := "L001444.A35.P1", part := 1, kind := .right, holder := some .national },
  { uid := "L001444.A35.P1", part := 2, kind := .endeavour },
  { uid := "L001444.A35.P2", kind := .delegation, reservation := .byStatute },
  { uid := "L001444.A35.P3", kind := .endeavour },
  { uid := "L001444.A36.P1", part := 1, kind := .declaration },
  { uid := "L001444.A36.P1", part := 2, kind := .stateDuty },
  { uid := "L001444.A36.P2", kind := .endeavour },
  { uid := "L001444.A36.P3", kind := .guarantee, holder := some .national },
  { uid := "L001444.A37.P1", kind := .guarantee, holder := some .national },
  { uid := "L001444.A37.P2", part := 1, kind := .limitation, reservation := .byStatute },
  { uid := "L001444.A37.P2", part := 2, kind := .prohibition },
  { uid := "L001444.A38", kind := .personDuty, holder := some .national, reservation := .asStatuteProvides },
  { uid := "L001444.A39.P1", kind := .personDuty, holder := some .national, reservation := .asStatuteProvides },
  { uid := "L001444.A39.P2", kind := .protection, holder := some .person }
]

/-- Every clause of chapter 2 points at a recorded paragraph, and every paragraph has a clause. -/
theorem chapter2_clauses_have_sources :
    chapter2.all (fun c => chapter2Sources.any (·.uid == c.uid)) = true := by decide

theorem chapter2_sources_have_clauses :
    chapter2Sources.all (fun s => chapter2.any (·.uid == s.uid)) = true := by decide

/-- By the text alone, no chapter-2 clause is held by a foreigner (none names 외국인, and 외국인 is below
neither 국민 nor any narrower class). Clauses held by `person` ("누구든지") do reach foreigners. -/
theorem foreigner_text_holder_only_via_person :
    (chapter2.filter (fun cl => decide (cl.HeldUnder [] .foreigner))).map (·.holder) =
      [some .person, some .person, some .person, some .person, some .person, some .person,
       some .legalSubject, some .person] := by decide

/-! ## 제10조: an example reading extending a clause to foreigners -/

/-- Doctrine treats some rights as rights of human beings (인간의 권리) that foreigners hold although the text
says "모든 국민". Which rights belong there is disputed; this example reading covers only 제10조 제1문. -/
def foreignerDignity : HolderReading where
  name      := "C.foreigner-dignity"
  basis     := "doctrine: 제10조 protects human beings as such; the list of such rights is disputed"
  clauses   := ["L001444.A10"]
  extendsTo := .person

theorem A10.foreigner_not_by_text : ¬ HolderUnder [] "L001444.A10" .national .foreigner := by decide
theorem A10.foreigner_under_reading : HolderUnder [foreignerDignity] "L001444.A10" .national .foreigner := by
  decide

/-! ## 제11조제1항 제2문: the listed grounds -/

/-- Grounds of different treatment. -/
inductive Ground where
  | sex
  | religion
  | socialStatus
  | other (label : String)
  deriving Repr, DecidableEq

/-- The grounds the text lists: 성별ㆍ종교 또는 사회적 신분. -/
def A11.P1.listed : Ground → Bool
  | .sex | .religion | .socialStatus => true
  | .other _ => false

/-- Is the list closed? A named reading decides which grounds the second sentence covers. -/
structure GroundsReading where
  name   : String
  basis  : String
  covers : Ground → Bool

def A11.P1.exhaustive : GroundsReading :=
  ⟨"C.A11.grounds-exhaustive", "the list in 제11조제1항 제2문 is closed", A11.P1.listed⟩
def A11.P1.illustrative : GroundsReading :=
  ⟨"C.A11.grounds-illustrative", "the list gives examples; other grounds are covered too", fun _ => true⟩

theorem A11.P1.age_only_if_illustrative :
    A11.P1.illustrative.covers (.other "나이") = true ∧ A11.P1.exhaustive.covers (.other "나이") = false :=
  ⟨rfl, rfl⟩

/-! ## 제12조제3항 and 제16조: warrants -/

/-- Facts about one coercive measure `e` (an event entity). Primitive: the text does not define them. -/
opaque «적법절차에따름» : Pred       -- e is carried out in accordance with due process (적법한 절차에 따라)
opaque «영장사전제시» : Pred         -- a warrant issued by a judge on a prosecutor's request was shown beforehand
opaque «사후영장청구» : Pred         -- a warrant was requested afterwards
opaque «현행범인» : Pred             -- the person was caught in the act
opaque «도피염려» : Pred             -- there is a risk of flight
opaque «증거인멸염려» : Pred         -- there is a risk of destroying evidence
opaque «주거압수수색» : Pred         -- e is a seizure or search of a home
/-- Upper limit, in years, of the statutory sentence of the offence the measure concerns (장기). -/
opaque «법정형장기» : World → Entity → Nat

/-- The measures 제12조제3항 covers: 체포ㆍ구속ㆍ압수 또는 수색 (base vocabulary). -/
def A12.P3.measure : Pred := fun w e => «체포» w e ∨ «구속» w e ∨ «압수» w e ∨ «수색» w e

/-- 단서: caught in the act, or an offence with a maximum of 3 years or more and a risk of flight or of
destroying evidence. -/
def A12.P3.exception : Pred := fun w e =>
  «현행범인» w e ∨ (3 ≤ «법정형장기» w e ∧ («도피염려» w e ∨ «증거인멸염려» w e))

/-- 제12조제3항 is met: due process, and a prior warrant, or in the 단서 cases a warrant requested afterwards. -/
def A12.P3.met : Pred := fun w e =>
  «적법절차에따름» w e ∧ («영장사전제시» w e ∨ (A12.P3.exception w e ∧ «사후영장청구» w e))

def A12.P3.violated : Pred := fun w e => A12.P3.measure w e ∧ ¬ A12.P3.met w e

theorem A12.P3.prior_warrant_meets {w : World} {e : Entity} (hd : «적법절차에따름» w e)
    (hw : «영장사전제시» w e) : A12.P3.met w e :=
  ⟨hd, Or.inl hw⟩

/-- Outside the 단서 a measure without a prior warrant violates 제12조제3항, whatever is done afterwards. -/
theorem A12.P3.no_exception_needs_prior_warrant {w : World} {e : Entity} (hm : A12.P3.measure w e)
    (hf : ¬ «현행범인» w e) (hs : «법정형장기» w e < 3) (hw : ¬ «영장사전제시» w e) : A12.P3.violated w e := by
  refine ⟨hm, fun ⟨_, h⟩ => ?_⟩
  rcases h with h | ⟨hx, _⟩
  · exact hw h
  · rcases hx with h | ⟨h3, _⟩
    · exact hf h
    · omega

/-- Even in the 단서 cases, no warrant at all (neither before nor requested after) violates it. -/
theorem A12.P3.exception_still_needs_request {w : World} {e : Entity} (hm : A12.P3.measure w e)
    (hw : ¬ «영장사전제시» w e) (hr : ¬ «사후영장청구» w e) : A12.P3.violated w e :=
  ⟨hm, fun ⟨_, h⟩ => h.elim hw (fun h => hr h.2)⟩

/-- 제16조 제2문 has no 단서 and does not mention due process. Whether the 단서 of 제12조제3항 also covers home
searches is disputed; the reading is a parameter with a name. -/
structure HomeSearchReading where
  name           : String
  basis          : String
  provisoApplies : Bool

def A16.textOnly : HomeSearchReading :=
  ⟨"C.A16.text-only", "제16조 제2문 has no 단서", false⟩
def A16.withProviso : HomeSearchReading :=
  ⟨"C.A16.proviso-applies", "read with 제12조제3항 단서 (disputed)", true⟩

def A16.met (r : HomeSearchReading) : Pred := fun w e =>
  «영장사전제시» w e ∨ (r.provisoApplies = true ∧ A12.P3.exception w e ∧ «사후영장청구» w e)

def A16.violated (r : HomeSearchReading) : Pred := fun w e => «주거압수수색» w e ∧ ¬ A16.met r w e

/-- On the text alone, a home search without a prior warrant violates 제16조, even when the person was caught in
the act and a warrant was requested afterwards. -/
theorem A16.textOnly_flagrant_violates {w : World} {e : Entity} (hh : «주거압수수색» w e)
    (hw : ¬ «영장사전제시» w e) : A16.violated A16.textOnly w e :=
  ⟨hh, fun h => h.elim hw (fun ⟨hp, _⟩ => Bool.noConfusion hp)⟩

/-- Under the proviso reading, the same search does not violate it. -/
theorem A16.withProviso_flagrant_ok {w : World} {e : Entity} (hf : «현행범인» w e)
    (hr : «사후영장청구» w e) : ¬ A16.violated A16.withProviso w e :=
  fun ⟨_, h⟩ => h (Or.inr ⟨rfl, Or.inl hf, hr⟩)

/-! ## 제12조제7항: a procedural consequence of 제12조제2항 -/

/-- A confession obtained by torture (among other means) cannot be used as evidence of guilt. -/
def A12.P7.consequence : Consequence where
  src         := "L001444.A12.P7"
  effect      := .evidenceExcluded
  forBreachOf := ["L001444.A12.P2"]

/-- The torture ban of 제12조제2항 has no criminal sanction in the Constitution but is backed procedurally:
"no sanction" alone is no reason to flag it. -/
theorem A12.P2.backed_procedurally : BackedBy [A12.P7.consequence] "L001444.A12.P2" .procedural :=
  ⟨_, List.mem_singleton_self _, List.mem_singleton_self _, rfl⟩

theorem A12.P2.not_unbacked : ¬ Unbacked [A12.P7.consequence] "L001444.A12.P2" :=
  not_unbacked_of_backed A12.P2.backed_procedurally

/-! ## 제13조제1항 전단: no prosecution for an act that was no crime when done -/

/-- The act `x` is a crime under the norms in force on day `d`: some prohibition or obligation in force then
is violated by it. Dated norms come from `Lawlean.Legal`. -/
def CriminalAt (ns : List VNorm) (d : Date) (w : World) (x : Entity) : Prop :=
  ∃ n ∈ inForceAt ns d, n.norm.violatedBy w x

/-- 제13조제1항 전단 as a necessary condition of prosecution: the act was a crime at the time it was done. -/
def A13.P1.prosecutable (ns : List VNorm) (actDate : Date) (w : World) (x : Entity) : Prop :=
  CriminalAt ns actDate w x

theorem effective_le_of_inForceAt {ns : List VNorm} {d : Date} {n : VNorm} (h : n ∈ inForceAt ns d) :
    n.validity.effective ≤ d := by
  simp only [inForceAt, List.mem_filter, Bool.and_eq_true, decide_eq_true_eq] at h
  exact h.2.1

/-- If every norm the act violates came into force only after the act, the act cannot be prosecuted. -/
theorem A13.P1.no_retroactive_crime {ns : List VNorm} {actDate : Date} {w : World} {x : Entity}
    (h : ∀ n ∈ ns, n.norm.violatedBy w x → actDate < n.validity.effective) :
    ¬ A13.P1.prosecutable ns actDate w x := by
  rintro ⟨n, hn, hv⟩
  have h1 := effective_le_of_inForceAt hn
  have hn' : n ∈ ns := (List.mem_filter.1 hn).1
  exact absurd h1 (Nat.not_le.mpr (h n hn' hv))

/-! ## 제27조제4항: presumption of innocence -/

opaque «무죄로취급됨» : Pred        -- x is treated as not guilty
opaque «유죄판결확정» : Pred        -- a judgment of guilt against x has become final

def A27.P4.presumption : Presumption where
  src   := "L001444.A27.P4"
  base  := SubjectClass.criminalDefendant.holds
  concl := «무죄로취급됨»
  rebut := «유죄판결확정»

/-- Taking 제27조제4항 as given (`h`), a defendant without a final conviction is treated as not guilty. -/
theorem A27.P4.until_final (h : A27.P4.presumption.statement) {w : World} {x : Entity}
    (hd : SubjectClass.criminalDefendant.holds w x) (hf : ¬ «유죄판결확정» w x) : «무죄로취급됨» w x :=
  h w x hd hf

/-! ## 제29조: state liability and its exclusion -/

opaque «직무상불법행위손해» : Pred   -- x suffered damage from an official's unlawful act in office
opaque «전투훈련등직무관련» : Pred   -- the damage is related to execution of duties such as combat or training
opaque «기타법률이정하는자» : Pred   -- others the statute names (제29조제2항, delegated)

/-- The groups of 제29조제2항. -/
def A29.P2.group : Pred := fun w x =>
  «군인» w x ∨ «군무원» w x ∨ «경찰공무원» w x ∨ «기타법률이정하는자» w x

/-- 제29조 as defeasible rules about "x may claim damages from the State or a public body": 제1항 grants it
(priority 0), 제2항 takes it away for the listed groups (priority 1). The 제2항 exception is in the text, not
a reading. -/
def A29.rules : List Defeasible := [
  { src := "L001444.A29.P1", priority := 0, holds := true,
    cond := fun w x => «국민» w x ∧ «직무상불법행위손해» w x },
  { src := "L001444.A29.P2", priority := 1, holds := false,
    cond := fun w x => A29.P2.group w x ∧ «직무상불법행위손해» w x ∧ «전투훈련등직무관련» w x }
]

theorem A29.soldier_in_training_no_claim {w : World} {x : Entity} (hs : «군인» w x)
    (hd : «직무상불법행위손해» w x) (ht : «전투훈련등직무관련» w x) : Defeasible.Outcome A29.rules w x false := by
  refine ⟨_, List.mem_cons_of_mem _ (List.mem_singleton_self _), ⟨Or.inl hs, hd, ht⟩, rfl, ?_⟩
  intro r hr _
  simp only [A29.rules, List.mem_cons, List.not_mem_nil, or_false] at hr
  rcases hr with rfl | rfl <;> decide

theorem A29.national_claim {w : World} {x : Entity} (hn : «국민» w x) (hd : «직무상불법행위손해» w x)
    (hx : ¬ (A29.P2.group w x ∧ «전투훈련등직무관련» w x)) : Defeasible.Outcome A29.rules w x true := by
  refine ⟨_, List.mem_cons_self .., ⟨hn, hd⟩, rfl, ?_⟩
  intro r hr hc
  simp only [A29.rules, List.mem_cons, List.not_mem_nil, or_false] at hr
  rcases hr with rfl | rfl
  · exact Nat.le_refl _
  · exact absurd ⟨hc.1, hc.2.2⟩ hx

/-! ## 제37조제2항 and 제21조제2항: limiting a right -/

/-- Purposes 제37조제2항 accepts, and anything else. -/
inductive Purpose where
  | nationalSecurity
  | publicOrder
  | publicWelfare
  | other
  deriving Repr, DecidableEq

/-- A measure that limits a right. `necessary` and `touchesEssence` are judgments (open texture), given as
propositions; `priorLicensing` marks a licence or censorship requirement for expression or assembly. -/
structure Restriction where
  /-- the right clause limited, e.g. "L001444.A21.P1" -/
  target         : Uid
  /-- rank of the instrument that limits it -/
  form           : Tier
  /-- a lower instrument issued under a specific delegation in a statute -/
  statutoryBasis : Bool := false
  purposes       : List Purpose
  necessary      : Prop
  touchesEssence : Prop
  priorLicensing : Bool := false

/-- What counts as "법률로써": a named reading. -/
structure FormReading where
  name  : String
  basis : String
  ok    : Restriction → Prop

/-- The words alone: a statute. -/
def A37.P2.textForm : FormReading :=
  ⟨"C.A37.form-statute", "법률로써: the instrument is a statute", fun r => r.form = .statute⟩

/-- A decree or ministerial rule issued under a specific statutory delegation also restricts "by statute"
(delegation itself is bounded by 제75조, 제95조). -/
def A37.P2.delegatedForm : FormReading :=
  ⟨"C.A37.form-delegated", "법률에 근거한 하위 규범도 포함 (위임의 한계: 제75조, 제95조)",
   fun r => r.form = .statute ∨ (r.statutoryBasis = true ∧ (r.form = .presidential ∨ r.form = .ministerial))⟩

/-- 제37조제2항: by statute (under the reading), for an accepted purpose, necessary, and not touching the
essence of the right. -/
def A37.P2.permitted (fr : FormReading) (r : Restriction) : Prop :=
  fr.ok r ∧ (∃ p ∈ r.purposes, p ≠ .other) ∧ r.necessary ∧ ¬ r.touchesEssence

/-- 제21조제2항 rules out licensing and censorship of expression and licensing of assembly outright. -/
def A21.P2.bars (r : Restriction) : Prop :=
  r.target = "L001444.A21.P1" ∧ r.priorLicensing = true

/-- A restriction is constitutional (as far as these two clauses go) when 제37조제2항 allows it and 제21조제2항
does not bar it. -/
def restrictionAllowed (fr : FormReading) (r : Restriction) : Prop :=
  A37.P2.permitted fr r ∧ ¬ A21.P2.bars r

theorem A37.P2.essence_never (fr : FormReading) (r : Restriction) (h : r.touchesEssence) :
    ¬ A37.P2.permitted fr r := fun hp => hp.2.2.2 h

theorem A37.P2.other_purpose_never (fr : FormReading) (r : Restriction)
    (h : ∀ p ∈ r.purposes, p = .other) : ¬ A37.P2.permitted fr r :=
  fun ⟨_, ⟨p, hp, hne⟩, _⟩ => hne (h p hp)

theorem A37.P2.text_implies_delegated (r : Restriction) (h : A37.P2.permitted A37.P2.textForm r) :
    A37.P2.permitted A37.P2.delegatedForm r :=
  ⟨Or.inl h.1, h.2⟩

/-- On the words alone a presidential decree never restricts a right. -/
theorem A37.P2.decree_not_by_text (r : Restriction) (h : r.form = .presidential) :
    ¬ A37.P2.permitted A37.P2.textForm r := fun hp => by
  have : r.form = .statute := hp.1
  rw [h] at this; cases this

/-- Under the delegated reading a decree with a statutory basis can (example with the judgments granted). -/
theorem A37.P2.decree_by_delegation :
    A37.P2.permitted A37.P2.delegatedForm
      { target := "L001444.A14", form := .presidential, statutoryBasis := true,
        purposes := [.publicWelfare], necessary := True, touchesEssence := False } :=
  ⟨Or.inr ⟨rfl, Or.inl rfl⟩, ⟨.publicWelfare, List.mem_singleton_self _, by decide⟩, trivial, id⟩

/-- Licensing of assemblies is never allowed, however necessary, under any form reading. -/
theorem A21.P2.licensing_never (fr : FormReading) (r : Restriction) (ht : r.target = "L001444.A21.P1")
    (hl : r.priorLicensing = true) : ¬ restrictionAllowed fr r :=
  fun h => h.2 ⟨ht, hl⟩

end Lawlean.Constitution
