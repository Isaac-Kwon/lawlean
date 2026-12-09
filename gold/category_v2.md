# category v2: article role only (user chose proposal 1, 2026-12-09)

Norm character (obligation/power/right…) stays in per-norm `kind`. `category` = the article's role.

## Enum (14)
purpose, definition, principle, scope, substantive, procedure, organization, supervision, sanction_criminal, sanction_admin, transitional, effective_date, deleted, other

## Definitions (KO, for the prompt)
- purpose 목적 조항("…을 목적으로 한다").
- definition 용어 정의("…란 …을 말한다", 시행령의 "법 제N조에서 '대통령령으로 정하는 X'란 …").
- principle 기본 원칙·기본 이념·국가 등의 책무 선언 (구체적 행위 요건 없이 방향만 정함, "노력하여야 한다" 중심).
- scope 적용 범위·적용 제외·다른 법률(규정)과의 관계, 그리고 "어느 규정이 적용되는지"만 바꾸는 특례 (…을 적용하지 아니한다, …에 따른다, …에도 불구하고 X조를 적용).
- substantive 실체 규정: 누가 무엇을 해야/하면 안 되/할 수 있는지, 권리·책임·배상 기준 (수집·이용 요건, 제공 제한, 정보주체의 권리, 손해배상, 국가배상책임·배상기준).
- procedure 절차: 신청·심사·결정·통지·송달·이의·재심·분쟁조정·소송의 진행 방법·순서·기한·서식.
- organization 기관·위원회의 설치·구성·위원·임기·신분·소관 사무·회의·사무처.
- supervision 감독·집행: 자료제출 요구, 조사·검사, 시정·중지 명령, 개선 권고, 의견 제시, 평가·인증 등 행정청의 감독 수단.
- sanction_criminal 벌칙 (징역·벌금·몰수·추징, 양벌, 벌칙 적용 시 공무원 의제). sanction_admin 과태료·과징금.
- transitional 경과조치 · effective_date 시행일 · deleted 삭제 · other 그 밖.

## Tie-breaks
- 조문 제목과 속한 장을 먼저 본다. 여러 역할이 섞이면 제1항 본문의 역할.
- "다른 법률과의 관계" → scope.
- 특례: 새 허용·의무를 만들면 substantive (제28조의12 AI 특례), 적용 규정만 바꾸면 scope (제28조의7).

## Decisions by Isaac (2026-12-09)
- 위원의 제척·기피·회피 (PIPA 제7조의11, 제42조) → procedure: it governs how a matter is deliberated, not how the body is composed.
- 동의를 받는 방법 (제22조), 가명정보의 결합 제한 (제28조의3: 결합전문기관을 통한 결합·반출 승인) → procedure: they set how an act is carried out.
- 개인정보 보호책임자의 지정 등 (제31조) → organization: the article creates a position/body not defined elsewhere (지정, 업무, 독립성, 협의회).
- Rule: an article that brings a new office or body into being and gives it duties → organization, even when the duty is addressed to a private party.
- 제31조 is organization + procedure + obligation at once → split by paragraph, each part categorized (`category_parts`, see gold/README.md). Applied to 19 mixed articles. 조문 안에 역할이 섞이면 항 단위로 나눠 각각 분류한다.

## Old → new (automatic conversion)
- obligation / prohibition / permission / right / power / state_duty → substantive; except state_duty that is only a 책무 declaration → principle, and 감독 수단 articles (power) → supervision.
- special_rule → scope or substantive per the tie-break.
- deeming / presumption / mutatis / delegation as categories are dropped: use the role of the subject matter (제69조 벌칙 적용 시 공무원 의제 → sanction_criminal).

## Kind conventions added (proposal 3)
- permission vs power: power when the subject acts as a public authority or a body the law designates for a public function over others (보호위원회, 중앙행정기관, 지자체, 분쟁조정위원회, 결합전문기관, 심의회와 그 위원장). permission when the subject acts for itself as a private party (개인정보처리자, 정보주체, 단체, 당사자). Mixed subject lists acting as applicants (국가·지자체·단체·정보주체가 의뢰·신청할 수 있다) → permission, k2 power.
- 신분보장 "위원은 …경우를 제외하고는 그 의사에 반하여 면직 또는 해촉되지 아니한다" → prohibition with subject (임면권자); excepted 호 in exc with exc_logic; k2 constitutive. "독립하여 직무를 수행한다" → declaration.
