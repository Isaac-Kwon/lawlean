# Norm-level axes (v3 draft, 2026-12-09)

Isaac (2026-12-09): article categories are too coarse ("너무 뭉뚱그려서 분석이 제대로 안 된다", "더 갈라라"). The unit of analysis moves down to the **norm slot** (lawlean/corpus/slots.py). Every norm gets four axes, each with an optional runner-up and scores. Article and paragraph categories are no longer hand labels; they are **derived** from the norms (see Aggregation).

[한국어] 분석 단위를 조문에서 규범 슬롯으로 내린다. 규범마다 4축(역할 role, 성격 kind, 수범자 addressee, 대상 object)을 붙이고, 확실하지 않으면 2순위와 점수를 쓴다. 조문·항 카테고리는 손으로 달지 않고 규범에서 집계한다.

## 1. role: what the norm does in the legal system / 규범이 체계 안에서 하는 일

| role | 뜻 | typical text |
|---|---|---|
| purpose | 법의 목적 | …을 목적으로 한다 |
| principle | 원칙·이념·책무 선언 (구체 요건 없이 방향만) | 노력하여야 한다, 원칙, 기본계획 수립 책무 |
| definition | 용어 정의, 시행령의 "대통령령으로 정하는 X란" | …란 …을 말한다 |
| scope | 적용 범위·적용 제외·다른 법률과의 관계·적용 규정만 바꾸는 특례 | 적용하지 아니한다, …에 따른다, …에도 불구하고 X조를 적용 |
| establishment | 기관·직위·제도를 새로 만든다 (설치·지정·신설) | …를 둔다, 보호책임자를 지정하여야 한다, 협의회를 구성할 수 있다 |
| composition | 기관의 구성: 정원·위원 자격·임명·위촉·임기·신분보장·의결정족수·대행 | 30명 이내로 구성, 임기 2년, 면직되지 아니한다, 과반수로 의결 |
| competence | 권한·소관 사무의 배분 (누가 무엇을 맡는가) | 소관 사무, 업무를 수행한다, 대표한다, 총괄한다, 심의·처리한다 |
| conduct | 실체 행위규범: 무엇을 해야/하면 안 되/할 수 있는가 그 자체 | 수집할 수 있다, 제공하여서는 아니 된다, 안전조치를 하여야 한다 |
| entitlement | 사람이 가지는 권리·청구권 (상대방에게 요구할 수 있는 지위) | 열람을 요구할 수 있다, 전송을 요구할 수 있다, 위자료를 청구할 수 있다 |
| liability | 손해배상·구상·책임의 성립과 범위, 배상 기준 | 배상하여야 한다, 구상할 수 있다, 배상기준, 공제 |
| procedure | 이미 있는 행위·권리·처분을 어떻게·언제·어떤 형식으로 하는가, 공적 절차의 단계 | 신청, 심사, 결정, 통지 방법, 기한, 송달, 이의, 재심, 서식, 동의 받는 방법 |
| supervision | 행정청의 감독·집행 수단 | 자료제출 요구, 조사·검사, 시정·중지 명령, 개선 권고, 평가, 인증 |
| sanction_criminal | 형벌·몰수·양벌·벌칙 적용 시 공무원 의제 | 징역, 벌금, 공무원으로 본다(형법 적용) |
| sanction_admin | 과태료·과징금과 그 산정·감경·징수·환급 | 과징금을 부과할 수 있다, 가산금을 징수한다 |
| delegation | 하위 법령·고시에 정하도록 맡김 (위임 그 자체) | 대통령령으로 정한다, 보호위원회가 고시한다 |
| transitional | 경과조치 | 종전의 규정에 따른다 |
| effective_date | 시행일 | 공포한 날부터 시행한다 |
| other | 위에 없음 (issues 에 이유) | |

Tie-breaks
- conduct vs procedure: whether an act is required, forbidden or allowed → conduct; how/when/in what form an already required act is done, or a step of an official process → procedure. 유출 통지 의무 자체 = conduct, 통지 시기·방법 = procedure. 동의 받을 때 알릴 사항 = procedure (Isaac: 제22조).
- conduct vs entitlement: the norm is phrased as the beneficiary's claim (정보주체는 …요구할 수 있다) → entitlement; phrased as the duty-bearer's act (처리자는 …하여야 한다) → conduct, even if it answers a right.
- establishment vs composition vs competence: creates the body/office → establishment; who sits in it and how it decides → composition; what it does → competence. 제척·기피·회피 → procedure (Isaac).
- competence vs supervision: a supervisory power listed among a body's 소관 사무 → competence; a provision that itself grants and conditions the supervisory measure → supervision.
- delegation is always role delegation (kind delegation too); the delegated subject matter goes into object.
- A norm inside a 과징금 article about 산정·징수·환급 → sanction_admin; inside a 벌칙 article → sanction_criminal.
- deeming/presumption/constitutive kinds take the role of what they affect: 보정하면 적법한 신청으로 본다 → procedure; 공무원으로 본다 (형법) → sanction_criminal; 영업양수자등은 처리자로 본다 → scope.

## 2. kind: unchanged

The deontic/effect kinds of gold/README.md (obligation, prohibition, permission, right, power, constitutive, declaration, definition, delegation, mutatis, deeming, presumption, sanction) with the existing rules.

## 3. addressee: who is bound or empowered / 수범자

`to` = normalized name (a list when the text names several); `to_class` = one class.
- Normalize to the law's defined term or the shortest canonical actor name, without conditions: "권고를 받은 개인정보처리자" → 개인정보처리자, "대통령령으로 정하는 기준에 해당하는 개인정보처리자" → 개인정보처리자 (the condition belongs in cond), "보호위원회(기본계획 수립 시)" → 보호위원회, "위원장(지구심의회의 위원장)" → 지구심의회 위원장.
- For a prohibition with an implied subject use the actor (신분보장 → 임면권자). For delegation: the delegate (대통령령 → 대통령, 고시 → the agency).
- Norms that bind no one (definition, constitutive effect on a thing: "보정기간은 산입하지 아니한다", "유효기간은 3년") → to = "-" , to_class none.

to_class
| class | who |
|---|---|
| state | 국가, 지방자치단체 (as legal persons: 배상주체) |
| agency | 행정기관·위원회·심의회와 그 위원장·위원이 공적 기능으로 행동할 때 (보호위원회, 분쟁조정위원회, 지구심의회, 중앙행정기관의 장) |
| official | 공무원·위원·직원이 개인으로 구속될 때 (신분, 형법상 공무원 의제, 증표 제시) |
| court | 법원 |
| constitutional | 국회·헌법재판소·중앙선거관리위원회 등 헌법기관 (법원 제외) |
| designated | 법이 지정한 공적 기능의 기관 (결합전문기관, 인증기관, 전문기관, 금융기관 수납) |
| private_entity | 개인정보처리자·영업양수자등·단체·사업주·보호책임자 등 사적 주체 (사업자 측) |
| individual | 정보주체·피해자·유족·신청인·당사자 (권리 주체 측) |
| anyone | 누구든지, 위반한 자 (일반 수범자) |
| rulemaker | 위임받는 법령 제정권자 (대통령령, 총리령, 고시) |
| mixed | 서로 다른 class 가 나열될 때 (국가·지자체·단체·정보주체가 신청) |
| none | 수범자 없음 |

## 4. object: two readings / 대상 (두 가지)

Isaac (2026-12-09): label both readings ("둘 다 해야").

### 4a. target: the verb's direct object / 동사의 직접 목적어
`tgt` = what the act in `act` is done to, as written (shortest noun phrase, no conditions): 알려야 한다 → 알릴 사항 (수집 출처, 유출 항목); 동의를 받아야 → 동의; 위촉한다 → 위원; 과징금을 부과 → 과징금; 공개 → 공개 대상 (평가 결과, 처리방침). No verb object (…가 된다, 제척된다, 적용하지 아니한다, 효력을 잃는다) → the thing the effect falls on (위원, 이 규정, 결정). Delegation → the delegated matter, classed by what is delegated, not as rule (Isaac 2026-12-09: 위임 내용이 절차면 절차): …의 방법·절차·기한 → proceeding; 산정기준 → money; 조직·자격 → body. 위임 대상은 위임하는 내용의 유형으로 분류한다.
`tgt_class`: the classes of 4b plus `person` (a person or body acted on: 위원을 위촉, 공무원에게 구상, 당사자에게 제시 → the thing handed over is the target; the person only when the act is done to the person).
Information to be given (알릴 사항, 공개 내용, 통지·신고·게재 사항) is record or act depending on context, with no fixed rule (Isaac 2026-12-09: "문맥에 따라 다르다"). Label the reading the context favours and give the other as runner-up with scores: compact `tc2` + `tcs` [s1, s2] (expanded `target_class_score`); lenient scoring accepts either when the margin is under 0.2. Gold: 56 such slots, tgt_class record, tc2 act, tcs [0.6, 0.5]. 알릴 사항은 문맥에 따라 record 또는 act: 1·2순위와 점수를 함께 쓴다.

### 4b. object: subject matter the norm regulates / 규율 주제
`obj` = what the provision is about in the law's scheme: the law's defined term if one fits (개인정보, 가명정보, 고유식별정보, 민감정보, 개인정보파일, 개인정보 처리방침, 영상정보처리기기, 보호위원회 …), else the shortest canonical noun (분쟁조정, 과징금, 배상금, 배상신청, 위원, 기본계획, 인증 …). Usually shared by the norms of one paragraph.

`obj_class` / `tgt_class`
| class | 뜻 |
|---|---|
| personal_data | 개인정보와 그 하위 유형 (가명정보, 고유식별정보, 민감정보, 영상) |
| record | 문서·계획·방침·보고서·신청서·결정서·파일, 알릴 사항·공개 내용 같은 정보 내용 |
| body | 기관·위원회·직위 (organization 의 대상) |
| person | 사람·기관이 행위를 직접 받는 경우 (tgt 만) |
| proceeding | 신청·사건·조정·소송·심의·재심 |
| money | 과징금·배상금·가산금·비용·이자 |
| measure | 감독·집행 처분 (명령, 권고, 인증, 평가, 조사) |
| right | 권리·청구권 자체 (열람권, 전송요구, 동의) |
| rule | 법령·규정·적용 관계 (scope, delegation, definition) |
| act | 그 밖의 행위 자체 (영상 촬영, 영업양도, 결합, 개선조치) |

Example 제34조①1호: tgt "유출등이 된 개인정보의 항목" record, obj "개인정보" personal_data. 제40조③: tgt "위촉위원" person, obj "분쟁조정위원회" body.

Compact fields: `tgt`, `tgt_class` (optional `tgt2`), `obj`, `obj_class` (optional `obj2`). Expanded: `target`, `target_class`, `object`, `object_class`.

## 5. Scores

Each axis: top-1, optional runner-up, scores [s1, s2] (0–1, not summing to 1). ambiguous = margin < 0.2 or s1 < 0.5 (same as now). Omit runner-up when sure.

Compact answer per norm (pipeline schema, alongside the existing fields):
`{"slot":"N3","kind":"obligation","k2":…,"ks":[…],"role":"procedure","r2":"conduct","rs":[0.7,0.5],"to":["개인정보처리자"],"to_class":"private_entity","obj":"개인정보","obj_class":"personal_data", …}`
Addressee/object runner-ups only when the text is truly ambiguous (`to2`, `obj2`).

Expanded (irfmt): `role`, `role_score`, `addressee`, `addressee_class`, `object`, `object_class`.

## 6. Aggregation (derived categories)

- role → v2 category group: purpose, principle, definition, scope → same; establishment, composition, competence → organization; conduct, entitlement, liability → substantive; procedure, supervision, sanction_criminal, sanction_admin, transitional, effective_date → same; delegation → not counted; other → other.
- Paragraph category = the group with the most norms in the paragraph (ties → the paragraph's first norm). Only delegation → the group of what it delegates (from object), else other.
- Article category = same rule over the article's norms; the article also keeps a **role profile** (counts per role) and the paragraph categories. Deleted article/paragraph → deleted.
- No exceptions to the majority rule (Isaac 2026-12-09: 28조의9 and 28조의12 derive to procedure and stay so).
- Mixed articles show up as a profile with several groups instead of one forced label; `category_parts` (gold, 2026-12-09) becomes the derived paragraph categories.

## 7. Mapping from current gold

- Seed role from the paragraph's `category_parts` / article category and the norm kind: organization + constitutive "둔다" → establishment; organization + 구성·임기·자격·신분 → composition; organization + power (소관 사무, 수행) → competence; substantive + right/"요구할 수 있다" by 정보주체 → entitlement; substantive + 배상/구상 → liability; substantive otherwise → conduct; delegation kind → delegation. Every seed is then reviewed by hand.
- addressee from `subj` by the normalization above; object from `act` / defined terms.

## 8. Scoring

Per-slot accuracy (strict + lenient) for role, kind, to_class, tgt_class, obj_class; exact-match (after normalization) F1 for `to`, `tgt` and `obj`; derived article/paragraph category accuracy as before.
