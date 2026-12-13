-- SPDX-License-Identifier: Apache-2.0
-- law: 개인정보 보호법 (L011357, MST 289415) 제15조 · 개인정보 보호법 시행령 (L011468, MST 291731) 제14조의2
-- corpus: legalize-kr @ 430ea6e8 (pinned 2026-12-09)
import Lawlean.Examples.SymPIPA
import Lawlean.Base
import Lawlean.Foundation.Basic

set_option linter.unusedVariables false

/-!
# 개인정보 보호법 제15조 (개인정보의 수집ㆍ이용), 제1항–제3항 — hand-written reading

Written by hand from the pinned text. Every `Source` literal is compared with the corpus by
`tests/lean/test_foundation_sources.py`. `Examples/PIPA_A15.lean` is an older sketch of 제1항 that drops the
object of the act; tests keep it as a negative example.

## Decomposition

Each word or phrase of the text becomes a small element that is declared once and reused, and every link
inside a phrase ("정보주체의 동의", "수집 목적", "개인정보처리자의 정당한 이익") is a relation between elements.
No predicate stands for a whole phrase.

* The terms 제2조 defines and 제15조 uses are written here as definitions, from the text of each item: «개인정보»
  (제1호 가–다목), «가명처리» (제1호의2), «처리» (제2호), «정보주체» (제3호), «개인정보파일» (제4호),
  «개인정보처리자» (제5호), «공공기관» (제6호). They replace the generated ones of `Examples/SymPIPA.lean`.
* Primitive events come from `Examples/SymPIPA.lean`: «수집», «이용», «제공», «알림», «동의», «공개» and others.
* Base terms come from `Lawlean.Base`: «권리», «의무», «법령», «법률», «계약», «당사자», «채무», «이행», «기간».
* Roles of an event come from `Lawlean.Sym`: «행위자» (who does it), «상대방» (to whom), «대상» (to what),
  «내용» (what it conveys).
* Declared here: nouns («목적», «이익», «업무», «조치», «범위», «불이익» …), events («요청», «변경», «거부» …) and
  relations («귀속» = whose, «목적의» = purpose of an act, «기준»/«범위안» = range of / inside a range,
  «관련», «관한», «정함», «결과», «때» …).
* Words whose meaning the law leaves open are shared by word and kept apart by unit: `«필요» u` is
  `Sym.evaluative2 "필요한" u`, so 제1항 제4호·제5호·제6호·제7호 use the same word without being forced to mean
  the same thing.

The same symbols tie the paragraphs together: the consent of 제1항제1호 (`«동의받음»`) is the condition of
제2항 and is absent from 제3항; the purpose of the collection (`«목적의» c p`) bounds the use in 제1항, is the
first matter of 제2항, and is the "당초 수집 목적" of 제3항; «불이익» appears in 제2항제4호 and 제3항.

| Unit | Norm here |
|---|---|
| 제1항 "…수집할 수 있으며" | `A15.P1.collect` (permission) |
| 제1항 "…그 수집 목적의 범위에서 이용할 수 있다" | `A15.P1.use` (permission) |
| 제2항 제1문 | `A15.P2.inform` (obligation) |
| 제2항 제2문 | `A15.P2.onChange` (obligation) |
| 제3항 with 시행령 제14조의2제1항 | `A15.P3.use` (permission) |
| 시행령 제14조의2제2항 | `Decree.A14_2.P2` (obligation) |

Readings chosen in definitions (each is said where it is made):
R1 the ground of 제1항 governs both verbs; R2 every data subject of i consents; R3 the second sentence of
제6호 is a further condition about the same interest; R4 "이를" in 제2항 제2문 is the change; R5 under 제3항 the
outcome of the consideration is an open judgment (`A15.P3.weighed`); R6 "제3자" is anyone who is neither the
data subject nor the controller; R7 "안전과 안녕" is read as either of the two.

Contested points are named assumptions (`Foundation.Assumption`) used only as hypotheses:
`A15.reading.informedConsent`, `A15.reading.cumulative`; the illustration "공중위생 등" is
`A15.reading.publicHealth` (not contested).

Not modelled: time (one situation `w`), 제22조, 제22조의2, 제16조, and the relation of 제3항 to 제18조제1항.
-/

namespace Lawlean.Examples.PIPA15

open Lawlean Lawlean.Sym Lawlean.Foundation
open Lawlean.Sym.L011357 hiding «개인정보» «정보주체» «개인정보처리자» «공공기관» «처리» «처리행위»
open Lawlean.Base («권리» «의무» «법령» «법률» «계약» «당사자» «채무» «이행» «기간»)

/-! ## Source text -/
def A2.I1.src : Source := ⟨"L011357.A2.I1", "\"개인정보\"란 살아 있는 개인에 관한 정보로서 다음 각 목의 어느 하나에 해당하는 정보를 말한다."⟩
def A2.I1.S1.src : Source := ⟨"L011357.A2.I1.S1", "성명, 주민등록번호 및 영상 등을 통하여 개인을 알아볼 수 있는 정보"⟩
def A2.I1.S2.src : Source := ⟨"L011357.A2.I1.S2", "해당 정보만으로는 특정 개인을 알아볼 수 없더라도 다른 정보와 쉽게 결합하여 알아볼 수 있는 정보. 이 경우 쉽게 결합할 수 있는지 여부는 다른 정보의 입수 가능성 등 개인을 알아보는 데 소요되는 시간, 비용, 기술 등을 합리적으로 고려하여야 한다."⟩
def A2.I1.S3.src : Source := ⟨"L011357.A2.I1.S3", "가목 또는 나목을 제1호의2에 따라 가명처리함으로써 원래의 상태로 복원하기 위한 추가 정보의 사용ㆍ결합 없이는 특정 개인을 알아볼 수 없는 정보(이하 \"가명정보\"라 한다)"⟩
def A2.I1_2.src : Source := ⟨"L011357.A2.I1_2", "\"가명처리\"란 개인정보의 일부를 삭제하거나 일부 또는 전부를 대체하는 등의 방법으로 추가 정보가 없이는 특정 개인을 알아볼 수 없도록 처리하는 것을 말한다."⟩
def A2.I2.src : Source := ⟨"L011357.A2.I2", "\"처리\"란 개인정보의 수집, 생성, 연계, 연동, 기록, 저장, 보유, 가공, 편집, 검색, 출력, 정정(訂正), 복구, 이용, 제공, 공개, 파기(破棄), 그 밖에 이와 유사한 행위를 말한다."⟩
def A2.I3.src : Source := ⟨"L011357.A2.I3", "\"정보주체\"란 처리되는 정보에 의하여 알아볼 수 있는 사람으로서 그 정보의 주체가 되는 사람을 말한다."⟩
def A2.I4.src : Source := ⟨"L011357.A2.I4", "\"개인정보파일\"이란 개인정보를 쉽게 검색할 수 있도록 일정한 규칙에 따라 체계적으로 배열하거나 구성한 개인정보의 집합물(集合物)을 말한다."⟩
def A2.I5.src : Source := ⟨"L011357.A2.I5", "\"개인정보처리자\"란 업무를 목적으로 개인정보파일을 운용하기 위하여 스스로 또는 다른 사람을 통하여 개인정보를 처리하는 공공기관, 법인, 단체 및 개인 등을 말한다."⟩
def A2.I6.src : Source := ⟨"L011357.A2.I6", "\"공공기관\"이란 다음 각 목의 기관을 말한다."⟩
def A2.I6.S1.src : Source := ⟨"L011357.A2.I6.S1", "국회, 법원, 헌법재판소, 중앙선거관리위원회의 행정사무를 처리하는 기관, 중앙행정기관(대통령 소속 기관과 국무총리 소속 기관을 포함한다) 및 그 소속 기관, 지방자치단체"⟩
def A2.I6.S2.src : Source := ⟨"L011357.A2.I6.S2", "그 밖의 국가기관 및 공공단체 중 대통령령으로 정하는 기관"⟩
def A15.P1.src : Source := ⟨"L011357.A15.P1", "개인정보처리자는 다음 각 호의 어느 하나에 해당하는 경우에는 개인정보를 수집할 수 있으며 그 수집 목적의 범위에서 이용할 수 있다."⟩
def A15.P1.I1.src : Source := ⟨"L011357.A15.P1.I1", "정보주체의 동의를 받은 경우"⟩
def A15.P1.I2.src : Source := ⟨"L011357.A15.P1.I2", "법률에 특별한 규정이 있거나 법령상 의무를 준수하기 위하여 불가피한 경우"⟩
def A15.P1.I3.src : Source := ⟨"L011357.A15.P1.I3", "공공기관이 법령 등에서 정하는 소관 업무의 수행을 위하여 불가피한 경우"⟩
def A15.P1.I4.src : Source := ⟨"L011357.A15.P1.I4", "정보주체와 체결한 계약을 이행하거나 계약을 체결하는 과정에서 정보주체의 요청에 따른 조치를 이행하기 위하여 필요한 경우"⟩
def A15.P1.I5.src : Source := ⟨"L011357.A15.P1.I5", "명백히 정보주체 또는 제3자의 급박한 생명, 신체, 재산의 이익을 위하여 필요하다고 인정되는 경우"⟩
def A15.P1.I6.src : Source := ⟨"L011357.A15.P1.I6", "개인정보처리자의 정당한 이익을 달성하기 위하여 필요한 경우로서 명백하게 정보주체의 권리보다 우선하는 경우. 이 경우 개인정보처리자의 정당한 이익과 상당한 관련이 있고 합리적인 범위를 초과하지 아니하는 경우에 한한다."⟩
def A15.P1.I7.src : Source := ⟨"L011357.A15.P1.I7", "공중위생 등 공공의 안전과 안녕을 위하여 긴급히 필요한 경우"⟩
def A15.P2.src : Source := ⟨"L011357.A15.P2", "개인정보처리자는 제1항제1호에 따른 동의를 받을 때에는 다음 각 호의 사항을 정보주체에게 알려야 한다. 다음 각 호의 어느 하나의 사항을 변경하는 경우에도 이를 알리고 동의를 받아야 한다."⟩
def A15.P2.I1.src : Source := ⟨"L011357.A15.P2.I1", "개인정보의 수집ㆍ이용 목적"⟩
def A15.P2.I2.src : Source := ⟨"L011357.A15.P2.I2", "수집하려는 개인정보의 항목"⟩
def A15.P2.I3.src : Source := ⟨"L011357.A15.P2.I3", "개인정보의 보유 및 이용 기간"⟩
def A15.P2.I4.src : Source := ⟨"L011357.A15.P2.I4", "동의를 거부할 권리가 있다는 사실 및 동의 거부에 따른 불이익이 있는 경우에는 그 불이익의 내용"⟩
def A15.P3.src : Source := ⟨"L011357.A15.P3", "개인정보처리자는 당초 수집 목적과 합리적으로 관련된 범위에서 정보주체에게 불이익이 발생하는지 여부, 암호화 등 안전성 확보에 필요한 조치를 하였는지 여부 등을 고려하여 대통령령으로 정하는 바에 따라 정보주체의 동의 없이 개인정보를 이용할 수 있다."⟩
def Decree.A14_2.P1.src : Source := ⟨"L011468.A14_2.P1", "개인정보처리자는 법 제15조제3항 또는 제17조제4항에 따라 정보주체의 동의 없이 개인정보를 이용 또는 제공(이하 \"개인정보의 추가적인 이용 또는 제공\"이라 한다)하려는 경우에는 다음 각 호의 사항을 고려해야 한다."⟩
def Decree.A14_2.P1.I1.src : Source := ⟨"L011468.A14_2.P1.I1", "당초 수집 목적과 관련성이 있는지 여부"⟩
def Decree.A14_2.P1.I2.src : Source := ⟨"L011468.A14_2.P1.I2", "개인정보를 수집한 정황 또는 처리 관행에 비추어 볼 때 개인정보의 추가적인 이용 또는 제공에 대한 예측 가능성이 있는지 여부"⟩
def Decree.A14_2.P1.I3.src : Source := ⟨"L011468.A14_2.P1.I3", "정보주체의 이익을 부당하게 침해하는지 여부"⟩
def Decree.A14_2.P1.I4.src : Source := ⟨"L011468.A14_2.P1.I4", "가명처리 또는 암호화 등 안전성 확보에 필요한 조치를 하였는지 여부"⟩
def Decree.A14_2.P2.src : Source := ⟨"L011468.A14_2.P2", "개인정보처리자는 개인정보의 추가적인 이용 또는 제공이 지속적으로 발생하는 경우에는 제1항 각 호의 고려사항에 대한 판단 기준을 법 제30조제1항에 따른 개인정보 처리방침에 공개하고, 법 제31조제1항에 따른 개인정보 보호책임자가 해당 기준에 따라 개인정보의 추가적인 이용 또는 제공을 하고 있는지 여부를 점검해야 한다."⟩

/-! ## Shared elements declared here -/

/-! ### Nouns: `«목적» w p` = p 는 목적 -/
opaque «목적» : World → Entity → Prop
opaque «이익» : World → Entity → Prop
opaque «업무» : World → Entity → Prop
opaque «규정» : World → Entity → Prop
opaque «조치» : World → Entity → Prop
opaque «범위» : World → Entity → Prop
opaque «항목» : World → Entity → Prop
opaque «불이익» : World → Entity → Prop
opaque «생명» : World → Entity → Prop
opaque «신체» : World → Entity → Prop
opaque «재산» : World → Entity → Prop
/-- 공공 (the public) -/
opaque «공공» : World → Entity → Prop
opaque «안전» : World → Entity → Prop
opaque «안녕» : World → Entity → Prop
opaque «공중위생» : World → Entity → Prop
/-- 개인정보 처리방침 (법 제30조제1항) -/
opaque «처리방침» : World → Entity → Prop
/-- 개인정보 보호책임자 (법 제31조제1항) -/
opaque «보호책임자» : World → Entity → Prop
opaque «판단기준» : World → Entity → Prop

/-! ### Events: `«요청» w q` = q 는 요청 행위 (roles: «행위자» «상대방» «대상» «내용») -/
opaque «준수» : World → Entity → Prop
opaque «수행» : World → Entity → Prop
opaque «체결» : World → Entity → Prop
opaque «요청» : World → Entity → Prop
opaque «달성» : World → Entity → Prop
opaque «변경» : World → Entity → Prop
opaque «거부» : World → Entity → Prop
opaque «보유» : World → Entity → Prop
opaque «점검» : World → Entity → Prop
opaque «암호화» : World → Entity → Prop

/-! ### Relations (argument order in the comment) -/
/-- a 는 b 의 것: b 의 이익·권리·의무·업무·불이익·처리방침 ("~의") -/
opaque «귀속» : World → Entity → Entity → Prop
/-- p 는 행위 a 의 목적 ("수집 목적", "이용 목적") -/
opaque «목적의» : World → Entity → Entity → Prop
/-- 범위 s 는 z 가 정하는 범위 ("목적의 범위", "이익의 합리적인 범위") -/
opaque «기준» : World → Entity → Entity → Prop
/-- 행위 a 는 범위 s 안에 있다 ("범위에서") -/
opaque «범위안» : World → Entity → Entity → Prop
/-- a 는 b 와 관련됨 ("관련이 있고", "관련된", "관련성") -/
opaque «관련» : World → Entity → Entity → Prop
/-- a 는 b 에 관한 것 (생명·신체·재산의 이익, 정보 i 에 관한 권리) -/
opaque «관한» : World → Entity → Entity → Prop
/-- 법령·규정 l 이 z 를 정함 ("법령에서 정하는", "특별한 규정이 있거나") -/
opaque «정함» : World → Entity → Entity → Prop
/-- 규정 r 이 법령 l 에 들어 있음 ("법률에 … 규정") -/
opaque «속함» : World → Entity → Entity → Prop
/-- n 은 행위 g 에 따른 결과 ("거부에 따른 불이익", "불이익이 발생하는지") -/
opaque «결과» : World → Entity → Entity → Prop
/-- 행위 q 는 행위 t 의 과정에서 일어남 ("체결하는 과정에서") -/
opaque «과정» : World → Entity → Entity → Prop
/-- 행위 e 는 행위 d 를 할 때 일어남 ("동의를 받을 때에는") -/
opaque «때» : World → Entity → Entity → Prop
/-- 행위 a 는 기간 t 동안 이어짐 ("보유 및 이용 기간") -/
opaque «동안» : World → Entity → Entity → Prop
/-- h 는 정보 i 의 항목 -/
opaque «항목의» : World → Entity → Entity → Prop
/-- 행위 e 가 이익 b 를 침해함 -/
opaque «침해» : World → Entity → Entity → Prop
/-- 동의 d 가 제1항제1호의 동의로 인정됨 (제22조, 제22조의2, 의사표시의 하자 등 제15조 밖의 규칙이 정함) -/
opaque «동의유효» : World → Entity → Prop

/-! ### Open words: one word, meaning kept per unit -/
def «필요» (u : Uid) : World → Entity → Entity → Prop := evaluative2 "필요한" u
def «불가피» (u : Uid) : World → Entity → Entity → Prop := evaluative2 "불가피한" u
def «명백히» (u : Uid) : World → Entity → Entity → Prop := evaluative2 "명백히" u
def «긴급히» (u : Uid) : World → Entity → Entity → Prop := evaluative2 "긴급히" u
def «우선» (u : Uid) : World → Entity → Entity → Prop := evaluative2 "우선하는" u
def «상당한» (u : Uid) : World → Entity → Entity → Prop := evaluative2 "상당한" u
def «합리적» (u : Uid) : World → Entity → Entity → Prop := evaluative2 "합리적인" u
def «부당하게» (u : Uid) : World → Entity → Entity → Prop := evaluative2 "부당하게" u
def «예측가능» (u : Uid) : World → Entity → Entity → Prop := evaluative2 "예측 가능성이 있는" u
def «급박한» (u : Uid) : World → Entity → Prop := OT.evaluative "급박한" u
def «정당한» (u : Uid) : World → Entity → Prop := OT.evaluative "정당한" u
def «특별한» (u : Uid) : World → Entity → Prop := OT.evaluative "특별한" u
def «지속적» (u : Uid) : World → Entity → Prop := OT.evaluative "지속적으로" u
/-- "… 등": further members of an open list -/
def «등» (u : Uid) : World → Entity → Prop := OT.evaluative "등" u

/-! ## 제2조 (정의)
The defined terms 제15조 uses. Each is a definition; what the text does not define stays `opaque`. -/

/-! ### Words of the definitions -/
opaque «개인» : World → Entity → Prop
opaque «살아있는» : World → Entity → Prop
opaque «사람» : World → Entity → Prop
opaque «성명» : World → Entity → Prop
opaque «주민등록번호» : World → Entity → Prop
opaque «영상» : World → Entity → Prop
opaque «추가정보» : World → Entity → Prop
opaque «일부» : World → Entity → Entity → Prop
opaque «삭제» : World → Entity → Prop
opaque «대체» : World → Entity → Prop
opaque «연계» : World → Entity → Prop
opaque «연동» : World → Entity → Prop
opaque «기록» : World → Entity → Prop
opaque «가공» : World → Entity → Prop
opaque «편집» : World → Entity → Prop
opaque «검색» : World → Entity → Prop
opaque «출력» : World → Entity → Prop
opaque «정정» : World → Entity → Prop
opaque «복구» : World → Entity → Prop
opaque «집합물» : World → Entity → Prop
opaque «규칙» : World → Entity → Prop
opaque «배열» : World → Entity → Prop
opaque «구성» : World → Entity → Prop
opaque «운용» : World → Entity → Prop
opaque «법인» : World → Entity → Prop
opaque «단체» : World → Entity → Prop
opaque «국회» : World → Entity → Prop
opaque «법원» : World → Entity → Prop
opaque «헌법재판소» : World → Entity → Prop
opaque «중앙선거관리위원회» : World → Entity → Prop
opaque «행정사무» : World → Entity → Prop
opaque «중앙행정기관» : World → Entity → Prop
opaque «지방자치단체» : World → Entity → Prop
opaque «국가기관» : World → Entity → Prop
opaque «공공단체» : World → Entity → Prop
/-- 대통령령으로 정하는 기관 (the delegation of 제6호 나목) -/
opaque «대통령령기관» : World → Entity → Prop
/-- m 은 정보 i 에 담김 -/
opaque «담김» : World → Entity → Entity → Prop
/-- m 만으로 개인 p 를 알아볼 수 있음 -/
opaque «알아봄» : World → Entity → Entity → Prop
/-- k 는 정보 i 와 다른 정보 j 를 결합한 것 -/
opaque «결합» : World → Entity → Entity → Entity → Prop
/-- y 는 정보 i 의 주체 -/
opaque «주체» : World → Entity → Entity → Prop
/-- a 는 b 에 속하는 기관 ("소속 기관") -/
opaque «소속» : World → Entity → Entity → Prop
/-- x 가 z 를 통하여 함 ("다른 사람을 통하여") -/
opaque «통하여» : World → Entity → Entity → Prop

def «쉽게» (u : Uid) : World → Entity → Entity → Prop := evaluative2 "쉽게" u
def «체계적» (u : Uid) : World → Entity → Prop := OT.evaluative "체계적으로" u
def «유사» (u : Uid) : World → Entity → Prop := OT.evaluative "그 밖에 이와 유사한" u

/-! ### 제1호 개인정보, 제1호의2 가명처리 -/
/-- 가목: 성명, 주민등록번호 및 영상 등을 통하여 개인 p 를 알아볼 수 있는 정보 i -/
def A2.I1.S1 (w : World) (i p : Entity) : Prop :=
  ∃ m, («성명» w m ∨ «주민등록번호» w m ∨ «영상» w m ∨ «등» "L011357.A2.I1.S1" w m) ∧
    «담김» w m i ∧ «알아봄» w m p

/-- 나목: i 만으로는 알아볼 수 없어도 다른 정보 j 와 쉽게 결합하여 알아볼 수 있는 정보. 둘째 문장의 고려
(입수 가능성, 시간, 비용, 기술)는 «쉽게» 의 판단에 맡긴다. -/
def A2.I1.S2 (w : World) (i p : Entity) : Prop :=
  ¬ «알아봄» w i p ∧
  ∃ j k, j ≠ i ∧ «결합» w k i j ∧ «쉽게» "L011357.A2.I1.S2" w i j ∧ «알아봄» w k p

/-- 제1호의2: 개인정보의 일부를 삭제하거나 일부 또는 전부를 대체하는 등의 방법으로, 추가 정보가 없이는 특정
개인을 알아볼 수 없도록 처리하는 행위 g (대상 o, 결과 r) -/
def «가명처리» (w : World) (g : Entity) : Prop :=
  ∃ o r, «대상» w g o ∧ «결과» w r g ∧
    ((∃ h, «일부» w h o ∧ («삭제» w g ∨ «대체» w g) ∧ «대상» w g h) ∨
      «대체» w g ∨ «등» "L011357.A2.I1_2" w g) ∧
    ∀ p, ¬ «알아봄» w r p

/-- 다목 (가명정보): 가목 또는 나목의 정보 o 를 가명처리한 결과 i 로서, 그것만으로는 알아볼 수 없는 것 -/
def A2.I1.S3 (w : World) (i p : Entity) : Prop :=
  ∃ o g, (A2.I1.S1 w o p ∨ A2.I1.S2 w o p) ∧
    «가명처리» w g ∧ «대상» w g o ∧ «결과» w i g ∧ ¬ «알아봄» w i p

/-- 제1호: 살아 있는 개인에 관한 정보로서 가목, 나목, 다목의 어느 하나 -/
def «개인정보» (w : World) (i : Entity) : Prop :=
  ∃ p, «개인» w p ∧ «살아있는» w p ∧ «관한» w i p ∧
    (A2.I1.S1 w i p ∨ A2.I1.S2 w i p ∨ A2.I1.S3 w i p)

/-! ### 제2호 처리, 제3호 정보주체 -/
/-- 제2호가 드는 행위 -/
def «처리행위» (w : World) (e : Entity) : Prop :=
  «수집» w e ∨ «생성» w e ∨ «연계» w e ∨ «연동» w e ∨ «기록» w e ∨ «저장» w e ∨ «보유» w e ∨
  «가공» w e ∨ «편집» w e ∨ «검색» w e ∨ «출력» w e ∨ «정정» w e ∨ «복구» w e ∨ «이용» w e ∨
  «제공» w e ∨ «공개» w e ∨ «파기» w e ∨ «유사» "L011357.A2.I2" w e

/-- x 가 정보 i 를 처리함 -/
def «처리» (w : World) (x i : Entity) : Prop :=
  ∃ e, «처리행위» w e ∧ «행위자» w e x ∧ «대상» w e i

/-- 제3호: 처리되는 정보 i 에 의하여 알아볼 수 있는 사람으로서 그 정보의 주체가 되는 사람 y -/
def «정보주체» (w : World) (y i : Entity) : Prop :=
  «사람» w y ∧ (∃ x, «처리» w x i) ∧
  (A2.I1.S1 w i y ∨ A2.I1.S2 w i y) ∧ «주체» w y i

/-! ### 제6호 공공기관, 제4호 개인정보파일, 제5호 개인정보처리자 -/
/-- 가목 -/
def A2.I6.S1 (w : World) (x : Entity) : Prop :=
  (∃ o a, («국회» w o ∨ «법원» w o ∨ «헌법재판소» w o ∨ «중앙선거관리위원회» w o) ∧
    «행정사무» w a ∧ «귀속» w a o ∧ «처리» w x a) ∨
  «중앙행정기관» w x ∨ (∃ c, «중앙행정기관» w c ∧ «소속» w x c) ∨
  «지방자치단체» w x

/-- 나목: 그 밖의 국가기관 및 공공단체 중 대통령령으로 정하는 기관 -/
def A2.I6.S2 (w : World) (x : Entity) : Prop :=
  ¬ A2.I6.S1 w x ∧ («국가기관» w x ∨ «공공단체» w x) ∧ «대통령령기관» w x

/-- 제6호 -/
def «공공기관» (w : World) (x : Entity) : Prop :=
  A2.I6.S1 w x ∨ A2.I6.S2 w x

/-- 제4호: 개인정보를 쉽게 검색할 수 있도록 일정한 규칙에 따라 체계적으로 배열하거나 구성한 개인정보의
집합물 f -/
def «개인정보파일» (w : World) (f : Entity) : Prop :=
  «집합물» w f ∧ (∀ i, «귀속» w i f → «개인정보» w i) ∧
  ∃ r a, «규칙» w r ∧ («배열» w a ∨ «구성» w a) ∧ «대상» w a f ∧ «기준» w a r ∧
    «체계적» "L011357.A2.I4" w a ∧
    ∀ q, «검색» w q → «대상» w q f → «쉽게» "L011357.A2.I4" w q f

/-- 제5호: 업무를 목적으로 개인정보파일을 운용하기 위하여 스스로 또는 다른 사람을 통하여 개인정보를 처리하는
공공기관, 법인, 단체 및 개인 등 x -/
def «개인정보처리자» (w : World) (x : Entity) : Prop :=
  («공공기관» w x ∨ «법인» w x ∨ «단체» w x ∨ «개인» w x ∨ «등» "L011357.A2.I5" w x) ∧
  ∃ f o v z i, «개인정보파일» w f ∧ «업무» w o ∧
    «운용» w v ∧ «행위자» w v x ∧ «대상» w v f ∧ «목적의» w v o ∧
    (z = x ∨ «통하여» w x z) ∧ «귀속» w i f ∧ «개인정보» w i ∧ «처리» w z i

/-! ### Phrases built from the parts -/
/-- x 가 행위 c 로 정보 i 를 수집함 -/
def «수집함» (w : World) (x i c : Entity) : Prop :=
  «수집» w c ∧ «행위자» w c x ∧ «대상» w c i

/-- x 가 y 에게서 a 에 대한 동의 d 를 받음 ("동의를 받다": 동의의 행위자 y, 상대방 x, 대상 a) -/
def «동의받음» (w : World) (x y d a : Entity) : Prop :=
  «동의» w d ∧ «행위자» w d y ∧ «상대방» w d x ∧ «대상» w d a

/-- 동의 d 를 받을 때 x 가 y 에게 z 를 알림 -/
def «알렸음» (w : World) (x y z d : Entity) : Prop :=
  ∃ e, «알림» w e ∧ «행위자» w e x ∧ «상대방» w e y ∧ «내용» w e z ∧ «때» w e d

/-- 법령 등: 법령, 또는 열린 "등" (제1항제3호) -/
def «법령등» (w : World) (l : Entity) : Prop :=
  «법령» w l ∨ «등» "L011357.A15.P1.I3" w l

/-- 제3자 (reading R6): 정보 i 의 정보주체도 처리자 x 도 아닌 자 -/
def «제3자» (w : World) (x i z : Entity) : Prop :=
  ¬ «정보주체» w z i ∧ z ≠ x

/-! ## 제1항 -/
/-- 근거: 처리자 x, 정보 i, 수집 행위 c 에 관한 조건 -/
abbrev Ground := World → Entity → Entity → Entity → Prop

/-- 제1호 (reading R2) -/
def A15.P1.I1 : Ground := fun w x i c =>
  (∃ y, «정보주체» w y i) ∧
  ∀ y, «정보주체» w y i → ∃ d, «동의받음» w x y d c ∧ «동의유효» w d

/-- 제2호: 법률의 특별한 규정, 또는 x 의 법령상 의무를 준수하는 데 불가피 -/
def A15.P1.I2 : Ground := fun w x i c =>
  (∃ l r, «법률» w l ∧ «규정» w r ∧ «속함» w r l ∧
    «특별한» "L011357.A15.P1.I2" w r ∧ «정함» w r c) ∨
  (∃ l o j, «법령» w l ∧ «의무» w o ∧ «정함» w l o ∧ «귀속» w o x ∧
    «준수» w j ∧ «행위자» w j x ∧ «대상» w j o ∧
    «불가피» "L011357.A15.P1.I2" w c j)

/-- 제3호: 공공기관 x 의 소관 업무 (법령 등이 정함) 를 수행하는 데 불가피 -/
def A15.P1.I3 : Ground := fun w x i c =>
  «공공기관» w x ∧
  ∃ l u j, «법령등» w l ∧ «정함» w l u ∧ «업무» w u ∧ «귀속» w u x ∧
    «수행» w j ∧ «행위자» w j x ∧ «대상» w j u ∧
    «불가피» "L011357.A15.P1.I3" w c j

/-- 제4호: 정보주체와의 계약을 이행하는 데, 또는 계약 체결 과정에서 정보주체가 요청한 조치를 하는 데 필요 -/
def A15.P1.I4 : Ground := fun w x i c =>
  ∃ y k, «정보주체» w y i ∧ «계약» w k ∧
    ((«당사자» w x k ∧ «당사자» w y k ∧
      ∃ o j, «채무» w o ∧ «정함» w k o ∧ «귀속» w o x ∧ «이행» w j o ∧
        «필요» "L011357.A15.P1.I4" w c j) ∨
     (∃ t q m, «체결» w t ∧ «대상» w t k ∧ «행위자» w t x ∧ «상대방» w t y ∧
        «요청» w q ∧ «행위자» w q y ∧ «상대방» w q x ∧ «과정» w q t ∧
        «조치» w m ∧ «내용» w q m ∧ «행위자» w m x ∧
        «필요» "L011357.A15.P1.I4" w c m))

/-- 제5호: 정보주체 또는 제3자의 생명·신체·재산에 관한 급박한 이익을 위하여 명백히 필요 -/
def A15.P1.I5 : Ground := fun w x i c =>
  ∃ z b o, («정보주체» w z i ∨ «제3자» w x i z) ∧
    «이익» w b ∧ «귀속» w b z ∧ «관한» w b o ∧ «귀속» w o z ∧
    («생명» w o ∨ «신체» w o ∨ «재산» w o) ∧
    «급박한» "L011357.A15.P1.I5" w b ∧
    «필요» "L011357.A15.P1.I5" w c b ∧ «명백히» "L011357.A15.P1.I5" w c b

/-- 제6호 제1문, x 의 정당한 이익 b 에 대하여 -/
def A15.P1.I6.main (w : World) (x i c b : Entity) : Prop :=
  (∃ a, «달성» w a ∧ «행위자» w a x ∧ «대상» w a b ∧
    «필요» "L011357.A15.P1.I6" w c a) ∧
  ∀ y r, «정보주체» w y i → «권리» w r → «귀속» w r y → «관한» w r i →
    «우선» "L011357.A15.P1.I6" w b r ∧ «명백히» "L011357.A15.P1.I6" w b r

/-- 제6호 제2문 "이 경우 … 에 한한다" (reading R3): 같은 이익 b 와 상당히 관련되고, b 가 정하는 합리적인
범위 안에 있음 -/
def A15.P1.I6.proviso (w : World) (x i c b : Entity) : Prop :=
  «관련» w c b ∧ «상당한» "L011357.A15.P1.I6" w c b ∧
  ∃ s, «범위» w s ∧ «기준» w s b ∧ «합리적» "L011357.A15.P1.I6" w s b ∧ «범위안» w c s

/-- 제6호 -/
def A15.P1.I6 : Ground := fun w x i c =>
  ∃ b, «이익» w b ∧ «귀속» w b x ∧ «정당한» "L011357.A15.P1.I6" w b ∧
    A15.P1.I6.main w x i c b ∧ A15.P1.I6.proviso w x i c b

/-- 제7호 (reading R7): 공공의 안전 또는 안녕을 위하여 긴급히 필요 -/
def A15.P1.I7 : Ground := fun w x i c =>
  ∃ z a, «공공» w z ∧ («안전» w a ∨ «안녕» w a) ∧ «귀속» w a z ∧
    «필요» "L011357.A15.P1.I7" w c a ∧ «긴급히» "L011357.A15.P1.I7" w c a

/-- "다음 각 호의 어느 하나에 해당하는 경우" -/
def A15.P1.ground : Ground := fun w x i c =>
  A15.P1.I1 w x i c ∨ A15.P1.I2 w x i c ∨ A15.P1.I3 w x i c ∨ A15.P1.I4 w x i c ∨
  A15.P1.I5 w x i c ∨ A15.P1.I6 w x i c ∨ A15.P1.I7 w x i c

/-- 제1항, 수집: 근거가 있으면 처리자 x 는 행위 c 로 개인정보 i 를 수집할 수 있다. -/
def A15.P1.collect : NormB (Entity × Entity × Entity) :=
  { src := "L011357.A15.P1"
    kind := .permission
    subject := fun w (x, i, c) => «개인정보처리자» w x
    cond := fun w (x, i, c) => «개인정보» w i ∧ A15.P1.ground w x i c
    act := fun w (x, i, c) => «수집» w c ∧ «행위자» w c x ∧ «대상» w c i }

/-- 제1항, 이용 (reading R1): 같은 근거로 한 수집 c 의 목적 p 가 정하는 범위 s 안에서 i 를 이용할 수 있다. -/
def A15.P1.use : NormB (Entity × Entity × Entity × Entity) :=
  { src := "L011357.A15.P1"
    kind := .permission
    subject := fun w (x, i, c, e) => «개인정보처리자» w x
    cond := fun w (x, i, c, e) =>
      «개인정보» w i ∧ A15.P1.ground w x i c ∧ «수집함» w x i c
    act := fun w (x, i, c, e) =>
      «이용» w e ∧ «행위자» w e x ∧ «대상» w e i ∧
      ∃ p s, «목적» w p ∧ «목적의» w c p ∧
        «범위» w s ∧ «기준» w s p ∧ «범위안» w e s }

/-! ## 제2항 -/
/-- 제2항 각 호: 수집 c 에 대한 동의 d (정보주체 y, 정보 i) 를 받을 때 알릴 사항 z -/
def A15.P2.I1 (w : World) (y i c d z : Entity) : Prop :=
  «목적» w z ∧ «목적의» w c z
def A15.P2.I2 (w : World) (y i c d z : Entity) : Prop :=
  «항목» w z ∧ «항목의» w z i
def A15.P2.I3 (w : World) (y i c d z : Entity) : Prop :=
  «기간» w z ∧ ∃ r u, «보유» w r ∧ «대상» w r i ∧ «이용» w u ∧ «대상» w u i ∧
    «동안» w r z ∧ «동안» w u z
/-- 제4호 앞부분: 동의 d 를 거부할 y 의 권리 -/
def A15.P2.I4.refusal (w : World) (y i c d z : Entity) : Prop :=
  «권리» w z ∧ «귀속» w z y ∧
  ∃ g, «거부» w g ∧ «행위자» w g y ∧ «대상» w g d ∧ «내용» w z g
/-- 제4호 뒷부분: 거부에 따른 y 의 불이익 (있는 경우에만 해당하는 z 가 있다) -/
def A15.P2.I4.detriment (w : World) (y i c d z : Entity) : Prop :=
  «불이익» w z ∧ «귀속» w z y ∧
  ∃ g, «거부» w g ∧ «행위자» w g y ∧ «대상» w g d ∧ «결과» w z g

/-- "다음 각 호의 사항" -/
def A15.P2.matter (w : World) (y i c d z : Entity) : Prop :=
  A15.P2.I1 w y i c d z ∨ A15.P2.I2 w y i c d z ∨ A15.P2.I3 w y i c d z ∨
  A15.P2.I4.refusal w y i c d z ∨ A15.P2.I4.detriment w y i c d z

/-- 제2항 제1문: 제1항제1호의 동의 d 를 받을 때 각 호의 사항을 모두 정보주체 y 에게 알려야 한다. -/
def A15.P2.inform : NormB (Entity × Entity × Entity × Entity × Entity) :=
  { src := "L011357.A15.P2"
    kind := .obligation
    subject := fun w (x, y, i, c, d) => «개인정보처리자» w x
    cond := fun w (x, y, i, c, d) =>
      «정보주체» w y i ∧ «수집함» w x i c ∧ «동의받음» w x y d c
    act := fun w (x, y, i, c, d) =>
      ∀ z, A15.P2.matter w y i c d z → «알렸음» w x y z d }

/-- 제2항 제2문 (reading R4): 사항을 바꾸는 행위 v 가 있으면, v 를 알리고 v 에 대한 동의를 받아야 한다. -/
def A15.P2.onChange : NormB (Entity × Entity × Entity × Entity × Entity × Entity) :=
  { src := "L011357.A15.P2"
    kind := .obligation
    subject := fun w (x, y, i, c, d, v) => «개인정보처리자» w x
    cond := fun w (x, y, i, c, d, v) =>
      «정보주체» w y i ∧ «수집함» w x i c ∧ «동의받음» w x y d c ∧
      «변경» w v ∧ «행위자» w v x ∧ ∃ z, A15.P2.matter w y i c d z ∧ «대상» w v z
    act := fun w (x, y, i, c, d, v) =>
      ∃ d', «동의받음» w x y d' v ∧ «알렸음» w x y v d' }

/-! ## 제3항 and 시행령 제14조의2 -/
/-- 고려할 사항: 법률이 든 것 (불이익) 과 시행령 제14조의2제1항 각 호. 안전조치는 법률과 제4호가 함께 든다. -/
inductive A15.P3.Factor where
  | disadvantage -- 법 제15조제3항: 정보주체에게 불이익이 발생하는지 여부
  | related      -- 시행령 제1호: 당초 수집 목적과 관련성이 있는지 여부
  | foreseeable  -- 시행령 제2호: 예측 가능성이 있는지 여부
  | undueHarm    -- 시행령 제3호: 정보주체의 이익을 부당하게 침해하는지 여부
  | safeguards   -- 법 제15조제3항, 시행령 제4호: 가명처리·암호화 등 안전성 확보에 필요한 조치
  deriving DecidableEq, Repr

/-- 각 사항이 이용 e 쪽으로 답해지는 경우 (같은 요소로 짠다) -/
def A15.P3.favours (w : World) (x i c e : Entity) : A15.P3.Factor → Prop
  | .disadvantage => ¬ ∃ y n, «정보주체» w y i ∧ «불이익» w n ∧ «귀속» w n y ∧ «결과» w n e
  | .related => ∃ p q, «목적의» w c p ∧ «목적의» w e q ∧ «관련» w q p
  | .foreseeable => «예측가능» "L011468.A14_2.P1.I2" w e c
  | .undueHarm => ¬ ∃ y b, «정보주체» w y i ∧ «이익» w b ∧ «귀속» w b y ∧ «침해» w e b ∧
      «부당하게» "L011468.A14_2.P1.I3" w e b
  | .safeguards => ∃ m, «조치» w m ∧ «행위자» w m x ∧ «대상» w m i ∧
      («가명처리» w m ∨ «암호화» w m ∨ «등» "L011468.A14_2.P1.I4" w m)

/-- 제3항의 위임: "대통령령으로 정하는 바에 따라" → 시행령 제14조의2 -/
def A15.P3.delegated : Delegated A15.P3.Factor :=
  { src := "L011357.A15.P3", instrument := "대통령령"
    what := "대통령령으로 정하는 바에 따라 (시행령 제14조의2: 제1항 고려사항, 제2항 공개ㆍ점검)" }

/-- x 가 이용 e 에 대해 사항 f 를 고려함 -/
opaque «고려함» : World → Entity → Entity → A15.P3.Factor → Prop

/-- 고려한 결과 x 의 이용 e 가 허용되는 쪽으로 판단됨 (reading R5: 판단의 방법은 법령이 정하지 않음) -/
def A15.P3.weighed : World → Entity → Entity → Prop :=
  evaluative2 "등을 고려하여" "L011357.A15.P3"

/-- 제3항: 처리자 x 는 수집 c 로 얻은 i 를, c 의 목적 p 와 합리적으로 관련된 범위 s 에서, 고려할 사항을
모두 고려하여, 정보주체의 동의 없이 이용할 수 있다. 동의는 조건에 나오지 않는다. -/
def A15.P3.use : NormB (Entity × Entity × Entity × Entity) :=
  { src := "L011357.A15.P3"
    kind := .permission
    subject := fun w (x, i, c, e) => «개인정보처리자» w x
    cond := fun w (x, i, c, e) => «개인정보» w i ∧ «수집함» w x i c
    act := fun w (x, i, c, e) =>
      «이용» w e ∧ «행위자» w e x ∧ «대상» w e i ∧
      (∃ p s, «목적» w p ∧ «목적의» w c p ∧
        «범위» w s ∧ «관련» w s p ∧ «합리적» "L011357.A15.P3" w s p ∧ «범위안» w e s) ∧
      (∀ f, «고려함» w x e f) ∧ A15.P3.weighed w x e }

/-- 시행령 제14조의2제2항: 동의 없는 이용·제공 e 가 지속적이면 판단 기준을 처리방침에 공개하고,
보호책임자가 점검해야 한다. 제3항 허용의 조건이 아니라 별도 의무로 읽었다. -/
def Decree.A14_2.P2 : NormB (Entity × Entity) :=
  { src := "L011468.A14_2.P2"
    kind := .obligation
    subject := fun w (x, e) => «개인정보처리자» w x
    cond := fun w (x, e) =>
      («이용» w e ∨ «제공» w e) ∧ «행위자» w e x ∧
      (∀ y d, ¬ «동의받음» w x y d e) ∧ «지속적» "L011468.A14_2.P2" w e
    act := fun w (x, e) =>
      (∃ k o g, «판단기준» w k ∧ «처리방침» w o ∧ «귀속» w o x ∧ «내용» w o k ∧
        «공개» w g ∧ «행위자» w g x ∧ «대상» w g o) ∧
      (∃ q h, «보호책임자» w q ∧ «귀속» w q x ∧
        «점검» w h ∧ «행위자» w h q ∧ «대상» w h e) }

/-! ## Named readings (assumptions, never axioms) -/

/-- 제2항의 사항을 알리지 않고 받은 동의는 제1항제1호의 동의가 아니다. -/
def A15.reading.informedConsent : Assumption :=
  { name := "L011357.A15.P2.notice-conditions-consent"
    claim := ∀ w x y i c d, «정보주체» w y i → «동의받음» w x y d c → «동의유효» w d →
      ∀ z, A15.P2.matter w y i c d z → «알렸음» w x y z d
    basis := "제2항은 알릴 의무만 정하고, 알리지 않은 동의의 효과는 정하지 않는다. " ++
      "그 동의를 제1호의 동의로 보지 않는 읽기와 의무 위반에 그친다는 읽기가 있을 수 있다." }

/-- 제3항: 시행령의 네 사항이 모두 이용 쪽이어야 한다. 반대 읽기는 종합 판단 (`weighed` 만). -/
def A15.reading.cumulative : Assumption :=
  { name := "L011357.A15.P3.factors-cumulative"
    claim := ∀ w x i c e, A15.P3.weighed w x e →
      ∀ f, f ≠ .disadvantage → A15.P3.favours w x i c e f
    basis := "시행령 제14조의2제1항은 '고려해야 한다'고만 한다. 네 사항을 각각의 요건으로 " ++
      "보는지, 종합하여 판단할 요소로 보는지는 해석에 달려 있다." }

/-- 제7호 "공중위생 등 공공의 안전과 안녕": 공중위생은 공공의 안전·안녕의 한 예다. -/
def A15.reading.publicHealth : Assumption :=
  { name := "L011357.A15.P1.I7.public-health-example"
    claim := ∀ w a, «공중위생» w a → ∃ z, «공공» w z ∧ («안전» w a ∨ «안녕» w a) ∧ «귀속» w a z
    basis := "제7호의 '공중위생 등'은 뒤의 '공공의 안전과 안녕'의 예시다."
    contested := false }

/-! ## What the shared structure gives -/

/-- 정보주체 모두의 유효한 동의가 있으면 수집이 허용된다 (제1항제1호). -/
theorem A15.P1.consent_licenses (w : World) (x i c : Entity)
    (hx : «개인정보처리자» w x) (hi : «개인정보» w i) (hc : «수집함» w x i c)
    (h1 : A15.P1.I1 w x i c) : A15.P1.collect.licenses w (x, i, c) :=
  ⟨Or.inl rfl, ⟨hx, ⟨hi, Or.inl h1⟩, not_false⟩, hc⟩

/-- 제1항제1호의 동의는 제2항의 조건과 같은 기호다: 동의로 수집하면 알릴 의무가 걸린다. -/
theorem A15.P2.consent_ground_triggers_notice (w : World) (x y i c : Entity)
    (hx : «개인정보처리자» w x) (hy : «정보주체» w y i) (hc : «수집함» w x i c)
    (h1 : A15.P1.I1 w x i c) : ∃ d, A15.P2.inform.applies w (x, y, i, c, d) :=
  let ⟨d, hd, _⟩ := h1.2 y hy
  ⟨d, hx, ⟨hy, hc, hd⟩, not_false⟩

/-- 제2항의 의무를 다했다면, 제1항의 이용을 묶는 바로 그 수집 목적 p 를 정보주체에게 알렸다. -/
theorem A15.P2.purpose_bounding_use_was_told (w : World) (x y i c d e : Entity)
    (hn : A15.P2.inform.act w (x, y, i, c, d)) (hu : A15.P1.use.act w (x, i, c, e)) :
    ∃ p, «목적의» w c p ∧ «알렸음» w x y p d :=
  let ⟨_, _, _, p, _, hp, hcp, _⟩ := hu
  ⟨p, hcp, hn p (Or.inl ⟨hp, hcp⟩)⟩

/-- 제3항은 동의가 전혀 없어도 적용될 수 있다. -/
theorem A15.P3.applies_without_consent (w : World) (x i c e : Entity)
    (hx : «개인정보처리자» w x) (hi : «개인정보» w i) (hc : «수집함» w x i c)
    (_noConsent : ∀ y d, ¬ «동의받음» w x y d e) : A15.P3.use.applies w (x, i, c, e) :=
  ⟨hx, ⟨hi, hc⟩, not_false⟩

/-- 제1항과 제3항은 같은 수집 목적 p 와 같은 «범위» 를 쓴다. 다만 "p 의 범위" 가 곧 "p 와 합리적으로 관련된
범위" 라는 것은 텍스트에서 나오지 않으므로, 그 연결 `link` 를 가정으로 받는다. -/
theorem A15.P3.range_from_P1 (w : World) (x i c e : Entity)
    (link : ∀ s p, «기준» w s p → «관련» w s p ∧ «합리적» "L011357.A15.P3" w s p)
    (hu : A15.P1.use.act w (x, i, c, e)) :
    ∃ p s, «목적» w p ∧ «목적의» w c p ∧
      «범위» w s ∧ «관련» w s p ∧ «합리적» "L011357.A15.P3" w s p ∧ «범위안» w e s :=
  let ⟨_, _, _, p, s, hp, hcp, hs, hb, hin⟩ := hu
  ⟨p, s, hp, hcp, hs, (link s p hb).1, (link s p hb).2, hin⟩

/-- 제6호 제2문이 맞지 않으면 제6호는 근거가 되지 않는다. -/
theorem A15.P1.I6_needs_proviso (w : World) (x i c : Entity)
    (h : ∀ b, ¬ A15.P1.I6.proviso w x i c b) : ¬ A15.P1.I6 w x i c :=
  fun ⟨b, _, _, _, _, hp⟩ => h b hp

/-- informedConsent 아래에서: 거부권을 알리지 않았다면 제1호(동의)는 근거가 아니다. -/
theorem A15.P1.I1_needs_refusal_notice (hr : A15.reading.informedConsent.claim)
    (w : World) (x y i c : Entity) (hy : «정보주체» w y i)
    (hex : ∀ d, ∃ z, A15.P2.I4.refusal w y i c d z)
    (hno : ∀ d z, A15.P2.I4.refusal w y i c d z → ¬ «알렸음» w x y z d) :
    ¬ A15.P1.I1 w x i c :=
  fun ⟨_, hall⟩ =>
    let ⟨d, hd, hv⟩ := hall y hy
    let ⟨z, hz⟩ := hex d
    hno d z hz (hr w x y i c d hy hd hv z (Or.inr (Or.inr (Or.inr (Or.inl hz)))))

/-- cumulative 아래에서: 안전조치가 없으면 제3항으로 이용할 수 없다. -/
theorem A15.P3.needs_safeguards (hr : A15.reading.cumulative.claim)
    (w : World) (x i c e : Entity) (hno : ¬ A15.P3.favours w x i c e .safeguards) :
    ¬ A15.P3.use.act w (x, i, c, e) :=
  fun ⟨_, _, _, _, _, hw⟩ => hno (hr w x i c e hw .safeguards (by decide))

/-- publicHealth 아래에서: 공중위생을 위하여 긴급히 필요한 수집은 제7호에 해당한다. -/
theorem A15.P1.I7_public_health (hr : A15.reading.publicHealth.claim)
    (w : World) (x i c a : Entity) (ha : «공중위생» w a)
    (hn : «필요» "L011357.A15.P1.I7" w c a) (hu : «긴급히» "L011357.A15.P1.I7" w c a) :
    A15.P1.I7 w x i c :=
  let ⟨z, hz, hk, hb⟩ := hr w a ha
  ⟨z, a, hz, hk, hb, hn, hu⟩

end Lawlean.Examples.PIPA15
