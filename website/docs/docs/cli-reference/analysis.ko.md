# 분석 (analysis)

말뭉치와 그래프에 대한 규칙 기반 분석.

| 명령 | 요약 |
|---|---|
| [`adr-measure`](#analysis-adr-measure) | 설계 결정 기록(ADR)에 인용한 측정값 (Q3.2) |
| [`analyses`](#analysis-analyses) | 그래프에 대한 규칙 기반 분석 |
| [`annex-calc`](#analysis-annex-calc) | 별표의 표와 일반기준으로 질의에 값, 범위 또는 거절 이유를 답하기 |
| [`annex-ceilings`](#analysis-annex-ceilings) | 별표의 일반기준이 조문으로만 가리키는 법정 상한을 근거 문장과 함께 조문에서 읽기 |
| [`annex-check`](#analysis-annex-check) | 타입 붙인 별표 칸의 시드 표본을 뽑아 원본 텍스트와 대조 |
| [`annex-fetch`](#analysis-annex-fetch) | 고정 말뭉치 별표 가운데 수집본에 없는 파일만 고정 링크에서 받기 |
| [`annex-ordinance-fines`](#analysis-annex-ordinance-fines) | 조례 본문과 별표에서 지방자치법 제34조의 상한(1,000만원)을 넘는 과태료(한글 숫자 포함) |
| [`annex-refs`](#analysis-annex-refs) | 공식 목록에 없는 별표와 서식 번호 인용 (F1) |
| [`annex-rules`](#analysis-annex-rules) | 별표의 일반기준·비고를 정해진 패턴으로 규칙 기록으로 읽고, 읽지 못한 문장도 표시 |
| [`annex-sanction-tables`](#analysis-annex-sanction-tables) | 과태료·과징금 부과기준과 행정처분기준 별표의 위반 행: 금액을 법률상 상한과, 인용 조문을 고정 말뭉치와 대조 |
| [`annex-tables`](#analysis-annex-tables) | 별표의 표에 타입 붙이기: 머리행, 행 키, 금액·비율·기간·범위·처분, 일반기준과 비고 |
| [`annex-text`](#analysis-annex-text) | 고정 말뭉치의 모든 별표를 원본 파일과 대응시켜 문단과 표를 읽기 |
| [`annot-evidence`](#analysis-annot-evidence) | 주석 저장소의 술어 구간에 독립 증거(그 조문을 인용하는 벌칙ㆍ과태료 규정, 명시된 무효, 캐시가 있으면 영문 표현)를 달고 라벨과의 관계를 냅니다 |
| [`annot-import`](#analysis-annot-import) | 양태 라벨 연구를 구간 키 주석 저장소로 가져옵니다. 라벨마다 고정 원문의 술어 구간에 붙이고, 못 찾은 줄은 사유와 함께 남깁니다 (NM1) |
| [`annot-irscore`](#analysis-annot-irscore) | 기존 sym 실행의 규범을 주석 저장소와 대조합니다. 라벨이 붙은 절마다 종류, 극성, 수범자, 수치를 비교하고 재실행 목록을 냅니다(초안 읽기 표, 모델 호출 없음). |
| [`annot-merge`](#analysis-annot-merge) | 주석 묶음에 대해 쓴 라벨을 합칩니다. 같은 모델과 다른 모델의 카파를 따로 내고, 등급, 대조 줄 이탈 경보, 최소 대립쌍 결과를 냅니다. 모델은 부르지 않습니다. |
| [`annot-packets`](#analysis-annot-packets) | 주석 저장소에서 눈가림 라벨링 묶음을 만듭니다. 무작위 일치도 표본, 정답을 아는 대조 줄, 힌트를 뺀 변형, 최소 대립쌍, 판정용 묶음이며 모델은 부르지 않습니다. |
| [`annot-readings`](#analysis-annot-readings) | 읽기 표를 주석 저장소와 대조합니다. 저장소의 모든 라벨에 행이 정확히 하나 있는지 확인하고, 검토 목록도 만듭니다. |
| [`annot-report`](#analysis-annot-report) | 주석 저장소의 라벨 비율을 표본 비율과 가중 비율로, 구간 추정과 함께 냅니다. 시행 여부와 부칙별로 나누고, 등급별 개수와 일치도를 함께 적습니다. |
| [`annot-rules`](#analysis-annot-rules) | 주석 저장소에서 결정 목록을 배웁니다. 남겨 둔 줄에서 채택한 규칙, 구간을 붙인 시험 정밀도, 적용 범위, 라벨러가 더 필요한 나머지를 냅니다. |
| [`base-vocab`](#analysis-base-vocab) | 말뭉치에서 기본 어휘로 가는 링크 |
| [`base-vocab-build`](#analysis-base-vocab-build) | 기본 어휘 파일 만들기 |
| [`cannot-study`](#analysis-cannot-study) | 법률의 '할 수 없다'를 추출해 어간 유형과 라벨 묶음을 만들고 시행 여부로 나누어 냄 (HS1) |
| [`cc-status`](#analysis-cc-status) | 조문참고자료의 헌법재판소 결정 표시를 조문별 표로 (XK3) |
| [`clauses`](#analysis-clauses) | 절 나누기와 조사 역할 후보 (Q1.2) |
| [`codes-build`](#analysis-codes-build) | 기본법 한 묶음의 IR을 Lean과 단위 기록으로 만들고, 선택하면 채택하고 lake로 빌드함 (F6.3) |
| [`codes-build-brief`](#analysis-codes-build-brief) | 기본법 한 묶음의 실행 디렉터리와 모델에 줄 지시문(시스템·과제 프롬프트, 어휘, 계보)을 만듦 (F6.4) |
| [`codes-build-check`](#analysis-codes-build-check) | 기본법 한 묶음의 IR 파일을 구문, 범위, 상호 참조, 어휘로 검사함 (F6.3) |
| [`codes-build-coverage`](#analysis-codes-build-coverage) | 채택된 IR이 기본법을 얼마나 덮는지 법 단위로 셈 (F6.3) |
| [`codes-build-init`](#analysis-codes-build-init) | 채택된 IR로 기본법의 빈 Lean 모듈(등록부, 검토표)을 씀 (F6.3) |
| [`codes-chunks`](#analysis-codes-chunks) | 여섯 기본법을 편·장·절 경계에서 끊어 조문 20개 안팎의 순서 있는 묶음으로 나누고 재개 가능한 state.json을 씀 (F6.5) |
| [`codes-free-all`](#analysis-codes-free-all) | 하네스 없는 실행의 덮음, 출처, 검사를 한 실행 디렉터리에 함께 만듦 (`FN3`, `FN4`, `FN5`) |
| [`codes-free-check`](#analysis-codes-free-check) | 하네스 없는 실행(파일 또는 Lake 프로젝트)을 컴파일하고 해석 사이의 관계를 뽑으며 충족 가능한 정리가 없는 파일에 표시함 (FN5) |
| [`codes-free-coverage`](#analysis-codes-free-coverage) | 하네스 없이 쓴 Lean 파일이 단위 목록의 어느 조·항·호를 덮는지(덮음, 그럴듯함, 빠짐)를 근거와 함께 냄 (FN3) |
| [`codes-free-join`](#analysis-codes-free-join) | 하네스 없는 쪽의 후보(관계, 노트의 검토 후보)와 하네스 쪽의 후보(IR 후보, 심사 판정)를 단위마다 합쳐 일치, 한쪽만, 충돌로 나눔. 후보 흐름용 findings.jsonl도 냄 (FN6) |
| [`codes-free-notes-check`](#analysis-codes-free-notes-check) | 하네스 없는 실행의 `NOTES` 파일을 `NOTES` 스키마와 `Lean` 소스에 맞춰 검사함 (FR2) |
| [`codes-free-postpass`](#analysis-codes-free-postpass) | 하네스 없는 실행의 결과를 모듈과 조마다 점검함: 증명되지 않은 해석, sorry와 공리, 노트가 말하는 개수·이름이 Lean 파일과 어긋나는 곳, 오래된 상호 참조, 덮지 못한 단위 (FN2) |
| [`codes-free-record`](#analysis-codes-free-record) | 하네스 없는 실행의 매니페스트에 넣을 출처 블록(모델, 프롬프트와 파일 해시, 도구 체인, 정리별 공리, 개수)을 만듦 (FN4) |
| [`codes-free-review`](#analysis-codes-free-review) | 하네스 없는 실행의 검토 기록(조마다 review.jsonl과 review_sheet.md)을 만듦 (FR3) |
| [`codes-free-vocab`](#analysis-codes-free-vocab) | 하네스 없는 실행의 모듈들이 함께 쓰는 어휘 후보(타입, 생성자, Reading 이름, 주체, 따옴표 용어)를 용어층에 연결해 냄 (FN8) |
| [`codes-judge-packets`](#analysis-codes-judge-packets) | 기본법 단위에서 층화 표본을 시드로 뽑아 눈가림 판정 묶음, 평가표, 심은 변형본을 만듦 (F6.6) |
| [`codes-judge-read`](#analysis-codes-judge-read) | 판정자가 쓴 판정 파일을 읽어 요약을 냄 (F6.6) |
| [`codes-record-check`](#analysis-codes-record-check) | 기본법 해석 기록(units.jsonl)을 schemas/codes_unit.v1.json에 맞춰 검증함 (F6.2) |
| [`codes-units`](#analysis-codes-units) | 여섯 기본법(헌법·민법·상법·형법·민사소송법·형사소송법)의 조·항·호·목을 핀 시점 그대로 나열하고 본문 해시, 삭제 표시, 부칙 시행 예정 표지를 붙임 (F6.1) |
| [`conflicts`](#analysis-conflicts) | 충돌 후보와 보고서 |
| [`decompose`](#analysis-decompose) | 문장을 절로 나누기 |
| [`ext-analyses`](#analysis-ext-analyses) | 행정규칙, 조례, 판례에 걸친 분석 |
| [`extract-rules`](#analysis-extract-rules) | 모델 없이 규칙으로 뽑을 수 있는 것을 추출: 벌칙, 위임, 대조 |
| [`foundation-measure`](#analysis-foundation-measure) | sym 답이 술어를 어떻게 이름 붙이는지 측정 (ADR 0004) |
| [`gosi-link`](#analysis-gosi-link) | 행정규칙을 이를 위임한 법령 조항에 연결 (Q3.1) |
| [`implicit-terms`](#analysis-implicit-terms) | 법령 간 암묵적 용어 링크 |
| [`interp-bai`](#analysis-interp-bai) | 감사원 사전컨설팅 의견이 인용하는 조문과 판단 후보 (E8) |
| [`interp-bodies`](#analysis-interp-bodies) | 해석기관과 인용 법령 소관부처의 대조 (E6) |
| [`interp-cases`](#analysis-interp-cases) | 개인정보 보호법 묶음과 시범 법령에 대해 공식 해석례를 시험 사례 후보로 정리 (E4) |
| [`interp-index`](#analysis-interp-index) | 해석례가 인용하는 조문을 단위 ID로 색인하고 건수를 셈 (E1) |
| [`interp-stale`](#analysis-interp-stale) | 해석 이후 조문이 바뀌었거나 법령이 개정된 해석례 후보 (E5) |
| [`interp-vs-findings`](#analysis-interp-vs-findings) | 검토 후보가 해석례가 있는 규정에 놓이는지 확인 (E2) |
| [`interp-vs-questions`](#analysis-interp-vs-questions) | 검토 시트의 열린 질문마다 관련 있는 해석례 후보를 찾음 (E3) |
| [`ir-prompt-trial`](#analysis-ir-prompt-trial) | 라벨이 붙은 표본으로 sym 프롬프트 판을 시험합니다. 대상 절, 시드를 고정한 조문 목록, 요청 묶음을 만들고 답 파일을 채점합니다(모델 호출 없음). |
| [`law-dates`](#analysis-law-dates) | 고정 스냅샷의 날짜 표와 날짜 기반 질의 (Q1.1) |
| [`legal-checks`](#analysis-legal-checks) | 법령 특유의 구조와 점검 |
| [`modal-study`](#analysis-modal-study) | 하네스의 모든 양태(금지, 불가, 의무, 허용, 부정, 간주, 추정, 서술)의 절 끝 술어를 동사별로 묶고, 층화 표본과 라벨링용 묶음, 양태별 열린 코딩 표본을 만듦 (HS3) |
| [`modality-diff`](#analysis-modality-diff) | 두 기록 사이에서 달라진 양태 분류를 건수, 예시, 시드 표본과 함께 냄 (NM3) |
| [`modality-score`](#analysis-modality-score) | 글자 범위로 식별한 라벨 저장소에 대해 분류별 양태 판정기의 정밀도와 재현율을 라벨 등급별로 냄 (NM3) |
| [`modality-snapshot`](#analysis-modality-snapshot) | 고정한 legalize-kr 본문의 모든 절에 양태 판정기가 붙이는 분류를 기록함 (NM3) |
| [`numeric-ranges`](#analysis-numeric-ranges) | 대통령령·규칙의 수치가 위임 조문의 범위 안에 있는지 보고, 개념별 수치 분포를 시행 여부로 나누어 냄 (XK11+XK13) |
| [`numeric-ranges-sample`](#analysis-numeric-ranges-sample) | 수치 범위 실행에서 분류별 30건을 시드로 뽑아 독립 판정자에게 넘길 표본을 만듦 (XK11+XK13) |
| [`official-aliases`](#analysis-official-aliases) | 공식 법령 약칭 사전을 만들고 그래프의 인용과 대조 (C1) |
| [`official-amend-stats`](#analysis-official-amend-stats) | 법령·부처·연도별 개정 통계 |
| [`official-amendment-content`](#analysis-official-amendment-content) | 법령별 최근 개정 신구조문 대비 분류(문구·번호·실질) |
| [`official-annex-sanctions`](#analysis-official-annex-sanctions) | 별표(과태료·처분 기준)로 제재되는 것으로 보이는 의무 조문 |
| [`official-annex-stats`](#analysis-official-annex-stats) | 규정별 별표와 서식 수 |
| [`official-article-dates`](#analysis-official-article-dates) | 조문별 시행일과 시행 예정 버전이 바꾸는 조문 |
| [`official-batch-corpus`](#analysis-official-batch-corpus) | 제출한 배치가 쓴 말뭉치 버전과 고정 버전 비교 |
| [`official-citation-marks`](#analysis-official-citation-marks) | 위임 답변이 인용으로 표시한 법령과 그래프 인용의 비교 |
| [`official-constitutional`](#analysis-official-constitutional) | 개정이 인용한 헌법불합치·위헌 결정과 결정에서 공포까지의 기간 |
| [`official-cross-ministry`](#analysis-official-cross-ministry) | 한 부처에서 다른 부처로 가는 위임 |
| [`official-definitions`](#analysis-official-definitions) | 법령용어사전의 정의 대비 우리 정의어 추출의 재현율 (D1) |
| [`official-delegation-agreement`](#analysis-official-delegation-agreement) | 위임 유형별로 법제처 목록과 그래프의 일치도 비교 |
| [`official-delegation-depth`](#analysis-official-delegation-depth) | 위임 사슬의 깊이와 팬아웃 |
| [`official-delegation-lag`](#analysis-official-delegation-lag) | 위임 조문이 생기거나 바뀐 뒤 하위 규정이 마련되기까지의 기간 |
| [`official-deleted-refs`](#analysis-official-deleted-refs) | 폐지·삭제된 대상에 대한 인용과 날짜 |
| [`official-english-lag`](#analysis-official-english-lag) | 영문본이 한글 본문보다 뒤처진 정도 |
| [`official-everyday-terms`](#analysis-official-everyday-terms) | 일상용어와 연결된 법령용어의 동의어 색인 (D6) |
| [`official-hierarchy`](#analysis-official-hierarchy) | 우리 상위법 연결과 법제처 체계도의 비교, 상위법 없는 법령 |
| [`official-history-stats`](#analysis-official-history-stats) | 모든 버전의 개정 이력 통계(조문 생존, 제정 직후 개정, 벌칙 변경, 복잡도) |
| [`official-homonyms`](#analysis-official-homonyms) | 공식 정의에서 뜻이 다를 수 있는 동음이의 용어 (D4) |
| [`official-lex-specialis`](#analysis-official-lex-specialis) | 특별법과 일반법의 쌍과 그 근거 |
| [`official-list-topics`](#analysis-official-list-topics) | 본문 없이 목록만 수집한 해석례의 제목 주제 통계 |
| [`official-local-coverage`](#analysis-official-local-coverage) | 조례에 위임하는 법령 조문별 자치법규가 연결된 지자체 수 |
| [`official-notice-delegation`](#analysis-official-notice-delegation) | 행정규칙(고시) 위임이 admrule-kr에 연결되는 정도 |
| [`official-oldnew-agreement`](#analysis-official-oldnew-agreement) | 우리 이력 차이와 법제처 신구조문 대비표의 일치도 |
| [`official-ordinance-basis`](#analysis-official-ordinance-basis) | 법령 근거가 보이지 않는 의무·벌칙 조례 조문 |
| [`official-ordinance-delegation`](#analysis-official-ordinance-delegation) | 법령 조문과 법제처가 연결한 조례 조문을 조례 본문과 대조 |
| [`official-ordinance-deviation`](#analysis-official-ordinance-deviation) | 같은 이름 조례의 숫자를 지자체 간 비교한 편차 |
| [`official-ordinance-reasons`](#analysis-official-ordinance-reasons) | 자치법규 제개정 이유의 규칙 기반 분류 |
| [`official-outside-definitions`](#analysis-official-outside-definitions) | 해당 법령에는 정의가 없고 다른 법령에만 정의된 용어 (D3) |
| [`official-parallel-articles`](#analysis-official-parallel-articles) | 한영 대응 조문, 대응률, 명명용 용어집 후보 |
| [`official-redelegation`](#analysis-official-redelegation) | 법률은 시행령까지만 정하고 시행령이 다시 위임하는 조문 |
| [`official-relation-types`](#analysis-official-relation-types) | 법령 간 관계 유형과 인용 그래프 비교 |
| [`official-renames`](#analysis-official-renames) | 법령의 옛 제명을 아직 인용하는 곳 (C2) |
| [`official-renumbering`](#analysis-official-renumbering) | 이동된 조문의 옛 번호를 그대로 인용하는 곳 |
| [`official-repealed`](#analysis-official-repealed) | 현행 법령 목록에 없는 고정 법령의 사유와 날짜 |
| [`official-review-deadline`](#analysis-official-review-deadline) | 행정규칙 재검토기한 조항(주기형·고정형)과 기한이 지난 규칙 |
| [`official-rule-amendments`](#analysis-official-rule-amendments) | 행정규칙의 최근 개정 신구조문 대비 분류(일부 데이터) |
| [`official-rule-owners`](#analysis-official-rule-owners) | 행정규칙의 소관부처와 담당부서 |
| [`official-rule-pins`](#analysis-official-rule-pins) | 목록보다 오래된 행정규칙·자치법규 고정본 |
| [`official-term-conflicts`](#analysis-official-term-conflicts) | 법령용어사전에서 정의가 서로 다른 용어 (D2) |
| [`official-term-scope`](#analysis-official-term-scope) | 정의 범위 밖에서 쓰인 정의어(공식 용어-조문 연결 대비) |
| [`official-term-translations`](#analysis-official-term-translations) | 같은 법령용어의 영문본 간 번역 차이 |
| [`official-unknown-words`](#analysis-official-unknown-words) | 법령에 없는 단어가 공식 법령용어인지 일상용어인지 분류 (D5) |
| [`open-texture`](#analysis-open-texture) | 개방적 구조(open texture) 목록 |
| [`predicates`](#analysis-predicates) | 절 끝 술어와 행위 계열 |
| [`prefilter`](#analysis-prefilter) | 고정 말뭉치에 대한 규칙 경로 (T0 사전 필터) |
| [`q5-compare`](#analysis-q5-compare) | 말뭉치 전체에서 sym 답 비교 (Q5) |
| [`q5-corpus`](#analysis-q5-corpus) | Q5를 위한 말뭉치 측정 |
| [`quantities`](#analysis-quantities) | sym 답의 숫자를 유형 있는 값으로 (N1.1) |
| [`quantity-anchor`](#analysis-quantity-anchor) | 조문의 숫자와 IR·Lean의 숫자를 단위별·법령별로 맞대어 봄 (XK6 1단계) |
| [`reader-bundle`](#analysis-reader-bundle) | 조문 읽기 묶음: 준용 대상, 용어, 위임 사슬, 부칙, 결정 (RE1) |
| [`reader-impact`](#analysis-reader-impact) | 개정 영향 색인: 조문마다 무엇이 어느 깊이까지 의존하는지 (RE3) |
| [`reader-lint`](#analysis-reader-lint) | 초안 점검: 붙여 넣은 초안의 복잡도, 문체, 약칭, 위임 범위, 인용 (RE5) |
| [`reader-obligations`](#analysis-reader-obligations) | 주체별 의무 시트: 신고, 기한, 서식, 벌칙 (RE2) |
| [`reader-similar`](#analysis-reader-similar) | 비슷한 조항 찾기: 가장 가까운 상투 문구 군집 구성원과 군집의 다수 문언 (RE4) |
| [`signal-validation`](#analysis-signal-validation) | 검토 신호(복잡도·포괄위임·관용구 이탈·깨진 인용·용어 충돌)가 외부 증거(해석례·개정·결정)와 맞는지 순위상관과 리프트로 측정 (N8) |
| [`structure-baseline`](#analysis-structure-baseline) | 본문·항을 규칙(Kiwi 절 분리)으로 조건·예외·효과·종결 유형으로 나누어 IR 규범 필드와 단위별로 맞대고, 선택 재실행 후보를 냄 (XK8) |
| [`survey-abbrev`](#analysis-survey-abbrev) | 정의된 용어와 약칭의 일관성 검토 후보 (PA4) |
| [`survey-bodies`](#analysis-survey-bodies) | 법령이 만든 기구의 목록, 이를 인용하는 곳, 비슷한 이름 (PA9) |
| [`survey-boilerplate`](#analysis-survey-boilerplate) | 상투 문구 군집(shingle과 MinHash), 벗어난 문구, 주의 의무 단서가 없는 양벌규정 (PA6) |
| [`survey-complexity`](#analysis-survey-complexity) | 법령, 부처, 연도별 조문 복잡도 지표와 종합 점수 (PA2) |
| [`survey-delegation-scope`](#analysis-survey-delegation-scope) | 위임의 범위 유형: 명시, 일부, 포괄, 절차 (PA7) |
| [`survey-holders`](#analysis-survey-holders) | 인접 항·조문 사이에서 권리·의무 주체가 달라지는 곳(국민/누구든지, 형사피고인/형사피의자) 검토 후보 (FN7) |
| [`survey-legal-checks`](#analysis-survey-legal-checks) | 그래프 실행에 대한 03d 단계: 기간, 간주, 준용, 경과 규정, 법원 주석 (PA8의 입력) |
| [`survey-network`](#analysis-survey-network) | 법령과 조문 네트워크: 연결 정도, PageRank, k-core, 매개 중심성, 공동체, 읽기 부담 (PA1) |
| [`survey-penalty`](#analysis-survey-penalty) | 벌칙 기록의 비례성. 잠정이며 비율표는 소유자가 확인해야 합니다 (PA5) |
| [`survey-procedure-periods`](#analysis-survey-procedure-periods) | 같은 절차인데 기간이 다른 경우를 절차 명사별로, 벗어난 값과 함께 (PA8) |
| [`survey-style`](#analysis-survey-style) | 근거 있는 규칙표로 본 법령과 부처별 쉬운 법령 문체 규칙 적중 수 (PA3) |
| [`sym-analyze`](#analysis-sym-analyze) | 복구한 sym 실행의 낱말, 인용, 폐포, 근거 분석 (Q2) |
| [`tax-chain`](#analysis-tax-chain) | 시범 세법의 세액 계산 사슬: 수량 노드, 연산·위임·인용·덧씌움 간선, 정확한 세율표, 검토 후보 점검 (TX1, TX2) |
| [`tax-lean-spec`](#analysis-tax-lean-spec) | 소득세법 제55조 세율표의 Lean 상수를 말뭉치 본문에서 생성하거나 대조 (TX3) |
| [`tax-ops`](#analysis-tax-ops) | 시범 세법과 관련 법령의 산술 표현 형태, 범위 집계, 독립 판정용 표본 (TX0) |
| [`temporal`](#analysis-temporal) | 개정 이력을 따르는 시간축 (전체 이력 필요) |
| [`term-clusters`](#analysis-term-clusters) | 빈출 용어와 군집 |
| [`term-types`](#analysis-term-types) | 규칙 기반 용어 유형 |
| [`terms-apply`](#analysis-terms-apply) | 용어 관계: 조사 실행의 후보에 결과 열(설명됨, 잠정, 열린 관계, 관계 없음)을 더함. 어떤 후보도 버리지 않음 |
| [`terms-build`](#analysis-terms-build) | 용어 관계: 데이터 파일(vocab/terms)을 고정된 그래프에 맞춰 점검하고, 근거 경로가 있는 폐포를 만들어 용어 실행으로 씀 |
| [`terms-check`](#analysis-terms-check) | 용어 관계: 용어 실행의 일관성 점검 C0-C8(엄격한 부분집합 순환, 서로소와 부분집합 충돌, 범위, 출처, 해석). 충돌이 있으면 종료 코드 1 |
| [`terms-lean`](#analysis-terms-lean) | 용어 관계: Lean 모듈 Lawlean.Terms 생성(관계는 상태별 가정 묶음, 이견이 있는 해석은 별도 명제). 원하면 빌드까지 실행 |
| [`terms-status`](#analysis-terms-status) | 용어 관계: 유형과 상태별 개수, 열린 관계, 작업 목록의 앞부분 |
| [`terms-treaty-lean`](#analysis-terms-treaty-lean) | 조약 확장: 조약 확장 실행에서 Lean 모듈 Lawlean.Treaty 생성(조약 조항은 해석할 단위, 기록마다 holdsByTreaty와 판정, 국내법적 효력은 열린 가설). 원하면 빌드까지 실행 |
| [`translation-status`](#analysis-translation-status) | 단위별 번역 상태(유형 있음, 구조만, 불투명, 미분할, 건너뜀)와 숫자 정합 범위 (XK9) |
| [`treaty-implementation`](#analysis-treaty-implementation) | 조약을 이행하는 법령의 연결표 (G2) |
| [`treaty-refs`](#analysis-treaty-refs) | 법령에 인용된 조약명과 조문을 law.go.kr 조약 기록에 대조 (G1) |
| [`unit-cycles`](#analysis-unit-cycles) | 조문 및 단위 수준의 순환 |
| [`verbs`](#analysis-verbs) | 법률 동사 어휘 후보 (Q1.3) |

### `analysis adr-measure` { #analysis-adr-measure }

설계 결정 기록(ADR)에 인용한 측정값 (Q3.2)

종류: 도구 (명령 하나 뒤의 스크립트); 자원 등급: `cpu`

<a href="../command-flow/#analysis.adr-measure">명령 흐름</a>

**예시**

```bash
lawlean-cli analysis adr-measure
```

| 옵션 | 타입 | 기본값 | 필수 | 값 | 설명 |
|---|---|---|---|---|---|
| `--statutes` | `path` |  |  | 자유 입력 (path) | 법령 본문이 든 디렉터리 또는 실행. |
| `--job` (공통) | `boolean` |  |  | 켜고 끄는 스위치 | 여기서 실행하지 않고 데몬의 대기열에 올립니다. |
| `--params-file` (공통) | `path` |  |  | 자유 입력 (path) | 옵션을 이 JSON 파일에서 읽습니다. 옵션 이름을 키로 하는 객체이며, 데몬 작업의 params와 같은 키를 씁니다. 명령줄에 준 플래그가 파일보다 우선합니다. |
| `--print-params` (공통) | `boolean` |  |  | 켜고 끄는 스위치 | 실제로 적용될 옵션을 --params-file 형식의 JSON으로 출력하고, 실행하지 않고 끝냅니다. |
| `--print-run-id` (공통) | `boolean` |  |  | 켜고 끄는 스위치 | 표준 출력에는 새 실행 id만 쓰고, 진행 상황과 로그는 모두 표준 오류로 보냅니다 (셸 스크립트에서 `RUN=$(lawlean-cli ... --print-run-id)`). 명령이 실패하면 0이 아닌 값으로 끝납니다. |
| `--host` (공통) | `string` |  |  | `hosts`에서 | 모델 서버 주소. 비우면 설정된 주소를 씁니다. |
| `--allow-commit-mismatch` (공통) | `boolean` |  |  | 켜고 끄는 스위치 | --host와 함께 쓰며, 이 체크아웃과 호스트의 커밋이 달라도 올립니다. 쓰지 않으면 두 커밋을 보여 주고 멈춥니다. |

### `analysis analyses` { #analysis-analyses }

그래프에 대한 규칙 기반 분석

종류: 단계 (manifest가 있는 실행을 만듦); 자원 등급: `cpu`

<a href="../command-flow/#analysis.analyses">명령 흐름</a>

그래프에 대한 규칙 기반 분석. 앞선 실행의 산출물을 읽습니다: `edges`, `law_graph`, `laws`, `term_uses`, `terms`, `units` (--input-run으로 다른 실행을 지정하지 않으면 해당 산출 단계의 현재 실행). 쓰는 산출물: `analysis`.

**예시**

```bash
lawlean-cli analysis analyses
lawlean-cli analysis analyses --job
```

| 옵션 | 타입 | 기본값 | 필수 | 값 | 설명 |
|---|---|---|---|---|---|
| `--today` | `string` |  |  | 자유 입력 (date) | YYYY-MM-DD. 기본: 말뭉치 고정일 |
| `--verbose` (공통) | `integer` |  |  | 자유 입력 (number) | 더 자세히 출력합니다. |
| `--quiet` (공통) | `boolean` |  |  | 켜고 끄는 스위치 | 경고와 오류만 출력합니다. |
| `--note` | `string` |  |  | 자유 입력 (text) | 실행 매니페스트에 기록할 자유 형식 메모. |
| `--supersedes` | `string` |  |  | 자유 입력 (text) | 이 실행이 대체하는 실행의 id입니다. 매니페스트에 기록합니다. |
| `--input-run` (반복 가능) (공통) | `string` |  |  | `runs`에서 | 해당 산출 단계의 현재 실행 대신 이 실행의 산출물을 입력으로 씁니다. 여러 개면 반복. |
| `--preset` (공통) | `string` |  |  | `presets`에서 | 저장해 둔 이 매개변수 묶음에서 시작합니다. |
| `--job` (공통) | `boolean` |  |  | 켜고 끄는 스위치 | 여기서 실행하지 않고 데몬의 대기열에 올립니다. |
| `--params-file` (공통) | `path` |  |  | 자유 입력 (path) | 옵션을 이 JSON 파일에서 읽습니다. 옵션 이름을 키로 하는 객체이며, 데몬 작업의 params와 같은 키를 씁니다. 명령줄에 준 플래그가 파일보다 우선합니다. |
| `--print-params` (공통) | `boolean` |  |  | 켜고 끄는 스위치 | 실제로 적용될 옵션을 --params-file 형식의 JSON으로 출력하고, 실행하지 않고 끝냅니다. |
| `--print-run-id` (공통) | `boolean` |  |  | 켜고 끄는 스위치 | 표준 출력에는 새 실행 id만 쓰고, 진행 상황과 로그는 모두 표준 오류로 보냅니다 (셸 스크립트에서 `RUN=$(lawlean-cli ... --print-run-id)`). 명령이 실패하면 0이 아닌 값으로 끝납니다. |
| `--host` (공통) | `string` |  |  | `hosts`에서 | 모델 서버 주소. 비우면 설정된 주소를 씁니다. |
| `--allow-commit-mismatch` (공통) | `boolean` |  |  | 켜고 끄는 스위치 | --host와 함께 쓰며, 이 체크아웃과 호스트의 커밋이 달라도 올립니다. 쓰지 않으면 두 커밋을 보여 주고 멈춥니다. |

### `analysis annex-calc` { #analysis-annex-calc }

별표의 표와 일반기준으로 질의에 값, 범위 또는 거절 이유를 답하기

종류: 단계 (manifest가 있는 실행을 만듦); 자원 등급: `cpu`

<a href="../command-flow/#analysis.annex-calc">명령 흐름</a>

별표의 표와 일반기준으로 질의에 값, 범위 또는 거절 이유를 답하기. 앞선 실행의 산출물을 읽습니다: `annex_tables` (--input-run으로 다른 실행을 지정하지 않으면 해당 산출 단계의 현재 실행). 쓰는 산출물: `annex_calc`.

**예시**

```bash
lawlean-cli analysis annex-calc
lawlean-cli analysis annex-calc --job
```

| 옵션 | 타입 | 기본값 | 필수 | 값 | 설명 |
|---|---|---|---|---|---|
| `--queries` | `string` |  |  | 자유 입력 (text) | 별표의 표로 답할 질의 파일(JSON lines)입니다. 없으면 칸을 세기만 합니다. |
| `--laws` (반복 가능) | `string` |  |  | `laws`에서; `@파일` 가능 | 이 법령만 봅니다 (uid 또는 제명). |
| `--sample` | `integer` |  |  | 자유 입력 (number) | 직접 판정할 표본으로 분류마다 sample.jsonl에 쓰는 행 수입니다(기본값 30). |
| `--input-run` (반복 가능) (공통) | `string` |  |  | `runs`에서 | 해당 산출 단계의 현재 실행 대신 이 실행의 산출물을 입력으로 씁니다. 여러 개면 반복. |
| `--preset` (공통) | `string` |  |  | `presets`에서 | 저장해 둔 이 매개변수 묶음에서 시작합니다. |
| `--job` (공통) | `boolean` |  |  | 켜고 끄는 스위치 | 여기서 실행하지 않고 데몬의 대기열에 올립니다. |
| `--params-file` (공통) | `path` |  |  | 자유 입력 (path) | 옵션을 이 JSON 파일에서 읽습니다. 옵션 이름을 키로 하는 객체이며, 데몬 작업의 params와 같은 키를 씁니다. 명령줄에 준 플래그가 파일보다 우선합니다. |
| `--print-params` (공통) | `boolean` |  |  | 켜고 끄는 스위치 | 실제로 적용될 옵션을 --params-file 형식의 JSON으로 출력하고, 실행하지 않고 끝냅니다. |
| `--print-run-id` (공통) | `boolean` |  |  | 켜고 끄는 스위치 | 표준 출력에는 새 실행 id만 쓰고, 진행 상황과 로그는 모두 표준 오류로 보냅니다 (셸 스크립트에서 `RUN=$(lawlean-cli ... --print-run-id)`). 명령이 실패하면 0이 아닌 값으로 끝납니다. |
| `--host` (공통) | `string` |  |  | `hosts`에서 | 모델 서버 주소. 비우면 설정된 주소를 씁니다. |
| `--allow-commit-mismatch` (공통) | `boolean` |  |  | 켜고 끄는 스위치 | --host와 함께 쓰며, 이 체크아웃과 호스트의 커밋이 달라도 올립니다. 쓰지 않으면 두 커밋을 보여 주고 멈춥니다. |

### `analysis annex-ceilings` { #analysis-annex-ceilings }

별표의 일반기준이 조문으로만 가리키는 법정 상한을 근거 문장과 함께 조문에서 읽기

종류: 단계 (manifest가 있는 실행을 만듦); 자원 등급: `cpu`

<a href="../command-flow/#analysis.annex-ceilings">명령 흐름</a>

별표의 일반기준이 조문으로만 가리키는 법정 상한을 근거 문장과 함께 조문에서 읽기. 앞선 실행의 산출물을 읽습니다: `annex_rules`, `annex_tables`, `laws`, `units` (--input-run으로 다른 실행을 지정하지 않으면 해당 산출 단계의 현재 실행). 쓰는 산출물: `annex_ceilings`.

**예시**

```bash
lawlean-cli analysis annex-ceilings
lawlean-cli analysis annex-ceilings --job
```

| 옵션 | 타입 | 기본값 | 필수 | 값 | 설명 |
|---|---|---|---|---|---|
| `--laws` (반복 가능) | `string` |  |  | `laws`에서; `@파일` 가능 | 이 법령만 봅니다 (uid 또는 제명). |
| `--sample` | `integer` |  |  | 자유 입력 (number) | 직접 판정할 표본으로 분류마다 sample.jsonl에 쓰는 행 수입니다(기본값 30). |
| `--input-run` (반복 가능) (공통) | `string` |  |  | `runs`에서 | 해당 산출 단계의 현재 실행 대신 이 실행의 산출물을 입력으로 씁니다. 여러 개면 반복. |
| `--preset` (공통) | `string` |  |  | `presets`에서 | 저장해 둔 이 매개변수 묶음에서 시작합니다. |
| `--job` (공통) | `boolean` |  |  | 켜고 끄는 스위치 | 여기서 실행하지 않고 데몬의 대기열에 올립니다. |
| `--params-file` (공통) | `path` |  |  | 자유 입력 (path) | 옵션을 이 JSON 파일에서 읽습니다. 옵션 이름을 키로 하는 객체이며, 데몬 작업의 params와 같은 키를 씁니다. 명령줄에 준 플래그가 파일보다 우선합니다. |
| `--print-params` (공통) | `boolean` |  |  | 켜고 끄는 스위치 | 실제로 적용될 옵션을 --params-file 형식의 JSON으로 출력하고, 실행하지 않고 끝냅니다. |
| `--print-run-id` (공통) | `boolean` |  |  | 켜고 끄는 스위치 | 표준 출력에는 새 실행 id만 쓰고, 진행 상황과 로그는 모두 표준 오류로 보냅니다 (셸 스크립트에서 `RUN=$(lawlean-cli ... --print-run-id)`). 명령이 실패하면 0이 아닌 값으로 끝납니다. |
| `--host` (공통) | `string` |  |  | `hosts`에서 | 모델 서버 주소. 비우면 설정된 주소를 씁니다. |
| `--allow-commit-mismatch` (공통) | `boolean` |  |  | 켜고 끄는 스위치 | --host와 함께 쓰며, 이 체크아웃과 호스트의 커밋이 달라도 올립니다. 쓰지 않으면 두 커밋을 보여 주고 멈춥니다. |

### `analysis annex-check` { #analysis-annex-check }

타입 붙인 별표 칸의 시드 표본을 뽑아 원본 텍스트와 대조

종류: 단계 (manifest가 있는 실행을 만듦); 자원 등급: `cpu`

<a href="../command-flow/#analysis.annex-check">명령 흐름</a>

타입 붙인 별표 칸의 시드 표본을 뽑아 원본 텍스트와 대조. 앞선 실행의 산출물을 읽습니다: `annex_tables` (--input-run으로 다른 실행을 지정하지 않으면 해당 산출 단계의 현재 실행). 쓰는 산출물: `annex_check`.

**예시**

```bash
lawlean-cli analysis annex-check
lawlean-cli analysis annex-check --job
```

| 옵션 | 타입 | 기본값 | 필수 | 값 | 설명 |
|---|---|---|---|---|---|
| `--files` | `string` |  |  | 자유 입력 (text) | 수집한 별표 파일의 디렉터리입니다. 기본값은 <법제처 캐시>/files입니다. |
| `--annexes` | `integer` |  |  | 자유 입력 (number) | 표본으로 뽑을 별표 수입니다(기본값 60). |
| `--cells` | `integer` |  |  | 자유 입력 (number) | 표본 별표마다 뽑을 타입 붙은 값 칸 수입니다(기본값 5). |
| `--input-run` (반복 가능) (공통) | `string` |  |  | `runs`에서 | 해당 산출 단계의 현재 실행 대신 이 실행의 산출물을 입력으로 씁니다. 여러 개면 반복. |
| `--preset` (공통) | `string` |  |  | `presets`에서 | 저장해 둔 이 매개변수 묶음에서 시작합니다. |
| `--job` (공통) | `boolean` |  |  | 켜고 끄는 스위치 | 여기서 실행하지 않고 데몬의 대기열에 올립니다. |
| `--params-file` (공통) | `path` |  |  | 자유 입력 (path) | 옵션을 이 JSON 파일에서 읽습니다. 옵션 이름을 키로 하는 객체이며, 데몬 작업의 params와 같은 키를 씁니다. 명령줄에 준 플래그가 파일보다 우선합니다. |
| `--print-params` (공통) | `boolean` |  |  | 켜고 끄는 스위치 | 실제로 적용될 옵션을 --params-file 형식의 JSON으로 출력하고, 실행하지 않고 끝냅니다. |
| `--print-run-id` (공통) | `boolean` |  |  | 켜고 끄는 스위치 | 표준 출력에는 새 실행 id만 쓰고, 진행 상황과 로그는 모두 표준 오류로 보냅니다 (셸 스크립트에서 `RUN=$(lawlean-cli ... --print-run-id)`). 명령이 실패하면 0이 아닌 값으로 끝납니다. |
| `--host` (공통) | `string` |  |  | `hosts`에서 | 모델 서버 주소. 비우면 설정된 주소를 씁니다. |
| `--allow-commit-mismatch` (공통) | `boolean` |  |  | 켜고 끄는 스위치 | --host와 함께 쓰며, 이 체크아웃과 호스트의 커밋이 달라도 올립니다. 쓰지 않으면 두 커밋을 보여 주고 멈춥니다. |

### `analysis annex-fetch` { #analysis-annex-fetch }

고정 말뭉치 별표 가운데 수집본에 없는 파일만 고정 링크에서 받기

종류: 단계 (manifest가 있는 실행을 만듦); 자원 등급: `io`

<a href="../command-flow/#analysis.annex-fetch">명령 흐름</a>

고정 말뭉치 별표 가운데 수집본에 없는 파일만 고정 링크에서 받기. 쓰는 산출물: `annex_fetch`.

**예시**

```bash
lawlean-cli analysis annex-fetch
lawlean-cli analysis annex-fetch --job
```

| 옵션 | 타입 | 기본값 | 필수 | 값 | 설명 |
|---|---|---|---|---|---|
| `--dry-run` | `boolean` |  |  | 켜고 끄는 스위치 | 없는 파일 수만 세고 요청하지 않습니다. |
| `--include-deleted` | `boolean` |  |  | 켜고 끄는 스위치 | 고정 제목이 삭제라고 하는 별표의 파일도 받습니다. |
| `--retry-failed` | `boolean` |  |  | 켜고 끄는 스위치 | 영구 원인으로 실패한 항목을 다시 요청합니다. |
| `--workers` | `integer` |  |  | 자유 입력 (number) | 내려받기 작업자 수(1 또는 2)입니다. |
| `--gap` | `number` |  |  | 자유 입력 (number) | 작업자마다 내려받기 사이에 쉬는 시간(0.5초 이상)입니다. |
| `--limit` | `integer` |  |  | 자유 입력 (number) | 요청이 이 수에 이르면 멈춥니다(0: 전부). |
| `--retries` | `integer` |  |  | 자유 입력 (number) | 실패한 요청을 몇 번 다시 시도할지. |
| `--preset` (공통) | `string` |  |  | `presets`에서 | 저장해 둔 이 매개변수 묶음에서 시작합니다. |
| `--job` (공통) | `boolean` |  |  | 켜고 끄는 스위치 | 여기서 실행하지 않고 데몬의 대기열에 올립니다. |
| `--params-file` (공통) | `path` |  |  | 자유 입력 (path) | 옵션을 이 JSON 파일에서 읽습니다. 옵션 이름을 키로 하는 객체이며, 데몬 작업의 params와 같은 키를 씁니다. 명령줄에 준 플래그가 파일보다 우선합니다. |
| `--print-params` (공통) | `boolean` |  |  | 켜고 끄는 스위치 | 실제로 적용될 옵션을 --params-file 형식의 JSON으로 출력하고, 실행하지 않고 끝냅니다. |
| `--print-run-id` (공통) | `boolean` |  |  | 켜고 끄는 스위치 | 표준 출력에는 새 실행 id만 쓰고, 진행 상황과 로그는 모두 표준 오류로 보냅니다 (셸 스크립트에서 `RUN=$(lawlean-cli ... --print-run-id)`). 명령이 실패하면 0이 아닌 값으로 끝납니다. |
| `--host` (공통) | `string` |  |  | `hosts`에서 | 모델 서버 주소. 비우면 설정된 주소를 씁니다. |
| `--allow-commit-mismatch` (공통) | `boolean` |  |  | 켜고 끄는 스위치 | --host와 함께 쓰며, 이 체크아웃과 호스트의 커밋이 달라도 올립니다. 쓰지 않으면 두 커밋을 보여 주고 멈춥니다. |

### `analysis annex-ordinance-fines` { #analysis-annex-ordinance-fines }

조례 본문과 별표에서 지방자치법 제34조의 상한(1,000만원)을 넘는 과태료(한글 숫자 포함)

종류: 단계 (manifest가 있는 실행을 만듦); 자원 등급: `cpu`

<a href="../command-flow/#analysis.annex-ordinance-fines">명령 흐름</a>

조례 본문과 별표에서 지방자치법 제34조의 상한(1,000만원)을 넘는 과태료(한글 숫자 포함). 앞선 실행의 산출물을 읽습니다: `docs_ordinance`, `laws`, `units_ordinance` (--input-run으로 다른 실행을 지정하지 않으면 해당 산출 단계의 현재 실행). 쓰는 산출물: `annex_ordinance_fines`.

**예시**

```bash
lawlean-cli analysis annex-ordinance-fines
lawlean-cli analysis annex-ordinance-fines --job
```

| 옵션 | 타입 | 기본값 | 필수 | 값 | 설명 |
|---|---|---|---|---|---|
| `--files` | `string` |  |  | 자유 입력 (text) | 수집한 별표 파일의 디렉터리입니다. 기본값은 <법제처 캐시>/files입니다. |
| `--cap` | `integer` |  |  | 자유 입력 (number) | 상한(원). 기본값은 10,000,000원(지방자치법 제34조)입니다. |
| `--laws` (반복 가능) | `string` |  |  | `laws`에서; `@파일` 가능 | 이 법령만 봅니다 (uid 또는 제명). |
| `--sample` | `integer` |  |  | 자유 입력 (number) | 직접 판정할 표본으로 분류마다 sample.jsonl에 쓰는 행 수입니다(기본값 30). |
| `--snapshot` | `string` |  |  | 자유 입력 (path) | 이전 실행이 기록한 캐시 파일만 읽습니다(실행 ID, 디렉터리 또는 파일). |
| `--input-run` (반복 가능) (공통) | `string` |  |  | `runs`에서 | 해당 산출 단계의 현재 실행 대신 이 실행의 산출물을 입력으로 씁니다. 여러 개면 반복. |
| `--preset` (공통) | `string` |  |  | `presets`에서 | 저장해 둔 이 매개변수 묶음에서 시작합니다. |
| `--job` (공통) | `boolean` |  |  | 켜고 끄는 스위치 | 여기서 실행하지 않고 데몬의 대기열에 올립니다. |
| `--params-file` (공통) | `path` |  |  | 자유 입력 (path) | 옵션을 이 JSON 파일에서 읽습니다. 옵션 이름을 키로 하는 객체이며, 데몬 작업의 params와 같은 키를 씁니다. 명령줄에 준 플래그가 파일보다 우선합니다. |
| `--print-params` (공통) | `boolean` |  |  | 켜고 끄는 스위치 | 실제로 적용될 옵션을 --params-file 형식의 JSON으로 출력하고, 실행하지 않고 끝냅니다. |
| `--print-run-id` (공통) | `boolean` |  |  | 켜고 끄는 스위치 | 표준 출력에는 새 실행 id만 쓰고, 진행 상황과 로그는 모두 표준 오류로 보냅니다 (셸 스크립트에서 `RUN=$(lawlean-cli ... --print-run-id)`). 명령이 실패하면 0이 아닌 값으로 끝납니다. |
| `--host` (공통) | `string` |  |  | `hosts`에서 | 모델 서버 주소. 비우면 설정된 주소를 씁니다. |
| `--allow-commit-mismatch` (공통) | `boolean` |  |  | 켜고 끄는 스위치 | --host와 함께 쓰며, 이 체크아웃과 호스트의 커밋이 달라도 올립니다. 쓰지 않으면 두 커밋을 보여 주고 멈춥니다. |

### `analysis annex-refs` { #analysis-annex-refs }

공식 목록에 없는 별표와 서식 번호 인용 (F1)

종류: 단계 (manifest가 있는 실행을 만듦); 자원 등급: `cpu`

<a href="../command-flow/#analysis.annex-refs">명령 흐름</a>

공식 목록에 없는 별표와 서식 번호 인용 (F1). 앞선 실행의 산출물을 읽습니다: `laws`, `units` (--input-run으로 다른 실행을 지정하지 않으면 해당 산출 단계의 현재 실행). 쓰는 산출물: `tool_output`.

**예시**

```bash
lawlean-cli analysis annex-refs
lawlean-cli analysis annex-refs --job
```

| 옵션 | 타입 | 기본값 | 필수 | 값 | 설명 |
|---|---|---|---|---|---|
| `--cache` | `string` |  |  | 자유 입력 (path) | law.go.kr 캐시 디렉터리입니다. 기본값은 data/collection/lawgo-api입니다. |
| `--snapshot` | `string` |  |  | `runs`에서 | 이 분석의 이전 실행과 같은 캐시 파일을 읽습니다 (실행 ID 또는 디렉터리). |
| `--date` | `string` |  |  | 자유 입력 (text) | 기준일 YYYY-MM-DD. 기본값은 2026-12-09입니다. |
| `--laws` (반복 가능) | `string` |  |  | `laws`에서; `@파일` 가능 | 이 법령만 봅니다 (uid 또는 제명). |
| `--sample` | `integer` |  |  | 자유 입력 (number) | 직접 판정할 표본 행 수를 sample.jsonl에 씁니다 (고정 시드). |
| `--settle` | `number` |  |  | 자유 입력 (number) | 이 초 수 안에 쓰인 캐시 파일은 건너뜁니다 (수집기가 쓰는 중일 수 있습니다). |
| `--input-run` (반복 가능) (공통) | `string` |  |  | `runs`에서 | 해당 산출 단계의 현재 실행 대신 이 실행의 산출물을 입력으로 씁니다. 여러 개면 반복. |
| `--preset` (공통) | `string` |  |  | `presets`에서 | 저장해 둔 이 매개변수 묶음에서 시작합니다. |
| `--job` (공통) | `boolean` |  |  | 켜고 끄는 스위치 | 여기서 실행하지 않고 데몬의 대기열에 올립니다. |
| `--params-file` (공통) | `path` |  |  | 자유 입력 (path) | 옵션을 이 JSON 파일에서 읽습니다. 옵션 이름을 키로 하는 객체이며, 데몬 작업의 params와 같은 키를 씁니다. 명령줄에 준 플래그가 파일보다 우선합니다. |
| `--print-params` (공통) | `boolean` |  |  | 켜고 끄는 스위치 | 실제로 적용될 옵션을 --params-file 형식의 JSON으로 출력하고, 실행하지 않고 끝냅니다. |
| `--print-run-id` (공통) | `boolean` |  |  | 켜고 끄는 스위치 | 표준 출력에는 새 실행 id만 쓰고, 진행 상황과 로그는 모두 표준 오류로 보냅니다 (셸 스크립트에서 `RUN=$(lawlean-cli ... --print-run-id)`). 명령이 실패하면 0이 아닌 값으로 끝납니다. |
| `--host` (공통) | `string` |  |  | `hosts`에서 | 모델 서버 주소. 비우면 설정된 주소를 씁니다. |
| `--allow-commit-mismatch` (공통) | `boolean` |  |  | 켜고 끄는 스위치 | --host와 함께 쓰며, 이 체크아웃과 호스트의 커밋이 달라도 올립니다. 쓰지 않으면 두 커밋을 보여 주고 멈춥니다. |

### `analysis annex-rules` { #analysis-annex-rules }

별표의 일반기준·비고를 정해진 패턴으로 규칙 기록으로 읽고, 읽지 못한 문장도 표시

종류: 단계 (manifest가 있는 실행을 만듦); 자원 등급: `cpu`

<a href="../command-flow/#analysis.annex-rules">명령 흐름</a>

별표의 일반기준·비고를 정해진 패턴으로 규칙 기록으로 읽고, 읽지 못한 문장도 표시. 앞선 실행의 산출물을 읽습니다: `annex_tables`, `annex_text` (--input-run으로 다른 실행을 지정하지 않으면 해당 산출 단계의 현재 실행). 쓰는 산출물: `annex_rules`.

**예시**

```bash
lawlean-cli analysis annex-rules
lawlean-cli analysis annex-rules --job
```

| 옵션 | 타입 | 기본값 | 필수 | 값 | 설명 |
|---|---|---|---|---|---|
| `--laws` (반복 가능) | `string` |  |  | `laws`에서; `@파일` 가능 | 이 법령만 봅니다 (uid 또는 제명). |
| `--sample` | `integer` |  |  | 자유 입력 (number) | 직접 판정할 표본으로 분류마다 sample.jsonl에 쓰는 행 수입니다(기본값 30). |
| `--reading` (반복 가능) | `string` |  |  | 자유 입력 (text); `@파일` 가능 | 읽지 못한 별표 문장을 모델이 읽은 실행의 ID이며, 그 기록을 함께 넣습니다. |
| `--input-run` (반복 가능) (공통) | `string` |  |  | `runs`에서 | 해당 산출 단계의 현재 실행 대신 이 실행의 산출물을 입력으로 씁니다. 여러 개면 반복. |
| `--preset` (공통) | `string` |  |  | `presets`에서 | 저장해 둔 이 매개변수 묶음에서 시작합니다. |
| `--job` (공통) | `boolean` |  |  | 켜고 끄는 스위치 | 여기서 실행하지 않고 데몬의 대기열에 올립니다. |
| `--params-file` (공통) | `path` |  |  | 자유 입력 (path) | 옵션을 이 JSON 파일에서 읽습니다. 옵션 이름을 키로 하는 객체이며, 데몬 작업의 params와 같은 키를 씁니다. 명령줄에 준 플래그가 파일보다 우선합니다. |
| `--print-params` (공통) | `boolean` |  |  | 켜고 끄는 스위치 | 실제로 적용될 옵션을 --params-file 형식의 JSON으로 출력하고, 실행하지 않고 끝냅니다. |
| `--print-run-id` (공통) | `boolean` |  |  | 켜고 끄는 스위치 | 표준 출력에는 새 실행 id만 쓰고, 진행 상황과 로그는 모두 표준 오류로 보냅니다 (셸 스크립트에서 `RUN=$(lawlean-cli ... --print-run-id)`). 명령이 실패하면 0이 아닌 값으로 끝납니다. |
| `--host` (공통) | `string` |  |  | `hosts`에서 | 모델 서버 주소. 비우면 설정된 주소를 씁니다. |
| `--allow-commit-mismatch` (공통) | `boolean` |  |  | 켜고 끄는 스위치 | --host와 함께 쓰며, 이 체크아웃과 호스트의 커밋이 달라도 올립니다. 쓰지 않으면 두 커밋을 보여 주고 멈춥니다. |

### `analysis annex-sanction-tables` { #analysis-annex-sanction-tables }

과태료·과징금 부과기준과 행정처분기준 별표의 위반 행: 금액을 법률상 상한과, 인용 조문을 고정 말뭉치와 대조

종류: 단계 (manifest가 있는 실행을 만듦); 자원 등급: `cpu`

<a href="../command-flow/#analysis.annex-sanction-tables">명령 흐름</a>

과태료·과징금 부과기준과 행정처분기준 별표의 위반 행: 금액을 법률상 상한과, 인용 조문을 고정 말뭉치와 대조. 앞선 실행의 산출물을 읽습니다: `laws`, `units` (--input-run으로 다른 실행을 지정하지 않으면 해당 산출 단계의 현재 실행). 쓰는 산출물: `annex_sanction_tables`.

**예시**

```bash
lawlean-cli analysis annex-sanction-tables
lawlean-cli analysis annex-sanction-tables --job
```

| 옵션 | 타입 | 기본값 | 필수 | 값 | 설명 |
|---|---|---|---|---|---|
| `--files` | `string` |  |  | 자유 입력 (text) | 수집한 별표 파일의 디렉터리입니다. 기본값은 <법제처 캐시>/files입니다. |
| `--sanctions` | `string` |  |  | 자유 입력 (path) | extract_rules 실행 ID 또는 sanctions.jsonl 경로입니다. 법률상 상한 대조를 더합니다. |
| `--census` | `integer` |  |  | 자유 입력 (number) | 법령·행정규칙·자치법규 별표 목록마다 고정 시드로 이만큼의 파일을 더 읽어 형식별로 읽힌 수를 셉니다. |
| `--laws` (반복 가능) | `string` |  |  | `laws`에서; `@파일` 가능 | 이 법령만 봅니다 (uid 또는 제명). |
| `--sample` | `integer` |  |  | 자유 입력 (number) | 직접 판정할 표본으로 분류마다 sample.jsonl에 쓰는 행 수입니다(기본값 30). |
| `--snapshot` | `string` |  |  | 자유 입력 (path) | 이전 실행이 기록한 캐시 파일만 읽습니다(실행 ID, 디렉터리 또는 파일). |
| `--input-run` (반복 가능) (공통) | `string` |  |  | `runs`에서 | 해당 산출 단계의 현재 실행 대신 이 실행의 산출물을 입력으로 씁니다. 여러 개면 반복. |
| `--preset` (공통) | `string` |  |  | `presets`에서 | 저장해 둔 이 매개변수 묶음에서 시작합니다. |
| `--job` (공통) | `boolean` |  |  | 켜고 끄는 스위치 | 여기서 실행하지 않고 데몬의 대기열에 올립니다. |
| `--params-file` (공통) | `path` |  |  | 자유 입력 (path) | 옵션을 이 JSON 파일에서 읽습니다. 옵션 이름을 키로 하는 객체이며, 데몬 작업의 params와 같은 키를 씁니다. 명령줄에 준 플래그가 파일보다 우선합니다. |
| `--print-params` (공통) | `boolean` |  |  | 켜고 끄는 스위치 | 실제로 적용될 옵션을 --params-file 형식의 JSON으로 출력하고, 실행하지 않고 끝냅니다. |
| `--print-run-id` (공통) | `boolean` |  |  | 켜고 끄는 스위치 | 표준 출력에는 새 실행 id만 쓰고, 진행 상황과 로그는 모두 표준 오류로 보냅니다 (셸 스크립트에서 `RUN=$(lawlean-cli ... --print-run-id)`). 명령이 실패하면 0이 아닌 값으로 끝납니다. |
| `--host` (공통) | `string` |  |  | `hosts`에서 | 모델 서버 주소. 비우면 설정된 주소를 씁니다. |
| `--allow-commit-mismatch` (공통) | `boolean` |  |  | 켜고 끄는 스위치 | --host와 함께 쓰며, 이 체크아웃과 호스트의 커밋이 달라도 올립니다. 쓰지 않으면 두 커밋을 보여 주고 멈춥니다. |

### `analysis annex-tables` { #analysis-annex-tables }

별표의 표에 타입 붙이기: 머리행, 행 키, 금액·비율·기간·범위·처분, 일반기준과 비고

종류: 단계 (manifest가 있는 실행을 만듦); 자원 등급: `cpu`

<a href="../command-flow/#analysis.annex-tables">명령 흐름</a>

별표의 표에 타입 붙이기: 머리행, 행 키, 금액·비율·기간·범위·처분, 일반기준과 비고. 앞선 실행의 산출물을 읽습니다: `annex_text` (--input-run으로 다른 실행을 지정하지 않으면 해당 산출 단계의 현재 실행). 쓰는 산출물: `annex_tables`.

**예시**

```bash
lawlean-cli analysis annex-tables
lawlean-cli analysis annex-tables --job
```

| 옵션 | 타입 | 기본값 | 필수 | 값 | 설명 |
|---|---|---|---|---|---|
| `--laws` (반복 가능) | `string` |  |  | `laws`에서; `@파일` 가능 | 이 법령만 봅니다 (uid 또는 제명). |
| `--sample` | `integer` |  |  | 자유 입력 (number) | 직접 판정할 표본으로 분류마다 sample.jsonl에 쓰는 행 수입니다(기본값 30). |
| `--input-run` (반복 가능) (공통) | `string` |  |  | `runs`에서 | 해당 산출 단계의 현재 실행 대신 이 실행의 산출물을 입력으로 씁니다. 여러 개면 반복. |
| `--preset` (공통) | `string` |  |  | `presets`에서 | 저장해 둔 이 매개변수 묶음에서 시작합니다. |
| `--job` (공통) | `boolean` |  |  | 켜고 끄는 스위치 | 여기서 실행하지 않고 데몬의 대기열에 올립니다. |
| `--params-file` (공통) | `path` |  |  | 자유 입력 (path) | 옵션을 이 JSON 파일에서 읽습니다. 옵션 이름을 키로 하는 객체이며, 데몬 작업의 params와 같은 키를 씁니다. 명령줄에 준 플래그가 파일보다 우선합니다. |
| `--print-params` (공통) | `boolean` |  |  | 켜고 끄는 스위치 | 실제로 적용될 옵션을 --params-file 형식의 JSON으로 출력하고, 실행하지 않고 끝냅니다. |
| `--print-run-id` (공통) | `boolean` |  |  | 켜고 끄는 스위치 | 표준 출력에는 새 실행 id만 쓰고, 진행 상황과 로그는 모두 표준 오류로 보냅니다 (셸 스크립트에서 `RUN=$(lawlean-cli ... --print-run-id)`). 명령이 실패하면 0이 아닌 값으로 끝납니다. |
| `--host` (공통) | `string` |  |  | `hosts`에서 | 모델 서버 주소. 비우면 설정된 주소를 씁니다. |
| `--allow-commit-mismatch` (공통) | `boolean` |  |  | 켜고 끄는 스위치 | --host와 함께 쓰며, 이 체크아웃과 호스트의 커밋이 달라도 올립니다. 쓰지 않으면 두 커밋을 보여 주고 멈춥니다. |

### `analysis annex-text` { #analysis-annex-text }

고정 말뭉치의 모든 별표를 원본 파일과 대응시켜 문단과 표를 읽기

종류: 단계 (manifest가 있는 실행을 만듦); 자원 등급: `cpu`

<a href="../command-flow/#analysis.annex-text">명령 흐름</a>

고정 말뭉치의 모든 별표를 원본 파일과 대응시켜 문단과 표를 읽기. 앞선 실행의 산출물을 읽습니다: `edges`, `laws`, `units` (--input-run으로 다른 실행을 지정하지 않으면 해당 산출 단계의 현재 실행). 쓰는 산출물: `annex_text`.

**예시**

```bash
lawlean-cli analysis annex-text
lawlean-cli analysis annex-text --job
```

| 옵션 | 타입 | 기본값 | 필수 | 값 | 설명 |
|---|---|---|---|---|---|
| `--files` | `string` |  |  | 자유 입력 (text) | 수집한 별표 파일의 디렉터리입니다. 기본값은 <법제처 캐시>/files입니다. |
| `--workers` | `integer` |  |  | 자유 입력 (number) | 파일을 읽는 프로세스 수입니다(기본값: 최대 8). |
| `--laws` (반복 가능) | `string` |  |  | `laws`에서; `@파일` 가능 | 이 법령만 봅니다 (uid 또는 제명). |
| `--sample` | `integer` |  |  | 자유 입력 (number) | 직접 판정할 표본으로 분류마다 sample.jsonl에 쓰는 행 수입니다(기본값 30). |
| `--snapshot` | `string` |  |  | 자유 입력 (path) | 이전 실행이 기록한 캐시 파일만 읽습니다(실행 ID, 디렉터리 또는 파일). |
| `--input-run` (반복 가능) (공통) | `string` |  |  | `runs`에서 | 해당 산출 단계의 현재 실행 대신 이 실행의 산출물을 입력으로 씁니다. 여러 개면 반복. |
| `--preset` (공통) | `string` |  |  | `presets`에서 | 저장해 둔 이 매개변수 묶음에서 시작합니다. |
| `--job` (공통) | `boolean` |  |  | 켜고 끄는 스위치 | 여기서 실행하지 않고 데몬의 대기열에 올립니다. |
| `--params-file` (공통) | `path` |  |  | 자유 입력 (path) | 옵션을 이 JSON 파일에서 읽습니다. 옵션 이름을 키로 하는 객체이며, 데몬 작업의 params와 같은 키를 씁니다. 명령줄에 준 플래그가 파일보다 우선합니다. |
| `--print-params` (공통) | `boolean` |  |  | 켜고 끄는 스위치 | 실제로 적용될 옵션을 --params-file 형식의 JSON으로 출력하고, 실행하지 않고 끝냅니다. |
| `--print-run-id` (공통) | `boolean` |  |  | 켜고 끄는 스위치 | 표준 출력에는 새 실행 id만 쓰고, 진행 상황과 로그는 모두 표준 오류로 보냅니다 (셸 스크립트에서 `RUN=$(lawlean-cli ... --print-run-id)`). 명령이 실패하면 0이 아닌 값으로 끝납니다. |
| `--host` (공통) | `string` |  |  | `hosts`에서 | 모델 서버 주소. 비우면 설정된 주소를 씁니다. |
| `--allow-commit-mismatch` (공통) | `boolean` |  |  | 켜고 끄는 스위치 | --host와 함께 쓰며, 이 체크아웃과 호스트의 커밋이 달라도 올립니다. 쓰지 않으면 두 커밋을 보여 주고 멈춥니다. |

### `analysis annot-evidence` { #analysis-annot-evidence }

주석 저장소의 술어 구간에 독립 증거(그 조문을 인용하는 벌칙ㆍ과태료 규정, 명시된 무효, 캐시가 있으면 영문 표현)를 달고 라벨과의 관계를 냅니다

종류: 도구 (명령 하나 뒤의 스크립트); 자원 등급: `cpu`

<a href="../command-flow/#analysis.annot-evidence">명령 흐름</a>

**예시**

```bash
lawlean-cli analysis annot-evidence
```

| 옵션 | 타입 | 기본값 | 필수 | 값 | 설명 |
|---|---|---|---|---|---|
| `--annot` | `string` |  |  | 자유 입력 (text) | 주석 저장소(annot_import 실행 디렉터리 또는 records.jsonl 파일, 작업 공간 안)를 지정합니다. |
| `--sanctions` | `string` |  |  | 자유 입력 (path) | sanctions.jsonl이 있는 규칙 추출 실행을 지정합니다. |
| `--english-cache` | `path` |  |  | 자유 입력 (path) | 영문 법령 본문이 담긴 law.go.kr 캐시 폴더를 지정합니다. |
| `--drafting-candidates` | `boolean` | `false` |  | 켜고 끄는 스위치 | 처벌 규정이 있는 '할 수 없다' 술어를 입법 문장 검토 후보로도 표시합니다. |
| `--sample` | `integer` | `40` |  | 자유 입력 (number) | 직접 읽어 볼 제재 연결 표본의 수를 지정합니다. |
| `--seed` | `integer` | `20261225` |  | 자유 입력 (number) | 그 표본의 난수 시드를 지정합니다. |
| `--workers` | `integer` | `8` |  | 자유 입력 (number) | 말뭉치를 읽는 프로세스 수(1이면 이 프로세스에서 처리). |
| `--no-tui --plain` (공통) | `boolean` | `false` |  | 켜고 끄는 스위치 | 화면 대신 상태 줄을 출력합니다. |
| `--job` (공통) | `boolean` |  |  | 켜고 끄는 스위치 | 여기서 실행하지 않고 데몬의 대기열에 올립니다. |
| `--params-file` (공통) | `path` |  |  | 자유 입력 (path) | 옵션을 이 JSON 파일에서 읽습니다. 옵션 이름을 키로 하는 객체이며, 데몬 작업의 params와 같은 키를 씁니다. 명령줄에 준 플래그가 파일보다 우선합니다. |
| `--print-params` (공통) | `boolean` |  |  | 켜고 끄는 스위치 | 실제로 적용될 옵션을 --params-file 형식의 JSON으로 출력하고, 실행하지 않고 끝냅니다. |
| `--print-run-id` (공통) | `boolean` |  |  | 켜고 끄는 스위치 | 표준 출력에는 새 실행 id만 쓰고, 진행 상황과 로그는 모두 표준 오류로 보냅니다 (셸 스크립트에서 `RUN=$(lawlean-cli ... --print-run-id)`). 명령이 실패하면 0이 아닌 값으로 끝납니다. |
| `--host` (공통) | `string` |  |  | `hosts`에서 | 모델 서버 주소. 비우면 설정된 주소를 씁니다. |
| `--allow-commit-mismatch` (공통) | `boolean` |  |  | 켜고 끄는 스위치 | --host와 함께 쓰며, 이 체크아웃과 호스트의 커밋이 달라도 올립니다. 쓰지 않으면 두 커밋을 보여 주고 멈춥니다. |

### `analysis annot-import` { #analysis-annot-import }

양태 라벨 연구를 구간 키 주석 저장소로 가져옵니다. 라벨마다 고정 원문의 술어 구간에 붙이고, 못 찾은 줄은 사유와 함께 남깁니다 (NM1)

종류: 도구 (명령 하나 뒤의 스크립트); 자원 등급: `cpu`

<a href="../command-flow/#analysis.annot-import">명령 흐름</a>

**예시**

```bash
lawlean-cli analysis annot-import
```

| 옵션 | 타입 | 기본값 | 필수 | 값 | 설명 |
|---|---|---|---|---|---|
| `--study` | `string` |  |  | 자유 입력 (text) | '수 없다' 연구 실행(발견 목록, 묶음, 라벨)을 지정합니다. |
| `--agree` | `string` |  |  | 자유 입력 (text) | 그 연구의 두 번째 라벨링 실행을 지정합니다. |
| `--other` | `string` |  |  | 자유 입력 (text) | 'other' 라벨을 세분류한 실행을 지정합니다. |
| `--modal-labels` | `string` |  |  | 자유 입력 (text) | 양태 연구의 의미 라벨링 실행을 지정합니다. |
| `--workers` | `integer` | `8` |  | 자유 입력 (number) | 말뭉치를 읽는 프로세스 수(1이면 이 프로세스에서 처리). |
| `--no-tui --plain` (공통) | `boolean` | `false` |  | 켜고 끄는 스위치 | 화면 대신 상태 줄을 출력합니다. |
| `--job` (공통) | `boolean` |  |  | 켜고 끄는 스위치 | 여기서 실행하지 않고 데몬의 대기열에 올립니다. |
| `--params-file` (공통) | `path` |  |  | 자유 입력 (path) | 옵션을 이 JSON 파일에서 읽습니다. 옵션 이름을 키로 하는 객체이며, 데몬 작업의 params와 같은 키를 씁니다. 명령줄에 준 플래그가 파일보다 우선합니다. |
| `--print-params` (공통) | `boolean` |  |  | 켜고 끄는 스위치 | 실제로 적용될 옵션을 --params-file 형식의 JSON으로 출력하고, 실행하지 않고 끝냅니다. |
| `--print-run-id` (공통) | `boolean` |  |  | 켜고 끄는 스위치 | 표준 출력에는 새 실행 id만 쓰고, 진행 상황과 로그는 모두 표준 오류로 보냅니다 (셸 스크립트에서 `RUN=$(lawlean-cli ... --print-run-id)`). 명령이 실패하면 0이 아닌 값으로 끝납니다. |
| `--host` (공통) | `string` |  |  | `hosts`에서 | 모델 서버 주소. 비우면 설정된 주소를 씁니다. |
| `--allow-commit-mismatch` (공통) | `boolean` |  |  | 켜고 끄는 스위치 | --host와 함께 쓰며, 이 체크아웃과 호스트의 커밋이 달라도 올립니다. 쓰지 않으면 두 커밋을 보여 주고 멈춥니다. |

### `analysis annot-irscore` { #analysis-annot-irscore }

기존 sym 실행의 규범을 주석 저장소와 대조합니다. 라벨이 붙은 절마다 종류, 극성, 수범자, 수치를 비교하고 재실행 목록을 냅니다(초안 읽기 표, 모델 호출 없음).

종류: 도구 (명령 하나 뒤의 스크립트); 자원 등급: `cpu`

<a href="../command-flow/#analysis.annot-irscore">명령 흐름</a>

**예시**

```bash
lawlean-cli analysis annot-irscore --sym <SYM>
```

| 옵션 | 타입 | 기본값 | 필수 | 값 | 설명 |
|---|---|---|---|---|---|
| `--sym` | `string` |  | 예 | `sym_runs`에서 | answers.jsonl이 있는 sym 실행 디렉터리를 지정합니다. |
| `--store` | `string` |  |  | 자유 입력 (text) | 주석 저장소(annot_import 실행 디렉터리 또는 records.jsonl 파일)를 지정합니다. |
| `--table` | `path` |  |  | 자유 입력 (path) | 읽기 표를 지정합니다(기본값 vocab/readings.tsv). |
| `--drafts` | `boolean` | `false` |  | 켜고 끄는 스위치 | 읽기 표의 초안 행도 사용합니다(확정된 행은 이 옵션이 필요 없습니다). |
| `--actors` | `path` |  |  | 자유 입력 (path) | 수범자 비교에 쓰는 행위자 표를 지정합니다. |
| `--workers` | `integer` | `8` |  | 자유 입력 (number) | 말뭉치를 읽는 프로세스 수(1이면 이 프로세스에서 처리). |
| `--no-tui --plain` (공통) | `boolean` | `false` |  | 켜고 끄는 스위치 | 화면 대신 상태 줄을 출력합니다. |
| `--job` (공통) | `boolean` |  |  | 켜고 끄는 스위치 | 여기서 실행하지 않고 데몬의 대기열에 올립니다. |
| `--params-file` (공통) | `path` |  |  | 자유 입력 (path) | 옵션을 이 JSON 파일에서 읽습니다. 옵션 이름을 키로 하는 객체이며, 데몬 작업의 params와 같은 키를 씁니다. 명령줄에 준 플래그가 파일보다 우선합니다. |
| `--print-params` (공통) | `boolean` |  |  | 켜고 끄는 스위치 | 실제로 적용될 옵션을 --params-file 형식의 JSON으로 출력하고, 실행하지 않고 끝냅니다. |
| `--print-run-id` (공통) | `boolean` |  |  | 켜고 끄는 스위치 | 표준 출력에는 새 실행 id만 쓰고, 진행 상황과 로그는 모두 표준 오류로 보냅니다 (셸 스크립트에서 `RUN=$(lawlean-cli ... --print-run-id)`). 명령이 실패하면 0이 아닌 값으로 끝납니다. |
| `--host` (공통) | `string` |  |  | `hosts`에서 | 모델 서버 주소. 비우면 설정된 주소를 씁니다. |
| `--allow-commit-mismatch` (공통) | `boolean` |  |  | 켜고 끄는 스위치 | --host와 함께 쓰며, 이 체크아웃과 호스트의 커밋이 달라도 올립니다. 쓰지 않으면 두 커밋을 보여 주고 멈춥니다. |

### `analysis annot-merge` { #analysis-annot-merge }

주석 묶음에 대해 쓴 라벨을 합칩니다. 같은 모델과 다른 모델의 카파를 따로 내고, 등급, 대조 줄 이탈 경보, 최소 대립쌍 결과를 냅니다. 모델은 부르지 않습니다.

종류: 도구 (명령 하나 뒤의 스크립트); 자원 등급: `cpu`

<a href="../command-flow/#analysis.annot-merge">명령 흐름</a>

**예시**

```bash
lawlean-cli analysis annot-merge
```

| 옵션 | 타입 | 기본값 | 필수 | 값 | 설명 |
|---|---|---|---|---|---|
| `--store` | `path` |  |  | 자유 입력 (path) | 주석 저장소(annot_import 실행 디렉터리 또는 records.jsonl 파일, 작업 공간 안)를 지정합니다. |
| `--no-tui --plain` (공통) | `boolean` | `false` |  | 켜고 끄는 스위치 | 화면 대신 상태 줄을 출력합니다. |
| `--packets` (반복 가능) | `string` |  |  | 자유 입력 (text); `@파일` 가능 | annot_packets 실행을 지정합니다(여러 번 가능). |
| `--labels` (반복 가능) | `string` |  |  | 자유 입력 (path); `@파일` 가능 | 라벨 파일 디렉터리를 지정합니다(여러 번 가능). |
| `--model` | `string` |  |  | `models`에서 | 메타 파일이 없는 라벨 파일의 모델 이름. |
| `--control-min` | `number` | `0.9` |  | 자유 입력 (number) | 대조 줄 정확도가 이 값보다 낮으면 경보를 냅니다. |
| `--job` (공통) | `boolean` |  |  | 켜고 끄는 스위치 | 여기서 실행하지 않고 데몬의 대기열에 올립니다. |
| `--params-file` (공통) | `path` |  |  | 자유 입력 (path) | 옵션을 이 JSON 파일에서 읽습니다. 옵션 이름을 키로 하는 객체이며, 데몬 작업의 params와 같은 키를 씁니다. 명령줄에 준 플래그가 파일보다 우선합니다. |
| `--print-params` (공통) | `boolean` |  |  | 켜고 끄는 스위치 | 실제로 적용될 옵션을 --params-file 형식의 JSON으로 출력하고, 실행하지 않고 끝냅니다. |
| `--print-run-id` (공통) | `boolean` |  |  | 켜고 끄는 스위치 | 표준 출력에는 새 실행 id만 쓰고, 진행 상황과 로그는 모두 표준 오류로 보냅니다 (셸 스크립트에서 `RUN=$(lawlean-cli ... --print-run-id)`). 명령이 실패하면 0이 아닌 값으로 끝납니다. |
| `--host` (공통) | `string` |  |  | `hosts`에서 | 모델 서버 주소. 비우면 설정된 주소를 씁니다. |
| `--allow-commit-mismatch` (공통) | `boolean` |  |  | 켜고 끄는 스위치 | --host와 함께 쓰며, 이 체크아웃과 호스트의 커밋이 달라도 올립니다. 쓰지 않으면 두 커밋을 보여 주고 멈춥니다. |

### `analysis annot-packets` { #analysis-annot-packets }

주석 저장소에서 눈가림 라벨링 묶음을 만듭니다. 무작위 일치도 표본, 정답을 아는 대조 줄, 힌트를 뺀 변형, 최소 대립쌍, 판정용 묶음이며 모델은 부르지 않습니다.

종류: 도구 (명령 하나 뒤의 스크립트); 자원 등급: `cpu`

<a href="../command-flow/#analysis.annot-packets">명령 흐름</a>

**예시**

```bash
lawlean-cli analysis annot-packets
```

| 옵션 | 타입 | 기본값 | 필수 | 값 | 설명 |
|---|---|---|---|---|---|
| `--store` | `path` |  |  | 자유 입력 (path) | 주석 저장소(annot_import 실행 디렉터리 또는 records.jsonl 파일, 작업 공간 안)를 지정합니다. |
| `--no-tui --plain` (공통) | `boolean` | `false` |  | 켜고 끄는 스위치 | 화면 대신 상태 줄을 출력합니다. |
| `--adjudicate` | `string` |  |  | 자유 입력 (text) | 불일치 파일이나 병합 실행으로 판정용 묶음을 만듭니다. 값이 없으면 저장소의 두 라벨링을 씁니다. |
| `--per-class` | `integer` | `300` |  | 자유 입력 (number) | 코드북마다 무작위로 뽑는 줄 수. |
| `--packet-size` | `integer` | `100` |  | 자유 입력 (number) | 묶음 하나의 줄 수. |
| `--control-share` | `number` | `0.05` |  | 자유 입력 (number) | 묶음마다 정답을 아는 대조 줄의 비율. |
| `--ablate` | `integer` | `300` |  | 자유 입력 (number) | 스크립트 힌트 없이 다시 내는 표본 줄 수(모든 코드북 합계). |
| `--mutants` | `integer` | `30` |  | 자유 입력 (number) | 코드북마다 만드는 최소 대립쌍 수(어미나 주체를 바꿈). |
| `--seed` | `integer` | `20261225` |  | 자유 입력 (number) | 표본의 시드. |
| `--workers` | `integer` | `8` |  | 자유 입력 (number) | 말뭉치를 읽는 프로세스 수(1이면 이 프로세스에서 처리). |
| `--replaces` | `string` |  |  | 자유 입력 (text) | 이 실행이 대체하는 이전 묶음 실행의 id. 매니페스트에 기록됩니다. |
| `--job` (공통) | `boolean` |  |  | 켜고 끄는 스위치 | 여기서 실행하지 않고 데몬의 대기열에 올립니다. |
| `--params-file` (공통) | `path` |  |  | 자유 입력 (path) | 옵션을 이 JSON 파일에서 읽습니다. 옵션 이름을 키로 하는 객체이며, 데몬 작업의 params와 같은 키를 씁니다. 명령줄에 준 플래그가 파일보다 우선합니다. |
| `--print-params` (공통) | `boolean` |  |  | 켜고 끄는 스위치 | 실제로 적용될 옵션을 --params-file 형식의 JSON으로 출력하고, 실행하지 않고 끝냅니다. |
| `--print-run-id` (공통) | `boolean` |  |  | 켜고 끄는 스위치 | 표준 출력에는 새 실행 id만 쓰고, 진행 상황과 로그는 모두 표준 오류로 보냅니다 (셸 스크립트에서 `RUN=$(lawlean-cli ... --print-run-id)`). 명령이 실패하면 0이 아닌 값으로 끝납니다. |
| `--host` (공통) | `string` |  |  | `hosts`에서 | 모델 서버 주소. 비우면 설정된 주소를 씁니다. |
| `--allow-commit-mismatch` (공통) | `boolean` |  |  | 켜고 끄는 스위치 | --host와 함께 쓰며, 이 체크아웃과 호스트의 커밋이 달라도 올립니다. 쓰지 않으면 두 커밋을 보여 주고 멈춥니다. |

### `analysis annot-readings` { #analysis-annot-readings }

읽기 표를 주석 저장소와 대조합니다. 저장소의 모든 라벨에 행이 정확히 하나 있는지 확인하고, 검토 목록도 만듭니다.

종류: 도구 (명령 하나 뒤의 스크립트); 자원 등급: `cpu`

<a href="../command-flow/#analysis.annot-readings">명령 흐름</a>

**예시**

```bash
lawlean-cli analysis annot-readings
```

| 옵션 | 타입 | 기본값 | 필수 | 값 | 설명 |
|---|---|---|---|---|---|
| `--store` | `string` |  |  | 자유 입력 (text) | 주석 저장소(annot_import 실행 디렉터리 또는 records.jsonl 파일)를 지정합니다. |
| `--table` | `path` |  |  | 자유 입력 (path) | 읽기 표를 지정합니다(기본값 vocab/readings.tsv). |
| `--json` | `boolean` | `false` |  | 켜고 끄는 스위치 | 전체 결과를 JSON으로 출력합니다. |
| `--review` | `boolean` | `false` |  | 켜고 끄는 스위치 | 구성 규범 기본값에서 제외해 둔 절의 검토 목록을 씁니다. |
| `--out-dir` | `path` |  |  | 자유 입력 (path) | --review와 함께 씁니다. 새 실행 대신 이 위치에 목록을 씁니다(매니페스트 없음). |
| `--workers` | `integer` | `8` |  | 자유 입력 (number) | 말뭉치를 읽는 프로세스 수(1이면 이 프로세스에서 처리). |
| `--no-tui --plain` (공통) | `boolean` | `false` |  | 켜고 끄는 스위치 | 화면 대신 상태 줄을 출력합니다. |
| `--guide` | `boolean` | `false` |  | 켜고 끄는 스위치 | 라벨 해설 데이터에서 docs/labels.md와 docs/labels.ko.md를 만듭니다. |
| `--check` | `boolean` | `false` |  | 켜고 끄는 스위치 | --guide와 함께 씁니다. 아무것도 쓰지 않고, 문서가 최신이 아니면 실패합니다. |
| `--label` | `string` |  |  | 자유 입력 (text) | 라벨 해설에서 항목 하나를 출력합니다(읽기, 라벨 또는 코드북/라벨). |
| `--lang` | `string` | `en` |  | 다음 중 하나 `en`, `ko` | --label의 출력 언어를 고릅니다. |
| `--job` (공통) | `boolean` |  |  | 켜고 끄는 스위치 | 여기서 실행하지 않고 데몬의 대기열에 올립니다. |
| `--params-file` (공통) | `path` |  |  | 자유 입력 (path) | 옵션을 이 JSON 파일에서 읽습니다. 옵션 이름을 키로 하는 객체이며, 데몬 작업의 params와 같은 키를 씁니다. 명령줄에 준 플래그가 파일보다 우선합니다. |
| `--print-params` (공통) | `boolean` |  |  | 켜고 끄는 스위치 | 실제로 적용될 옵션을 --params-file 형식의 JSON으로 출력하고, 실행하지 않고 끝냅니다. |
| `--print-run-id` (공통) | `boolean` |  |  | 켜고 끄는 스위치 | 표준 출력에는 새 실행 id만 쓰고, 진행 상황과 로그는 모두 표준 오류로 보냅니다 (셸 스크립트에서 `RUN=$(lawlean-cli ... --print-run-id)`). 명령이 실패하면 0이 아닌 값으로 끝납니다. |
| `--host` (공통) | `string` |  |  | `hosts`에서 | 모델 서버 주소. 비우면 설정된 주소를 씁니다. |
| `--allow-commit-mismatch` (공통) | `boolean` |  |  | 켜고 끄는 스위치 | --host와 함께 쓰며, 이 체크아웃과 호스트의 커밋이 달라도 올립니다. 쓰지 않으면 두 커밋을 보여 주고 멈춥니다. |

### `analysis annot-report` { #analysis-annot-report }

주석 저장소의 라벨 비율을 표본 비율과 가중 비율로, 구간 추정과 함께 냅니다. 시행 여부와 부칙별로 나누고, 등급별 개수와 일치도를 함께 적습니다.

종류: 도구 (명령 하나 뒤의 스크립트); 자원 등급: `cpu`

<a href="../command-flow/#analysis.annot-report">명령 흐름</a>

**예시**

```bash
lawlean-cli analysis annot-report
```

| 옵션 | 타입 | 기본값 | 필수 | 값 | 설명 |
|---|---|---|---|---|---|
| `--store` | `path` |  |  | 자유 입력 (path) | 주석 저장소(annot_import 실행 디렉터리 또는 records.jsonl 파일, 작업 공간 안)를 지정합니다. |
| `--no-tui --plain` (공통) | `boolean` | `false` |  | 켜고 끄는 스위치 | 화면 대신 상태 줄을 출력합니다. |
| `--job` (공통) | `boolean` |  |  | 켜고 끄는 스위치 | 여기서 실행하지 않고 데몬의 대기열에 올립니다. |
| `--params-file` (공통) | `path` |  |  | 자유 입력 (path) | 옵션을 이 JSON 파일에서 읽습니다. 옵션 이름을 키로 하는 객체이며, 데몬 작업의 params와 같은 키를 씁니다. 명령줄에 준 플래그가 파일보다 우선합니다. |
| `--print-params` (공통) | `boolean` |  |  | 켜고 끄는 스위치 | 실제로 적용될 옵션을 --params-file 형식의 JSON으로 출력하고, 실행하지 않고 끝냅니다. |
| `--print-run-id` (공통) | `boolean` |  |  | 켜고 끄는 스위치 | 표준 출력에는 새 실행 id만 쓰고, 진행 상황과 로그는 모두 표준 오류로 보냅니다 (셸 스크립트에서 `RUN=$(lawlean-cli ... --print-run-id)`). 명령이 실패하면 0이 아닌 값으로 끝납니다. |
| `--host` (공통) | `string` |  |  | `hosts`에서 | 모델 서버 주소. 비우면 설정된 주소를 씁니다. |
| `--allow-commit-mismatch` (공통) | `boolean` |  |  | 켜고 끄는 스위치 | --host와 함께 쓰며, 이 체크아웃과 호스트의 커밋이 달라도 올립니다. 쓰지 않으면 두 커밋을 보여 주고 멈춥니다. |

### `analysis annot-rules` { #analysis-annot-rules }

주석 저장소에서 결정 목록을 배웁니다. 남겨 둔 줄에서 채택한 규칙, 구간을 붙인 시험 정밀도, 적용 범위, 라벨러가 더 필요한 나머지를 냅니다.

종류: 도구 (명령 하나 뒤의 스크립트); 자원 등급: `cpu`

<a href="../command-flow/#analysis.annot-rules">명령 흐름</a>

**예시**

```bash
lawlean-cli analysis annot-rules
```

| 옵션 | 타입 | 기본값 | 필수 | 값 | 설명 |
|---|---|---|---|---|---|
| `--store` | `path` |  |  | 자유 입력 (path) | 주석 저장소(annot_import 실행 디렉터리 또는 records.jsonl 파일, 작업 공간 안)를 지정합니다. |
| `--no-tui --plain` (공통) | `boolean` | `false` |  | 켜고 끄는 스위치 | 화면 대신 상태 줄을 출력합니다. |
| `--sanction` | `path` |  |  | 자유 입력 (path) | 제재 증거 실행의 결과 파일 또는 인용된 uid 목록(JSONL). 제재 연결 특징을 더합니다. |
| `--purity` | `number` | `0.95` |  | 자유 입력 (number) | 규칙이 채택 줄에서 갖춰야 하는 순도. |
| `--min-n` | `integer` | `30` |  | 자유 입력 (number) | 규칙에 필요한 채택 줄 수. |
| `--max-terms` | `integer` | `2` |  | 자유 입력 (number) | 규칙 하나에서 결합하는 특징 수. |
| `--seed` | `integer` | `20261225` |  | 자유 입력 (number) | 분할의 시드. |
| `--workers` | `integer` | `8` |  | 자유 입력 (number) | 말뭉치를 읽는 프로세스 수(1이면 이 프로세스에서 처리). |
| `--job` (공통) | `boolean` |  |  | 켜고 끄는 스위치 | 여기서 실행하지 않고 데몬의 대기열에 올립니다. |
| `--params-file` (공통) | `path` |  |  | 자유 입력 (path) | 옵션을 이 JSON 파일에서 읽습니다. 옵션 이름을 키로 하는 객체이며, 데몬 작업의 params와 같은 키를 씁니다. 명령줄에 준 플래그가 파일보다 우선합니다. |
| `--print-params` (공통) | `boolean` |  |  | 켜고 끄는 스위치 | 실제로 적용될 옵션을 --params-file 형식의 JSON으로 출력하고, 실행하지 않고 끝냅니다. |
| `--print-run-id` (공통) | `boolean` |  |  | 켜고 끄는 스위치 | 표준 출력에는 새 실행 id만 쓰고, 진행 상황과 로그는 모두 표준 오류로 보냅니다 (셸 스크립트에서 `RUN=$(lawlean-cli ... --print-run-id)`). 명령이 실패하면 0이 아닌 값으로 끝납니다. |
| `--host` (공통) | `string` |  |  | `hosts`에서 | 모델 서버 주소. 비우면 설정된 주소를 씁니다. |
| `--allow-commit-mismatch` (공통) | `boolean` |  |  | 켜고 끄는 스위치 | --host와 함께 쓰며, 이 체크아웃과 호스트의 커밋이 달라도 올립니다. 쓰지 않으면 두 커밋을 보여 주고 멈춥니다. |

### `analysis base-vocab` { #analysis-base-vocab }

말뭉치에서 기본 어휘로 가는 링크

종류: 단계 (manifest가 있는 실행을 만듦); 자원 등급: `cpu`

<a href="../command-flow/#analysis.base-vocab">명령 흐름</a>

말뭉치에서 기본 어휘로 가는 링크. 앞선 실행의 산출물을 읽습니다: `laws`, `terms`, `units` (--input-run으로 다른 실행을 지정하지 않으면 해당 산출 단계의 현재 실행). 쓰는 산출물: `base_links`.

**예시**

```bash
lawlean-cli analysis base-vocab
lawlean-cli analysis base-vocab --job
```

| 옵션 | 타입 | 기본값 | 필수 | 값 | 설명 |
|---|---|---|---|---|---|
| `--lean` | `string` |  |  | 자유 입력 (text) | 기본 어휘의 Lean 뼈대를 쓸 법령 uid. |
| `--verbose` (공통) | `integer` |  |  | 자유 입력 (number) | 더 자세히 출력합니다. |
| `--quiet` (공통) | `boolean` |  |  | 켜고 끄는 스위치 | 경고와 오류만 출력합니다. |
| `--input-run` (반복 가능) (공통) | `string` |  |  | `runs`에서 | 해당 산출 단계의 현재 실행 대신 이 실행의 산출물을 입력으로 씁니다. 여러 개면 반복. |
| `--preset` (공통) | `string` |  |  | `presets`에서 | 저장해 둔 이 매개변수 묶음에서 시작합니다. |
| `--job` (공통) | `boolean` |  |  | 켜고 끄는 스위치 | 여기서 실행하지 않고 데몬의 대기열에 올립니다. |
| `--params-file` (공통) | `path` |  |  | 자유 입력 (path) | 옵션을 이 JSON 파일에서 읽습니다. 옵션 이름을 키로 하는 객체이며, 데몬 작업의 params와 같은 키를 씁니다. 명령줄에 준 플래그가 파일보다 우선합니다. |
| `--print-params` (공통) | `boolean` |  |  | 켜고 끄는 스위치 | 실제로 적용될 옵션을 --params-file 형식의 JSON으로 출력하고, 실행하지 않고 끝냅니다. |
| `--print-run-id` (공통) | `boolean` |  |  | 켜고 끄는 스위치 | 표준 출력에는 새 실행 id만 쓰고, 진행 상황과 로그는 모두 표준 오류로 보냅니다 (셸 스크립트에서 `RUN=$(lawlean-cli ... --print-run-id)`). 명령이 실패하면 0이 아닌 값으로 끝납니다. |
| `--host` (공통) | `string` |  |  | `hosts`에서 | 모델 서버 주소. 비우면 설정된 주소를 씁니다. |
| `--allow-commit-mismatch` (공통) | `boolean` |  |  | 켜고 끄는 스위치 | --host와 함께 쓰며, 이 체크아웃과 호스트의 커밋이 달라도 올립니다. 쓰지 않으면 두 커밋을 보여 주고 멈춥니다. |

### `analysis base-vocab-build` { #analysis-base-vocab-build }

기본 어휘 파일 만들기

종류: 도구 (명령 하나 뒤의 스크립트); 자원 등급: `cpu`

<a href="../command-flow/#analysis.base-vocab-build">명령 흐름</a>

**예시**

```bash
lawlean-cli analysis base-vocab-build --out <OUT>
```

| 옵션 | 타입 | 기본값 | 필수 | 값 | 설명 |
|---|---|---|---|---|---|
| `--out` | `path` |  | 예 | 자유 입력 (path) | 여섯 법전이 든 01/02 산출 디렉터리 |
| `--verbose -v` (공통) | `integer` | `0` |  | 자유 입력 (number) | 더 자세히 출력합니다. |
| `--no-tui` (공통) | `boolean` | `false` |  | 켜고 끄는 스위치 | 전체 화면 대시보드 대신 일반 줄로 출력합니다. |
| `--quiet -q` (공통) | `boolean` | `false` |  | 켜고 끄는 스위치 | 경고와 오류만 출력합니다. |
| `--job` (공통) | `boolean` |  |  | 켜고 끄는 스위치 | 여기서 실행하지 않고 데몬의 대기열에 올립니다. |
| `--params-file` (공통) | `path` |  |  | 자유 입력 (path) | 옵션을 이 JSON 파일에서 읽습니다. 옵션 이름을 키로 하는 객체이며, 데몬 작업의 params와 같은 키를 씁니다. 명령줄에 준 플래그가 파일보다 우선합니다. |
| `--print-params` (공통) | `boolean` |  |  | 켜고 끄는 스위치 | 실제로 적용될 옵션을 --params-file 형식의 JSON으로 출력하고, 실행하지 않고 끝냅니다. |
| `--print-run-id` (공통) | `boolean` |  |  | 켜고 끄는 스위치 | 표준 출력에는 새 실행 id만 쓰고, 진행 상황과 로그는 모두 표준 오류로 보냅니다 (셸 스크립트에서 `RUN=$(lawlean-cli ... --print-run-id)`). 명령이 실패하면 0이 아닌 값으로 끝납니다. |
| `--host` (공통) | `string` |  |  | `hosts`에서 | 모델 서버 주소. 비우면 설정된 주소를 씁니다. |
| `--allow-commit-mismatch` (공통) | `boolean` |  |  | 켜고 끄는 스위치 | --host와 함께 쓰며, 이 체크아웃과 호스트의 커밋이 달라도 올립니다. 쓰지 않으면 두 커밋을 보여 주고 멈춥니다. |

### `analysis cannot-study` { #analysis-cannot-study }

법률의 '할 수 없다'를 추출해 어간 유형과 라벨 묶음을 만들고 시행 여부로 나누어 냄 (HS1)

종류: 도구 (명령 하나 뒤의 스크립트); 자원 등급: `cpu`

<a href="../command-flow/#analysis.cannot-study">명령 흐름</a>

**예시**

```bash
lawlean-cli analysis cannot-study
```

| 옵션 | 타입 | 기본값 | 필수 | 값 | 설명 |
|---|---|---|---|---|---|
| `--limit` | `integer` |  |  | 자유 입력 (number) | 앞의 N개 법령 파일만 읽습니다(시험용). |
| `--no-tui --plain` | `boolean` | `false` |  | 켜고 끄는 스위치 | 한 줄씩 상태를 출력합니다(기본값). |
| `--job` (공통) | `boolean` |  |  | 켜고 끄는 스위치 | 여기서 실행하지 않고 데몬의 대기열에 올립니다. |
| `--params-file` (공통) | `path` |  |  | 자유 입력 (path) | 옵션을 이 JSON 파일에서 읽습니다. 옵션 이름을 키로 하는 객체이며, 데몬 작업의 params와 같은 키를 씁니다. 명령줄에 준 플래그가 파일보다 우선합니다. |
| `--print-params` (공통) | `boolean` |  |  | 켜고 끄는 스위치 | 실제로 적용될 옵션을 --params-file 형식의 JSON으로 출력하고, 실행하지 않고 끝냅니다. |
| `--print-run-id` (공통) | `boolean` |  |  | 켜고 끄는 스위치 | 표준 출력에는 새 실행 id만 쓰고, 진행 상황과 로그는 모두 표준 오류로 보냅니다 (셸 스크립트에서 `RUN=$(lawlean-cli ... --print-run-id)`). 명령이 실패하면 0이 아닌 값으로 끝납니다. |
| `--host` (공통) | `string` |  |  | `hosts`에서 | 모델 서버 주소. 비우면 설정된 주소를 씁니다. |
| `--allow-commit-mismatch` (공통) | `boolean` |  |  | 켜고 끄는 스위치 | --host와 함께 쓰며, 이 체크아웃과 호스트의 커밋이 달라도 올립니다. 쓰지 않으면 두 커밋을 보여 주고 멈춥니다. |

### `analysis cc-status` { #analysis-cc-status }

조문참고자료의 헌법재판소 결정 표시를 조문별 표로 (XK3)

종류: 단계 (manifest가 있는 실행을 만듦); 자원 등급: `cpu`

<a href="../command-flow/#analysis.cc-status">명령 흐름</a>

조문참고자료의 헌법재판소 결정 표시를 조문별 표로 (XK3). 앞선 실행의 산출물을 읽습니다: `laws` (--input-run으로 다른 실행을 지정하지 않으면 해당 산출 단계의 현재 실행). 쓰는 산출물: `tool_output`.

**예시**

```bash
lawlean-cli analysis cc-status
lawlean-cli analysis cc-status --job
```

| 옵션 | 타입 | 기본값 | 필수 | 값 | 설명 |
|---|---|---|---|---|---|
| `--cache` | `string` |  |  | 자유 입력 (path) | law.go.kr 캐시 디렉터리입니다. 기본값은 data/collection/lawgo-api입니다. |
| `--snapshot` | `string` |  |  | `runs`에서 | 이 분석의 이전 실행과 같은 캐시 파일을 읽습니다 (실행 ID 또는 디렉터리). |
| `--date` | `string` |  |  | 자유 입력 (text) | 기준일 YYYY-MM-DD. 기본값은 2026-12-09입니다. |
| `--laws` (반복 가능) | `string` |  |  | `laws`에서; `@파일` 가능 | 이 법령만 봅니다 (uid 또는 제명). |
| `--sample` | `integer` |  |  | 자유 입력 (number) | 직접 판정할 표본 행 수를 sample.jsonl에 씁니다 (고정 시드). |
| `--settle` | `number` |  |  | 자유 입력 (number) | 이 초 수 안에 쓰인 캐시 파일은 건너뜁니다 (수집기가 쓰는 중일 수 있습니다). |
| `--input-run` (반복 가능) (공통) | `string` |  |  | `runs`에서 | 해당 산출 단계의 현재 실행 대신 이 실행의 산출물을 입력으로 씁니다. 여러 개면 반복. |
| `--preset` (공통) | `string` |  |  | `presets`에서 | 저장해 둔 이 매개변수 묶음에서 시작합니다. |
| `--job` (공통) | `boolean` |  |  | 켜고 끄는 스위치 | 여기서 실행하지 않고 데몬의 대기열에 올립니다. |
| `--params-file` (공통) | `path` |  |  | 자유 입력 (path) | 옵션을 이 JSON 파일에서 읽습니다. 옵션 이름을 키로 하는 객체이며, 데몬 작업의 params와 같은 키를 씁니다. 명령줄에 준 플래그가 파일보다 우선합니다. |
| `--print-params` (공통) | `boolean` |  |  | 켜고 끄는 스위치 | 실제로 적용될 옵션을 --params-file 형식의 JSON으로 출력하고, 실행하지 않고 끝냅니다. |
| `--print-run-id` (공통) | `boolean` |  |  | 켜고 끄는 스위치 | 표준 출력에는 새 실행 id만 쓰고, 진행 상황과 로그는 모두 표준 오류로 보냅니다 (셸 스크립트에서 `RUN=$(lawlean-cli ... --print-run-id)`). 명령이 실패하면 0이 아닌 값으로 끝납니다. |
| `--host` (공통) | `string` |  |  | `hosts`에서 | 모델 서버 주소. 비우면 설정된 주소를 씁니다. |
| `--allow-commit-mismatch` (공통) | `boolean` |  |  | 켜고 끄는 스위치 | --host와 함께 쓰며, 이 체크아웃과 호스트의 커밋이 달라도 올립니다. 쓰지 않으면 두 커밋을 보여 주고 멈춥니다. |

### `analysis clauses` { #analysis-clauses }

절 나누기와 조사 역할 후보 (Q1.2)

종류: 도구 (명령 하나 뒤의 스크립트); 자원 등급: `cpu`

<a href="../command-flow/#analysis.clauses">명령 흐름</a>

**예시**

```bash
lawlean-cli analysis clauses
```

| 옵션 | 타입 | 기본값 | 필수 | 값 | 설명 |
|---|---|---|---|---|---|
| `--out` (공통) | `path` |  |  | 자유 입력 (path) | 결과를 쓸 디렉터리. 파이프라인 스크립트에서는 입력을 읽는 곳이기도 합니다. |
| `--law` (반복 가능) | `string` |  |  | `laws`에서; `@파일` 가능 | 법령 uid (L-ID). 여러 개면 반복 |
| `--all` | `boolean` | `false` |  | 켜고 끄는 스위치 | 모든 법령 (비교하지 않음) |
| `--jobs` | `integer` | `6` |  | 자유 입력 (number) | 병렬 프로세스 수. |
| `--plain` | `boolean` | `false` |  | 켜고 끄는 스위치 | 진행 화면 대신 상태 줄로 출력합니다 |
| `--verbose -v` (공통) | `integer` | `0` |  | 자유 입력 (number) | 더 자세히 출력합니다. |
| `--no-tui` (공통) | `boolean` | `false` |  | 켜고 끄는 스위치 | 전체 화면 대시보드 대신 일반 줄로 출력합니다. |
| `--quiet -q` (공통) | `boolean` | `false` |  | 켜고 끄는 스위치 | 경고와 오류만 출력합니다. |
| `--job` (공통) | `boolean` |  |  | 켜고 끄는 스위치 | 여기서 실행하지 않고 데몬의 대기열에 올립니다. |
| `--params-file` (공통) | `path` |  |  | 자유 입력 (path) | 옵션을 이 JSON 파일에서 읽습니다. 옵션 이름을 키로 하는 객체이며, 데몬 작업의 params와 같은 키를 씁니다. 명령줄에 준 플래그가 파일보다 우선합니다. |
| `--print-params` (공통) | `boolean` |  |  | 켜고 끄는 스위치 | 실제로 적용될 옵션을 --params-file 형식의 JSON으로 출력하고, 실행하지 않고 끝냅니다. |
| `--print-run-id` (공통) | `boolean` |  |  | 켜고 끄는 스위치 | 표준 출력에는 새 실행 id만 쓰고, 진행 상황과 로그는 모두 표준 오류로 보냅니다 (셸 스크립트에서 `RUN=$(lawlean-cli ... --print-run-id)`). 명령이 실패하면 0이 아닌 값으로 끝납니다. |
| `--host` (공통) | `string` |  |  | `hosts`에서 | 모델 서버 주소. 비우면 설정된 주소를 씁니다. |
| `--allow-commit-mismatch` (공통) | `boolean` |  |  | 켜고 끄는 스위치 | --host와 함께 쓰며, 이 체크아웃과 호스트의 커밋이 달라도 올립니다. 쓰지 않으면 두 커밋을 보여 주고 멈춥니다. |

### `analysis codes-build` { #analysis-codes-build }

기본법 한 묶음의 IR을 Lean과 단위 기록으로 만들고, 선택하면 채택하고 lake로 빌드함 (F6.3)

종류: 도구 (명령 하나 뒤의 스크립트); 자원 등급: `cpu`

<a href="../command-flow/#analysis.codes-build">명령 흐름</a>

**예시**

```bash
lawlean-cli analysis codes-build --code <CODE> --ir-file <IR_FILE>
```

| 옵션 | 타입 | 기본값 | 필수 | 값 | 설명 |
|---|---|---|---|---|---|
| `--code` | `string` |  | 예 | 다음 중 하나 `헌법`, `민법`, `상법`, `형법`, `민사소송법`, `형사소송법` | 여섯 기본법 가운데 하나를 지정합니다. |
| `--units-dir` | `string` |  |  | 자유 입력 (text) | units_<법>.jsonl이 있는 디렉터리(F6.1 출력)를 지정합니다. 기본값은 가장 최근의 codes_units 실행입니다. |
| `--no-tui` | `boolean` | `false` |  | 켜고 끄는 스위치 | 데몬이 넘기는 옵션이며 갱신 화면은 없습니다. |
| `--codes-root` | `string` |  |  | 자유 입력 (text) | 기본값은 이 저장소의 lean/Lawlean/Codes입니다. |
| `--no-corpus` | `boolean` | `false` |  | 켜고 끄는 스위치 | 코퍼스 핀과 파일 해시 검사를 건너뜁니다(시험 자료 전용). |
| `--ir-file` | `string` |  | 예 | 자유 입력 (text) | 모델이 쓴 IR 파일을 지정합니다. |
| `--chunk` | `string` |  |  | 자유 입력 (text) | 묶음 id를 지정합니다. 기본값은 IR의 `chunk` 머리말이나 파일 이름입니다. |
| `--articles` | `string` |  |  | 자유 입력 (text) | 묶음의 조문 범위입니다. IR에 모두 있어야 하고 그 밖의 조문은 없어야 합니다. |
| `--lineage` | `string` |  |  | 자유 입력 (text) | 지시문 단계의 lineage.json(프롬프트 해시, 실행 id, 모델)을 지정합니다. |
| `--model-version` | `string` |  |  | 자유 입력 (text) | 실행이 알려 준 모델 버전 문자열을 지정합니다. 기본값은 기록하지 않음입니다. |
| `--accept` | `boolean` | `false` |  | 켜고 끄는 스위치 | 오류가 없으면 IR을 lean/Lawlean/Codes/<법>/ir/에 복사합니다. |
| `--lake` | `boolean` | `false` |  | 켜고 끄는 스위치 | `lake build Lawlean.Codes.<법>`을 실행해 기록합니다(백그라운드 실행 권장). |
| `--run-dir` | `string` |  |  | 자유 입력 (path) | 지시문 단계의 실행 디렉터리를 지정합니다. 기본값은 새 실행입니다. |
| `--job` (공통) | `boolean` |  |  | 켜고 끄는 스위치 | 여기서 실행하지 않고 데몬의 대기열에 올립니다. |
| `--params-file` (공통) | `path` |  |  | 자유 입력 (path) | 옵션을 이 JSON 파일에서 읽습니다. 옵션 이름을 키로 하는 객체이며, 데몬 작업의 params와 같은 키를 씁니다. 명령줄에 준 플래그가 파일보다 우선합니다. |
| `--print-params` (공통) | `boolean` |  |  | 켜고 끄는 스위치 | 실제로 적용될 옵션을 --params-file 형식의 JSON으로 출력하고, 실행하지 않고 끝냅니다. |
| `--print-run-id` (공통) | `boolean` |  |  | 켜고 끄는 스위치 | 표준 출력에는 새 실행 id만 쓰고, 진행 상황과 로그는 모두 표준 오류로 보냅니다 (셸 스크립트에서 `RUN=$(lawlean-cli ... --print-run-id)`). 명령이 실패하면 0이 아닌 값으로 끝납니다. |
| `--host` (공통) | `string` |  |  | `hosts`에서 | 모델 서버 주소. 비우면 설정된 주소를 씁니다. |
| `--allow-commit-mismatch` (공통) | `boolean` |  |  | 켜고 끄는 스위치 | --host와 함께 쓰며, 이 체크아웃과 호스트의 커밋이 달라도 올립니다. 쓰지 않으면 두 커밋을 보여 주고 멈춥니다. |

### `analysis codes-build-brief` { #analysis-codes-build-brief }

기본법 한 묶음의 실행 디렉터리와 모델에 줄 지시문(시스템·과제 프롬프트, 어휘, 계보)을 만듦 (F6.4)

종류: 도구 (명령 하나 뒤의 스크립트); 자원 등급: `cpu`

<a href="../command-flow/#analysis.codes-build-brief">명령 흐름</a>

**예시**

```bash
lawlean-cli analysis codes-build-brief --code <CODE> --chunk <CHUNK> --articles <ARTICLES>
```

| 옵션 | 타입 | 기본값 | 필수 | 값 | 설명 |
|---|---|---|---|---|---|
| `--code` | `string` |  | 예 | 다음 중 하나 `헌법`, `민법`, `상법`, `형법`, `민사소송법`, `형사소송법` | 여섯 기본법 가운데 하나를 지정합니다. |
| `--units-dir` | `string` |  |  | 자유 입력 (text) | units_<법>.jsonl이 있는 디렉터리(F6.1 출력)를 지정합니다. 기본값은 가장 최근의 codes_units 실행입니다. |
| `--no-tui` | `boolean` | `false` |  | 켜고 끄는 스위치 | 데몬이 넘기는 옵션이며 갱신 화면은 없습니다. |
| `--codes-root` | `string` |  |  | 자유 입력 (text) | 기본값은 이 저장소의 lean/Lawlean/Codes입니다. |
| `--no-corpus` | `boolean` | `false` |  | 켜고 끄는 스위치 | 코퍼스 핀과 파일 해시 검사를 건너뜁니다(시험 자료 전용). |
| `--chunk` | `string` |  | 예 | 자유 입력 (text) | 묶음 id(법-번호 형식, 예: constitution-001)를 지정합니다. |
| `--articles` | `string` |  | 예 | 자유 입력 (text) | 묶음의 조문 범위입니다(예: A1..A9 또는 A1,A3). F6.5의 state.json을 따릅니다. |
| `--prompts` | `string` |  |  | 자유 입력 (text) | system.md와 task.md가 있는 디렉터리를 지정합니다(기본: prompts/f6). |
| `--job` (공통) | `boolean` |  |  | 켜고 끄는 스위치 | 여기서 실행하지 않고 데몬의 대기열에 올립니다. |
| `--params-file` (공통) | `path` |  |  | 자유 입력 (path) | 옵션을 이 JSON 파일에서 읽습니다. 옵션 이름을 키로 하는 객체이며, 데몬 작업의 params와 같은 키를 씁니다. 명령줄에 준 플래그가 파일보다 우선합니다. |
| `--print-params` (공통) | `boolean` |  |  | 켜고 끄는 스위치 | 실제로 적용될 옵션을 --params-file 형식의 JSON으로 출력하고, 실행하지 않고 끝냅니다. |
| `--print-run-id` (공통) | `boolean` |  |  | 켜고 끄는 스위치 | 표준 출력에는 새 실행 id만 쓰고, 진행 상황과 로그는 모두 표준 오류로 보냅니다 (셸 스크립트에서 `RUN=$(lawlean-cli ... --print-run-id)`). 명령이 실패하면 0이 아닌 값으로 끝납니다. |
| `--host` (공통) | `string` |  |  | `hosts`에서 | 모델 서버 주소. 비우면 설정된 주소를 씁니다. |
| `--allow-commit-mismatch` (공통) | `boolean` |  |  | 켜고 끄는 스위치 | --host와 함께 쓰며, 이 체크아웃과 호스트의 커밋이 달라도 올립니다. 쓰지 않으면 두 커밋을 보여 주고 멈춥니다. |

### `analysis codes-build-check` { #analysis-codes-build-check }

기본법 한 묶음의 IR 파일을 구문, 범위, 상호 참조, 어휘로 검사함 (F6.3)

종류: 도구 (명령 하나 뒤의 스크립트); 자원 등급: `cpu`

<a href="../command-flow/#analysis.codes-build-check">명령 흐름</a>

**예시**

```bash
lawlean-cli analysis codes-build-check --code <CODE> --ir-file <IR_FILE>
```

| 옵션 | 타입 | 기본값 | 필수 | 값 | 설명 |
|---|---|---|---|---|---|
| `--code` | `string` |  | 예 | 다음 중 하나 `헌법`, `민법`, `상법`, `형법`, `민사소송법`, `형사소송법` | 여섯 기본법 가운데 하나를 지정합니다. |
| `--units-dir` | `string` |  |  | 자유 입력 (text) | units_<법>.jsonl이 있는 디렉터리(F6.1 출력)를 지정합니다. 기본값은 가장 최근의 codes_units 실행입니다. |
| `--no-tui` | `boolean` | `false` |  | 켜고 끄는 스위치 | 데몬이 넘기는 옵션이며 갱신 화면은 없습니다. |
| `--codes-root` | `string` |  |  | 자유 입력 (text) | 기본값은 이 저장소의 lean/Lawlean/Codes입니다. |
| `--no-corpus` | `boolean` | `false` |  | 켜고 끄는 스위치 | 코퍼스 핀과 파일 해시 검사를 건너뜁니다(시험 자료 전용). |
| `--ir-file` | `string` |  | 예 | 자유 입력 (text) | 모델이 쓴 IR 파일을 지정합니다. |
| `--chunk` | `string` |  |  | 자유 입력 (text) | 묶음 id를 지정합니다. 기본값은 IR의 `chunk` 머리말이나 파일 이름입니다. |
| `--articles` | `string` |  |  | 자유 입력 (text) | 묶음의 조문 범위입니다. IR에 모두 있어야 하고 그 밖의 조문은 없어야 합니다. |
| `--lineage` | `string` |  |  | 자유 입력 (text) | 지시문 단계의 lineage.json(프롬프트 해시, 실행 id, 모델)을 지정합니다. |
| `--model-version` | `string` |  |  | 자유 입력 (text) | 실행이 알려 준 모델 버전 문자열을 지정합니다. 기본값은 기록하지 않음입니다. |
| `--job` (공통) | `boolean` |  |  | 켜고 끄는 스위치 | 여기서 실행하지 않고 데몬의 대기열에 올립니다. |
| `--params-file` (공통) | `path` |  |  | 자유 입력 (path) | 옵션을 이 JSON 파일에서 읽습니다. 옵션 이름을 키로 하는 객체이며, 데몬 작업의 params와 같은 키를 씁니다. 명령줄에 준 플래그가 파일보다 우선합니다. |
| `--print-params` (공통) | `boolean` |  |  | 켜고 끄는 스위치 | 실제로 적용될 옵션을 --params-file 형식의 JSON으로 출력하고, 실행하지 않고 끝냅니다. |
| `--print-run-id` (공통) | `boolean` |  |  | 켜고 끄는 스위치 | 표준 출력에는 새 실행 id만 쓰고, 진행 상황과 로그는 모두 표준 오류로 보냅니다 (셸 스크립트에서 `RUN=$(lawlean-cli ... --print-run-id)`). 명령이 실패하면 0이 아닌 값으로 끝납니다. |
| `--host` (공통) | `string` |  |  | `hosts`에서 | 모델 서버 주소. 비우면 설정된 주소를 씁니다. |
| `--allow-commit-mismatch` (공통) | `boolean` |  |  | 켜고 끄는 스위치 | --host와 함께 쓰며, 이 체크아웃과 호스트의 커밋이 달라도 올립니다. 쓰지 않으면 두 커밋을 보여 주고 멈춥니다. |

### `analysis codes-build-coverage` { #analysis-codes-build-coverage }

채택된 IR이 기본법을 얼마나 덮는지 법 단위로 셈 (F6.3)

종류: 도구 (명령 하나 뒤의 스크립트); 자원 등급: `cpu`

<a href="../command-flow/#analysis.codes-build-coverage">명령 흐름</a>

**예시**

```bash
lawlean-cli analysis codes-build-coverage --code <CODE>
```

| 옵션 | 타입 | 기본값 | 필수 | 값 | 설명 |
|---|---|---|---|---|---|
| `--code` | `string` |  | 예 | 다음 중 하나 `헌법`, `민법`, `상법`, `형법`, `민사소송법`, `형사소송법` | 여섯 기본법 가운데 하나를 지정합니다. |
| `--units-dir` | `string` |  |  | 자유 입력 (text) | units_<법>.jsonl이 있는 디렉터리(F6.1 출력)를 지정합니다. 기본값은 가장 최근의 codes_units 실행입니다. |
| `--no-tui` | `boolean` | `false` |  | 켜고 끄는 스위치 | 데몬이 넘기는 옵션이며 갱신 화면은 없습니다. |
| `--codes-root` | `string` |  |  | 자유 입력 (text) | 기본값은 이 저장소의 lean/Lawlean/Codes입니다. |
| `--no-corpus` | `boolean` | `false` |  | 켜고 끄는 스위치 | 코퍼스 핀과 파일 해시 검사를 건너뜁니다(시험 자료 전용). |
| `--job` (공통) | `boolean` |  |  | 켜고 끄는 스위치 | 여기서 실행하지 않고 데몬의 대기열에 올립니다. |
| `--params-file` (공통) | `path` |  |  | 자유 입력 (path) | 옵션을 이 JSON 파일에서 읽습니다. 옵션 이름을 키로 하는 객체이며, 데몬 작업의 params와 같은 키를 씁니다. 명령줄에 준 플래그가 파일보다 우선합니다. |
| `--print-params` (공통) | `boolean` |  |  | 켜고 끄는 스위치 | 실제로 적용될 옵션을 --params-file 형식의 JSON으로 출력하고, 실행하지 않고 끝냅니다. |
| `--print-run-id` (공통) | `boolean` |  |  | 켜고 끄는 스위치 | 표준 출력에는 새 실행 id만 쓰고, 진행 상황과 로그는 모두 표준 오류로 보냅니다 (셸 스크립트에서 `RUN=$(lawlean-cli ... --print-run-id)`). 명령이 실패하면 0이 아닌 값으로 끝납니다. |
| `--host` (공통) | `string` |  |  | `hosts`에서 | 모델 서버 주소. 비우면 설정된 주소를 씁니다. |
| `--allow-commit-mismatch` (공통) | `boolean` |  |  | 켜고 끄는 스위치 | --host와 함께 쓰며, 이 체크아웃과 호스트의 커밋이 달라도 올립니다. 쓰지 않으면 두 커밋을 보여 주고 멈춥니다. |

### `analysis codes-build-init` { #analysis-codes-build-init }

채택된 IR로 기본법의 빈 Lean 모듈(등록부, 검토표)을 씀 (F6.3)

종류: 도구 (명령 하나 뒤의 스크립트); 자원 등급: `cpu`

<a href="../command-flow/#analysis.codes-build-init">명령 흐름</a>

**예시**

```bash
lawlean-cli analysis codes-build-init --code <CODE>
```

| 옵션 | 타입 | 기본값 | 필수 | 값 | 설명 |
|---|---|---|---|---|---|
| `--code` | `string` |  | 예 | 다음 중 하나 `헌법`, `민법`, `상법`, `형법`, `민사소송법`, `형사소송법` | 여섯 기본법 가운데 하나를 지정합니다. |
| `--units-dir` | `string` |  |  | 자유 입력 (text) | units_<법>.jsonl이 있는 디렉터리(F6.1 출력)를 지정합니다. 기본값은 가장 최근의 codes_units 실행입니다. |
| `--no-tui` | `boolean` | `false` |  | 켜고 끄는 스위치 | 데몬이 넘기는 옵션이며 갱신 화면은 없습니다. |
| `--codes-root` | `string` |  |  | 자유 입력 (text) | 기본값은 이 저장소의 lean/Lawlean/Codes입니다. |
| `--no-corpus` | `boolean` | `false` |  | 켜고 끄는 스위치 | 코퍼스 핀과 파일 해시 검사를 건너뜁니다(시험 자료 전용). |
| `--job` (공통) | `boolean` |  |  | 켜고 끄는 스위치 | 여기서 실행하지 않고 데몬의 대기열에 올립니다. |
| `--params-file` (공통) | `path` |  |  | 자유 입력 (path) | 옵션을 이 JSON 파일에서 읽습니다. 옵션 이름을 키로 하는 객체이며, 데몬 작업의 params와 같은 키를 씁니다. 명령줄에 준 플래그가 파일보다 우선합니다. |
| `--print-params` (공통) | `boolean` |  |  | 켜고 끄는 스위치 | 실제로 적용될 옵션을 --params-file 형식의 JSON으로 출력하고, 실행하지 않고 끝냅니다. |
| `--print-run-id` (공통) | `boolean` |  |  | 켜고 끄는 스위치 | 표준 출력에는 새 실행 id만 쓰고, 진행 상황과 로그는 모두 표준 오류로 보냅니다 (셸 스크립트에서 `RUN=$(lawlean-cli ... --print-run-id)`). 명령이 실패하면 0이 아닌 값으로 끝납니다. |
| `--host` (공통) | `string` |  |  | `hosts`에서 | 모델 서버 주소. 비우면 설정된 주소를 씁니다. |
| `--allow-commit-mismatch` (공통) | `boolean` |  |  | 켜고 끄는 스위치 | --host와 함께 쓰며, 이 체크아웃과 호스트의 커밋이 달라도 올립니다. 쓰지 않으면 두 커밋을 보여 주고 멈춥니다. |

### `analysis codes-chunks` { #analysis-codes-chunks }

여섯 기본법을 편·장·절 경계에서 끊어 조문 20개 안팎의 순서 있는 묶음으로 나누고 재개 가능한 state.json을 씀 (F6.5)

종류: 도구 (명령 하나 뒤의 스크립트); 자원 등급: `cpu`

<a href="../command-flow/#analysis.codes-chunks">명령 흐름</a>

**예시**

```bash
lawlean-cli analysis codes-chunks
```

| 옵션 | 타입 | 기본값 | 필수 | 값 | 설명 |
|---|---|---|---|---|---|
| `--units-run` | `string` |  |  | 자유 입력 (text) | units 실행(out/runs 아래 id 또는 디렉터리)을 지정합니다. |
| `--target` | `integer` | `20` |  | 자유 입력 (number) | 묶음 하나당 살아 있는 조문 수의 목표를 지정합니다. |
| `--codes` (반복 가능) | `string` |  |  | 자유 입력 (text); `@파일` 가능 | 나열할 법을 지정합니다(기본값은 여섯 법 전부). |
| `--resume` | `boolean` | `false` |  | 켜고 끄는 스위치 | --out 안의 state.json을 이어 갑니다. 끝난 묶음은 두고 나머지를 다시 계산합니다. |
| `--no-tui --plain` | `boolean` | `false` |  | 켜고 끄는 스위치 | 갱신되는 표 대신 한 줄씩 상태를 출력합니다. |
| `--job` (공통) | `boolean` |  |  | 켜고 끄는 스위치 | 여기서 실행하지 않고 데몬의 대기열에 올립니다. |
| `--params-file` (공통) | `path` |  |  | 자유 입력 (path) | 옵션을 이 JSON 파일에서 읽습니다. 옵션 이름을 키로 하는 객체이며, 데몬 작업의 params와 같은 키를 씁니다. 명령줄에 준 플래그가 파일보다 우선합니다. |
| `--print-params` (공통) | `boolean` |  |  | 켜고 끄는 스위치 | 실제로 적용될 옵션을 --params-file 형식의 JSON으로 출력하고, 실행하지 않고 끝냅니다. |
| `--print-run-id` (공통) | `boolean` |  |  | 켜고 끄는 스위치 | 표준 출력에는 새 실행 id만 쓰고, 진행 상황과 로그는 모두 표준 오류로 보냅니다 (셸 스크립트에서 `RUN=$(lawlean-cli ... --print-run-id)`). 명령이 실패하면 0이 아닌 값으로 끝납니다. |
| `--host` (공통) | `string` |  |  | `hosts`에서 | 모델 서버 주소. 비우면 설정된 주소를 씁니다. |
| `--allow-commit-mismatch` (공통) | `boolean` |  |  | 켜고 끄는 스위치 | --host와 함께 쓰며, 이 체크아웃과 호스트의 커밋이 달라도 올립니다. 쓰지 않으면 두 커밋을 보여 주고 멈춥니다. |

### `analysis codes-free-all` { #analysis-codes-free-all }

하네스 없는 실행의 덮음, 출처, 검사를 한 실행 디렉터리에 함께 만듦 (`FN3`, `FN4`, `FN5`)

종류: 도구 (명령 하나 뒤의 스크립트); 자원 등급: `cpu`

<a href="../command-flow/#analysis.codes-free-all">명령 흐름</a>

**예시**

```bash
lawlean-cli analysis codes-free-all --run <RUN>
```

| 옵션 | 타입 | 기본값 | 필수 | 값 | 설명 |
|---|---|---|---|---|---|
| `--run` | `string` |  | 예 | `runs`에서 | 점검할 하네스 없는 실행(out/runs 아래 id 또는 디렉터리)을 지정합니다. |
| `--no-tui --plain` | `boolean` | `false` |  | 켜고 끄는 스위치 | 상태 줄로 출력합니다 (기본값. 단계 래퍼를 위해 남겨 둠) |
| `--units` | `path` |  |  | `runs`에서 | 단위 목록(units_<법>.jsonl) 또는 그것을 가진 units 실행을 지정합니다. |
| `--code` | `string` | `constitution` |  | 자유 입력 (text) | --units가 실행 디렉터리일 때 목록의 기본법 이름을 지정합니다. |
| `--articles` | `string` |  |  | 자유 입력 (text) | 점검할 조문 범위입니다(예: 1-39). 기본값은 전체입니다. |
| `--lake-dir` | `path` |  |  | 자유 입력 (path) | 파일을 하나씩 실행할 Lake 프로젝트를 지정합니다. 기본값은 작업 공간의 lean/입니다. |
| `--job` (공통) | `boolean` |  |  | 켜고 끄는 스위치 | 여기서 실행하지 않고 데몬의 대기열에 올립니다. |
| `--params-file` (공통) | `path` |  |  | 자유 입력 (path) | 옵션을 이 JSON 파일에서 읽습니다. 옵션 이름을 키로 하는 객체이며, 데몬 작업의 params와 같은 키를 씁니다. 명령줄에 준 플래그가 파일보다 우선합니다. |
| `--print-params` (공통) | `boolean` |  |  | 켜고 끄는 스위치 | 실제로 적용될 옵션을 --params-file 형식의 JSON으로 출력하고, 실행하지 않고 끝냅니다. |
| `--print-run-id` (공통) | `boolean` |  |  | 켜고 끄는 스위치 | 표준 출력에는 새 실행 id만 쓰고, 진행 상황과 로그는 모두 표준 오류로 보냅니다 (셸 스크립트에서 `RUN=$(lawlean-cli ... --print-run-id)`). 명령이 실패하면 0이 아닌 값으로 끝납니다. |
| `--host` (공통) | `string` |  |  | `hosts`에서 | 모델 서버 주소. 비우면 설정된 주소를 씁니다. |
| `--allow-commit-mismatch` (공통) | `boolean` |  |  | 켜고 끄는 스위치 | --host와 함께 쓰며, 이 체크아웃과 호스트의 커밋이 달라도 올립니다. 쓰지 않으면 두 커밋을 보여 주고 멈춥니다. |

### `analysis codes-free-check` { #analysis-codes-free-check }

하네스 없는 실행(파일 또는 Lake 프로젝트)을 컴파일하고 해석 사이의 관계를 뽑으며 충족 가능한 정리가 없는 파일에 표시함 (FN5)

종류: 도구 (명령 하나 뒤의 스크립트); 자원 등급: `cpu`

<a href="../command-flow/#analysis.codes-free-check">명령 흐름</a>

**예시**

```bash
lawlean-cli analysis codes-free-check --run <RUN>
```

| 옵션 | 타입 | 기본값 | 필수 | 값 | 설명 |
|---|---|---|---|---|---|
| `--run` | `string` |  | 예 | `runs`에서 | 점검할 하네스 없는 실행(out/runs 아래 id 또는 디렉터리)을 지정합니다. |
| `--no-tui --plain` | `boolean` | `false` |  | 켜고 끄는 스위치 | 상태 줄로 출력합니다 (기본값. 단계 래퍼를 위해 남겨 둠) |
| `--lake-dir` | `path` |  |  | 자유 입력 (path) | 파일을 하나씩 실행할 Lake 프로젝트를 지정합니다. 기본값은 작업 공간의 lean/입니다. |
| `--job` (공통) | `boolean` |  |  | 켜고 끄는 스위치 | 여기서 실행하지 않고 데몬의 대기열에 올립니다. |
| `--params-file` (공통) | `path` |  |  | 자유 입력 (path) | 옵션을 이 JSON 파일에서 읽습니다. 옵션 이름을 키로 하는 객체이며, 데몬 작업의 params와 같은 키를 씁니다. 명령줄에 준 플래그가 파일보다 우선합니다. |
| `--print-params` (공통) | `boolean` |  |  | 켜고 끄는 스위치 | 실제로 적용될 옵션을 --params-file 형식의 JSON으로 출력하고, 실행하지 않고 끝냅니다. |
| `--print-run-id` (공통) | `boolean` |  |  | 켜고 끄는 스위치 | 표준 출력에는 새 실행 id만 쓰고, 진행 상황과 로그는 모두 표준 오류로 보냅니다 (셸 스크립트에서 `RUN=$(lawlean-cli ... --print-run-id)`). 명령이 실패하면 0이 아닌 값으로 끝납니다. |
| `--host` (공통) | `string` |  |  | `hosts`에서 | 모델 서버 주소. 비우면 설정된 주소를 씁니다. |
| `--allow-commit-mismatch` (공통) | `boolean` |  |  | 켜고 끄는 스위치 | --host와 함께 쓰며, 이 체크아웃과 호스트의 커밋이 달라도 올립니다. 쓰지 않으면 두 커밋을 보여 주고 멈춥니다. |

### `analysis codes-free-coverage` { #analysis-codes-free-coverage }

하네스 없이 쓴 Lean 파일이 단위 목록의 어느 조·항·호를 덮는지(덮음, 그럴듯함, 빠짐)를 근거와 함께 냄 (FN3)

종류: 도구 (명령 하나 뒤의 스크립트); 자원 등급: `cpu`

<a href="../command-flow/#analysis.codes-free-coverage">명령 흐름</a>

**예시**

```bash
lawlean-cli analysis codes-free-coverage --run <RUN>
```

| 옵션 | 타입 | 기본값 | 필수 | 값 | 설명 |
|---|---|---|---|---|---|
| `--run` | `string` |  | 예 | `runs`에서 | 점검할 하네스 없는 실행(out/runs 아래 id 또는 디렉터리)을 지정합니다. |
| `--no-tui --plain` | `boolean` | `false` |  | 켜고 끄는 스위치 | 상태 줄로 출력합니다 (기본값. 단계 래퍼를 위해 남겨 둠) |
| `--units` | `path` |  |  | `runs`에서 | 단위 목록(units_<법>.jsonl) 또는 그것을 가진 units 실행을 지정합니다. |
| `--code` | `string` | `constitution` |  | 자유 입력 (text) | --units가 실행 디렉터리일 때 목록의 기본법 이름을 지정합니다. |
| `--articles` | `string` |  |  | 자유 입력 (text) | 점검할 조문 범위입니다(예: 1-39). 기본값은 전체입니다. |
| `--job` (공통) | `boolean` |  |  | 켜고 끄는 스위치 | 여기서 실행하지 않고 데몬의 대기열에 올립니다. |
| `--params-file` (공통) | `path` |  |  | 자유 입력 (path) | 옵션을 이 JSON 파일에서 읽습니다. 옵션 이름을 키로 하는 객체이며, 데몬 작업의 params와 같은 키를 씁니다. 명령줄에 준 플래그가 파일보다 우선합니다. |
| `--print-params` (공통) | `boolean` |  |  | 켜고 끄는 스위치 | 실제로 적용될 옵션을 --params-file 형식의 JSON으로 출력하고, 실행하지 않고 끝냅니다. |
| `--print-run-id` (공통) | `boolean` |  |  | 켜고 끄는 스위치 | 표준 출력에는 새 실행 id만 쓰고, 진행 상황과 로그는 모두 표준 오류로 보냅니다 (셸 스크립트에서 `RUN=$(lawlean-cli ... --print-run-id)`). 명령이 실패하면 0이 아닌 값으로 끝납니다. |
| `--host` (공통) | `string` |  |  | `hosts`에서 | 모델 서버 주소. 비우면 설정된 주소를 씁니다. |
| `--allow-commit-mismatch` (공통) | `boolean` |  |  | 켜고 끄는 스위치 | --host와 함께 쓰며, 이 체크아웃과 호스트의 커밋이 달라도 올립니다. 쓰지 않으면 두 커밋을 보여 주고 멈춥니다. |

### `analysis codes-free-join` { #analysis-codes-free-join }

하네스 없는 쪽의 후보(관계, 노트의 검토 후보)와 하네스 쪽의 후보(IR 후보, 심사 판정)를 단위마다 합쳐 일치, 한쪽만, 충돌로 나눔. 후보 흐름용 findings.jsonl도 냄 (FN6)

종류: 도구 (명령 하나 뒤의 스크립트); 자원 등급: `cpu`

<a href="../command-flow/#analysis.codes-free-join">명령 흐름</a>

**예시**

```bash
lawlean-cli analysis codes-free-join --run <RUN>
```

| 옵션 | 타입 | 기본값 | 필수 | 값 | 설명 |
|---|---|---|---|---|---|
| `--run` | `string` |  | 예 | `runs`에서 | 점검할 하네스 없는 실행(out/runs 아래 id 또는 디렉터리)을 지정합니다. |
| `--no-tui --plain` | `boolean` | `false` |  | 켜고 끄는 스위치 | 상태 줄로 출력합니다 (기본값. 단계 래퍼를 위해 남겨 둠) |
| `--units` | `path` |  |  | `runs`에서 | 단위 목록(units_<법>.jsonl) 또는 그것을 가진 units 실행을 지정합니다. |
| `--code` | `string` | `constitution` |  | 자유 입력 (text) | --units가 실행 디렉터리일 때 목록의 기본법 이름을 지정합니다. |
| `--articles` | `string` |  |  | 자유 입력 (text) | 점검할 조문 범위입니다(예: 1-39). 기본값은 전체입니다. |
| `--harness-run` (반복 가능) | `string` |  |  | 자유 입력 (text); `@파일` 가능 | f6-interpret 실행(ir/*.codes, issues.json)을 지정합니다. 여러 번 쓸 수 있습니다. |
| `--judge-run` (반복 가능) | `string` |  |  | 자유 입력 (text); `@파일` 가능 | codes_judge 실행(key/key.json, verdicts/*.jsonl)을 지정합니다. 여러 번 쓸 수 있습니다. |
| `--compare-run` (반복 가능) | `string` |  |  | 자유 입력 (text); `@파일` 가능 | f6_compare 실행(하네스 쪽 pass2 문제 목록)을 지정합니다. 여러 번 쓸 수 있습니다. |
| `--relations` | `path` |  |  | 자유 입력 (path) | 이전 검사의 relations.jsonl을 지정합니다. 기본값은 Lean 파일에서 다시 계산합니다. |
| `--review` | `path` |  |  | 자유 입력 (path) | 이전 검토의 review.jsonl을 지정합니다. 기본값은 노트가 있으면 다시 계산합니다. |
| `--prefix` | `string` |  |  | 자유 입력 (text) | 법령 uid 접두어입니다. 기본값은 단위 목록에서 읽고, 없으면 L001444입니다. |
| `--job` (공통) | `boolean` |  |  | 켜고 끄는 스위치 | 여기서 실행하지 않고 데몬의 대기열에 올립니다. |
| `--params-file` (공통) | `path` |  |  | 자유 입력 (path) | 옵션을 이 JSON 파일에서 읽습니다. 옵션 이름을 키로 하는 객체이며, 데몬 작업의 params와 같은 키를 씁니다. 명령줄에 준 플래그가 파일보다 우선합니다. |
| `--print-params` (공통) | `boolean` |  |  | 켜고 끄는 스위치 | 실제로 적용될 옵션을 --params-file 형식의 JSON으로 출력하고, 실행하지 않고 끝냅니다. |
| `--print-run-id` (공통) | `boolean` |  |  | 켜고 끄는 스위치 | 표준 출력에는 새 실행 id만 쓰고, 진행 상황과 로그는 모두 표준 오류로 보냅니다 (셸 스크립트에서 `RUN=$(lawlean-cli ... --print-run-id)`). 명령이 실패하면 0이 아닌 값으로 끝납니다. |
| `--host` (공통) | `string` |  |  | `hosts`에서 | 모델 서버 주소. 비우면 설정된 주소를 씁니다. |
| `--allow-commit-mismatch` (공통) | `boolean` |  |  | 켜고 끄는 스위치 | --host와 함께 쓰며, 이 체크아웃과 호스트의 커밋이 달라도 올립니다. 쓰지 않으면 두 커밋을 보여 주고 멈춥니다. |

### `analysis codes-free-notes-check` { #analysis-codes-free-notes-check }

하네스 없는 실행의 `NOTES` 파일을 `NOTES` 스키마와 `Lean` 소스에 맞춰 검사함 (FR2)

종류: 도구 (명령 하나 뒤의 스크립트); 자원 등급: `cpu`

<a href="../command-flow/#analysis.codes-free-notes-check">명령 흐름</a>

**예시**

```bash
lawlean-cli analysis codes-free-notes-check --run <RUN>
```

| 옵션 | 타입 | 기본값 | 필수 | 값 | 설명 |
|---|---|---|---|---|---|
| `--run` | `string` |  | 예 | `runs`에서 | 점검할 하네스 없는 실행(out/runs 아래 id 또는 디렉터리)을 지정합니다. |
| `--no-tui --plain` | `boolean` | `false` |  | 켜고 끄는 스위치 | 상태 줄로 출력합니다 (기본값. 단계 래퍼를 위해 남겨 둠) |
| `--units` | `path` |  |  | `runs`에서 | 단위 목록(units_<법>.jsonl) 또는 그것을 가진 units 실행을 지정합니다. |
| `--code` | `string` | `constitution` |  | 자유 입력 (text) | --units가 실행 디렉터리일 때 목록의 기본법 이름을 지정합니다. |
| `--articles` | `string` |  |  | 자유 입력 (text) | 점검할 조문 범위입니다(예: 1-39). 기본값은 전체입니다. |
| `--strict` | `boolean` | `false` |  | 켜고 끄는 스위치 | 오류가 있으면 종료 코드 1로 끝냅니다. |
| `--job` (공통) | `boolean` |  |  | 켜고 끄는 스위치 | 여기서 실행하지 않고 데몬의 대기열에 올립니다. |
| `--params-file` (공통) | `path` |  |  | 자유 입력 (path) | 옵션을 이 JSON 파일에서 읽습니다. 옵션 이름을 키로 하는 객체이며, 데몬 작업의 params와 같은 키를 씁니다. 명령줄에 준 플래그가 파일보다 우선합니다. |
| `--print-params` (공통) | `boolean` |  |  | 켜고 끄는 스위치 | 실제로 적용될 옵션을 --params-file 형식의 JSON으로 출력하고, 실행하지 않고 끝냅니다. |
| `--print-run-id` (공통) | `boolean` |  |  | 켜고 끄는 스위치 | 표준 출력에는 새 실행 id만 쓰고, 진행 상황과 로그는 모두 표준 오류로 보냅니다 (셸 스크립트에서 `RUN=$(lawlean-cli ... --print-run-id)`). 명령이 실패하면 0이 아닌 값으로 끝납니다. |
| `--host` (공통) | `string` |  |  | `hosts`에서 | 모델 서버 주소. 비우면 설정된 주소를 씁니다. |
| `--allow-commit-mismatch` (공통) | `boolean` |  |  | 켜고 끄는 스위치 | --host와 함께 쓰며, 이 체크아웃과 호스트의 커밋이 달라도 올립니다. 쓰지 않으면 두 커밋을 보여 주고 멈춥니다. |

### `analysis codes-free-postpass` { #analysis-codes-free-postpass }

하네스 없는 실행의 결과를 모듈과 조마다 점검함: 증명되지 않은 해석, sorry와 공리, 노트가 말하는 개수·이름이 Lean 파일과 어긋나는 곳, 오래된 상호 참조, 덮지 못한 단위 (FN2)

종류: 도구 (명령 하나 뒤의 스크립트); 자원 등급: `cpu`

<a href="../command-flow/#analysis.codes-free-postpass">명령 흐름</a>

**예시**

```bash
lawlean-cli analysis codes-free-postpass --run <RUN>
```

| 옵션 | 타입 | 기본값 | 필수 | 값 | 설명 |
|---|---|---|---|---|---|
| `--run` | `string` |  | 예 | `runs`에서 | 점검할 하네스 없는 실행(out/runs 아래 id 또는 디렉터리)을 지정합니다. |
| `--no-tui --plain` | `boolean` | `false` |  | 켜고 끄는 스위치 | 상태 줄로 출력합니다 (기본값. 단계 래퍼를 위해 남겨 둠) |
| `--units` | `path` |  |  | `runs`에서 | 단위 목록(units_<법>.jsonl) 또는 그것을 가진 units 실행을 지정합니다. |
| `--code` | `string` | `constitution` |  | 자유 입력 (text) | --units가 실행 디렉터리일 때 목록의 기본법 이름을 지정합니다. |
| `--articles` | `string` |  |  | 자유 입력 (text) | 점검할 조문 범위입니다(예: 1-39). 기본값은 전체입니다. |
| `--strict` | `boolean` | `false` |  | 켜고 끄는 스위치 | 검토할 행이 있으면 종료 코드 1로 끝냅니다. |
| `--job` (공통) | `boolean` |  |  | 켜고 끄는 스위치 | 여기서 실행하지 않고 데몬의 대기열에 올립니다. |
| `--params-file` (공통) | `path` |  |  | 자유 입력 (path) | 옵션을 이 JSON 파일에서 읽습니다. 옵션 이름을 키로 하는 객체이며, 데몬 작업의 params와 같은 키를 씁니다. 명령줄에 준 플래그가 파일보다 우선합니다. |
| `--print-params` (공통) | `boolean` |  |  | 켜고 끄는 스위치 | 실제로 적용될 옵션을 --params-file 형식의 JSON으로 출력하고, 실행하지 않고 끝냅니다. |
| `--print-run-id` (공통) | `boolean` |  |  | 켜고 끄는 스위치 | 표준 출력에는 새 실행 id만 쓰고, 진행 상황과 로그는 모두 표준 오류로 보냅니다 (셸 스크립트에서 `RUN=$(lawlean-cli ... --print-run-id)`). 명령이 실패하면 0이 아닌 값으로 끝납니다. |
| `--host` (공통) | `string` |  |  | `hosts`에서 | 모델 서버 주소. 비우면 설정된 주소를 씁니다. |
| `--allow-commit-mismatch` (공통) | `boolean` |  |  | 켜고 끄는 스위치 | --host와 함께 쓰며, 이 체크아웃과 호스트의 커밋이 달라도 올립니다. 쓰지 않으면 두 커밋을 보여 주고 멈춥니다. |

### `analysis codes-free-record` { #analysis-codes-free-record }

하네스 없는 실행의 매니페스트에 넣을 출처 블록(모델, 프롬프트와 파일 해시, 도구 체인, 정리별 공리, 개수)을 만듦 (FN4)

종류: 도구 (명령 하나 뒤의 스크립트); 자원 등급: `cpu`

<a href="../command-flow/#analysis.codes-free-record">명령 흐름</a>

**예시**

```bash
lawlean-cli analysis codes-free-record --run <RUN>
```

| 옵션 | 타입 | 기본값 | 필수 | 값 | 설명 |
|---|---|---|---|---|---|
| `--run` | `string` |  | 예 | `runs`에서 | 점검할 하네스 없는 실행(out/runs 아래 id 또는 디렉터리)을 지정합니다. |
| `--no-tui --plain` | `boolean` | `false` |  | 켜고 끄는 스위치 | 상태 줄로 출력합니다 (기본값. 단계 래퍼를 위해 남겨 둠) |
| `--lake-dir` | `path` |  |  | 자유 입력 (path) | 파일을 하나씩 실행할 Lake 프로젝트를 지정합니다. 기본값은 작업 공간의 lean/입니다. |
| `--manifest-out` | `path` |  |  | 자유 입력 (path) | 출처 블록을 넣은 매니페스트를 이 파일에 씁니다. |
| `--in-place` | `boolean` | `false` |  | 켜고 끄는 스위치 | 실행 자체의 manifest.json을 고쳐 씁니다. |
| `--dry-run` | `boolean` | `false` |  | 켜고 끄는 스위치 | 출처 JSON만 출력합니다(나머지 둘이 없으면 기본값). |
| `--check-json` | `path` |  |  | 자유 입력 (path) | 컴파일 결과를 가져올 이전 검사의 check.json을 지정합니다. |
| `--no-axioms` | `boolean` | `false` |  | 켜고 끄는 스위치 | `#print axioms` 컴파일을 건너뜁니다. |
| `--job` (공통) | `boolean` |  |  | 켜고 끄는 스위치 | 여기서 실행하지 않고 데몬의 대기열에 올립니다. |
| `--params-file` (공통) | `path` |  |  | 자유 입력 (path) | 옵션을 이 JSON 파일에서 읽습니다. 옵션 이름을 키로 하는 객체이며, 데몬 작업의 params와 같은 키를 씁니다. 명령줄에 준 플래그가 파일보다 우선합니다. |
| `--print-params` (공통) | `boolean` |  |  | 켜고 끄는 스위치 | 실제로 적용될 옵션을 --params-file 형식의 JSON으로 출력하고, 실행하지 않고 끝냅니다. |
| `--print-run-id` (공통) | `boolean` |  |  | 켜고 끄는 스위치 | 표준 출력에는 새 실행 id만 쓰고, 진행 상황과 로그는 모두 표준 오류로 보냅니다 (셸 스크립트에서 `RUN=$(lawlean-cli ... --print-run-id)`). 명령이 실패하면 0이 아닌 값으로 끝납니다. |
| `--host` (공통) | `string` |  |  | `hosts`에서 | 모델 서버 주소. 비우면 설정된 주소를 씁니다. |
| `--allow-commit-mismatch` (공통) | `boolean` |  |  | 켜고 끄는 스위치 | --host와 함께 쓰며, 이 체크아웃과 호스트의 커밋이 달라도 올립니다. 쓰지 않으면 두 커밋을 보여 주고 멈춥니다. |

### `analysis codes-free-review` { #analysis-codes-free-review }

하네스 없는 실행의 검토 기록(조마다 review.jsonl과 review_sheet.md)을 만듦 (FR3)

종류: 도구 (명령 하나 뒤의 스크립트); 자원 등급: `cpu`

<a href="../command-flow/#analysis.codes-free-review">명령 흐름</a>

**예시**

```bash
lawlean-cli analysis codes-free-review --run <RUN>
```

| 옵션 | 타입 | 기본값 | 필수 | 값 | 설명 |
|---|---|---|---|---|---|
| `--run` | `string` |  | 예 | `runs`에서 | 점검할 하네스 없는 실행(out/runs 아래 id 또는 디렉터리)을 지정합니다. |
| `--no-tui --plain` | `boolean` | `false` |  | 켜고 끄는 스위치 | 상태 줄로 출력합니다 (기본값. 단계 래퍼를 위해 남겨 둠) |
| `--units` | `path` |  |  | `runs`에서 | 단위 목록(units_<법>.jsonl) 또는 그것을 가진 units 실행을 지정합니다. |
| `--code` | `string` | `constitution` |  | 자유 입력 (text) | --units가 실행 디렉터리일 때 목록의 기본법 이름을 지정합니다. |
| `--articles` | `string` |  |  | 자유 입력 (text) | 점검할 조문 범위입니다(예: 1-39). 기본값은 전체입니다. |
| `--relations` | `path` |  |  | 자유 입력 (path) | 이전 검사의 relations.jsonl을 지정합니다. 기본값은 Lean 파일에서 다시 계산합니다. |
| `--coverage` | `path` |  |  | 자유 입력 (path) | 이전 포함 검사의 coverage.jsonl을 지정합니다. 기본값은 다시 계산합니다. |
| `--job` (공통) | `boolean` |  |  | 켜고 끄는 스위치 | 여기서 실행하지 않고 데몬의 대기열에 올립니다. |
| `--params-file` (공통) | `path` |  |  | 자유 입력 (path) | 옵션을 이 JSON 파일에서 읽습니다. 옵션 이름을 키로 하는 객체이며, 데몬 작업의 params와 같은 키를 씁니다. 명령줄에 준 플래그가 파일보다 우선합니다. |
| `--print-params` (공통) | `boolean` |  |  | 켜고 끄는 스위치 | 실제로 적용될 옵션을 --params-file 형식의 JSON으로 출력하고, 실행하지 않고 끝냅니다. |
| `--print-run-id` (공통) | `boolean` |  |  | 켜고 끄는 스위치 | 표준 출력에는 새 실행 id만 쓰고, 진행 상황과 로그는 모두 표준 오류로 보냅니다 (셸 스크립트에서 `RUN=$(lawlean-cli ... --print-run-id)`). 명령이 실패하면 0이 아닌 값으로 끝납니다. |
| `--host` (공통) | `string` |  |  | `hosts`에서 | 모델 서버 주소. 비우면 설정된 주소를 씁니다. |
| `--allow-commit-mismatch` (공통) | `boolean` |  |  | 켜고 끄는 스위치 | --host와 함께 쓰며, 이 체크아웃과 호스트의 커밋이 달라도 올립니다. 쓰지 않으면 두 커밋을 보여 주고 멈춥니다. |

### `analysis codes-free-vocab` { #analysis-codes-free-vocab }

하네스 없는 실행의 모듈들이 함께 쓰는 어휘 후보(타입, 생성자, Reading 이름, 주체, 따옴표 용어)를 용어층에 연결해 냄 (FN8)

종류: 도구 (명령 하나 뒤의 스크립트); 자원 등급: `cpu`

<a href="../command-flow/#analysis.codes-free-vocab">명령 흐름</a>

**예시**

```bash
lawlean-cli analysis codes-free-vocab --run <RUN>
```

| 옵션 | 타입 | 기본값 | 필수 | 값 | 설명 |
|---|---|---|---|---|---|
| `--run` | `string` |  | 예 | `runs`에서 | 점검할 하네스 없는 실행(out/runs 아래 id 또는 디렉터리)을 지정합니다. |
| `--no-tui --plain` | `boolean` | `false` |  | 켜고 끄는 스위치 | 상태 줄로 출력합니다 (기본값. 단계 래퍼를 위해 남겨 둠) |
| `--terms` | `path` |  |  | 자유 입력 (path) | 용어층 terms.tsv를 지정합니다. 기본값은 vocab/terms/terms.tsv입니다. |
| `--against` | `path` |  |  | 자유 입력 (path) | 이전 vocab_candidates.jsonl을 지정하면 새로 생긴 이름을 따로 냅니다. |
| `--job` (공통) | `boolean` |  |  | 켜고 끄는 스위치 | 여기서 실행하지 않고 데몬의 대기열에 올립니다. |
| `--params-file` (공통) | `path` |  |  | 자유 입력 (path) | 옵션을 이 JSON 파일에서 읽습니다. 옵션 이름을 키로 하는 객체이며, 데몬 작업의 params와 같은 키를 씁니다. 명령줄에 준 플래그가 파일보다 우선합니다. |
| `--print-params` (공통) | `boolean` |  |  | 켜고 끄는 스위치 | 실제로 적용될 옵션을 --params-file 형식의 JSON으로 출력하고, 실행하지 않고 끝냅니다. |
| `--print-run-id` (공통) | `boolean` |  |  | 켜고 끄는 스위치 | 표준 출력에는 새 실행 id만 쓰고, 진행 상황과 로그는 모두 표준 오류로 보냅니다 (셸 스크립트에서 `RUN=$(lawlean-cli ... --print-run-id)`). 명령이 실패하면 0이 아닌 값으로 끝납니다. |
| `--host` (공통) | `string` |  |  | `hosts`에서 | 모델 서버 주소. 비우면 설정된 주소를 씁니다. |
| `--allow-commit-mismatch` (공통) | `boolean` |  |  | 켜고 끄는 스위치 | --host와 함께 쓰며, 이 체크아웃과 호스트의 커밋이 달라도 올립니다. 쓰지 않으면 두 커밋을 보여 주고 멈춥니다. |

### `analysis codes-judge-packets` { #analysis-codes-judge-packets }

기본법 단위에서 층화 표본을 시드로 뽑아 눈가림 판정 묶음, 평가표, 심은 변형본을 만듦 (F6.6)

종류: 도구 (명령 하나 뒤의 스크립트); 자원 등급: `cpu`

<a href="../command-flow/#analysis.codes-judge-packets">명령 흐름</a>

**예시**

```bash
lawlean-cli analysis codes-judge-packets --units <UNITS>
```

| 옵션 | 타입 | 기본값 | 필수 | 값 | 설명 |
|---|---|---|---|---|---|
| `--units` | `string` |  | 예 | `runs`에서 | 단위 기록 jsonl 파일을 지정합니다(PLAN_F6 5절). |
| `--texts` | `string` |  |  | 자유 입력 (text) | 단위 id와 본문을 담은 jsonl 파일입니다. 없으면 각 기록의 본문 필드를 씁니다. |
| `--seed` (공통) | `integer` | `20261222` |  | 자유 입력 (number) | 무작위 표본의 시드. 같은 실행을 되풀이할 수 있게 합니다. |
| `--fraction` | `number` | `0.1` |  | 자유 입력 (number) | 층마다 뽑을 단위의 비율을 지정합니다(기본 0.10). |
| `--mutants-per-op` | `integer` | `0` |  | 자유 입력 (number) | 변형 연산마다 시드로 만든 변형본을 최대 N개 더합니다(보정에는 30개 이상). |
| `--job` (공통) | `boolean` |  |  | 켜고 끄는 스위치 | 여기서 실행하지 않고 데몬의 대기열에 올립니다. |
| `--params-file` (공통) | `path` |  |  | 자유 입력 (path) | 옵션을 이 JSON 파일에서 읽습니다. 옵션 이름을 키로 하는 객체이며, 데몬 작업의 params와 같은 키를 씁니다. 명령줄에 준 플래그가 파일보다 우선합니다. |
| `--print-params` (공통) | `boolean` |  |  | 켜고 끄는 스위치 | 실제로 적용될 옵션을 --params-file 형식의 JSON으로 출력하고, 실행하지 않고 끝냅니다. |
| `--print-run-id` (공통) | `boolean` |  |  | 켜고 끄는 스위치 | 표준 출력에는 새 실행 id만 쓰고, 진행 상황과 로그는 모두 표준 오류로 보냅니다 (셸 스크립트에서 `RUN=$(lawlean-cli ... --print-run-id)`). 명령이 실패하면 0이 아닌 값으로 끝납니다. |
| `--host` (공통) | `string` |  |  | `hosts`에서 | 모델 서버 주소. 비우면 설정된 주소를 씁니다. |
| `--allow-commit-mismatch` (공통) | `boolean` |  |  | 켜고 끄는 스위치 | --host와 함께 쓰며, 이 체크아웃과 호스트의 커밋이 달라도 올립니다. 쓰지 않으면 두 커밋을 보여 주고 멈춥니다. |

### `analysis codes-judge-read` { #analysis-codes-judge-read }

판정자가 쓴 판정 파일을 읽어 요약을 냄 (F6.6)

종류: 도구 (명령 하나 뒤의 스크립트); 자원 등급: `cpu`

<a href="../command-flow/#analysis.codes-judge-read">명령 흐름</a>

**예시**

```bash
lawlean-cli analysis codes-judge-read --verdicts <VERDICTS>
```

| 옵션 | 타입 | 기본값 | 필수 | 값 | 설명 |
|---|---|---|---|---|---|
| `--verdicts` (반복 가능) | `string` |  | 예 | 자유 입력 (text); `@파일` 가능 | 판정자가 쓴 판정 파일을 지정합니다. |
| `--job` (공통) | `boolean` |  |  | 켜고 끄는 스위치 | 여기서 실행하지 않고 데몬의 대기열에 올립니다. |
| `--params-file` (공통) | `path` |  |  | 자유 입력 (path) | 옵션을 이 JSON 파일에서 읽습니다. 옵션 이름을 키로 하는 객체이며, 데몬 작업의 params와 같은 키를 씁니다. 명령줄에 준 플래그가 파일보다 우선합니다. |
| `--print-params` (공통) | `boolean` |  |  | 켜고 끄는 스위치 | 실제로 적용될 옵션을 --params-file 형식의 JSON으로 출력하고, 실행하지 않고 끝냅니다. |
| `--print-run-id` (공통) | `boolean` |  |  | 켜고 끄는 스위치 | 표준 출력에는 새 실행 id만 쓰고, 진행 상황과 로그는 모두 표준 오류로 보냅니다 (셸 스크립트에서 `RUN=$(lawlean-cli ... --print-run-id)`). 명령이 실패하면 0이 아닌 값으로 끝납니다. |
| `--host` (공통) | `string` |  |  | `hosts`에서 | 모델 서버 주소. 비우면 설정된 주소를 씁니다. |
| `--allow-commit-mismatch` (공통) | `boolean` |  |  | 켜고 끄는 스위치 | --host와 함께 쓰며, 이 체크아웃과 호스트의 커밋이 달라도 올립니다. 쓰지 않으면 두 커밋을 보여 주고 멈춥니다. |

### `analysis codes-record-check` { #analysis-codes-record-check }

기본법 해석 기록(units.jsonl)을 schemas/codes_unit.v1.json에 맞춰 검증함 (F6.2)

종류: 도구 (명령 하나 뒤의 스크립트); 자원 등급: `cpu`

<a href="../command-flow/#analysis.codes-record-check">명령 흐름</a>

**예시**

```bash
lawlean-cli analysis codes-record-check <FILES>
```

| 옵션 | 타입 | 기본값 | 필수 | 값 | 설명 |
|---|---|---|---|---|---|
| `files` (위치 인자) (반복 가능) | `path` |  | 예 | 자유 입력 (path) | 검증할 해석 기록 파일(units.jsonl)을 지정합니다. |
| `--quiet` | `boolean` | `false` |  | 켜고 끄는 스위치 | 문제마다 출력하지 않고 파일별 결과 한 줄만 출력합니다. |
| `--job` (공통) | `boolean` |  |  | 켜고 끄는 스위치 | 여기서 실행하지 않고 데몬의 대기열에 올립니다. |
| `--params-file` (공통) | `path` |  |  | 자유 입력 (path) | 옵션을 이 JSON 파일에서 읽습니다. 옵션 이름을 키로 하는 객체이며, 데몬 작업의 params와 같은 키를 씁니다. 명령줄에 준 플래그가 파일보다 우선합니다. |
| `--print-params` (공통) | `boolean` |  |  | 켜고 끄는 스위치 | 실제로 적용될 옵션을 --params-file 형식의 JSON으로 출력하고, 실행하지 않고 끝냅니다. |
| `--print-run-id` (공통) | `boolean` |  |  | 켜고 끄는 스위치 | 표준 출력에는 새 실행 id만 쓰고, 진행 상황과 로그는 모두 표준 오류로 보냅니다 (셸 스크립트에서 `RUN=$(lawlean-cli ... --print-run-id)`). 명령이 실패하면 0이 아닌 값으로 끝납니다. |
| `--host` (공통) | `string` |  |  | `hosts`에서 | 모델 서버 주소. 비우면 설정된 주소를 씁니다. |
| `--allow-commit-mismatch` (공통) | `boolean` |  |  | 켜고 끄는 스위치 | --host와 함께 쓰며, 이 체크아웃과 호스트의 커밋이 달라도 올립니다. 쓰지 않으면 두 커밋을 보여 주고 멈춥니다. |

### `analysis codes-units` { #analysis-codes-units }

여섯 기본법(헌법·민법·상법·형법·민사소송법·형사소송법)의 조·항·호·목을 핀 시점 그대로 나열하고 본문 해시, 삭제 표시, 부칙 시행 예정 표지를 붙임 (F6.1)

종류: 도구 (명령 하나 뒤의 스크립트); 자원 등급: `cpu`

<a href="../command-flow/#analysis.codes-units">명령 흐름</a>

**예시**

```bash
lawlean-cli analysis codes-units
```

| 옵션 | 타입 | 기본값 | 필수 | 값 | 설명 |
|---|---|---|---|---|---|
| `--codes` (반복 가능) | `string` |  |  | 자유 입력 (text); `@파일` 가능 | 나열할 법을 지정합니다(기본값은 여섯 법 전부). |
| `--no-tui --plain` | `boolean` | `false` |  | 켜고 끄는 스위치 | 갱신되는 표 대신 한 줄씩 상태를 출력합니다. |
| `--job` (공통) | `boolean` |  |  | 켜고 끄는 스위치 | 여기서 실행하지 않고 데몬의 대기열에 올립니다. |
| `--params-file` (공통) | `path` |  |  | 자유 입력 (path) | 옵션을 이 JSON 파일에서 읽습니다. 옵션 이름을 키로 하는 객체이며, 데몬 작업의 params와 같은 키를 씁니다. 명령줄에 준 플래그가 파일보다 우선합니다. |
| `--print-params` (공통) | `boolean` |  |  | 켜고 끄는 스위치 | 실제로 적용될 옵션을 --params-file 형식의 JSON으로 출력하고, 실행하지 않고 끝냅니다. |
| `--print-run-id` (공통) | `boolean` |  |  | 켜고 끄는 스위치 | 표준 출력에는 새 실행 id만 쓰고, 진행 상황과 로그는 모두 표준 오류로 보냅니다 (셸 스크립트에서 `RUN=$(lawlean-cli ... --print-run-id)`). 명령이 실패하면 0이 아닌 값으로 끝납니다. |
| `--host` (공통) | `string` |  |  | `hosts`에서 | 모델 서버 주소. 비우면 설정된 주소를 씁니다. |
| `--allow-commit-mismatch` (공통) | `boolean` |  |  | 켜고 끄는 스위치 | --host와 함께 쓰며, 이 체크아웃과 호스트의 커밋이 달라도 올립니다. 쓰지 않으면 두 커밋을 보여 주고 멈춥니다. |

### `analysis conflicts` { #analysis-conflicts }

충돌 후보와 보고서

종류: 단계 (manifest가 있는 실행을 만듦); 자원 등급: `cpu`

<a href="../command-flow/#analysis.conflicts">명령 흐름</a>

충돌 후보와 보고서. 앞선 실행의 산출물을 읽습니다: `edges`, `laws`, `units` (--input-run으로 다른 실행을 지정하지 않으면 해당 산출 단계의 현재 실행). 쓰는 산출물: `analysis`.

**예시**

```bash
lawlean-cli analysis conflicts
lawlean-cli analysis conflicts --job
```

| 옵션 | 타입 | 기본값 | 필수 | 값 | 설명 |
|---|---|---|---|---|---|
| `--cmd` | `string` | `collect` |  | 다음 중 하나 `collect`, `report` | `collect`: 충돌 후보 모으기, `report`: 모델 검토 뒤 보고서 쓰기. |
| `--verbose` (공통) | `integer` |  |  | 자유 입력 (number) | 더 자세히 출력합니다. |
| `--quiet` (공통) | `boolean` |  |  | 켜고 끄는 스위치 | 경고와 오류만 출력합니다. |
| `--sort` | `string` |  |  | 다음 중 하나 `p`, `margin` | `report`: 판정에 대해 모델이 적은 확률로 정렬합니다. `p`: 높은 것부터, `margin`: p1 - p2 가 작은 것부터. 확률은 순서일 뿐 보정된 값이 아닙니다. |
| `--input-run` (반복 가능) (공통) | `string` |  |  | `runs`에서 | 해당 산출 단계의 현재 실행 대신 이 실행의 산출물을 입력으로 씁니다. 여러 개면 반복. |
| `--preset` (공통) | `string` |  |  | `presets`에서 | 저장해 둔 이 매개변수 묶음에서 시작합니다. |
| `--job` (공통) | `boolean` |  |  | 켜고 끄는 스위치 | 여기서 실행하지 않고 데몬의 대기열에 올립니다. |
| `--params-file` (공통) | `path` |  |  | 자유 입력 (path) | 옵션을 이 JSON 파일에서 읽습니다. 옵션 이름을 키로 하는 객체이며, 데몬 작업의 params와 같은 키를 씁니다. 명령줄에 준 플래그가 파일보다 우선합니다. |
| `--print-params` (공통) | `boolean` |  |  | 켜고 끄는 스위치 | 실제로 적용될 옵션을 --params-file 형식의 JSON으로 출력하고, 실행하지 않고 끝냅니다. |
| `--print-run-id` (공통) | `boolean` |  |  | 켜고 끄는 스위치 | 표준 출력에는 새 실행 id만 쓰고, 진행 상황과 로그는 모두 표준 오류로 보냅니다 (셸 스크립트에서 `RUN=$(lawlean-cli ... --print-run-id)`). 명령이 실패하면 0이 아닌 값으로 끝납니다. |
| `--host` (공통) | `string` |  |  | `hosts`에서 | 모델 서버 주소. 비우면 설정된 주소를 씁니다. |
| `--allow-commit-mismatch` (공통) | `boolean` |  |  | 켜고 끄는 스위치 | --host와 함께 쓰며, 이 체크아웃과 호스트의 커밋이 달라도 올립니다. 쓰지 않으면 두 커밋을 보여 주고 멈춥니다. |

### `analysis decompose` { #analysis-decompose }

문장을 절로 나누기

종류: 단계 (manifest가 있는 실행을 만듦); 자원 등급: `cpu`

<a href="../command-flow/#analysis.decompose">명령 흐름</a>

문장을 절로 나누기. 앞선 실행의 산출물을 읽습니다: `laws`, `units` (--input-run으로 다른 실행을 지정하지 않으면 해당 산출 단계의 현재 실행). 쓰는 산출물: `decomp`.

**예시**

```bash
lawlean-cli analysis decompose
lawlean-cli analysis decompose --job
```

| 옵션 | 타입 | 기본값 | 필수 | 값 | 설명 |
|---|---|---|---|---|---|
| `--law` (반복 가능) (공통) | `string` |  |  | `laws`에서; `@파일` 가능 | 작업할 법령. uid나 제목으로 지정하며 여러 개면 반복. |
| `--samples` | `integer` |  |  | 자유 입력 (number) | 패턴마다 남기는 예문 수. |
| `--verbose` (공통) | `integer` |  |  | 자유 입력 (number) | 더 자세히 출력합니다. |
| `--quiet` (공통) | `boolean` |  |  | 켜고 끄는 스위치 | 경고와 오류만 출력합니다. |
| `--input-run` (반복 가능) (공통) | `string` |  |  | `runs`에서 | 해당 산출 단계의 현재 실행 대신 이 실행의 산출물을 입력으로 씁니다. 여러 개면 반복. |
| `--preset` (공통) | `string` |  |  | `presets`에서 | 저장해 둔 이 매개변수 묶음에서 시작합니다. |
| `--job` (공통) | `boolean` |  |  | 켜고 끄는 스위치 | 여기서 실행하지 않고 데몬의 대기열에 올립니다. |
| `--params-file` (공통) | `path` |  |  | 자유 입력 (path) | 옵션을 이 JSON 파일에서 읽습니다. 옵션 이름을 키로 하는 객체이며, 데몬 작업의 params와 같은 키를 씁니다. 명령줄에 준 플래그가 파일보다 우선합니다. |
| `--print-params` (공통) | `boolean` |  |  | 켜고 끄는 스위치 | 실제로 적용될 옵션을 --params-file 형식의 JSON으로 출력하고, 실행하지 않고 끝냅니다. |
| `--print-run-id` (공통) | `boolean` |  |  | 켜고 끄는 스위치 | 표준 출력에는 새 실행 id만 쓰고, 진행 상황과 로그는 모두 표준 오류로 보냅니다 (셸 스크립트에서 `RUN=$(lawlean-cli ... --print-run-id)`). 명령이 실패하면 0이 아닌 값으로 끝납니다. |
| `--host` (공통) | `string` |  |  | `hosts`에서 | 모델 서버 주소. 비우면 설정된 주소를 씁니다. |
| `--allow-commit-mismatch` (공통) | `boolean` |  |  | 켜고 끄는 스위치 | --host와 함께 쓰며, 이 체크아웃과 호스트의 커밋이 달라도 올립니다. 쓰지 않으면 두 커밋을 보여 주고 멈춥니다. |

### `analysis ext-analyses` { #analysis-ext-analyses }

행정규칙, 조례, 판례에 걸친 분석

종류: 단계 (manifest가 있는 실행을 만듦); 자원 등급: `cpu`

<a href="../command-flow/#analysis.ext-analyses">명령 흐름</a>

행정규칙, 조례, 판례에 걸친 분석. 앞선 실행의 산출물을 읽습니다: `edges`, `laws`, `units` (--input-run으로 다른 실행을 지정하지 않으면 해당 산출 단계의 현재 실행). 쓰는 산출물: `analysis`.

**예시**

```bash
lawlean-cli analysis ext-analyses
lawlean-cli analysis ext-analyses --job
```

| 옵션 | 타입 | 기본값 | 필수 | 값 | 설명 |
|---|---|---|---|---|---|
| `--verbose` (공통) | `integer` |  |  | 자유 입력 (number) | 더 자세히 출력합니다. |
| `--quiet` (공통) | `boolean` |  |  | 켜고 끄는 스위치 | 경고와 오류만 출력합니다. |
| `--input-run` (반복 가능) (공통) | `string` |  |  | `runs`에서 | 해당 산출 단계의 현재 실행 대신 이 실행의 산출물을 입력으로 씁니다. 여러 개면 반복. |
| `--preset` (공통) | `string` |  |  | `presets`에서 | 저장해 둔 이 매개변수 묶음에서 시작합니다. |
| `--job` (공통) | `boolean` |  |  | 켜고 끄는 스위치 | 여기서 실행하지 않고 데몬의 대기열에 올립니다. |
| `--params-file` (공통) | `path` |  |  | 자유 입력 (path) | 옵션을 이 JSON 파일에서 읽습니다. 옵션 이름을 키로 하는 객체이며, 데몬 작업의 params와 같은 키를 씁니다. 명령줄에 준 플래그가 파일보다 우선합니다. |
| `--print-params` (공통) | `boolean` |  |  | 켜고 끄는 스위치 | 실제로 적용될 옵션을 --params-file 형식의 JSON으로 출력하고, 실행하지 않고 끝냅니다. |
| `--print-run-id` (공통) | `boolean` |  |  | 켜고 끄는 스위치 | 표준 출력에는 새 실행 id만 쓰고, 진행 상황과 로그는 모두 표준 오류로 보냅니다 (셸 스크립트에서 `RUN=$(lawlean-cli ... --print-run-id)`). 명령이 실패하면 0이 아닌 값으로 끝납니다. |
| `--host` (공통) | `string` |  |  | `hosts`에서 | 모델 서버 주소. 비우면 설정된 주소를 씁니다. |
| `--allow-commit-mismatch` (공통) | `boolean` |  |  | 켜고 끄는 스위치 | --host와 함께 쓰며, 이 체크아웃과 호스트의 커밋이 달라도 올립니다. 쓰지 않으면 두 커밋을 보여 주고 멈춥니다. |

### `analysis extract-rules` { #analysis-extract-rules }

모델 없이 규칙으로 뽑을 수 있는 것을 추출: 벌칙, 위임, 대조

종류: 도구 (명령 하나 뒤의 스크립트); 자원 등급: `cpu`

<a href="../command-flow/#analysis.extract-rules">명령 흐름</a>

**예시**

```bash
lawlean-cli analysis extract-rules --graph <GRAPH> --gate <GATE> --answers <ANSWERS>
```

| 옵션 | 타입 | 기본값 | 필수 | 값 | 설명 |
|---|---|---|---|---|---|
| `--graph` | `path` |  | 예 | `runs`에서 | 02단계 실행 디렉터리 |
| `--gate` | `path` |  | 예 | `runs`에서 | ml_gate 실행 (best.jsonl, articles.jsonl) |
| `--answers` | `path` |  | 예 | `runs`에서 | 배치 복구 실행 |
| `--name` | `string` | `haiku_laws` |  | 자유 입력 (text) | <answers>/sym_run 안의 sym 실행 |
| `--corpus` | `path` |  |  | 자유 입력 (path) | 작업할 말뭉치. 선택지에 이 명령의 말뭉치가 나옵니다. |
| `--ml` | `path` |  |  | 자유 입력 (path) | 쓸 lawlean-ml 출력 디렉터리. |
| `--cache` | `path` |  |  | 자유 입력 (path) | law.go.kr 응답을 캐시해 둔 디렉터리. |
| `--admrule` | `path` |  |  | 자유 입력 (path) | 행정규칙 말뭉치(고정 커밋의 admrule-kr 체크아웃) 디렉터리. |
| `--out` (공통) | `path` |  |  | 자유 입력 (path) | 결과를 쓸 디렉터리. 파이프라인 스크립트에서는 입력을 읽는 곳이기도 합니다. |
| `--workers` (공통) | `integer` | `6` |  | 자유 입력 (number) | 병렬 작업자 수. |
| `--seed` (공통) | `integer` | `20261212` |  | 자유 입력 (number) | 무작위 표본의 시드. 같은 실행을 되풀이할 수 있게 합니다. |
| `--profile` | `string` | `local` |  | `profiles`에서 | 매니페스트에 기록할 컴퓨팅 프로필 이름 |
| `--verbose -v` (공통) | `integer` | `0` |  | 자유 입력 (number) | 더 자세히 출력합니다. |
| `--no-tui` (공통) | `boolean` | `false` |  | 켜고 끄는 스위치 | 전체 화면 대시보드 대신 일반 줄로 출력합니다. |
| `--quiet -q` (공통) | `boolean` | `false` |  | 켜고 끄는 스위치 | 경고와 오류만 출력합니다. |
| `--job` (공통) | `boolean` |  |  | 켜고 끄는 스위치 | 여기서 실행하지 않고 데몬의 대기열에 올립니다. |
| `--params-file` (공통) | `path` |  |  | 자유 입력 (path) | 옵션을 이 JSON 파일에서 읽습니다. 옵션 이름을 키로 하는 객체이며, 데몬 작업의 params와 같은 키를 씁니다. 명령줄에 준 플래그가 파일보다 우선합니다. |
| `--print-params` (공통) | `boolean` |  |  | 켜고 끄는 스위치 | 실제로 적용될 옵션을 --params-file 형식의 JSON으로 출력하고, 실행하지 않고 끝냅니다. |
| `--print-run-id` (공통) | `boolean` |  |  | 켜고 끄는 스위치 | 표준 출력에는 새 실행 id만 쓰고, 진행 상황과 로그는 모두 표준 오류로 보냅니다 (셸 스크립트에서 `RUN=$(lawlean-cli ... --print-run-id)`). 명령이 실패하면 0이 아닌 값으로 끝납니다. |
| `--host` (공통) | `string` |  |  | `hosts`에서 | 모델 서버 주소. 비우면 설정된 주소를 씁니다. |
| `--allow-commit-mismatch` (공통) | `boolean` |  |  | 켜고 끄는 스위치 | --host와 함께 쓰며, 이 체크아웃과 호스트의 커밋이 달라도 올립니다. 쓰지 않으면 두 커밋을 보여 주고 멈춥니다. |

### `analysis foundation-measure` { #analysis-foundation-measure }

sym 답이 술어를 어떻게 이름 붙이는지 측정 (ADR 0004)

종류: 도구 (명령 하나 뒤의 스크립트); 자원 등급: `cpu`

<a href="../command-flow/#analysis.foundation-measure">명령 흐름</a>

**예시**

```bash
lawlean-cli analysis foundation-measure
```

| 옵션 | 타입 | 기본값 | 필수 | 값 | 설명 |
|---|---|---|---|---|---|
| `cmd` (위치 인자) | `string` | `measure` |  | 다음 중 하나 `measure`, `score` | 실행할 동작. 선택지에 이 명령의 동작이 모두 나옵니다. |
| `--run` | `path` |  |  | `runs`에서 | 입력을 읽을 실행 (또는 실행 디렉터리). |
| `--sample-per-tier` | `integer` | `40` |  | 자유 입력 (number) | 등급마다의 표본 크기. |
| `--seed` (공통) | `integer` | `20261212` |  | 자유 입력 (number) | 무작위 표본의 시드. 같은 실행을 되풀이할 수 있게 합니다. |
| `--terms` | `path` |  |  | 자유 입력 (path) | 전체 말뭉치의 02단계 terms.jsonl (법령이 정의한 용어) |
| `--sample` | `path` |  |  | 자유 입력 (path) | 전체 대신 이 크기의 무작위 표본을 씁니다. |
| `--job` (공통) | `boolean` |  |  | 켜고 끄는 스위치 | 여기서 실행하지 않고 데몬의 대기열에 올립니다. |
| `--params-file` (공통) | `path` |  |  | 자유 입력 (path) | 옵션을 이 JSON 파일에서 읽습니다. 옵션 이름을 키로 하는 객체이며, 데몬 작업의 params와 같은 키를 씁니다. 명령줄에 준 플래그가 파일보다 우선합니다. |
| `--print-params` (공통) | `boolean` |  |  | 켜고 끄는 스위치 | 실제로 적용될 옵션을 --params-file 형식의 JSON으로 출력하고, 실행하지 않고 끝냅니다. |
| `--print-run-id` (공통) | `boolean` |  |  | 켜고 끄는 스위치 | 표준 출력에는 새 실행 id만 쓰고, 진행 상황과 로그는 모두 표준 오류로 보냅니다 (셸 스크립트에서 `RUN=$(lawlean-cli ... --print-run-id)`). 명령이 실패하면 0이 아닌 값으로 끝납니다. |
| `--host` (공통) | `string` |  |  | `hosts`에서 | 모델 서버 주소. 비우면 설정된 주소를 씁니다. |
| `--allow-commit-mismatch` (공통) | `boolean` |  |  | 켜고 끄는 스위치 | --host와 함께 쓰며, 이 체크아웃과 호스트의 커밋이 달라도 올립니다. 쓰지 않으면 두 커밋을 보여 주고 멈춥니다. |

### `analysis gosi-link` { #analysis-gosi-link }

행정규칙을 이를 위임한 법령 조항에 연결 (Q3.1)

종류: 도구 (명령 하나 뒤의 스크립트); 자원 등급: `cpu`

<a href="../command-flow/#analysis.gosi-link">명령 흐름</a>

**예시**

```bash
lawlean-cli analysis gosi-link
```

| 옵션 | 타입 | 기본값 | 필수 | 값 | 설명 |
|---|---|---|---|---|---|
| `--data` | `path` |  |  | `data_dirs`에서 | 말뭉치가 있는 데이터 디렉터리 (기본: 작업 공간의 data 폴더). |
| `--statutes` | `path` |  |  | 자유 입력 (path) | 법령 본문이 든 디렉터리 또는 실행. |
| `--limit` | `integer` | `0` |  | 자유 입력 (number) | 이 개수만큼 처리하면 멈춥니다 (0 또는 비움: 제한 없음). |
| `--job` (공통) | `boolean` |  |  | 켜고 끄는 스위치 | 여기서 실행하지 않고 데몬의 대기열에 올립니다. |
| `--params-file` (공통) | `path` |  |  | 자유 입력 (path) | 옵션을 이 JSON 파일에서 읽습니다. 옵션 이름을 키로 하는 객체이며, 데몬 작업의 params와 같은 키를 씁니다. 명령줄에 준 플래그가 파일보다 우선합니다. |
| `--print-params` (공통) | `boolean` |  |  | 켜고 끄는 스위치 | 실제로 적용될 옵션을 --params-file 형식의 JSON으로 출력하고, 실행하지 않고 끝냅니다. |
| `--print-run-id` (공통) | `boolean` |  |  | 켜고 끄는 스위치 | 표준 출력에는 새 실행 id만 쓰고, 진행 상황과 로그는 모두 표준 오류로 보냅니다 (셸 스크립트에서 `RUN=$(lawlean-cli ... --print-run-id)`). 명령이 실패하면 0이 아닌 값으로 끝납니다. |
| `--host` (공통) | `string` |  |  | `hosts`에서 | 모델 서버 주소. 비우면 설정된 주소를 씁니다. |
| `--allow-commit-mismatch` (공통) | `boolean` |  |  | 켜고 끄는 스위치 | --host와 함께 쓰며, 이 체크아웃과 호스트의 커밋이 달라도 올립니다. 쓰지 않으면 두 커밋을 보여 주고 멈춥니다. |

### `analysis implicit-terms` { #analysis-implicit-terms }

법령 간 암묵적 용어 링크

종류: 단계 (manifest가 있는 실행을 만듦); 자원 등급: `cpu`

<a href="../command-flow/#analysis.implicit-terms">명령 흐름</a>

법령 간 암묵적 용어 링크. 앞선 실행의 산출물을 읽습니다: `law_graph`, `laws`, `terms`, `units` (--input-run으로 다른 실행을 지정하지 않으면 해당 산출 단계의 현재 실행). 쓰는 산출물: `implicit_terms`.

**예시**

```bash
lawlean-cli analysis implicit-terms
lawlean-cli analysis implicit-terms --job
```

| 옵션 | 타입 | 기본값 | 필수 | 값 | 설명 |
|---|---|---|---|---|---|
| `--law` (반복 가능) (공통) | `string` |  |  | `laws`에서; `@파일` 가능 | 작업할 법령. uid나 제목으로 지정하며 여러 개면 반복. |
| `--max-cand` | `integer` |  |  | 자유 입력 (number) | 용어마다 남기는 후보 링크의 최대 수. |
| `--verbose` (공통) | `integer` |  |  | 자유 입력 (number) | 더 자세히 출력합니다. |
| `--quiet` (공통) | `boolean` |  |  | 켜고 끄는 스위치 | 경고와 오류만 출력합니다. |
| `--input-run` (반복 가능) (공통) | `string` |  |  | `runs`에서 | 해당 산출 단계의 현재 실행 대신 이 실행의 산출물을 입력으로 씁니다. 여러 개면 반복. |
| `--preset` (공통) | `string` |  |  | `presets`에서 | 저장해 둔 이 매개변수 묶음에서 시작합니다. |
| `--job` (공통) | `boolean` |  |  | 켜고 끄는 스위치 | 여기서 실행하지 않고 데몬의 대기열에 올립니다. |
| `--params-file` (공통) | `path` |  |  | 자유 입력 (path) | 옵션을 이 JSON 파일에서 읽습니다. 옵션 이름을 키로 하는 객체이며, 데몬 작업의 params와 같은 키를 씁니다. 명령줄에 준 플래그가 파일보다 우선합니다. |
| `--print-params` (공통) | `boolean` |  |  | 켜고 끄는 스위치 | 실제로 적용될 옵션을 --params-file 형식의 JSON으로 출력하고, 실행하지 않고 끝냅니다. |
| `--print-run-id` (공통) | `boolean` |  |  | 켜고 끄는 스위치 | 표준 출력에는 새 실행 id만 쓰고, 진행 상황과 로그는 모두 표준 오류로 보냅니다 (셸 스크립트에서 `RUN=$(lawlean-cli ... --print-run-id)`). 명령이 실패하면 0이 아닌 값으로 끝납니다. |
| `--host` (공통) | `string` |  |  | `hosts`에서 | 모델 서버 주소. 비우면 설정된 주소를 씁니다. |
| `--allow-commit-mismatch` (공통) | `boolean` |  |  | 켜고 끄는 스위치 | --host와 함께 쓰며, 이 체크아웃과 호스트의 커밋이 달라도 올립니다. 쓰지 않으면 두 커밋을 보여 주고 멈춥니다. |

### `analysis interp-bai` { #analysis-interp-bai }

감사원 사전컨설팅 의견이 인용하는 조문과 판단 후보 (E8)

종류: 단계 (manifest가 있는 실행을 만듦); 자원 등급: `cpu`

<a href="../command-flow/#analysis.interp-bai">명령 흐름</a>

감사원 사전컨설팅 의견이 인용하는 조문과 판단 후보 (E8). 앞선 실행의 산출물을 읽습니다: `laws`, `units` (--input-run으로 다른 실행을 지정하지 않으면 해당 산출 단계의 현재 실행). 쓰는 산출물: `tool_output`.

**예시**

```bash
lawlean-cli analysis interp-bai
lawlean-cli analysis interp-bai --job
```

| 옵션 | 타입 | 기본값 | 필수 | 값 | 설명 |
|---|---|---|---|---|---|
| `--cache` | `string` |  |  | 자유 입력 (path) | law.go.kr 캐시 디렉터리입니다. 기본값은 data/collection/lawgo-api입니다. |
| `--snapshot` | `string` |  |  | `runs`에서 | 이 분석의 이전 실행과 같은 캐시 파일을 읽습니다 (실행 ID 또는 디렉터리). |
| `--date` | `string` |  |  | 자유 입력 (text) | 기준일 YYYY-MM-DD. 기본값은 2026-12-09입니다. |
| `--laws` (반복 가능) | `string` |  |  | `laws`에서; `@파일` 가능 | 이 법령만 봅니다 (uid 또는 제명). |
| `--sample` | `integer` |  |  | 자유 입력 (number) | 직접 판정할 표본 행 수를 sample.jsonl에 씁니다 (고정 시드). |
| `--settle` | `number` |  |  | 자유 입력 (number) | 이 초 수 안에 쓰인 캐시 파일은 건너뜁니다 (수집기가 쓰는 중일 수 있습니다). |
| `--fields` | `string` |  |  | 자유 입력 (text) | 인용을 읽을 해석례 항목(쉼표로 구분). 기본값은 안건명,질의요지,관련법령입니다. |
| `--input-run` (반복 가능) (공통) | `string` |  |  | `runs`에서 | 해당 산출 단계의 현재 실행 대신 이 실행의 산출물을 입력으로 씁니다. 여러 개면 반복. |
| `--preset` (공통) | `string` |  |  | `presets`에서 | 저장해 둔 이 매개변수 묶음에서 시작합니다. |
| `--job` (공통) | `boolean` |  |  | 켜고 끄는 스위치 | 여기서 실행하지 않고 데몬의 대기열에 올립니다. |
| `--params-file` (공통) | `path` |  |  | 자유 입력 (path) | 옵션을 이 JSON 파일에서 읽습니다. 옵션 이름을 키로 하는 객체이며, 데몬 작업의 params와 같은 키를 씁니다. 명령줄에 준 플래그가 파일보다 우선합니다. |
| `--print-params` (공통) | `boolean` |  |  | 켜고 끄는 스위치 | 실제로 적용될 옵션을 --params-file 형식의 JSON으로 출력하고, 실행하지 않고 끝냅니다. |
| `--print-run-id` (공통) | `boolean` |  |  | 켜고 끄는 스위치 | 표준 출력에는 새 실행 id만 쓰고, 진행 상황과 로그는 모두 표준 오류로 보냅니다 (셸 스크립트에서 `RUN=$(lawlean-cli ... --print-run-id)`). 명령이 실패하면 0이 아닌 값으로 끝납니다. |
| `--host` (공통) | `string` |  |  | `hosts`에서 | 모델 서버 주소. 비우면 설정된 주소를 씁니다. |
| `--allow-commit-mismatch` (공통) | `boolean` |  |  | 켜고 끄는 스위치 | --host와 함께 쓰며, 이 체크아웃과 호스트의 커밋이 달라도 올립니다. 쓰지 않으면 두 커밋을 보여 주고 멈춥니다. |

### `analysis interp-bodies` { #analysis-interp-bodies }

해석기관과 인용 법령 소관부처의 대조 (E6)

종류: 단계 (manifest가 있는 실행을 만듦); 자원 등급: `cpu`

<a href="../command-flow/#analysis.interp-bodies">명령 흐름</a>

해석기관과 인용 법령 소관부처의 대조 (E6). 앞선 실행의 산출물을 읽습니다: `laws`, `units` (--input-run으로 다른 실행을 지정하지 않으면 해당 산출 단계의 현재 실행). 쓰는 산출물: `tool_output`.

**예시**

```bash
lawlean-cli analysis interp-bodies
lawlean-cli analysis interp-bodies --job
```

| 옵션 | 타입 | 기본값 | 필수 | 값 | 설명 |
|---|---|---|---|---|---|
| `--cache` | `string` |  |  | 자유 입력 (path) | law.go.kr 캐시 디렉터리입니다. 기본값은 data/collection/lawgo-api입니다. |
| `--snapshot` | `string` |  |  | `runs`에서 | 이 분석의 이전 실행과 같은 캐시 파일을 읽습니다 (실행 ID 또는 디렉터리). |
| `--date` | `string` |  |  | 자유 입력 (text) | 기준일 YYYY-MM-DD. 기본값은 2026-12-09입니다. |
| `--laws` (반복 가능) | `string` |  |  | `laws`에서; `@파일` 가능 | 이 법령만 봅니다 (uid 또는 제명). |
| `--sample` | `integer` |  |  | 자유 입력 (number) | 직접 판정할 표본 행 수를 sample.jsonl에 씁니다 (고정 시드). |
| `--settle` | `number` |  |  | 자유 입력 (number) | 이 초 수 안에 쓰인 캐시 파일은 건너뜁니다 (수집기가 쓰는 중일 수 있습니다). |
| `--index` | `string` |  |  | `runs`에서 | 모든 해석례를 다시 읽는 대신 해석 색인 실행의 인용을 다시 씁니다 (실행 ID 또는 디렉터리). |
| `--fields` | `string` |  |  | 자유 입력 (text) | 인용을 읽을 해석례 항목(쉼표로 구분). 기본값은 안건명,질의요지,관련법령입니다. |
| `--input-run` (반복 가능) (공통) | `string` |  |  | `runs`에서 | 해당 산출 단계의 현재 실행 대신 이 실행의 산출물을 입력으로 씁니다. 여러 개면 반복. |
| `--preset` (공통) | `string` |  |  | `presets`에서 | 저장해 둔 이 매개변수 묶음에서 시작합니다. |
| `--job` (공통) | `boolean` |  |  | 켜고 끄는 스위치 | 여기서 실행하지 않고 데몬의 대기열에 올립니다. |
| `--params-file` (공통) | `path` |  |  | 자유 입력 (path) | 옵션을 이 JSON 파일에서 읽습니다. 옵션 이름을 키로 하는 객체이며, 데몬 작업의 params와 같은 키를 씁니다. 명령줄에 준 플래그가 파일보다 우선합니다. |
| `--print-params` (공통) | `boolean` |  |  | 켜고 끄는 스위치 | 실제로 적용될 옵션을 --params-file 형식의 JSON으로 출력하고, 실행하지 않고 끝냅니다. |
| `--print-run-id` (공통) | `boolean` |  |  | 켜고 끄는 스위치 | 표준 출력에는 새 실행 id만 쓰고, 진행 상황과 로그는 모두 표준 오류로 보냅니다 (셸 스크립트에서 `RUN=$(lawlean-cli ... --print-run-id)`). 명령이 실패하면 0이 아닌 값으로 끝납니다. |
| `--host` (공통) | `string` |  |  | `hosts`에서 | 모델 서버 주소. 비우면 설정된 주소를 씁니다. |
| `--allow-commit-mismatch` (공통) | `boolean` |  |  | 켜고 끄는 스위치 | --host와 함께 쓰며, 이 체크아웃과 호스트의 커밋이 달라도 올립니다. 쓰지 않으면 두 커밋을 보여 주고 멈춥니다. |

### `analysis interp-cases` { #analysis-interp-cases }

개인정보 보호법 묶음과 시범 법령에 대해 공식 해석례를 시험 사례 후보로 정리 (E4)

종류: 단계 (manifest가 있는 실행을 만듦); 자원 등급: `cpu`

<a href="../command-flow/#analysis.interp-cases">명령 흐름</a>

개인정보 보호법 묶음과 시범 법령에 대해 공식 해석례를 시험 사례 후보로 정리 (E4). 앞선 실행의 산출물을 읽습니다: `laws`, `units` (--input-run으로 다른 실행을 지정하지 않으면 해당 산출 단계의 현재 실행). 쓰는 산출물: `tool_output`.

**예시**

```bash
lawlean-cli analysis interp-cases
lawlean-cli analysis interp-cases --job
```

| 옵션 | 타입 | 기본값 | 필수 | 값 | 설명 |
|---|---|---|---|---|---|
| `--cache` | `string` |  |  | 자유 입력 (path) | law.go.kr 캐시 디렉터리입니다. 기본값은 data/collection/lawgo-api입니다. |
| `--snapshot` | `string` |  |  | `runs`에서 | 이 분석의 이전 실행과 같은 캐시 파일을 읽습니다 (실행 ID 또는 디렉터리). |
| `--date` | `string` |  |  | 자유 입력 (text) | 기준일 YYYY-MM-DD. 기본값은 2026-12-09입니다. |
| `--laws` (반복 가능) | `string` |  |  | `laws`에서; `@파일` 가능 | 이 법령만 봅니다 (uid 또는 제명). |
| `--sample` | `integer` |  |  | 자유 입력 (number) | 분류마다 직접 판정할 표본 행 수를 sample.jsonl에 씁니다 (고정 시드). 기본값은 30이고 0이면 쓰지 않습니다. |
| `--settle` | `number` |  |  | 자유 입력 (number) | 이 초 수 안에 쓰인 캐시 파일은 건너뜁니다 (수집기가 쓰는 중일 수 있습니다). |
| `--interp-index` | `string` |  |  | `runs`에서 | 해석례 색인 실행(E1) (실행 ID 또는 디렉터리). 기본값은 그 단계의 현재 실행입니다. |
| `--targets` | `string` |  |  | `lawgo_targets`에서 | 사례를 뽑을 대상 법령. 묶음 이름(`pipa`, `pilot`) 또는 법령 uid를 쉼표로 구분합니다. 기본값은 `pipa,pilot`입니다. |
| `--seed` | `integer` |  |  | 자유 입력 (number) | 부트스트랩과 표본 추출의 시드. 기본값은 20261219입니다. |
| `--input-run` (반복 가능) (공통) | `string` |  |  | `runs`에서 | 해당 산출 단계의 현재 실행 대신 이 실행의 산출물을 입력으로 씁니다. 여러 개면 반복. |
| `--preset` (공통) | `string` |  |  | `presets`에서 | 저장해 둔 이 매개변수 묶음에서 시작합니다. |
| `--job` (공통) | `boolean` |  |  | 켜고 끄는 스위치 | 여기서 실행하지 않고 데몬의 대기열에 올립니다. |
| `--params-file` (공통) | `path` |  |  | 자유 입력 (path) | 옵션을 이 JSON 파일에서 읽습니다. 옵션 이름을 키로 하는 객체이며, 데몬 작업의 params와 같은 키를 씁니다. 명령줄에 준 플래그가 파일보다 우선합니다. |
| `--print-params` (공통) | `boolean` |  |  | 켜고 끄는 스위치 | 실제로 적용될 옵션을 --params-file 형식의 JSON으로 출력하고, 실행하지 않고 끝냅니다. |
| `--print-run-id` (공통) | `boolean` |  |  | 켜고 끄는 스위치 | 표준 출력에는 새 실행 id만 쓰고, 진행 상황과 로그는 모두 표준 오류로 보냅니다 (셸 스크립트에서 `RUN=$(lawlean-cli ... --print-run-id)`). 명령이 실패하면 0이 아닌 값으로 끝납니다. |
| `--host` (공통) | `string` |  |  | `hosts`에서 | 모델 서버 주소. 비우면 설정된 주소를 씁니다. |
| `--allow-commit-mismatch` (공통) | `boolean` |  |  | 켜고 끄는 스위치 | --host와 함께 쓰며, 이 체크아웃과 호스트의 커밋이 달라도 올립니다. 쓰지 않으면 두 커밋을 보여 주고 멈춥니다. |

### `analysis interp-index` { #analysis-interp-index }

해석례가 인용하는 조문을 단위 ID로 색인하고 건수를 셈 (E1)

종류: 단계 (manifest가 있는 실행을 만듦); 자원 등급: `cpu`

<a href="../command-flow/#analysis.interp-index">명령 흐름</a>

해석례가 인용하는 조문을 단위 ID로 색인하고 건수를 셈 (E1). 앞선 실행의 산출물을 읽습니다: `laws`, `units` (--input-run으로 다른 실행을 지정하지 않으면 해당 산출 단계의 현재 실행). 쓰는 산출물: `tool_output`.

**예시**

```bash
lawlean-cli analysis interp-index
lawlean-cli analysis interp-index --job
```

| 옵션 | 타입 | 기본값 | 필수 | 값 | 설명 |
|---|---|---|---|---|---|
| `--cache` | `string` |  |  | 자유 입력 (path) | law.go.kr 캐시 디렉터리입니다. 기본값은 data/collection/lawgo-api입니다. |
| `--snapshot` | `string` |  |  | `runs`에서 | 이 분석의 이전 실행과 같은 캐시 파일을 읽습니다 (실행 ID 또는 디렉터리). |
| `--date` | `string` |  |  | 자유 입력 (text) | 기준일 YYYY-MM-DD. 기본값은 2026-12-09입니다. |
| `--laws` (반복 가능) | `string` |  |  | `laws`에서; `@파일` 가능 | 이 법령만 봅니다 (uid 또는 제명). |
| `--sample` | `integer` |  |  | 자유 입력 (number) | 직접 판정할 표본 행 수를 sample.jsonl에 씁니다 (고정 시드). |
| `--settle` | `number` |  |  | 자유 입력 (number) | 이 초 수 안에 쓰인 캐시 파일은 건너뜁니다 (수집기가 쓰는 중일 수 있습니다). |
| `--fields` | `string` |  |  | 자유 입력 (text) | 인용을 읽을 해석례 항목(쉼표로 구분). 기본값은 안건명,질의요지,관련법령입니다. |
| `--threshold` | `integer` |  |  | 자유 입력 (number) | 규정을 '해석이 많음'으로 보는 해석 건수. 기본값은 10입니다. |
| `--input-run` (반복 가능) (공통) | `string` |  |  | `runs`에서 | 해당 산출 단계의 현재 실행 대신 이 실행의 산출물을 입력으로 씁니다. 여러 개면 반복. |
| `--preset` (공통) | `string` |  |  | `presets`에서 | 저장해 둔 이 매개변수 묶음에서 시작합니다. |
| `--job` (공통) | `boolean` |  |  | 켜고 끄는 스위치 | 여기서 실행하지 않고 데몬의 대기열에 올립니다. |
| `--params-file` (공통) | `path` |  |  | 자유 입력 (path) | 옵션을 이 JSON 파일에서 읽습니다. 옵션 이름을 키로 하는 객체이며, 데몬 작업의 params와 같은 키를 씁니다. 명령줄에 준 플래그가 파일보다 우선합니다. |
| `--print-params` (공통) | `boolean` |  |  | 켜고 끄는 스위치 | 실제로 적용될 옵션을 --params-file 형식의 JSON으로 출력하고, 실행하지 않고 끝냅니다. |
| `--print-run-id` (공통) | `boolean` |  |  | 켜고 끄는 스위치 | 표준 출력에는 새 실행 id만 쓰고, 진행 상황과 로그는 모두 표준 오류로 보냅니다 (셸 스크립트에서 `RUN=$(lawlean-cli ... --print-run-id)`). 명령이 실패하면 0이 아닌 값으로 끝납니다. |
| `--host` (공통) | `string` |  |  | `hosts`에서 | 모델 서버 주소. 비우면 설정된 주소를 씁니다. |
| `--allow-commit-mismatch` (공통) | `boolean` |  |  | 켜고 끄는 스위치 | --host와 함께 쓰며, 이 체크아웃과 호스트의 커밋이 달라도 올립니다. 쓰지 않으면 두 커밋을 보여 주고 멈춥니다. |

### `analysis interp-stale` { #analysis-interp-stale }

해석 이후 조문이 바뀌었거나 법령이 개정된 해석례 후보 (E5)

종류: 단계 (manifest가 있는 실행을 만듦); 자원 등급: `cpu`

<a href="../command-flow/#analysis.interp-stale">명령 흐름</a>

해석 이후 조문이 바뀌었거나 법령이 개정된 해석례 후보 (E5). 앞선 실행의 산출물을 읽습니다: `laws`, `units` (--input-run으로 다른 실행을 지정하지 않으면 해당 산출 단계의 현재 실행). 쓰는 산출물: `tool_output`.

**예시**

```bash
lawlean-cli analysis interp-stale
lawlean-cli analysis interp-stale --job
```

| 옵션 | 타입 | 기본값 | 필수 | 값 | 설명 |
|---|---|---|---|---|---|
| `--cache` | `string` |  |  | 자유 입력 (path) | law.go.kr 캐시 디렉터리입니다. 기본값은 data/collection/lawgo-api입니다. |
| `--snapshot` | `string` |  |  | `runs`에서 | 이 분석의 이전 실행과 같은 캐시 파일을 읽습니다 (실행 ID 또는 디렉터리). |
| `--date` | `string` |  |  | 자유 입력 (text) | 기준일 YYYY-MM-DD. 기본값은 2026-12-09입니다. |
| `--laws` (반복 가능) | `string` |  |  | `laws`에서; `@파일` 가능 | 이 법령만 봅니다 (uid 또는 제명). |
| `--sample` | `integer` |  |  | 자유 입력 (number) | 직접 판정할 표본 행 수를 sample.jsonl에 씁니다 (고정 시드). |
| `--settle` | `number` |  |  | 자유 입력 (number) | 이 초 수 안에 쓰인 캐시 파일은 건너뜁니다 (수집기가 쓰는 중일 수 있습니다). |
| `--min-amendments` | `integer` |  |  | 자유 입력 (number) | 해석 이후 법령이 이 횟수 이상 개정되면 후보로 봅니다. 기본값은 1입니다. |
| `--index` | `string` |  |  | `runs`에서 | 모든 해석례를 다시 읽는 대신 해석 색인 실행의 인용을 다시 씁니다 (실행 ID 또는 디렉터리). |
| `--fields` | `string` |  |  | 자유 입력 (text) | 인용을 읽을 해석례 항목(쉼표로 구분). 기본값은 안건명,질의요지,관련법령입니다. |
| `--input-run` (반복 가능) (공통) | `string` |  |  | `runs`에서 | 해당 산출 단계의 현재 실행 대신 이 실행의 산출물을 입력으로 씁니다. 여러 개면 반복. |
| `--preset` (공통) | `string` |  |  | `presets`에서 | 저장해 둔 이 매개변수 묶음에서 시작합니다. |
| `--job` (공통) | `boolean` |  |  | 켜고 끄는 스위치 | 여기서 실행하지 않고 데몬의 대기열에 올립니다. |
| `--params-file` (공통) | `path` |  |  | 자유 입력 (path) | 옵션을 이 JSON 파일에서 읽습니다. 옵션 이름을 키로 하는 객체이며, 데몬 작업의 params와 같은 키를 씁니다. 명령줄에 준 플래그가 파일보다 우선합니다. |
| `--print-params` (공통) | `boolean` |  |  | 켜고 끄는 스위치 | 실제로 적용될 옵션을 --params-file 형식의 JSON으로 출력하고, 실행하지 않고 끝냅니다. |
| `--print-run-id` (공통) | `boolean` |  |  | 켜고 끄는 스위치 | 표준 출력에는 새 실행 id만 쓰고, 진행 상황과 로그는 모두 표준 오류로 보냅니다 (셸 스크립트에서 `RUN=$(lawlean-cli ... --print-run-id)`). 명령이 실패하면 0이 아닌 값으로 끝납니다. |
| `--host` (공통) | `string` |  |  | `hosts`에서 | 모델 서버 주소. 비우면 설정된 주소를 씁니다. |
| `--allow-commit-mismatch` (공통) | `boolean` |  |  | 켜고 끄는 스위치 | --host와 함께 쓰며, 이 체크아웃과 호스트의 커밋이 달라도 올립니다. 쓰지 않으면 두 커밋을 보여 주고 멈춥니다. |

### `analysis interp-vs-findings` { #analysis-interp-vs-findings }

검토 후보가 해석례가 있는 규정에 놓이는지 확인 (E2)

종류: 단계 (manifest가 있는 실행을 만듦); 자원 등급: `cpu`

<a href="../command-flow/#analysis.interp-vs-findings">명령 흐름</a>

검토 후보가 해석례가 있는 규정에 놓이는지 확인 (E2). 앞선 실행의 산출물을 읽습니다: `laws`, `units` (--input-run으로 다른 실행을 지정하지 않으면 해당 산출 단계의 현재 실행). 쓰는 산출물: `tool_output`.

**예시**

```bash
lawlean-cli analysis interp-vs-findings
lawlean-cli analysis interp-vs-findings --job
```

| 옵션 | 타입 | 기본값 | 필수 | 값 | 설명 |
|---|---|---|---|---|---|
| `--cache` | `string` |  |  | 자유 입력 (path) | law.go.kr 캐시 디렉터리입니다. 기본값은 data/collection/lawgo-api입니다. |
| `--snapshot` | `string` |  |  | `runs`에서 | 이 분석의 이전 실행과 같은 캐시 파일을 읽습니다 (실행 ID 또는 디렉터리). |
| `--date` | `string` |  |  | 자유 입력 (text) | 기준일 YYYY-MM-DD. 기본값은 2026-12-09입니다. |
| `--laws` (반복 가능) | `string` |  |  | `laws`에서; `@파일` 가능 | 이 법령만 봅니다 (uid 또는 제명). |
| `--sample` | `integer` |  |  | 자유 입력 (number) | 직접 판정할 표본 행 수를 sample.jsonl에 씁니다 (고정 시드). |
| `--settle` | `number` |  |  | 자유 입력 (number) | 이 초 수 안에 쓰인 캐시 파일은 건너뜁니다 (수집기가 쓰는 중일 수 있습니다). |
| `--findings` (반복 가능) | `string` |  |  | `runs`에서; `@파일` 가능 | 결합할 검토 후보의 실행 또는 파일 (검사 실행의 defects.jsonl, 분석의 rows.jsonl). |
| `--index` | `string` |  |  | `runs`에서 | 모든 해석례를 다시 읽는 대신 해석 색인 실행의 인용을 다시 씁니다 (실행 ID 또는 디렉터리). |
| `--fields` | `string` |  |  | 자유 입력 (text) | 인용을 읽을 해석례 항목(쉼표로 구분). 기본값은 안건명,질의요지,관련법령입니다. |
| `--threshold` | `integer` |  |  | 자유 입력 (number) | 규정을 '해석이 많음'으로 보는 해석 건수. 기본값은 10입니다. |
| `--input-run` (반복 가능) (공통) | `string` |  |  | `runs`에서 | 해당 산출 단계의 현재 실행 대신 이 실행의 산출물을 입력으로 씁니다. 여러 개면 반복. |
| `--preset` (공통) | `string` |  |  | `presets`에서 | 저장해 둔 이 매개변수 묶음에서 시작합니다. |
| `--job` (공통) | `boolean` |  |  | 켜고 끄는 스위치 | 여기서 실행하지 않고 데몬의 대기열에 올립니다. |
| `--params-file` (공통) | `path` |  |  | 자유 입력 (path) | 옵션을 이 JSON 파일에서 읽습니다. 옵션 이름을 키로 하는 객체이며, 데몬 작업의 params와 같은 키를 씁니다. 명령줄에 준 플래그가 파일보다 우선합니다. |
| `--print-params` (공통) | `boolean` |  |  | 켜고 끄는 스위치 | 실제로 적용될 옵션을 --params-file 형식의 JSON으로 출력하고, 실행하지 않고 끝냅니다. |
| `--print-run-id` (공통) | `boolean` |  |  | 켜고 끄는 스위치 | 표준 출력에는 새 실행 id만 쓰고, 진행 상황과 로그는 모두 표준 오류로 보냅니다 (셸 스크립트에서 `RUN=$(lawlean-cli ... --print-run-id)`). 명령이 실패하면 0이 아닌 값으로 끝납니다. |
| `--host` (공통) | `string` |  |  | `hosts`에서 | 모델 서버 주소. 비우면 설정된 주소를 씁니다. |
| `--allow-commit-mismatch` (공통) | `boolean` |  |  | 켜고 끄는 스위치 | --host와 함께 쓰며, 이 체크아웃과 호스트의 커밋이 달라도 올립니다. 쓰지 않으면 두 커밋을 보여 주고 멈춥니다. |

### `analysis interp-vs-questions` { #analysis-interp-vs-questions }

검토 시트의 열린 질문마다 관련 있는 해석례 후보를 찾음 (E3)

종류: 단계 (manifest가 있는 실행을 만듦); 자원 등급: `cpu`

<a href="../command-flow/#analysis.interp-vs-questions">명령 흐름</a>

검토 시트의 열린 질문마다 관련 있는 해석례 후보를 찾음 (E3). 앞선 실행의 산출물을 읽습니다: `laws`, `units` (--input-run으로 다른 실행을 지정하지 않으면 해당 산출 단계의 현재 실행). 쓰는 산출물: `tool_output`.

**예시**

```bash
lawlean-cli analysis interp-vs-questions
lawlean-cli analysis interp-vs-questions --job
```

| 옵션 | 타입 | 기본값 | 필수 | 값 | 설명 |
|---|---|---|---|---|---|
| `--cache` | `string` |  |  | 자유 입력 (path) | law.go.kr 캐시 디렉터리입니다. 기본값은 data/collection/lawgo-api입니다. |
| `--snapshot` | `string` |  |  | `runs`에서 | 이 분석의 이전 실행과 같은 캐시 파일을 읽습니다 (실행 ID 또는 디렉터리). |
| `--date` | `string` |  |  | 자유 입력 (text) | 기준일 YYYY-MM-DD. 기본값은 2026-12-09입니다. |
| `--laws` (반복 가능) | `string` |  |  | `laws`에서; `@파일` 가능 | 이 법령만 봅니다 (uid 또는 제명). |
| `--sample` | `integer` |  |  | 자유 입력 (number) | 직접 판정할 표본 행 수를 sample.jsonl에 씁니다 (고정 시드). |
| `--settle` | `number` |  |  | 자유 입력 (number) | 이 초 수 안에 쓰인 캐시 파일은 건너뜁니다 (수집기가 쓰는 중일 수 있습니다). |
| `--questions` | `string` |  |  | 자유 입력 (path) | 열린 질문이 있는 검토 시트. 기본값은 저장소의 pipa/REVIEW.md입니다. |
| `--top` | `integer` |  |  | 자유 입력 (number) | 질문마다 남기는 해석례 후보 수. 기본값은 5입니다. |
| `--index` | `string` |  |  | `runs`에서 | 모든 해석례를 다시 읽는 대신 해석 색인 실행의 인용을 다시 씁니다 (실행 ID 또는 디렉터리). |
| `--fields` | `string` |  |  | 자유 입력 (text) | 인용을 읽을 해석례 항목(쉼표로 구분). 기본값은 안건명,질의요지,관련법령입니다. |
| `--input-run` (반복 가능) (공통) | `string` |  |  | `runs`에서 | 해당 산출 단계의 현재 실행 대신 이 실행의 산출물을 입력으로 씁니다. 여러 개면 반복. |
| `--preset` (공통) | `string` |  |  | `presets`에서 | 저장해 둔 이 매개변수 묶음에서 시작합니다. |
| `--job` (공통) | `boolean` |  |  | 켜고 끄는 스위치 | 여기서 실행하지 않고 데몬의 대기열에 올립니다. |
| `--params-file` (공통) | `path` |  |  | 자유 입력 (path) | 옵션을 이 JSON 파일에서 읽습니다. 옵션 이름을 키로 하는 객체이며, 데몬 작업의 params와 같은 키를 씁니다. 명령줄에 준 플래그가 파일보다 우선합니다. |
| `--print-params` (공통) | `boolean` |  |  | 켜고 끄는 스위치 | 실제로 적용될 옵션을 --params-file 형식의 JSON으로 출력하고, 실행하지 않고 끝냅니다. |
| `--print-run-id` (공통) | `boolean` |  |  | 켜고 끄는 스위치 | 표준 출력에는 새 실행 id만 쓰고, 진행 상황과 로그는 모두 표준 오류로 보냅니다 (셸 스크립트에서 `RUN=$(lawlean-cli ... --print-run-id)`). 명령이 실패하면 0이 아닌 값으로 끝납니다. |
| `--host` (공통) | `string` |  |  | `hosts`에서 | 모델 서버 주소. 비우면 설정된 주소를 씁니다. |
| `--allow-commit-mismatch` (공통) | `boolean` |  |  | 켜고 끄는 스위치 | --host와 함께 쓰며, 이 체크아웃과 호스트의 커밋이 달라도 올립니다. 쓰지 않으면 두 커밋을 보여 주고 멈춥니다. |

### `analysis ir-prompt-trial` { #analysis-ir-prompt-trial }

라벨이 붙은 표본으로 sym 프롬프트 판을 시험합니다. 대상 절, 시드를 고정한 조문 목록, 요청 묶음을 만들고 답 파일을 채점합니다(모델 호출 없음).

종류: 도구 (명령 하나 뒤의 스크립트); 자원 등급: `cpu`

<a href="../command-flow/#analysis.ir-prompt-trial">명령 흐름</a>

**예시**

```bash
lawlean-cli analysis ir-prompt-trial <COMMAND> --run <RUN>
```

| 옵션 | 타입 | 기본값 | 필수 | 값 | 설명 |
|---|---|---|---|---|---|
| `command` (위치 인자) | `string` |  | 예 | 다음 중 하나 `targets`, `sample`, `confirm`, `repair`, `packets`, `score`, `checksample`, `sanctionsample`, `check`, `checkrepair`, `checksheet` | 시험의 단계입니다. 이 순서대로 실행합니다. |
| `--run` | `path` |  | 예 | `runs`에서 | 시험의 실행 디렉터리를 지정합니다. |
| `--store` | `path` |  |  | 자유 입력 (path) | targets 단계에서 쓰는 `annot_merge` 실행 디렉터리입니다. |
| `--graph` | `path` |  |  | `runs`에서 | `sample`, `confirm`, `repair` 단계에서 쓰는 그래프 실행 디렉터리입니다. |
| `--prior` | `path` |  |  | 자유 입력 (path) | confirm 단계에서 그 DEV·TEST 법령을 제외할 시험 실행입니다. |
| `--confirm` | `path` |  |  | 자유 입력 (path) | checksample 단계에서 그 CONFIRM 법령도 함께 제외할 실행입니다. |
| `--checked` | `path` |  |  | 자유 입력 (path) | sanctionsample 단계에서 그 표적 점검 실행의 법령도 함께 제외합니다. |
| `--plan` | `path` |  |  | 자유 입력 (path) | checksample 단계에서 조문을 뽑을 배치 실행의 `plan.tsv` 파일입니다. |
| `--seed` | `string` | `irt-1` |  | 자유 입력 (text) | sample 단계의 시드입니다(기본값 irt-1). |
| `--dev-share` | `number` | `0.2` |  | 자유 입력 (number) | sample 단계에서 DEV용으로 남겨 두는 법령의 비율입니다. |
| `--max-chars` | `integer` | `7000` |  | 자유 입력 (number) | sample 단계에서 뽑는 조문 입력의 최대 길이입니다. |
| `--max-slots` | `integer` | `10` |  | 자유 입력 (number) | sample 단계에서 뽑는 조문의 최대 규범 슬롯 수입니다. |
| `--packet-dir` | `path` |  |  | 자유 입력 (path) | packets 단계에서 요청 파일과 답 파일을 두는 위치입니다. 실행자에게 이 경로가 보이므로 시험임이 드러나지 않는 이름을 씁니다. |
| `--arms` | `string` |  |  | 자유 입력 (text) | packets와 score 단계의 실험군을 쉼표로 지정합니다(기본값은 전부). |
| `--leave-out` | `string` |  |  | 자유 입력 (text) | score 단계에서 모든 실험군에서 빼는 패킷 번호를 쉼표로 지정합니다(보조 결과). |
| `--workers` | `integer` | `8` |  | 자유 입력 (number) | targets 단계의 말뭉치 구문 분석 프로세스 수입니다. |
| `--no-tui --plain` (공통) | `boolean` | `false` |  | 켜고 끄는 스위치 | 화면 대신 상태 줄을 출력합니다. |
| `--job` (공통) | `boolean` |  |  | 켜고 끄는 스위치 | 여기서 실행하지 않고 데몬의 대기열에 올립니다. |
| `--params-file` (공통) | `path` |  |  | 자유 입력 (path) | 옵션을 이 JSON 파일에서 읽습니다. 옵션 이름을 키로 하는 객체이며, 데몬 작업의 params와 같은 키를 씁니다. 명령줄에 준 플래그가 파일보다 우선합니다. |
| `--print-params` (공통) | `boolean` |  |  | 켜고 끄는 스위치 | 실제로 적용될 옵션을 --params-file 형식의 JSON으로 출력하고, 실행하지 않고 끝냅니다. |
| `--print-run-id` (공통) | `boolean` |  |  | 켜고 끄는 스위치 | 표준 출력에는 새 실행 id만 쓰고, 진행 상황과 로그는 모두 표준 오류로 보냅니다 (셸 스크립트에서 `RUN=$(lawlean-cli ... --print-run-id)`). 명령이 실패하면 0이 아닌 값으로 끝납니다. |
| `--host` (공통) | `string` |  |  | `hosts`에서 | 모델 서버 주소. 비우면 설정된 주소를 씁니다. |
| `--allow-commit-mismatch` (공통) | `boolean` |  |  | 켜고 끄는 스위치 | --host와 함께 쓰며, 이 체크아웃과 호스트의 커밋이 달라도 올립니다. 쓰지 않으면 두 커밋을 보여 주고 멈춥니다. |

### `analysis law-dates` { #analysis-law-dates }

고정 스냅샷의 날짜 표와 날짜 기반 질의 (Q1.1)

종류: 도구 (명령 하나 뒤의 스크립트); 자원 등급: `cpu`

<a href="../command-flow/#analysis.law-dates">명령 흐름</a>

**예시**

```bash
lawlean-cli analysis law-dates <CMD>
```

| 옵션 | 타입 | 기본값 | 필수 | 값 | 설명 |
|---|---|---|---|---|---|
| `cmd` (위치 인자) | `string` |  | 예 | 다음 중 하나 `build`, `at`, `verify` | `build`: 날짜 표 만들기, `at`: 특정 날짜에 시행 중인 법령, `verify`: 표 검증. |
| `--data` | `path` |  |  | `data_dirs`에서 | 말뭉치가 있는 데이터 디렉터리 (기본: 작업 공간의 data 폴더). |
| `--corpus` (반복 가능) | `string` |  |  | 다음 중 하나 `law`, `admrule`, `ordinance` | 작업할 말뭉치. 선택지에 이 명령의 말뭉치가 나옵니다. |
| `--run` | `path` |  |  | `runs`에서 | 읽을 날짜 표 실행. |
| `--at` | `string` |  |  | 자유 입력 (date) | 살펴볼 날짜. YYYY-MM-DD 형식. |
| `--list` | `string` |  |  | 다음 중 하나 `in_force`, `pending`, `unavailable`, `repealed`, `unknown` | 나열할 법령의 종류: 시행 중, 시행 예정, 이용 불가, 폐지, 알 수 없음. |
| `--limit` | `integer` | `10` |  | 자유 입력 (number) | 이 개수만큼 처리하면 멈춥니다 (0 또는 비움: 제한 없음). |
| `--seed` (공통) | `integer` | `0` |  | 자유 입력 (number) | 무작위 표본의 시드. 같은 실행을 되풀이할 수 있게 합니다. |
| `--verbose -v` (공통) | `integer` | `0` |  | 자유 입력 (number) | 더 자세히 출력합니다. |
| `--no-tui` (공통) | `boolean` | `false` |  | 켜고 끄는 스위치 | 전체 화면 대시보드 대신 일반 줄로 출력합니다. |
| `--quiet -q` (공통) | `boolean` | `false` |  | 켜고 끄는 스위치 | 경고와 오류만 출력합니다. |
| `--job` (공통) | `boolean` |  |  | 켜고 끄는 스위치 | 여기서 실행하지 않고 데몬의 대기열에 올립니다. |
| `--params-file` (공통) | `path` |  |  | 자유 입력 (path) | 옵션을 이 JSON 파일에서 읽습니다. 옵션 이름을 키로 하는 객체이며, 데몬 작업의 params와 같은 키를 씁니다. 명령줄에 준 플래그가 파일보다 우선합니다. |
| `--print-params` (공통) | `boolean` |  |  | 켜고 끄는 스위치 | 실제로 적용될 옵션을 --params-file 형식의 JSON으로 출력하고, 실행하지 않고 끝냅니다. |
| `--print-run-id` (공통) | `boolean` |  |  | 켜고 끄는 스위치 | 표준 출력에는 새 실행 id만 쓰고, 진행 상황과 로그는 모두 표준 오류로 보냅니다 (셸 스크립트에서 `RUN=$(lawlean-cli ... --print-run-id)`). 명령이 실패하면 0이 아닌 값으로 끝납니다. |
| `--host` (공통) | `string` |  |  | `hosts`에서 | 모델 서버 주소. 비우면 설정된 주소를 씁니다. |
| `--allow-commit-mismatch` (공통) | `boolean` |  |  | 켜고 끄는 스위치 | --host와 함께 쓰며, 이 체크아웃과 호스트의 커밋이 달라도 올립니다. 쓰지 않으면 두 커밋을 보여 주고 멈춥니다. |

### `analysis legal-checks` { #analysis-legal-checks }

법령 특유의 구조와 점검

종류: 단계 (manifest가 있는 실행을 만듦); 자원 등급: `cpu`

<a href="../command-flow/#analysis.legal-checks">명령 흐름</a>

법령 특유의 구조와 점검. 앞선 실행의 산출물을 읽습니다: `edges`, `law_graph`, `laws`, `parsed_docs`, `term_uses`, `terms`, `units` (--input-run으로 다른 실행을 지정하지 않으면 해당 산출 단계의 현재 실행). 쓰는 산출물: `analysis`.

**예시**

```bash
lawlean-cli analysis legal-checks
lawlean-cli analysis legal-checks --job
```

| 옵션 | 타입 | 기본값 | 필수 | 값 | 설명 |
|---|---|---|---|---|---|
| `--min-cite` | `integer` |  |  | 자유 입력 (number) | 법령이 목록에 오르기 위한 최소 인용 수. |
| `--cc-status` | `string` |  |  | 자유 입력 (text) | `analysis cc-status`가 만든 cc_status.jsonl(law.go.kr 캐시의 헌재 결정 표시)입니다. 이 표시가 cc_decisions.jsonl에 합쳐집니다. |
| `--verbose` (공통) | `integer` |  |  | 자유 입력 (number) | 더 자세히 출력합니다. |
| `--quiet` (공통) | `boolean` |  |  | 켜고 끄는 스위치 | 경고와 오류만 출력합니다. |
| `--input-run` (반복 가능) (공통) | `string` |  |  | `runs`에서 | 해당 산출 단계의 현재 실행 대신 이 실행의 산출물을 입력으로 씁니다. 여러 개면 반복. |
| `--preset` (공통) | `string` |  |  | `presets`에서 | 저장해 둔 이 매개변수 묶음에서 시작합니다. |
| `--job` (공통) | `boolean` |  |  | 켜고 끄는 스위치 | 여기서 실행하지 않고 데몬의 대기열에 올립니다. |
| `--params-file` (공통) | `path` |  |  | 자유 입력 (path) | 옵션을 이 JSON 파일에서 읽습니다. 옵션 이름을 키로 하는 객체이며, 데몬 작업의 params와 같은 키를 씁니다. 명령줄에 준 플래그가 파일보다 우선합니다. |
| `--print-params` (공통) | `boolean` |  |  | 켜고 끄는 스위치 | 실제로 적용될 옵션을 --params-file 형식의 JSON으로 출력하고, 실행하지 않고 끝냅니다. |
| `--print-run-id` (공통) | `boolean` |  |  | 켜고 끄는 스위치 | 표준 출력에는 새 실행 id만 쓰고, 진행 상황과 로그는 모두 표준 오류로 보냅니다 (셸 스크립트에서 `RUN=$(lawlean-cli ... --print-run-id)`). 명령이 실패하면 0이 아닌 값으로 끝납니다. |
| `--host` (공통) | `string` |  |  | `hosts`에서 | 모델 서버 주소. 비우면 설정된 주소를 씁니다. |
| `--allow-commit-mismatch` (공통) | `boolean` |  |  | 켜고 끄는 스위치 | --host와 함께 쓰며, 이 체크아웃과 호스트의 커밋이 달라도 올립니다. 쓰지 않으면 두 커밋을 보여 주고 멈춥니다. |

### `analysis modal-study` { #analysis-modal-study }

하네스의 모든 양태(금지, 불가, 의무, 허용, 부정, 간주, 추정, 서술)의 절 끝 술어를 동사별로 묶고, 층화 표본과 라벨링용 묶음, 양태별 열린 코딩 표본을 만듦 (HS3)

종류: 도구 (명령 하나 뒤의 스크립트); 자원 등급: `cpu`

<a href="../command-flow/#analysis.modal-study">명령 흐름</a>

**예시**

```bash
lawlean-cli analysis modal-study
```

| 옵션 | 타입 | 기본값 | 필수 | 값 | 설명 |
|---|---|---|---|---|---|
| `--limit` | `integer` |  |  | 자유 입력 (number) | 앞의 N개 법령 파일만 읽습니다(시험용). |
| `--target` | `integer` | `30000` |  | 자유 입력 (number) | 표본으로 뽑는 줄의 수(표본을 뽑는 모든 양태의 합계, 대략). |
| `--seed` | `integer` | `20261222` |  | 자유 입력 (number) | 표본 추출의 시드. |
| `--workers` | `integer` | `8` |  | 자유 입력 (number) | 읽기 프로세스 수(1이면 이 프로세스에서 처리). |
| `--min-group` | `integer` | `10` |  | 자유 입력 (number) | 서로 다른 문장이 이보다 적은 동사 묶음은 양태별 (rare) 묶음으로 합칩니다. |
| `--rare-cap` | `integer` | `500` |  | 자유 입력 (number) | 양태별 (rare) 묶음에서 뽑는 표본 줄 수의 상한. |
| `--include-cannot` | `boolean` | `false` |  | 켜고 끄는 스위치 | 불가(cannot) 양태도 표본으로 뽑아 묶습니다(HS1에서 이미 함). |
| `--replaces` | `string` |  |  | 자유 입력 (text) | 이 실행이 대체하는 이전 양태 연구의 실행 id. 매니페스트 params의 `replaces`에 기록됩니다. |
| `--no-tui --plain` | `boolean` | `false` |  | 켜고 끄는 스위치 | 한 줄씩 상태를 출력합니다(기본값). |
| `--job` (공통) | `boolean` |  |  | 켜고 끄는 스위치 | 여기서 실행하지 않고 데몬의 대기열에 올립니다. |
| `--params-file` (공통) | `path` |  |  | 자유 입력 (path) | 옵션을 이 JSON 파일에서 읽습니다. 옵션 이름을 키로 하는 객체이며, 데몬 작업의 params와 같은 키를 씁니다. 명령줄에 준 플래그가 파일보다 우선합니다. |
| `--print-params` (공통) | `boolean` |  |  | 켜고 끄는 스위치 | 실제로 적용될 옵션을 --params-file 형식의 JSON으로 출력하고, 실행하지 않고 끝냅니다. |
| `--print-run-id` (공통) | `boolean` |  |  | 켜고 끄는 스위치 | 표준 출력에는 새 실행 id만 쓰고, 진행 상황과 로그는 모두 표준 오류로 보냅니다 (셸 스크립트에서 `RUN=$(lawlean-cli ... --print-run-id)`). 명령이 실패하면 0이 아닌 값으로 끝납니다. |
| `--host` (공통) | `string` |  |  | `hosts`에서 | 모델 서버 주소. 비우면 설정된 주소를 씁니다. |
| `--allow-commit-mismatch` (공통) | `boolean` |  |  | 켜고 끄는 스위치 | --host와 함께 쓰며, 이 체크아웃과 호스트의 커밋이 달라도 올립니다. 쓰지 않으면 두 커밋을 보여 주고 멈춥니다. |

### `analysis modality-diff` { #analysis-modality-diff }

두 기록 사이에서 달라진 양태 분류를 건수, 예시, 시드 표본과 함께 냄 (NM3)

종류: 도구 (명령 하나 뒤의 스크립트); 자원 등급: `cpu`

<a href="../command-flow/#analysis.modality-diff">명령 흐름</a>

**예시**

```bash
lawlean-cli analysis modality-diff --before <BEFORE> --after <AFTER>
```

| 옵션 | 타입 | 기본값 | 필수 | 값 | 설명 |
|---|---|---|---|---|---|
| `--before` | `path` |  | 예 | 자유 입력 (path) | 변경 전 기록의 실행 디렉터리를 지정합니다. |
| `--after` | `path` |  | 예 | 자유 입력 (path) | 변경 후 기록의 실행 디렉터리를 지정합니다. |
| `--seed` | `integer` | `20261225` |  | 자유 입력 (number) | 표본 추출의 시드. |
| `--per-change` | `integer` | `40` |  | 자유 입력 (number) | 바뀐 분류 쌍마다 뽑을 서로 다른 절의 수를 지정합니다. |
| `--replaces` | `string` |  |  | 자유 입력 (text) | 이 실행이 대체하는 이전 비교 실행의 id입니다. manifest의 params에 기록합니다. |
| `--no-tui --plain` | `boolean` | `false` |  | 켜고 끄는 스위치 | 진행 화면 대신 상태 줄로 출력합니다 |
| `--job` (공통) | `boolean` |  |  | 켜고 끄는 스위치 | 여기서 실행하지 않고 데몬의 대기열에 올립니다. |
| `--params-file` (공통) | `path` |  |  | 자유 입력 (path) | 옵션을 이 JSON 파일에서 읽습니다. 옵션 이름을 키로 하는 객체이며, 데몬 작업의 params와 같은 키를 씁니다. 명령줄에 준 플래그가 파일보다 우선합니다. |
| `--print-params` (공통) | `boolean` |  |  | 켜고 끄는 스위치 | 실제로 적용될 옵션을 --params-file 형식의 JSON으로 출력하고, 실행하지 않고 끝냅니다. |
| `--print-run-id` (공통) | `boolean` |  |  | 켜고 끄는 스위치 | 표준 출력에는 새 실행 id만 쓰고, 진행 상황과 로그는 모두 표준 오류로 보냅니다 (셸 스크립트에서 `RUN=$(lawlean-cli ... --print-run-id)`). 명령이 실패하면 0이 아닌 값으로 끝납니다. |
| `--host` (공통) | `string` |  |  | `hosts`에서 | 모델 서버 주소. 비우면 설정된 주소를 씁니다. |
| `--allow-commit-mismatch` (공통) | `boolean` |  |  | 켜고 끄는 스위치 | --host와 함께 쓰며, 이 체크아웃과 호스트의 커밋이 달라도 올립니다. 쓰지 않으면 두 커밋을 보여 주고 멈춥니다. |

### `analysis modality-score` { #analysis-modality-score }

글자 범위로 식별한 라벨 저장소에 대해 분류별 양태 판정기의 정밀도와 재현율을 라벨 등급별로 냄 (NM3)

종류: 도구 (명령 하나 뒤의 스크립트); 자원 등급: `cpu`

<a href="../command-flow/#analysis.modality-score">명령 흐름</a>

**예시**

```bash
lawlean-cli analysis modality-score --store <STORE>
```

| 옵션 | 타입 | 기본값 | 필수 | 값 | 설명 |
|---|---|---|---|---|---|
| `--store` | `path` |  | 예 | 자유 입력 (path) | 주석 저장소(annot_import 실행 디렉터리 또는 records.jsonl 파일, 작업 공간 안)를 지정합니다. |
| `--workers` | `integer` | `8` |  | 자유 입력 (number) | 읽기 프로세스 수를 지정합니다. |
| `--replaces` | `string` |  |  | 자유 입력 (text) | 이 실행이 대체하는 이전 채점 실행의 id입니다. manifest의 params에 기록합니다. |
| `--no-tui --plain` | `boolean` | `false` |  | 켜고 끄는 스위치 | 진행 화면 대신 상태 줄로 출력합니다 |
| `--job` (공통) | `boolean` |  |  | 켜고 끄는 스위치 | 여기서 실행하지 않고 데몬의 대기열에 올립니다. |
| `--params-file` (공통) | `path` |  |  | 자유 입력 (path) | 옵션을 이 JSON 파일에서 읽습니다. 옵션 이름을 키로 하는 객체이며, 데몬 작업의 params와 같은 키를 씁니다. 명령줄에 준 플래그가 파일보다 우선합니다. |
| `--print-params` (공통) | `boolean` |  |  | 켜고 끄는 스위치 | 실제로 적용될 옵션을 --params-file 형식의 JSON으로 출력하고, 실행하지 않고 끝냅니다. |
| `--print-run-id` (공통) | `boolean` |  |  | 켜고 끄는 스위치 | 표준 출력에는 새 실행 id만 쓰고, 진행 상황과 로그는 모두 표준 오류로 보냅니다 (셸 스크립트에서 `RUN=$(lawlean-cli ... --print-run-id)`). 명령이 실패하면 0이 아닌 값으로 끝납니다. |
| `--host` (공통) | `string` |  |  | `hosts`에서 | 모델 서버 주소. 비우면 설정된 주소를 씁니다. |
| `--allow-commit-mismatch` (공통) | `boolean` |  |  | 켜고 끄는 스위치 | --host와 함께 쓰며, 이 체크아웃과 호스트의 커밋이 달라도 올립니다. 쓰지 않으면 두 커밋을 보여 주고 멈춥니다. |

### `analysis modality-snapshot` { #analysis-modality-snapshot }

고정한 legalize-kr 본문의 모든 절에 양태 판정기가 붙이는 분류를 기록함 (NM3)

종류: 도구 (명령 하나 뒤의 스크립트); 자원 등급: `cpu`

<a href="../command-flow/#analysis.modality-snapshot">명령 흐름</a>

**예시**

```bash
lawlean-cli analysis modality-snapshot
```

| 옵션 | 타입 | 기본값 | 필수 | 값 | 설명 |
|---|---|---|---|---|---|
| `--limit` | `integer` |  |  | 자유 입력 (number) | 앞의 N개 법령 파일만 읽습니다(시험용). |
| `--workers` | `integer` | `8` |  | 자유 입력 (number) | 읽기 프로세스 수를 지정합니다. |
| `--no-tui --plain` | `boolean` | `false` |  | 켜고 끄는 스위치 | 진행 화면 대신 상태 줄로 출력합니다 |
| `--job` (공통) | `boolean` |  |  | 켜고 끄는 스위치 | 여기서 실행하지 않고 데몬의 대기열에 올립니다. |
| `--params-file` (공통) | `path` |  |  | 자유 입력 (path) | 옵션을 이 JSON 파일에서 읽습니다. 옵션 이름을 키로 하는 객체이며, 데몬 작업의 params와 같은 키를 씁니다. 명령줄에 준 플래그가 파일보다 우선합니다. |
| `--print-params` (공통) | `boolean` |  |  | 켜고 끄는 스위치 | 실제로 적용될 옵션을 --params-file 형식의 JSON으로 출력하고, 실행하지 않고 끝냅니다. |
| `--print-run-id` (공통) | `boolean` |  |  | 켜고 끄는 스위치 | 표준 출력에는 새 실행 id만 쓰고, 진행 상황과 로그는 모두 표준 오류로 보냅니다 (셸 스크립트에서 `RUN=$(lawlean-cli ... --print-run-id)`). 명령이 실패하면 0이 아닌 값으로 끝납니다. |
| `--host` (공통) | `string` |  |  | `hosts`에서 | 모델 서버 주소. 비우면 설정된 주소를 씁니다. |
| `--allow-commit-mismatch` (공통) | `boolean` |  |  | 켜고 끄는 스위치 | --host와 함께 쓰며, 이 체크아웃과 호스트의 커밋이 달라도 올립니다. 쓰지 않으면 두 커밋을 보여 주고 멈춥니다. |

### `analysis numeric-ranges` { #analysis-numeric-ranges }

대통령령·규칙의 수치가 위임 조문의 범위 안에 있는지 보고, 개념별 수치 분포를 시행 여부로 나누어 냄 (XK11+XK13)

종류: 도구 (명령 하나 뒤의 스크립트); 자원 등급: `cpu`

<a href="../command-flow/#analysis.numeric-ranges">명령 흐름</a>

**예시**

```bash
lawlean-cli analysis numeric-ranges --graph <GRAPH>
```

| 옵션 | 타입 | 기본값 | 필수 | 값 | 설명 |
|---|---|---|---|---|---|
| `--graph` | `string` |  | 예 | `runs`에서 | 그래프 실행 (out/runs 아래의 ID 또는 디렉터리) |
| `--unit-dates` | `string` |  |  | 자유 입력 (text) | 조문별 시행 여부 표시(XK1)가 든 `official_article_dates` 실행의 `unit_dates.jsonl`을 지정합니다(선택). |
| `--no-distributions` | `boolean` | `false` |  | 켜고 끄는 스위치 | 위임 범위만 계산하고 개념별 분포표는 건너뜁니다. |
| `--judgements` | `path` |  |  | 자유 입력 (path) | 30행 표본에 대한 수작업 판정이 든 json 파일 |
| `--seed` | `integer` | `20261213` |  | 자유 입력 (number) | 모든 표본 추출 단계의 시드 |
| `--no-tui --plain` | `boolean` | `false` |  | 켜고 끄는 스위치 | 상태 줄로 출력합니다 (기본값. 단계 래퍼를 위해 남겨 둠) |
| `--job` (공통) | `boolean` |  |  | 켜고 끄는 스위치 | 여기서 실행하지 않고 데몬의 대기열에 올립니다. |
| `--params-file` (공통) | `path` |  |  | 자유 입력 (path) | 옵션을 이 JSON 파일에서 읽습니다. 옵션 이름을 키로 하는 객체이며, 데몬 작업의 params와 같은 키를 씁니다. 명령줄에 준 플래그가 파일보다 우선합니다. |
| `--print-params` (공통) | `boolean` |  |  | 켜고 끄는 스위치 | 실제로 적용될 옵션을 --params-file 형식의 JSON으로 출력하고, 실행하지 않고 끝냅니다. |
| `--print-run-id` (공통) | `boolean` |  |  | 켜고 끄는 스위치 | 표준 출력에는 새 실행 id만 쓰고, 진행 상황과 로그는 모두 표준 오류로 보냅니다 (셸 스크립트에서 `RUN=$(lawlean-cli ... --print-run-id)`). 명령이 실패하면 0이 아닌 값으로 끝납니다. |
| `--host` (공통) | `string` |  |  | `hosts`에서 | 모델 서버 주소. 비우면 설정된 주소를 씁니다. |
| `--allow-commit-mismatch` (공통) | `boolean` |  |  | 켜고 끄는 스위치 | --host와 함께 쓰며, 이 체크아웃과 호스트의 커밋이 달라도 올립니다. 쓰지 않으면 두 커밋을 보여 주고 멈춥니다. |

### `analysis numeric-ranges-sample` { #analysis-numeric-ranges-sample }

수치 범위 실행에서 분류별 30건을 시드로 뽑아 독립 판정자에게 넘길 표본을 만듦 (XK11+XK13)

종류: 도구 (명령 하나 뒤의 스크립트); 자원 등급: `cpu`

<a href="../command-flow/#analysis.numeric-ranges-sample">명령 흐름</a>

**예시**

```bash
lawlean-cli analysis numeric-ranges-sample --run <RUN>
```

| 옵션 | 타입 | 기본값 | 필수 | 값 | 설명 |
|---|---|---|---|---|---|
| `--run` | `string` |  | 예 | `runs`에서 | numeric-ranges 실행(out/runs 아래 id 또는 디렉터리)을 지정합니다. |
| `--seed` | `integer` | `20261213` |  | 자유 입력 (number) | 모든 표본 추출 단계의 시드 |
| `--no-tui --plain` | `boolean` | `false` |  | 켜고 끄는 스위치 | 상태 줄로 출력합니다 (기본값. 단계 래퍼를 위해 남겨 둠) |
| `--job` (공통) | `boolean` |  |  | 켜고 끄는 스위치 | 여기서 실행하지 않고 데몬의 대기열에 올립니다. |
| `--params-file` (공통) | `path` |  |  | 자유 입력 (path) | 옵션을 이 JSON 파일에서 읽습니다. 옵션 이름을 키로 하는 객체이며, 데몬 작업의 params와 같은 키를 씁니다. 명령줄에 준 플래그가 파일보다 우선합니다. |
| `--print-params` (공통) | `boolean` |  |  | 켜고 끄는 스위치 | 실제로 적용될 옵션을 --params-file 형식의 JSON으로 출력하고, 실행하지 않고 끝냅니다. |
| `--print-run-id` (공통) | `boolean` |  |  | 켜고 끄는 스위치 | 표준 출력에는 새 실행 id만 쓰고, 진행 상황과 로그는 모두 표준 오류로 보냅니다 (셸 스크립트에서 `RUN=$(lawlean-cli ... --print-run-id)`). 명령이 실패하면 0이 아닌 값으로 끝납니다. |
| `--host` (공통) | `string` |  |  | `hosts`에서 | 모델 서버 주소. 비우면 설정된 주소를 씁니다. |
| `--allow-commit-mismatch` (공통) | `boolean` |  |  | 켜고 끄는 스위치 | --host와 함께 쓰며, 이 체크아웃과 호스트의 커밋이 달라도 올립니다. 쓰지 않으면 두 커밋을 보여 주고 멈춥니다. |

### `analysis official-aliases` { #analysis-official-aliases }

공식 법령 약칭 사전을 만들고 그래프의 인용과 대조 (C1)

종류: 단계 (manifest가 있는 실행을 만듦); 자원 등급: `cpu`

<a href="../command-flow/#analysis.official-aliases">명령 흐름</a>

공식 법령 약칭 사전을 만들고 그래프의 인용과 대조 (C1). 앞선 실행의 산출물을 읽습니다: `edges`, `laws`, `units` (--input-run으로 다른 실행을 지정하지 않으면 해당 산출 단계의 현재 실행). 쓰는 산출물: `tool_output`.

**예시**

```bash
lawlean-cli analysis official-aliases
lawlean-cli analysis official-aliases --job
```

| 옵션 | 타입 | 기본값 | 필수 | 값 | 설명 |
|---|---|---|---|---|---|
| `--cache` | `string` |  |  | 자유 입력 (path) | law.go.kr 캐시 디렉터리입니다. 기본값은 data/collection/lawgo-api입니다. |
| `--snapshot` | `string` |  |  | `runs`에서 | 이 분석의 이전 실행과 같은 캐시 파일을 읽습니다 (실행 ID 또는 디렉터리). |
| `--date` | `string` |  |  | 자유 입력 (text) | 기준일 YYYY-MM-DD. 기본값은 2026-12-09입니다. |
| `--laws` (반복 가능) | `string` |  |  | `laws`에서; `@파일` 가능 | 이 법령만 봅니다 (uid 또는 제명). |
| `--sample` | `integer` |  |  | 자유 입력 (number) | 직접 판정할 표본 행 수를 sample.jsonl에 씁니다 (고정 시드). |
| `--settle` | `number` |  |  | 자유 입력 (number) | 이 초 수 안에 쓰인 캐시 파일은 건너뜁니다 (수집기가 쓰는 중일 수 있습니다). |
| `--input-run` (반복 가능) (공통) | `string` |  |  | `runs`에서 | 해당 산출 단계의 현재 실행 대신 이 실행의 산출물을 입력으로 씁니다. 여러 개면 반복. |
| `--preset` (공통) | `string` |  |  | `presets`에서 | 저장해 둔 이 매개변수 묶음에서 시작합니다. |
| `--job` (공통) | `boolean` |  |  | 켜고 끄는 스위치 | 여기서 실행하지 않고 데몬의 대기열에 올립니다. |
| `--params-file` (공통) | `path` |  |  | 자유 입력 (path) | 옵션을 이 JSON 파일에서 읽습니다. 옵션 이름을 키로 하는 객체이며, 데몬 작업의 params와 같은 키를 씁니다. 명령줄에 준 플래그가 파일보다 우선합니다. |
| `--print-params` (공통) | `boolean` |  |  | 켜고 끄는 스위치 | 실제로 적용될 옵션을 --params-file 형식의 JSON으로 출력하고, 실행하지 않고 끝냅니다. |
| `--print-run-id` (공통) | `boolean` |  |  | 켜고 끄는 스위치 | 표준 출력에는 새 실행 id만 쓰고, 진행 상황과 로그는 모두 표준 오류로 보냅니다 (셸 스크립트에서 `RUN=$(lawlean-cli ... --print-run-id)`). 명령이 실패하면 0이 아닌 값으로 끝납니다. |
| `--host` (공통) | `string` |  |  | `hosts`에서 | 모델 서버 주소. 비우면 설정된 주소를 씁니다. |
| `--allow-commit-mismatch` (공통) | `boolean` |  |  | 켜고 끄는 스위치 | --host와 함께 쓰며, 이 체크아웃과 호스트의 커밋이 달라도 올립니다. 쓰지 않으면 두 커밋을 보여 주고 멈춥니다. |

### `analysis official-amend-stats` { #analysis-official-amend-stats }

법령·부처·연도별 개정 통계

종류: 단계 (manifest가 있는 실행을 만듦); 자원 등급: `cpu`

<a href="../command-flow/#analysis.official-amend-stats">명령 흐름</a>

법령·부처·연도별 개정 통계. 앞선 실행의 산출물을 읽습니다: `laws` (--input-run으로 다른 실행을 지정하지 않으면 해당 산출 단계의 현재 실행). 쓰는 산출물: `official_amend_stats`.

**예시**

```bash
lawlean-cli analysis official-amend-stats
lawlean-cli analysis official-amend-stats --job
```

| 옵션 | 타입 | 기본값 | 필수 | 값 | 설명 |
|---|---|---|---|---|---|
| `--date` | `string` |  |  | 자유 입력 (text) | 기준일(YYYYMMDD). 기본값은 코퍼스 고정일입니다. |
| `--laws` (반복 가능) | `string` |  |  | `laws`에서; `@파일` 가능 | 이 법령만 봅니다 (uid 또는 제명). |
| `--sample` | `integer` |  |  | 자유 입력 (number) | 직접 판정할 표본 행 수를 sample.jsonl에 씁니다 (고정 시드). |
| `--snapshot` | `string` |  |  | 자유 입력 (path) | 이전 실행이 기록한 캐시 파일만 읽습니다(실행 ID, 디렉터리 또는 파일). |
| `--input-run` (반복 가능) (공통) | `string` |  |  | `runs`에서 | 해당 산출 단계의 현재 실행 대신 이 실행의 산출물을 입력으로 씁니다. 여러 개면 반복. |
| `--preset` (공통) | `string` |  |  | `presets`에서 | 저장해 둔 이 매개변수 묶음에서 시작합니다. |
| `--job` (공통) | `boolean` |  |  | 켜고 끄는 스위치 | 여기서 실행하지 않고 데몬의 대기열에 올립니다. |
| `--params-file` (공통) | `path` |  |  | 자유 입력 (path) | 옵션을 이 JSON 파일에서 읽습니다. 옵션 이름을 키로 하는 객체이며, 데몬 작업의 params와 같은 키를 씁니다. 명령줄에 준 플래그가 파일보다 우선합니다. |
| `--print-params` (공통) | `boolean` |  |  | 켜고 끄는 스위치 | 실제로 적용될 옵션을 --params-file 형식의 JSON으로 출력하고, 실행하지 않고 끝냅니다. |
| `--print-run-id` (공통) | `boolean` |  |  | 켜고 끄는 스위치 | 표준 출력에는 새 실행 id만 쓰고, 진행 상황과 로그는 모두 표준 오류로 보냅니다 (셸 스크립트에서 `RUN=$(lawlean-cli ... --print-run-id)`). 명령이 실패하면 0이 아닌 값으로 끝납니다. |
| `--host` (공통) | `string` |  |  | `hosts`에서 | 모델 서버 주소. 비우면 설정된 주소를 씁니다. |
| `--allow-commit-mismatch` (공통) | `boolean` |  |  | 켜고 끄는 스위치 | --host와 함께 쓰며, 이 체크아웃과 호스트의 커밋이 달라도 올립니다. 쓰지 않으면 두 커밋을 보여 주고 멈춥니다. |

### `analysis official-amendment-content` { #analysis-official-amendment-content }

법령별 최근 개정 신구조문 대비 분류(문구·번호·실질)

종류: 단계 (manifest가 있는 실행을 만듦); 자원 등급: `cpu`

<a href="../command-flow/#analysis.official-amendment-content">명령 흐름</a>

법령별 최근 개정 신구조문 대비 분류(문구·번호·실질). 앞선 실행의 산출물을 읽습니다: `laws` (--input-run으로 다른 실행을 지정하지 않으면 해당 산출 단계의 현재 실행). 쓰는 산출물: `official_amendment_content`.

**예시**

```bash
lawlean-cli analysis official-amendment-content
lawlean-cli analysis official-amendment-content --job
```

| 옵션 | 타입 | 기본값 | 필수 | 값 | 설명 |
|---|---|---|---|---|---|
| `--laws` (반복 가능) | `string` |  |  | `laws`에서; `@파일` 가능 | 이 법령만 봅니다 (uid 또는 제명). |
| `--sample` | `integer` |  |  | 자유 입력 (number) | 직접 판정할 표본 행 수를 sample.jsonl에 씁니다 (고정 시드). |
| `--snapshot` | `string` |  |  | 자유 입력 (path) | 이전 실행이 기록한 캐시 파일만 읽습니다(실행 ID, 디렉터리 또는 파일). |
| `--input-run` (반복 가능) (공통) | `string` |  |  | `runs`에서 | 해당 산출 단계의 현재 실행 대신 이 실행의 산출물을 입력으로 씁니다. 여러 개면 반복. |
| `--preset` (공통) | `string` |  |  | `presets`에서 | 저장해 둔 이 매개변수 묶음에서 시작합니다. |
| `--job` (공통) | `boolean` |  |  | 켜고 끄는 스위치 | 여기서 실행하지 않고 데몬의 대기열에 올립니다. |
| `--params-file` (공통) | `path` |  |  | 자유 입력 (path) | 옵션을 이 JSON 파일에서 읽습니다. 옵션 이름을 키로 하는 객체이며, 데몬 작업의 params와 같은 키를 씁니다. 명령줄에 준 플래그가 파일보다 우선합니다. |
| `--print-params` (공통) | `boolean` |  |  | 켜고 끄는 스위치 | 실제로 적용될 옵션을 --params-file 형식의 JSON으로 출력하고, 실행하지 않고 끝냅니다. |
| `--print-run-id` (공통) | `boolean` |  |  | 켜고 끄는 스위치 | 표준 출력에는 새 실행 id만 쓰고, 진행 상황과 로그는 모두 표준 오류로 보냅니다 (셸 스크립트에서 `RUN=$(lawlean-cli ... --print-run-id)`). 명령이 실패하면 0이 아닌 값으로 끝납니다. |
| `--host` (공통) | `string` |  |  | `hosts`에서 | 모델 서버 주소. 비우면 설정된 주소를 씁니다. |
| `--allow-commit-mismatch` (공통) | `boolean` |  |  | 켜고 끄는 스위치 | --host와 함께 쓰며, 이 체크아웃과 호스트의 커밋이 달라도 올립니다. 쓰지 않으면 두 커밋을 보여 주고 멈춥니다. |

### `analysis official-annex-sanctions` { #analysis-official-annex-sanctions }

별표(과태료·처분 기준)로 제재되는 것으로 보이는 의무 조문

종류: 단계 (manifest가 있는 실행을 만듦); 자원 등급: `cpu`

<a href="../command-flow/#analysis.official-annex-sanctions">명령 흐름</a>

별표(과태료·처분 기준)로 제재되는 것으로 보이는 의무 조문. 앞선 실행의 산출물을 읽습니다: `analysis`, `laws` (--input-run으로 다른 실행을 지정하지 않으면 해당 산출 단계의 현재 실행). 쓰는 산출물: `official_annex_sanctions`.

**예시**

```bash
lawlean-cli analysis official-annex-sanctions
lawlean-cli analysis official-annex-sanctions --job
```

| 옵션 | 타입 | 기본값 | 필수 | 값 | 설명 |
|---|---|---|---|---|---|
| `--laws` (반복 가능) | `string` |  |  | `laws`에서; `@파일` 가능 | 이 법령만 봅니다 (uid 또는 제명). |
| `--sample` | `integer` |  |  | 자유 입력 (number) | 직접 판정할 표본 행 수를 sample.jsonl에 씁니다 (고정 시드). |
| `--snapshot` | `string` |  |  | 자유 입력 (path) | 이전 실행이 기록한 캐시 파일만 읽습니다(실행 ID, 디렉터리 또는 파일). |
| `--input-run` (반복 가능) (공통) | `string` |  |  | `runs`에서 | 해당 산출 단계의 현재 실행 대신 이 실행의 산출물을 입력으로 씁니다. 여러 개면 반복. |
| `--preset` (공통) | `string` |  |  | `presets`에서 | 저장해 둔 이 매개변수 묶음에서 시작합니다. |
| `--job` (공통) | `boolean` |  |  | 켜고 끄는 스위치 | 여기서 실행하지 않고 데몬의 대기열에 올립니다. |
| `--params-file` (공통) | `path` |  |  | 자유 입력 (path) | 옵션을 이 JSON 파일에서 읽습니다. 옵션 이름을 키로 하는 객체이며, 데몬 작업의 params와 같은 키를 씁니다. 명령줄에 준 플래그가 파일보다 우선합니다. |
| `--print-params` (공통) | `boolean` |  |  | 켜고 끄는 스위치 | 실제로 적용될 옵션을 --params-file 형식의 JSON으로 출력하고, 실행하지 않고 끝냅니다. |
| `--print-run-id` (공통) | `boolean` |  |  | 켜고 끄는 스위치 | 표준 출력에는 새 실행 id만 쓰고, 진행 상황과 로그는 모두 표준 오류로 보냅니다 (셸 스크립트에서 `RUN=$(lawlean-cli ... --print-run-id)`). 명령이 실패하면 0이 아닌 값으로 끝납니다. |
| `--host` (공통) | `string` |  |  | `hosts`에서 | 모델 서버 주소. 비우면 설정된 주소를 씁니다. |
| `--allow-commit-mismatch` (공통) | `boolean` |  |  | 켜고 끄는 스위치 | --host와 함께 쓰며, 이 체크아웃과 호스트의 커밋이 달라도 올립니다. 쓰지 않으면 두 커밋을 보여 주고 멈춥니다. |

### `analysis official-annex-stats` { #analysis-official-annex-stats }

규정별 별표와 서식 수

종류: 단계 (manifest가 있는 실행을 만듦); 자원 등급: `cpu`

<a href="../command-flow/#analysis.official-annex-stats">명령 흐름</a>

규정별 별표와 서식 수. 앞선 실행의 산출물을 읽습니다: `laws` (--input-run으로 다른 실행을 지정하지 않으면 해당 산출 단계의 현재 실행). 쓰는 산출물: `official_annex_stats`.

**예시**

```bash
lawlean-cli analysis official-annex-stats
lawlean-cli analysis official-annex-stats --job
```

| 옵션 | 타입 | 기본값 | 필수 | 값 | 설명 |
|---|---|---|---|---|---|
| `--laws` (반복 가능) | `string` |  |  | `laws`에서; `@파일` 가능 | 이 법령만 봅니다 (uid 또는 제명). |
| `--sample` | `integer` |  |  | 자유 입력 (number) | 직접 판정할 표본 행 수를 sample.jsonl에 씁니다 (고정 시드). |
| `--snapshot` | `string` |  |  | 자유 입력 (path) | 이전 실행이 기록한 캐시 파일만 읽습니다(실행 ID, 디렉터리 또는 파일). |
| `--input-run` (반복 가능) (공통) | `string` |  |  | `runs`에서 | 해당 산출 단계의 현재 실행 대신 이 실행의 산출물을 입력으로 씁니다. 여러 개면 반복. |
| `--preset` (공통) | `string` |  |  | `presets`에서 | 저장해 둔 이 매개변수 묶음에서 시작합니다. |
| `--job` (공통) | `boolean` |  |  | 켜고 끄는 스위치 | 여기서 실행하지 않고 데몬의 대기열에 올립니다. |
| `--params-file` (공통) | `path` |  |  | 자유 입력 (path) | 옵션을 이 JSON 파일에서 읽습니다. 옵션 이름을 키로 하는 객체이며, 데몬 작업의 params와 같은 키를 씁니다. 명령줄에 준 플래그가 파일보다 우선합니다. |
| `--print-params` (공통) | `boolean` |  |  | 켜고 끄는 스위치 | 실제로 적용될 옵션을 --params-file 형식의 JSON으로 출력하고, 실행하지 않고 끝냅니다. |
| `--print-run-id` (공통) | `boolean` |  |  | 켜고 끄는 스위치 | 표준 출력에는 새 실행 id만 쓰고, 진행 상황과 로그는 모두 표준 오류로 보냅니다 (셸 스크립트에서 `RUN=$(lawlean-cli ... --print-run-id)`). 명령이 실패하면 0이 아닌 값으로 끝납니다. |
| `--host` (공통) | `string` |  |  | `hosts`에서 | 모델 서버 주소. 비우면 설정된 주소를 씁니다. |
| `--allow-commit-mismatch` (공통) | `boolean` |  |  | 켜고 끄는 스위치 | --host와 함께 쓰며, 이 체크아웃과 호스트의 커밋이 달라도 올립니다. 쓰지 않으면 두 커밋을 보여 주고 멈춥니다. |

### `analysis official-article-dates` { #analysis-official-article-dates }

조문별 시행일과 시행 예정 버전이 바꾸는 조문

종류: 단계 (manifest가 있는 실행을 만듦); 자원 등급: `cpu`

<a href="../command-flow/#analysis.official-article-dates">명령 흐름</a>

조문별 시행일과 시행 예정 버전이 바꾸는 조문. 앞선 실행의 산출물을 읽습니다: `laws` (--input-run으로 다른 실행을 지정하지 않으면 해당 산출 단계의 현재 실행). 쓰는 산출물: `official_article_dates`.

**예시**

```bash
lawlean-cli analysis official-article-dates
lawlean-cli analysis official-article-dates --job
```

| 옵션 | 타입 | 기본값 | 필수 | 값 | 설명 |
|---|---|---|---|---|---|
| `--date` | `string` |  |  | 자유 입력 (text) | 기준일(YYYYMMDD). 기본값은 코퍼스 고정일입니다. |
| `--laws` (반복 가능) | `string` |  |  | `laws`에서; `@파일` 가능 | 이 법령만 봅니다 (uid 또는 제명). |
| `--sample` | `integer` |  |  | 자유 입력 (number) | 직접 판정할 표본 행 수를 sample.jsonl에 씁니다 (고정 시드). |
| `--snapshot` | `string` |  |  | 자유 입력 (path) | 이전 실행이 기록한 캐시 파일만 읽습니다(실행 ID, 디렉터리 또는 파일). |
| `--input-run` (반복 가능) (공통) | `string` |  |  | `runs`에서 | 해당 산출 단계의 현재 실행 대신 이 실행의 산출물을 입력으로 씁니다. 여러 개면 반복. |
| `--preset` (공통) | `string` |  |  | `presets`에서 | 저장해 둔 이 매개변수 묶음에서 시작합니다. |
| `--job` (공통) | `boolean` |  |  | 켜고 끄는 스위치 | 여기서 실행하지 않고 데몬의 대기열에 올립니다. |
| `--params-file` (공통) | `path` |  |  | 자유 입력 (path) | 옵션을 이 JSON 파일에서 읽습니다. 옵션 이름을 키로 하는 객체이며, 데몬 작업의 params와 같은 키를 씁니다. 명령줄에 준 플래그가 파일보다 우선합니다. |
| `--print-params` (공통) | `boolean` |  |  | 켜고 끄는 스위치 | 실제로 적용될 옵션을 --params-file 형식의 JSON으로 출력하고, 실행하지 않고 끝냅니다. |
| `--print-run-id` (공통) | `boolean` |  |  | 켜고 끄는 스위치 | 표준 출력에는 새 실행 id만 쓰고, 진행 상황과 로그는 모두 표준 오류로 보냅니다 (셸 스크립트에서 `RUN=$(lawlean-cli ... --print-run-id)`). 명령이 실패하면 0이 아닌 값으로 끝납니다. |
| `--host` (공통) | `string` |  |  | `hosts`에서 | 모델 서버 주소. 비우면 설정된 주소를 씁니다. |
| `--allow-commit-mismatch` (공통) | `boolean` |  |  | 켜고 끄는 스위치 | --host와 함께 쓰며, 이 체크아웃과 호스트의 커밋이 달라도 올립니다. 쓰지 않으면 두 커밋을 보여 주고 멈춥니다. |

### `analysis official-batch-corpus` { #analysis-official-batch-corpus }

제출한 배치가 쓴 말뭉치 버전과 고정 버전 비교

종류: 단계 (manifest가 있는 실행을 만듦); 자원 등급: `cpu`

<a href="../command-flow/#analysis.official-batch-corpus">명령 흐름</a>

제출한 배치가 쓴 말뭉치 버전과 고정 버전 비교. 앞선 실행의 산출물을 읽습니다: `laws` (--input-run으로 다른 실행을 지정하지 않으면 해당 산출 단계의 현재 실행). 쓰는 산출물: `official_batch_corpus`.

**예시**

```bash
lawlean-cli analysis official-batch-corpus
lawlean-cli analysis official-batch-corpus --job
```

| 옵션 | 타입 | 기본값 | 필수 | 값 | 설명 |
|---|---|---|---|---|---|
| `--batch-laws` | `string` |  |  | 자유 입력 (text) | 배치를 만든 말뭉치의 `laws.jsonl` 파일. 기본값은 예전 `out/` 폴더입니다. |
| `--batch-plan` | `string` |  |  | 자유 입력 (text) | 배치 실행의 `plan.tsv` 파일. 법령별로 보낸 조문 수를 더합니다. |
| `--snapshot` | `string` |  |  | 자유 입력 (path) | 이전 실행이 기록한 캐시 파일만 읽습니다(실행 ID, 디렉터리 또는 파일). |
| `--laws` (반복 가능) | `string` |  |  | `laws`에서; `@파일` 가능 | 이 법령만 봅니다 (uid 또는 제명). |
| `--sample` | `integer` |  |  | 자유 입력 (number) | 직접 판정할 표본 행 수를 sample.jsonl에 씁니다 (고정 시드). |
| `--input-run` (반복 가능) (공통) | `string` |  |  | `runs`에서 | 해당 산출 단계의 현재 실행 대신 이 실행의 산출물을 입력으로 씁니다. 여러 개면 반복. |
| `--preset` (공통) | `string` |  |  | `presets`에서 | 저장해 둔 이 매개변수 묶음에서 시작합니다. |
| `--job` (공통) | `boolean` |  |  | 켜고 끄는 스위치 | 여기서 실행하지 않고 데몬의 대기열에 올립니다. |
| `--params-file` (공통) | `path` |  |  | 자유 입력 (path) | 옵션을 이 JSON 파일에서 읽습니다. 옵션 이름을 키로 하는 객체이며, 데몬 작업의 params와 같은 키를 씁니다. 명령줄에 준 플래그가 파일보다 우선합니다. |
| `--print-params` (공통) | `boolean` |  |  | 켜고 끄는 스위치 | 실제로 적용될 옵션을 --params-file 형식의 JSON으로 출력하고, 실행하지 않고 끝냅니다. |
| `--print-run-id` (공통) | `boolean` |  |  | 켜고 끄는 스위치 | 표준 출력에는 새 실행 id만 쓰고, 진행 상황과 로그는 모두 표준 오류로 보냅니다 (셸 스크립트에서 `RUN=$(lawlean-cli ... --print-run-id)`). 명령이 실패하면 0이 아닌 값으로 끝납니다. |
| `--host` (공통) | `string` |  |  | `hosts`에서 | 모델 서버 주소. 비우면 설정된 주소를 씁니다. |
| `--allow-commit-mismatch` (공통) | `boolean` |  |  | 켜고 끄는 스위치 | --host와 함께 쓰며, 이 체크아웃과 호스트의 커밋이 달라도 올립니다. 쓰지 않으면 두 커밋을 보여 주고 멈춥니다. |

### `analysis official-citation-marks` { #analysis-official-citation-marks }

위임 답변이 인용으로 표시한 법령과 그래프 인용의 비교

종류: 단계 (manifest가 있는 실행을 만듦); 자원 등급: `cpu`

<a href="../command-flow/#analysis.official-citation-marks">명령 흐름</a>

위임 답변이 인용으로 표시한 법령과 그래프 인용의 비교. 앞선 실행의 산출물을 읽습니다: `edges`, `laws` (--input-run으로 다른 실행을 지정하지 않으면 해당 산출 단계의 현재 실행). 쓰는 산출물: `official_citation_marks`.

**예시**

```bash
lawlean-cli analysis official-citation-marks
lawlean-cli analysis official-citation-marks --job
```

| 옵션 | 타입 | 기본값 | 필수 | 값 | 설명 |
|---|---|---|---|---|---|
| `--snapshot` | `string` |  |  | 자유 입력 (path) | 이전 실행이 기록한 캐시 파일만 읽습니다(실행 ID, 디렉터리 또는 파일). |
| `--laws` (반복 가능) | `string` |  |  | `laws`에서; `@파일` 가능 | 이 법령만 봅니다 (uid 또는 제명). |
| `--sample` | `integer` |  |  | 자유 입력 (number) | 직접 판정할 표본 행 수를 sample.jsonl에 씁니다 (고정 시드). |
| `--input-run` (반복 가능) (공통) | `string` |  |  | `runs`에서 | 해당 산출 단계의 현재 실행 대신 이 실행의 산출물을 입력으로 씁니다. 여러 개면 반복. |
| `--preset` (공통) | `string` |  |  | `presets`에서 | 저장해 둔 이 매개변수 묶음에서 시작합니다. |
| `--job` (공통) | `boolean` |  |  | 켜고 끄는 스위치 | 여기서 실행하지 않고 데몬의 대기열에 올립니다. |
| `--params-file` (공통) | `path` |  |  | 자유 입력 (path) | 옵션을 이 JSON 파일에서 읽습니다. 옵션 이름을 키로 하는 객체이며, 데몬 작업의 params와 같은 키를 씁니다. 명령줄에 준 플래그가 파일보다 우선합니다. |
| `--print-params` (공통) | `boolean` |  |  | 켜고 끄는 스위치 | 실제로 적용될 옵션을 --params-file 형식의 JSON으로 출력하고, 실행하지 않고 끝냅니다. |
| `--print-run-id` (공통) | `boolean` |  |  | 켜고 끄는 스위치 | 표준 출력에는 새 실행 id만 쓰고, 진행 상황과 로그는 모두 표준 오류로 보냅니다 (셸 스크립트에서 `RUN=$(lawlean-cli ... --print-run-id)`). 명령이 실패하면 0이 아닌 값으로 끝납니다. |
| `--host` (공통) | `string` |  |  | `hosts`에서 | 모델 서버 주소. 비우면 설정된 주소를 씁니다. |
| `--allow-commit-mismatch` (공통) | `boolean` |  |  | 켜고 끄는 스위치 | --host와 함께 쓰며, 이 체크아웃과 호스트의 커밋이 달라도 올립니다. 쓰지 않으면 두 커밋을 보여 주고 멈춥니다. |

### `analysis official-constitutional` { #analysis-official-constitutional }

개정이 인용한 헌법불합치·위헌 결정과 결정에서 공포까지의 기간

종류: 단계 (manifest가 있는 실행을 만듦); 자원 등급: `cpu`

<a href="../command-flow/#analysis.official-constitutional">명령 흐름</a>

개정이 인용한 헌법불합치·위헌 결정과 결정에서 공포까지의 기간. 앞선 실행의 산출물을 읽습니다: `laws` (--input-run으로 다른 실행을 지정하지 않으면 해당 산출 단계의 현재 실행). 쓰는 산출물: `official_constitutional`.

**예시**

```bash
lawlean-cli analysis official-constitutional
lawlean-cli analysis official-constitutional --job
```

| 옵션 | 타입 | 기본값 | 필수 | 값 | 설명 |
|---|---|---|---|---|---|
| `--laws` (반복 가능) | `string` |  |  | `laws`에서; `@파일` 가능 | 이 법령만 봅니다(uid, 법령ID 또는 제명). |
| `--sample` | `integer` |  |  | 자유 입력 (number) | 직접 판정할 표본을 분류마다 이 개수만큼 sample.jsonl에 씁니다(기본값 30, 0이면 쓰지 않음). |
| `--workers` | `integer` |  |  | 자유 입력 (number) | 저장된 본문을 읽는 프로세스 수입니다(0이면 8과 CPU 수 중 작은 값, 1이면 프로세스 하나). 결과는 값과 관계없이 같습니다. |
| `--snapshot` | `string` |  |  | 자유 입력 (path) | 이전 실행이 기록한 캐시 파일만 읽습니다(실행 ID, 디렉터리 또는 파일). |
| `--input-run` (반복 가능) (공통) | `string` |  |  | `runs`에서 | 해당 산출 단계의 현재 실행 대신 이 실행의 산출물을 입력으로 씁니다. 여러 개면 반복. |
| `--preset` (공통) | `string` |  |  | `presets`에서 | 저장해 둔 이 매개변수 묶음에서 시작합니다. |
| `--job` (공통) | `boolean` |  |  | 켜고 끄는 스위치 | 여기서 실행하지 않고 데몬의 대기열에 올립니다. |
| `--params-file` (공통) | `path` |  |  | 자유 입력 (path) | 옵션을 이 JSON 파일에서 읽습니다. 옵션 이름을 키로 하는 객체이며, 데몬 작업의 params와 같은 키를 씁니다. 명령줄에 준 플래그가 파일보다 우선합니다. |
| `--print-params` (공통) | `boolean` |  |  | 켜고 끄는 스위치 | 실제로 적용될 옵션을 --params-file 형식의 JSON으로 출력하고, 실행하지 않고 끝냅니다. |
| `--print-run-id` (공통) | `boolean` |  |  | 켜고 끄는 스위치 | 표준 출력에는 새 실행 id만 쓰고, 진행 상황과 로그는 모두 표준 오류로 보냅니다 (셸 스크립트에서 `RUN=$(lawlean-cli ... --print-run-id)`). 명령이 실패하면 0이 아닌 값으로 끝납니다. |
| `--host` (공통) | `string` |  |  | `hosts`에서 | 모델 서버 주소. 비우면 설정된 주소를 씁니다. |
| `--allow-commit-mismatch` (공통) | `boolean` |  |  | 켜고 끄는 스위치 | --host와 함께 쓰며, 이 체크아웃과 호스트의 커밋이 달라도 올립니다. 쓰지 않으면 두 커밋을 보여 주고 멈춥니다. |

### `analysis official-cross-ministry` { #analysis-official-cross-ministry }

한 부처에서 다른 부처로 가는 위임

종류: 단계 (manifest가 있는 실행을 만듦); 자원 등급: `cpu`

<a href="../command-flow/#analysis.official-cross-ministry">명령 흐름</a>

한 부처에서 다른 부처로 가는 위임. 앞선 실행의 산출물을 읽습니다: `laws` (--input-run으로 다른 실행을 지정하지 않으면 해당 산출 단계의 현재 실행). 쓰는 산출물: `official_cross_ministry`.

**예시**

```bash
lawlean-cli analysis official-cross-ministry
lawlean-cli analysis official-cross-ministry --job
```

| 옵션 | 타입 | 기본값 | 필수 | 값 | 설명 |
|---|---|---|---|---|---|
| `--snapshot` | `string` |  |  | 자유 입력 (path) | 이전 실행이 기록한 캐시 파일만 읽습니다(실행 ID, 디렉터리 또는 파일). |
| `--laws` (반복 가능) | `string` |  |  | `laws`에서; `@파일` 가능 | 이 법령만 봅니다 (uid 또는 제명). |
| `--sample` | `integer` |  |  | 자유 입력 (number) | 직접 판정할 표본 행 수를 sample.jsonl에 씁니다 (고정 시드). |
| `--input-run` (반복 가능) (공통) | `string` |  |  | `runs`에서 | 해당 산출 단계의 현재 실행 대신 이 실행의 산출물을 입력으로 씁니다. 여러 개면 반복. |
| `--preset` (공통) | `string` |  |  | `presets`에서 | 저장해 둔 이 매개변수 묶음에서 시작합니다. |
| `--job` (공통) | `boolean` |  |  | 켜고 끄는 스위치 | 여기서 실행하지 않고 데몬의 대기열에 올립니다. |
| `--params-file` (공통) | `path` |  |  | 자유 입력 (path) | 옵션을 이 JSON 파일에서 읽습니다. 옵션 이름을 키로 하는 객체이며, 데몬 작업의 params와 같은 키를 씁니다. 명령줄에 준 플래그가 파일보다 우선합니다. |
| `--print-params` (공통) | `boolean` |  |  | 켜고 끄는 스위치 | 실제로 적용될 옵션을 --params-file 형식의 JSON으로 출력하고, 실행하지 않고 끝냅니다. |
| `--print-run-id` (공통) | `boolean` |  |  | 켜고 끄는 스위치 | 표준 출력에는 새 실행 id만 쓰고, 진행 상황과 로그는 모두 표준 오류로 보냅니다 (셸 스크립트에서 `RUN=$(lawlean-cli ... --print-run-id)`). 명령이 실패하면 0이 아닌 값으로 끝납니다. |
| `--host` (공통) | `string` |  |  | `hosts`에서 | 모델 서버 주소. 비우면 설정된 주소를 씁니다. |
| `--allow-commit-mismatch` (공통) | `boolean` |  |  | 켜고 끄는 스위치 | --host와 함께 쓰며, 이 체크아웃과 호스트의 커밋이 달라도 올립니다. 쓰지 않으면 두 커밋을 보여 주고 멈춥니다. |

### `analysis official-definitions` { #analysis-official-definitions }

법령용어사전의 정의 대비 우리 정의어 추출의 재현율 (D1)

종류: 단계 (manifest가 있는 실행을 만듦); 자원 등급: `cpu`

<a href="../command-flow/#analysis.official-definitions">명령 흐름</a>

법령용어사전의 정의 대비 우리 정의어 추출의 재현율 (D1). 앞선 실행의 산출물을 읽습니다: `laws`, `terms` (--input-run으로 다른 실행을 지정하지 않으면 해당 산출 단계의 현재 실행). 쓰는 산출물: `tool_output`.

**예시**

```bash
lawlean-cli analysis official-definitions
lawlean-cli analysis official-definitions --job
```

| 옵션 | 타입 | 기본값 | 필수 | 값 | 설명 |
|---|---|---|---|---|---|
| `--cache` | `string` |  |  | 자유 입력 (path) | law.go.kr 캐시 디렉터리입니다. 기본값은 data/collection/lawgo-api입니다. |
| `--snapshot` | `string` |  |  | `runs`에서 | 이 분석의 이전 실행과 같은 캐시 파일을 읽습니다 (실행 ID 또는 디렉터리). |
| `--date` | `string` |  |  | 자유 입력 (text) | 기준일 YYYY-MM-DD. 기본값은 2026-12-09입니다. |
| `--laws` (반복 가능) | `string` |  |  | `laws`에서; `@파일` 가능 | 이 법령만 봅니다 (uid 또는 제명). |
| `--sample` | `integer` |  |  | 자유 입력 (number) | 직접 판정할 표본 행 수를 sample.jsonl에 씁니다 (고정 시드). |
| `--settle` | `number` |  |  | 자유 입력 (number) | 이 초 수 안에 쓰인 캐시 파일은 건너뜁니다 (수집기가 쓰는 중일 수 있습니다). |
| `--input-run` (반복 가능) (공통) | `string` |  |  | `runs`에서 | 해당 산출 단계의 현재 실행 대신 이 실행의 산출물을 입력으로 씁니다. 여러 개면 반복. |
| `--preset` (공통) | `string` |  |  | `presets`에서 | 저장해 둔 이 매개변수 묶음에서 시작합니다. |
| `--job` (공통) | `boolean` |  |  | 켜고 끄는 스위치 | 여기서 실행하지 않고 데몬의 대기열에 올립니다. |
| `--params-file` (공통) | `path` |  |  | 자유 입력 (path) | 옵션을 이 JSON 파일에서 읽습니다. 옵션 이름을 키로 하는 객체이며, 데몬 작업의 params와 같은 키를 씁니다. 명령줄에 준 플래그가 파일보다 우선합니다. |
| `--print-params` (공통) | `boolean` |  |  | 켜고 끄는 스위치 | 실제로 적용될 옵션을 --params-file 형식의 JSON으로 출력하고, 실행하지 않고 끝냅니다. |
| `--print-run-id` (공통) | `boolean` |  |  | 켜고 끄는 스위치 | 표준 출력에는 새 실행 id만 쓰고, 진행 상황과 로그는 모두 표준 오류로 보냅니다 (셸 스크립트에서 `RUN=$(lawlean-cli ... --print-run-id)`). 명령이 실패하면 0이 아닌 값으로 끝납니다. |
| `--host` (공통) | `string` |  |  | `hosts`에서 | 모델 서버 주소. 비우면 설정된 주소를 씁니다. |
| `--allow-commit-mismatch` (공통) | `boolean` |  |  | 켜고 끄는 스위치 | --host와 함께 쓰며, 이 체크아웃과 호스트의 커밋이 달라도 올립니다. 쓰지 않으면 두 커밋을 보여 주고 멈춥니다. |

### `analysis official-delegation-agreement` { #analysis-official-delegation-agreement }

위임 유형별로 법제처 목록과 그래프의 일치도 비교

종류: 단계 (manifest가 있는 실행을 만듦); 자원 등급: `cpu`

<a href="../command-flow/#analysis.official-delegation-agreement">명령 흐름</a>

위임 유형별로 법제처 목록과 그래프의 일치도 비교. 앞선 실행의 산출물을 읽습니다: `edges`, `laws` (--input-run으로 다른 실행을 지정하지 않으면 해당 산출 단계의 현재 실행). 쓰는 산출물: `official_delegation_agreement`.

**예시**

```bash
lawlean-cli analysis official-delegation-agreement
lawlean-cli analysis official-delegation-agreement --job
```

| 옵션 | 타입 | 기본값 | 필수 | 값 | 설명 |
|---|---|---|---|---|---|
| `--snapshot` | `string` |  |  | 자유 입력 (path) | 이전 실행이 기록한 캐시 파일만 읽습니다(실행 ID, 디렉터리 또는 파일). |
| `--laws` (반복 가능) | `string` |  |  | `laws`에서; `@파일` 가능 | 이 법령만 봅니다 (uid 또는 제명). |
| `--sample` | `integer` |  |  | 자유 입력 (number) | 직접 판정할 표본 행 수를 sample.jsonl에 씁니다 (고정 시드). |
| `--input-run` (반복 가능) (공통) | `string` |  |  | `runs`에서 | 해당 산출 단계의 현재 실행 대신 이 실행의 산출물을 입력으로 씁니다. 여러 개면 반복. |
| `--preset` (공통) | `string` |  |  | `presets`에서 | 저장해 둔 이 매개변수 묶음에서 시작합니다. |
| `--job` (공통) | `boolean` |  |  | 켜고 끄는 스위치 | 여기서 실행하지 않고 데몬의 대기열에 올립니다. |
| `--params-file` (공통) | `path` |  |  | 자유 입력 (path) | 옵션을 이 JSON 파일에서 읽습니다. 옵션 이름을 키로 하는 객체이며, 데몬 작업의 params와 같은 키를 씁니다. 명령줄에 준 플래그가 파일보다 우선합니다. |
| `--print-params` (공통) | `boolean` |  |  | 켜고 끄는 스위치 | 실제로 적용될 옵션을 --params-file 형식의 JSON으로 출력하고, 실행하지 않고 끝냅니다. |
| `--print-run-id` (공통) | `boolean` |  |  | 켜고 끄는 스위치 | 표준 출력에는 새 실행 id만 쓰고, 진행 상황과 로그는 모두 표준 오류로 보냅니다 (셸 스크립트에서 `RUN=$(lawlean-cli ... --print-run-id)`). 명령이 실패하면 0이 아닌 값으로 끝납니다. |
| `--host` (공통) | `string` |  |  | `hosts`에서 | 모델 서버 주소. 비우면 설정된 주소를 씁니다. |
| `--allow-commit-mismatch` (공통) | `boolean` |  |  | 켜고 끄는 스위치 | --host와 함께 쓰며, 이 체크아웃과 호스트의 커밋이 달라도 올립니다. 쓰지 않으면 두 커밋을 보여 주고 멈춥니다. |

### `analysis official-delegation-depth` { #analysis-official-delegation-depth }

위임 사슬의 깊이와 팬아웃

종류: 단계 (manifest가 있는 실행을 만듦); 자원 등급: `cpu`

<a href="../command-flow/#analysis.official-delegation-depth">명령 흐름</a>

위임 사슬의 깊이와 팬아웃. 앞선 실행의 산출물을 읽습니다: `laws` (--input-run으로 다른 실행을 지정하지 않으면 해당 산출 단계의 현재 실행). 쓰는 산출물: `official_delegation_depth`.

**예시**

```bash
lawlean-cli analysis official-delegation-depth
lawlean-cli analysis official-delegation-depth --job
```

| 옵션 | 타입 | 기본값 | 필수 | 값 | 설명 |
|---|---|---|---|---|---|
| `--snapshot` | `string` |  |  | 자유 입력 (path) | 이전 실행이 기록한 캐시 파일만 읽습니다(실행 ID, 디렉터리 또는 파일). |
| `--laws` (반복 가능) | `string` |  |  | `laws`에서; `@파일` 가능 | 이 법령만 봅니다 (uid 또는 제명). |
| `--sample` | `integer` |  |  | 자유 입력 (number) | 직접 판정할 표본 행 수를 sample.jsonl에 씁니다 (고정 시드). |
| `--input-run` (반복 가능) (공통) | `string` |  |  | `runs`에서 | 해당 산출 단계의 현재 실행 대신 이 실행의 산출물을 입력으로 씁니다. 여러 개면 반복. |
| `--preset` (공통) | `string` |  |  | `presets`에서 | 저장해 둔 이 매개변수 묶음에서 시작합니다. |
| `--job` (공통) | `boolean` |  |  | 켜고 끄는 스위치 | 여기서 실행하지 않고 데몬의 대기열에 올립니다. |
| `--params-file` (공통) | `path` |  |  | 자유 입력 (path) | 옵션을 이 JSON 파일에서 읽습니다. 옵션 이름을 키로 하는 객체이며, 데몬 작업의 params와 같은 키를 씁니다. 명령줄에 준 플래그가 파일보다 우선합니다. |
| `--print-params` (공통) | `boolean` |  |  | 켜고 끄는 스위치 | 실제로 적용될 옵션을 --params-file 형식의 JSON으로 출력하고, 실행하지 않고 끝냅니다. |
| `--print-run-id` (공통) | `boolean` |  |  | 켜고 끄는 스위치 | 표준 출력에는 새 실행 id만 쓰고, 진행 상황과 로그는 모두 표준 오류로 보냅니다 (셸 스크립트에서 `RUN=$(lawlean-cli ... --print-run-id)`). 명령이 실패하면 0이 아닌 값으로 끝납니다. |
| `--host` (공통) | `string` |  |  | `hosts`에서 | 모델 서버 주소. 비우면 설정된 주소를 씁니다. |
| `--allow-commit-mismatch` (공통) | `boolean` |  |  | 켜고 끄는 스위치 | --host와 함께 쓰며, 이 체크아웃과 호스트의 커밋이 달라도 올립니다. 쓰지 않으면 두 커밋을 보여 주고 멈춥니다. |

### `analysis official-delegation-lag` { #analysis-official-delegation-lag }

위임 조문이 생기거나 바뀐 뒤 하위 규정이 마련되기까지의 기간

종류: 단계 (manifest가 있는 실행을 만듦); 자원 등급: `cpu`

<a href="../command-flow/#analysis.official-delegation-lag">명령 흐름</a>

위임 조문이 생기거나 바뀐 뒤 하위 규정이 마련되기까지의 기간. 앞선 실행의 산출물을 읽습니다: `laws` (--input-run으로 다른 실행을 지정하지 않으면 해당 산출 단계의 현재 실행). 쓰는 산출물: `official_delegation_lag`.

**예시**

```bash
lawlean-cli analysis official-delegation-lag
lawlean-cli analysis official-delegation-lag --job
```

| 옵션 | 타입 | 기본값 | 필수 | 값 | 설명 |
|---|---|---|---|---|---|
| `--date` | `string` |  |  | 자유 입력 (text) | 기준일(YYYYMMDD). 기본값은 코퍼스 고정일입니다. |
| `--laws` (반복 가능) | `string` |  |  | `laws`에서; `@파일` 가능 | 이 법령만 봅니다(uid, 법령ID 또는 제명). |
| `--sample` | `integer` |  |  | 자유 입력 (number) | 직접 판정할 표본을 분류마다 이 개수만큼 sample.jsonl에 씁니다(기본값 30, 0이면 쓰지 않음). |
| `--workers` | `integer` |  |  | 자유 입력 (number) | 저장된 본문을 읽는 프로세스 수입니다(0이면 8과 CPU 수 중 작은 값, 1이면 프로세스 하나). 결과는 값과 관계없이 같습니다. |
| `--snapshot` | `string` |  |  | 자유 입력 (path) | 이전 실행이 기록한 캐시 파일만 읽습니다(실행 ID, 디렉터리 또는 파일). |
| `--input-run` (반복 가능) (공통) | `string` |  |  | `runs`에서 | 해당 산출 단계의 현재 실행 대신 이 실행의 산출물을 입력으로 씁니다. 여러 개면 반복. |
| `--preset` (공통) | `string` |  |  | `presets`에서 | 저장해 둔 이 매개변수 묶음에서 시작합니다. |
| `--job` (공통) | `boolean` |  |  | 켜고 끄는 스위치 | 여기서 실행하지 않고 데몬의 대기열에 올립니다. |
| `--params-file` (공통) | `path` |  |  | 자유 입력 (path) | 옵션을 이 JSON 파일에서 읽습니다. 옵션 이름을 키로 하는 객체이며, 데몬 작업의 params와 같은 키를 씁니다. 명령줄에 준 플래그가 파일보다 우선합니다. |
| `--print-params` (공통) | `boolean` |  |  | 켜고 끄는 스위치 | 실제로 적용될 옵션을 --params-file 형식의 JSON으로 출력하고, 실행하지 않고 끝냅니다. |
| `--print-run-id` (공통) | `boolean` |  |  | 켜고 끄는 스위치 | 표준 출력에는 새 실행 id만 쓰고, 진행 상황과 로그는 모두 표준 오류로 보냅니다 (셸 스크립트에서 `RUN=$(lawlean-cli ... --print-run-id)`). 명령이 실패하면 0이 아닌 값으로 끝납니다. |
| `--host` (공통) | `string` |  |  | `hosts`에서 | 모델 서버 주소. 비우면 설정된 주소를 씁니다. |
| `--allow-commit-mismatch` (공통) | `boolean` |  |  | 켜고 끄는 스위치 | --host와 함께 쓰며, 이 체크아웃과 호스트의 커밋이 달라도 올립니다. 쓰지 않으면 두 커밋을 보여 주고 멈춥니다. |

### `analysis official-deleted-refs` { #analysis-official-deleted-refs }

폐지·삭제된 대상에 대한 인용과 날짜

종류: 단계 (manifest가 있는 실행을 만듦); 자원 등급: `cpu`

<a href="../command-flow/#analysis.official-deleted-refs">명령 흐름</a>

폐지·삭제된 대상에 대한 인용과 날짜. 앞선 실행의 산출물을 읽습니다: `edges`, `laws`, `units` (--input-run으로 다른 실행을 지정하지 않으면 해당 산출 단계의 현재 실행). 쓰는 산출물: `official_deleted_refs`.

**예시**

```bash
lawlean-cli analysis official-deleted-refs
lawlean-cli analysis official-deleted-refs --job
```

| 옵션 | 타입 | 기본값 | 필수 | 값 | 설명 |
|---|---|---|---|---|---|
| `--date` | `string` |  |  | 자유 입력 (text) | 기준일(YYYYMMDD). 기본값은 코퍼스 고정일입니다. |
| `--snapshot` | `string` |  |  | 자유 입력 (path) | 이전 실행이 기록한 캐시 파일만 읽습니다(실행 ID, 디렉터리 또는 파일). |
| `--laws` (반복 가능) | `string` |  |  | `laws`에서; `@파일` 가능 | 이 법령만 봅니다 (uid 또는 제명). |
| `--sample` | `integer` |  |  | 자유 입력 (number) | 직접 판정할 표본 행 수를 sample.jsonl에 씁니다 (고정 시드). |
| `--input-run` (반복 가능) (공통) | `string` |  |  | `runs`에서 | 해당 산출 단계의 현재 실행 대신 이 실행의 산출물을 입력으로 씁니다. 여러 개면 반복. |
| `--preset` (공통) | `string` |  |  | `presets`에서 | 저장해 둔 이 매개변수 묶음에서 시작합니다. |
| `--job` (공통) | `boolean` |  |  | 켜고 끄는 스위치 | 여기서 실행하지 않고 데몬의 대기열에 올립니다. |
| `--params-file` (공통) | `path` |  |  | 자유 입력 (path) | 옵션을 이 JSON 파일에서 읽습니다. 옵션 이름을 키로 하는 객체이며, 데몬 작업의 params와 같은 키를 씁니다. 명령줄에 준 플래그가 파일보다 우선합니다. |
| `--print-params` (공통) | `boolean` |  |  | 켜고 끄는 스위치 | 실제로 적용될 옵션을 --params-file 형식의 JSON으로 출력하고, 실행하지 않고 끝냅니다. |
| `--print-run-id` (공통) | `boolean` |  |  | 켜고 끄는 스위치 | 표준 출력에는 새 실행 id만 쓰고, 진행 상황과 로그는 모두 표준 오류로 보냅니다 (셸 스크립트에서 `RUN=$(lawlean-cli ... --print-run-id)`). 명령이 실패하면 0이 아닌 값으로 끝납니다. |
| `--host` (공통) | `string` |  |  | `hosts`에서 | 모델 서버 주소. 비우면 설정된 주소를 씁니다. |
| `--allow-commit-mismatch` (공통) | `boolean` |  |  | 켜고 끄는 스위치 | --host와 함께 쓰며, 이 체크아웃과 호스트의 커밋이 달라도 올립니다. 쓰지 않으면 두 커밋을 보여 주고 멈춥니다. |

### `analysis official-english-lag` { #analysis-official-english-lag }

영문본이 한글 본문보다 뒤처진 정도

종류: 단계 (manifest가 있는 실행을 만듦); 자원 등급: `cpu`

<a href="../command-flow/#analysis.official-english-lag">명령 흐름</a>

영문본이 한글 본문보다 뒤처진 정도. 앞선 실행의 산출물을 읽습니다: `laws` (--input-run으로 다른 실행을 지정하지 않으면 해당 산출 단계의 현재 실행). 쓰는 산출물: `official_english_lag`.

**예시**

```bash
lawlean-cli analysis official-english-lag
lawlean-cli analysis official-english-lag --job
```

| 옵션 | 타입 | 기본값 | 필수 | 값 | 설명 |
|---|---|---|---|---|---|
| `--date` | `string` |  |  | 자유 입력 (text) | 기준일(YYYYMMDD). 기본값은 코퍼스 고정일입니다. |
| `--laws` (반복 가능) | `string` |  |  | `laws`에서; `@파일` 가능 | 이 법령만 봅니다 (uid 또는 제명). |
| `--sample` | `integer` |  |  | 자유 입력 (number) | 직접 판정할 표본 행 수를 sample.jsonl에 씁니다 (고정 시드). |
| `--snapshot` | `string` |  |  | 자유 입력 (path) | 이전 실행이 기록한 캐시 파일만 읽습니다(실행 ID, 디렉터리 또는 파일). |
| `--input-run` (반복 가능) (공통) | `string` |  |  | `runs`에서 | 해당 산출 단계의 현재 실행 대신 이 실행의 산출물을 입력으로 씁니다. 여러 개면 반복. |
| `--preset` (공통) | `string` |  |  | `presets`에서 | 저장해 둔 이 매개변수 묶음에서 시작합니다. |
| `--job` (공통) | `boolean` |  |  | 켜고 끄는 스위치 | 여기서 실행하지 않고 데몬의 대기열에 올립니다. |
| `--params-file` (공통) | `path` |  |  | 자유 입력 (path) | 옵션을 이 JSON 파일에서 읽습니다. 옵션 이름을 키로 하는 객체이며, 데몬 작업의 params와 같은 키를 씁니다. 명령줄에 준 플래그가 파일보다 우선합니다. |
| `--print-params` (공통) | `boolean` |  |  | 켜고 끄는 스위치 | 실제로 적용될 옵션을 --params-file 형식의 JSON으로 출력하고, 실행하지 않고 끝냅니다. |
| `--print-run-id` (공통) | `boolean` |  |  | 켜고 끄는 스위치 | 표준 출력에는 새 실행 id만 쓰고, 진행 상황과 로그는 모두 표준 오류로 보냅니다 (셸 스크립트에서 `RUN=$(lawlean-cli ... --print-run-id)`). 명령이 실패하면 0이 아닌 값으로 끝납니다. |
| `--host` (공통) | `string` |  |  | `hosts`에서 | 모델 서버 주소. 비우면 설정된 주소를 씁니다. |
| `--allow-commit-mismatch` (공통) | `boolean` |  |  | 켜고 끄는 스위치 | --host와 함께 쓰며, 이 체크아웃과 호스트의 커밋이 달라도 올립니다. 쓰지 않으면 두 커밋을 보여 주고 멈춥니다. |

### `analysis official-everyday-terms` { #analysis-official-everyday-terms }

일상용어와 연결된 법령용어의 동의어 색인 (D6)

종류: 단계 (manifest가 있는 실행을 만듦); 자원 등급: `cpu`

<a href="../command-flow/#analysis.official-everyday-terms">명령 흐름</a>

일상용어와 연결된 법령용어의 동의어 색인 (D6). 앞선 실행의 산출물을 읽습니다: `laws` (--input-run으로 다른 실행을 지정하지 않으면 해당 산출 단계의 현재 실행). 쓰는 산출물: `tool_output`.

**예시**

```bash
lawlean-cli analysis official-everyday-terms
lawlean-cli analysis official-everyday-terms --job
```

| 옵션 | 타입 | 기본값 | 필수 | 값 | 설명 |
|---|---|---|---|---|---|
| `--cache` | `string` |  |  | 자유 입력 (path) | law.go.kr 캐시 디렉터리입니다. 기본값은 data/collection/lawgo-api입니다. |
| `--snapshot` | `string` |  |  | `runs`에서 | 이 분석의 이전 실행과 같은 캐시 파일을 읽습니다 (실행 ID 또는 디렉터리). |
| `--date` | `string` |  |  | 자유 입력 (text) | 기준일 YYYY-MM-DD. 기본값은 2026-12-09입니다. |
| `--laws` (반복 가능) | `string` |  |  | `laws`에서; `@파일` 가능 | 이 법령만 봅니다 (uid 또는 제명). |
| `--sample` | `integer` |  |  | 자유 입력 (number) | 직접 판정할 표본 행 수를 sample.jsonl에 씁니다 (고정 시드). |
| `--settle` | `number` |  |  | 자유 입력 (number) | 이 초 수 안에 쓰인 캐시 파일은 건너뜁니다 (수집기가 쓰는 중일 수 있습니다). |
| `--input-run` (반복 가능) (공통) | `string` |  |  | `runs`에서 | 해당 산출 단계의 현재 실행 대신 이 실행의 산출물을 입력으로 씁니다. 여러 개면 반복. |
| `--preset` (공통) | `string` |  |  | `presets`에서 | 저장해 둔 이 매개변수 묶음에서 시작합니다. |
| `--job` (공통) | `boolean` |  |  | 켜고 끄는 스위치 | 여기서 실행하지 않고 데몬의 대기열에 올립니다. |
| `--params-file` (공통) | `path` |  |  | 자유 입력 (path) | 옵션을 이 JSON 파일에서 읽습니다. 옵션 이름을 키로 하는 객체이며, 데몬 작업의 params와 같은 키를 씁니다. 명령줄에 준 플래그가 파일보다 우선합니다. |
| `--print-params` (공통) | `boolean` |  |  | 켜고 끄는 스위치 | 실제로 적용될 옵션을 --params-file 형식의 JSON으로 출력하고, 실행하지 않고 끝냅니다. |
| `--print-run-id` (공통) | `boolean` |  |  | 켜고 끄는 스위치 | 표준 출력에는 새 실행 id만 쓰고, 진행 상황과 로그는 모두 표준 오류로 보냅니다 (셸 스크립트에서 `RUN=$(lawlean-cli ... --print-run-id)`). 명령이 실패하면 0이 아닌 값으로 끝납니다. |
| `--host` (공통) | `string` |  |  | `hosts`에서 | 모델 서버 주소. 비우면 설정된 주소를 씁니다. |
| `--allow-commit-mismatch` (공통) | `boolean` |  |  | 켜고 끄는 스위치 | --host와 함께 쓰며, 이 체크아웃과 호스트의 커밋이 달라도 올립니다. 쓰지 않으면 두 커밋을 보여 주고 멈춥니다. |

### `analysis official-hierarchy` { #analysis-official-hierarchy }

우리 상위법 연결과 법제처 체계도의 비교, 상위법 없는 법령

종류: 단계 (manifest가 있는 실행을 만듦); 자원 등급: `cpu`

<a href="../command-flow/#analysis.official-hierarchy">명령 흐름</a>

우리 상위법 연결과 법제처 체계도의 비교, 상위법 없는 법령. 앞선 실행의 산출물을 읽습니다: `laws` (--input-run으로 다른 실행을 지정하지 않으면 해당 산출 단계의 현재 실행). 쓰는 산출물: `official_hierarchy`.

**예시**

```bash
lawlean-cli analysis official-hierarchy
lawlean-cli analysis official-hierarchy --job
```

| 옵션 | 타입 | 기본값 | 필수 | 값 | 설명 |
|---|---|---|---|---|---|
| `--laws` (반복 가능) | `string` |  |  | `laws`에서; `@파일` 가능 | 이 법령만 봅니다 (uid 또는 제명). |
| `--sample` | `integer` |  |  | 자유 입력 (number) | 직접 판정할 표본 행 수를 sample.jsonl에 씁니다 (고정 시드). |
| `--snapshot` | `string` |  |  | 자유 입력 (path) | 이전 실행이 기록한 캐시 파일만 읽습니다(실행 ID, 디렉터리 또는 파일). |
| `--input-run` (반복 가능) (공통) | `string` |  |  | `runs`에서 | 해당 산출 단계의 현재 실행 대신 이 실행의 산출물을 입력으로 씁니다. 여러 개면 반복. |
| `--preset` (공통) | `string` |  |  | `presets`에서 | 저장해 둔 이 매개변수 묶음에서 시작합니다. |
| `--job` (공통) | `boolean` |  |  | 켜고 끄는 스위치 | 여기서 실행하지 않고 데몬의 대기열에 올립니다. |
| `--params-file` (공통) | `path` |  |  | 자유 입력 (path) | 옵션을 이 JSON 파일에서 읽습니다. 옵션 이름을 키로 하는 객체이며, 데몬 작업의 params와 같은 키를 씁니다. 명령줄에 준 플래그가 파일보다 우선합니다. |
| `--print-params` (공통) | `boolean` |  |  | 켜고 끄는 스위치 | 실제로 적용될 옵션을 --params-file 형식의 JSON으로 출력하고, 실행하지 않고 끝냅니다. |
| `--print-run-id` (공통) | `boolean` |  |  | 켜고 끄는 스위치 | 표준 출력에는 새 실행 id만 쓰고, 진행 상황과 로그는 모두 표준 오류로 보냅니다 (셸 스크립트에서 `RUN=$(lawlean-cli ... --print-run-id)`). 명령이 실패하면 0이 아닌 값으로 끝납니다. |
| `--host` (공통) | `string` |  |  | `hosts`에서 | 모델 서버 주소. 비우면 설정된 주소를 씁니다. |
| `--allow-commit-mismatch` (공통) | `boolean` |  |  | 켜고 끄는 스위치 | --host와 함께 쓰며, 이 체크아웃과 호스트의 커밋이 달라도 올립니다. 쓰지 않으면 두 커밋을 보여 주고 멈춥니다. |

### `analysis official-history-stats` { #analysis-official-history-stats }

모든 버전의 개정 이력 통계(조문 생존, 제정 직후 개정, 벌칙 변경, 복잡도)

종류: 단계 (manifest가 있는 실행을 만듦); 자원 등급: `cpu`

<a href="../command-flow/#analysis.official-history-stats">명령 흐름</a>

모든 버전의 개정 이력 통계(조문 생존, 제정 직후 개정, 벌칙 변경, 복잡도). 앞선 실행의 산출물을 읽습니다: `laws` (--input-run으로 다른 실행을 지정하지 않으면 해당 산출 단계의 현재 실행). 쓰는 산출물: `official_history_stats`.

**예시**

```bash
lawlean-cli analysis official-history-stats
lawlean-cli analysis official-history-stats --job
```

| 옵션 | 타입 | 기본값 | 필수 | 값 | 설명 |
|---|---|---|---|---|---|
| `--date` | `string` |  |  | 자유 입력 (text) | 기준일(YYYYMMDD). 기본값은 코퍼스 고정일입니다. |
| `--laws` (반복 가능) | `string` |  |  | `laws`에서; `@파일` 가능 | 이 법령만 봅니다(uid, 법령ID 또는 제명). |
| `--sample` | `integer` |  |  | 자유 입력 (number) | 직접 판정할 표본을 분류마다 이 개수만큼 sample.jsonl에 씁니다(기본값 30, 0이면 쓰지 않음). |
| `--workers` | `integer` |  |  | 자유 입력 (number) | 저장된 본문을 읽는 프로세스 수입니다(0이면 8과 CPU 수 중 작은 값, 1이면 프로세스 하나). 결과는 값과 관계없이 같습니다. |
| `--snapshot` | `string` |  |  | 자유 입력 (path) | 이전 실행이 기록한 캐시 파일만 읽습니다(실행 ID, 디렉터리 또는 파일). |
| `--input-run` (반복 가능) (공통) | `string` |  |  | `runs`에서 | 해당 산출 단계의 현재 실행 대신 이 실행의 산출물을 입력으로 씁니다. 여러 개면 반복. |
| `--preset` (공통) | `string` |  |  | `presets`에서 | 저장해 둔 이 매개변수 묶음에서 시작합니다. |
| `--job` (공통) | `boolean` |  |  | 켜고 끄는 스위치 | 여기서 실행하지 않고 데몬의 대기열에 올립니다. |
| `--params-file` (공통) | `path` |  |  | 자유 입력 (path) | 옵션을 이 JSON 파일에서 읽습니다. 옵션 이름을 키로 하는 객체이며, 데몬 작업의 params와 같은 키를 씁니다. 명령줄에 준 플래그가 파일보다 우선합니다. |
| `--print-params` (공통) | `boolean` |  |  | 켜고 끄는 스위치 | 실제로 적용될 옵션을 --params-file 형식의 JSON으로 출력하고, 실행하지 않고 끝냅니다. |
| `--print-run-id` (공통) | `boolean` |  |  | 켜고 끄는 스위치 | 표준 출력에는 새 실행 id만 쓰고, 진행 상황과 로그는 모두 표준 오류로 보냅니다 (셸 스크립트에서 `RUN=$(lawlean-cli ... --print-run-id)`). 명령이 실패하면 0이 아닌 값으로 끝납니다. |
| `--host` (공통) | `string` |  |  | `hosts`에서 | 모델 서버 주소. 비우면 설정된 주소를 씁니다. |
| `--allow-commit-mismatch` (공통) | `boolean` |  |  | 켜고 끄는 스위치 | --host와 함께 쓰며, 이 체크아웃과 호스트의 커밋이 달라도 올립니다. 쓰지 않으면 두 커밋을 보여 주고 멈춥니다. |

### `analysis official-homonyms` { #analysis-official-homonyms }

공식 정의에서 뜻이 다를 수 있는 동음이의 용어 (D4)

종류: 단계 (manifest가 있는 실행을 만듦); 자원 등급: `cpu`

<a href="../command-flow/#analysis.official-homonyms">명령 흐름</a>

공식 정의에서 뜻이 다를 수 있는 동음이의 용어 (D4). 앞선 실행의 산출물을 읽습니다: `laws` (--input-run으로 다른 실행을 지정하지 않으면 해당 산출 단계의 현재 실행). 쓰는 산출물: `tool_output`.

**예시**

```bash
lawlean-cli analysis official-homonyms
lawlean-cli analysis official-homonyms --job
```

| 옵션 | 타입 | 기본값 | 필수 | 값 | 설명 |
|---|---|---|---|---|---|
| `--cache` | `string` |  |  | 자유 입력 (path) | law.go.kr 캐시 디렉터리입니다. 기본값은 data/collection/lawgo-api입니다. |
| `--snapshot` | `string` |  |  | `runs`에서 | 이 분석의 이전 실행과 같은 캐시 파일을 읽습니다 (실행 ID 또는 디렉터리). |
| `--date` | `string` |  |  | 자유 입력 (text) | 기준일 YYYY-MM-DD. 기본값은 2026-12-09입니다. |
| `--laws` (반복 가능) | `string` |  |  | `laws`에서; `@파일` 가능 | 이 법령만 봅니다 (uid 또는 제명). |
| `--sample` | `integer` |  |  | 자유 입력 (number) | 직접 판정할 표본 행 수를 sample.jsonl에 씁니다 (고정 시드). |
| `--settle` | `number` |  |  | 자유 입력 (number) | 이 초 수 안에 쓰인 캐시 파일은 건너뜁니다 (수집기가 쓰는 중일 수 있습니다). |
| `--input-run` (반복 가능) (공통) | `string` |  |  | `runs`에서 | 해당 산출 단계의 현재 실행 대신 이 실행의 산출물을 입력으로 씁니다. 여러 개면 반복. |
| `--preset` (공통) | `string` |  |  | `presets`에서 | 저장해 둔 이 매개변수 묶음에서 시작합니다. |
| `--job` (공통) | `boolean` |  |  | 켜고 끄는 스위치 | 여기서 실행하지 않고 데몬의 대기열에 올립니다. |
| `--params-file` (공통) | `path` |  |  | 자유 입력 (path) | 옵션을 이 JSON 파일에서 읽습니다. 옵션 이름을 키로 하는 객체이며, 데몬 작업의 params와 같은 키를 씁니다. 명령줄에 준 플래그가 파일보다 우선합니다. |
| `--print-params` (공통) | `boolean` |  |  | 켜고 끄는 스위치 | 실제로 적용될 옵션을 --params-file 형식의 JSON으로 출력하고, 실행하지 않고 끝냅니다. |
| `--print-run-id` (공통) | `boolean` |  |  | 켜고 끄는 스위치 | 표준 출력에는 새 실행 id만 쓰고, 진행 상황과 로그는 모두 표준 오류로 보냅니다 (셸 스크립트에서 `RUN=$(lawlean-cli ... --print-run-id)`). 명령이 실패하면 0이 아닌 값으로 끝납니다. |
| `--host` (공통) | `string` |  |  | `hosts`에서 | 모델 서버 주소. 비우면 설정된 주소를 씁니다. |
| `--allow-commit-mismatch` (공통) | `boolean` |  |  | 켜고 끄는 스위치 | --host와 함께 쓰며, 이 체크아웃과 호스트의 커밋이 달라도 올립니다. 쓰지 않으면 두 커밋을 보여 주고 멈춥니다. |

### `analysis official-lex-specialis` { #analysis-official-lex-specialis }

특별법과 일반법의 쌍과 그 근거

종류: 단계 (manifest가 있는 실행을 만듦); 자원 등급: `cpu`

<a href="../command-flow/#analysis.official-lex-specialis">명령 흐름</a>

특별법과 일반법의 쌍과 그 근거. 앞선 실행의 산출물을 읽습니다: `edges`, `law_graph`, `laws`, `terms`, `units` (--input-run으로 다른 실행을 지정하지 않으면 해당 산출 단계의 현재 실행). 쓰는 산출물: `official_lex_specialis`.

**예시**

```bash
lawlean-cli analysis official-lex-specialis
lawlean-cli analysis official-lex-specialis --job
```

| 옵션 | 타입 | 기본값 | 필수 | 값 | 설명 |
|---|---|---|---|---|---|
| `--snapshot` | `string` |  |  | 자유 입력 (path) | 이전 실행이 기록한 캐시 파일만 읽습니다(실행 ID, 디렉터리 또는 파일). |
| `--laws` (반복 가능) | `string` |  |  | `laws`에서; `@파일` 가능 | 이 법령만 봅니다 (uid 또는 제명). |
| `--sample` | `integer` |  |  | 자유 입력 (number) | 직접 판정할 표본 행 수를 sample.jsonl에 씁니다 (고정 시드). |
| `--input-run` (반복 가능) (공통) | `string` |  |  | `runs`에서 | 해당 산출 단계의 현재 실행 대신 이 실행의 산출물을 입력으로 씁니다. 여러 개면 반복. |
| `--preset` (공통) | `string` |  |  | `presets`에서 | 저장해 둔 이 매개변수 묶음에서 시작합니다. |
| `--job` (공통) | `boolean` |  |  | 켜고 끄는 스위치 | 여기서 실행하지 않고 데몬의 대기열에 올립니다. |
| `--params-file` (공통) | `path` |  |  | 자유 입력 (path) | 옵션을 이 JSON 파일에서 읽습니다. 옵션 이름을 키로 하는 객체이며, 데몬 작업의 params와 같은 키를 씁니다. 명령줄에 준 플래그가 파일보다 우선합니다. |
| `--print-params` (공통) | `boolean` |  |  | 켜고 끄는 스위치 | 실제로 적용될 옵션을 --params-file 형식의 JSON으로 출력하고, 실행하지 않고 끝냅니다. |
| `--print-run-id` (공통) | `boolean` |  |  | 켜고 끄는 스위치 | 표준 출력에는 새 실행 id만 쓰고, 진행 상황과 로그는 모두 표준 오류로 보냅니다 (셸 스크립트에서 `RUN=$(lawlean-cli ... --print-run-id)`). 명령이 실패하면 0이 아닌 값으로 끝납니다. |
| `--host` (공통) | `string` |  |  | `hosts`에서 | 모델 서버 주소. 비우면 설정된 주소를 씁니다. |
| `--allow-commit-mismatch` (공통) | `boolean` |  |  | 켜고 끄는 스위치 | --host와 함께 쓰며, 이 체크아웃과 호스트의 커밋이 달라도 올립니다. 쓰지 않으면 두 커밋을 보여 주고 멈춥니다. |

### `analysis official-list-topics` { #analysis-official-list-topics }

본문 없이 목록만 수집한 해석례의 제목 주제 통계

종류: 단계 (manifest가 있는 실행을 만듦); 자원 등급: `cpu`

<a href="../command-flow/#analysis.official-list-topics">명령 흐름</a>

본문 없이 목록만 수집한 해석례의 제목 주제 통계. 앞선 실행의 산출물을 읽습니다: `laws` (--input-run으로 다른 실행을 지정하지 않으면 해당 산출 단계의 현재 실행). 쓰는 산출물: `official_list_topics`.

**예시**

```bash
lawlean-cli analysis official-list-topics
lawlean-cli analysis official-list-topics --job
```

| 옵션 | 타입 | 기본값 | 필수 | 값 | 설명 |
|---|---|---|---|---|---|
| `--laws` (반복 가능) | `string` |  |  | `laws`에서; `@파일` 가능 | 이 법령만 봅니다 (uid 또는 제명). |
| `--sample` | `integer` |  |  | 자유 입력 (number) | 직접 판정할 표본 행 수를 sample.jsonl에 씁니다 (고정 시드). |
| `--snapshot` | `string` |  |  | 자유 입력 (path) | 이전 실행이 기록한 캐시 파일만 읽습니다(실행 ID, 디렉터리 또는 파일). |
| `--input-run` (반복 가능) (공통) | `string` |  |  | `runs`에서 | 해당 산출 단계의 현재 실행 대신 이 실행의 산출물을 입력으로 씁니다. 여러 개면 반복. |
| `--preset` (공통) | `string` |  |  | `presets`에서 | 저장해 둔 이 매개변수 묶음에서 시작합니다. |
| `--job` (공통) | `boolean` |  |  | 켜고 끄는 스위치 | 여기서 실행하지 않고 데몬의 대기열에 올립니다. |
| `--params-file` (공통) | `path` |  |  | 자유 입력 (path) | 옵션을 이 JSON 파일에서 읽습니다. 옵션 이름을 키로 하는 객체이며, 데몬 작업의 params와 같은 키를 씁니다. 명령줄에 준 플래그가 파일보다 우선합니다. |
| `--print-params` (공통) | `boolean` |  |  | 켜고 끄는 스위치 | 실제로 적용될 옵션을 --params-file 형식의 JSON으로 출력하고, 실행하지 않고 끝냅니다. |
| `--print-run-id` (공통) | `boolean` |  |  | 켜고 끄는 스위치 | 표준 출력에는 새 실행 id만 쓰고, 진행 상황과 로그는 모두 표준 오류로 보냅니다 (셸 스크립트에서 `RUN=$(lawlean-cli ... --print-run-id)`). 명령이 실패하면 0이 아닌 값으로 끝납니다. |
| `--host` (공통) | `string` |  |  | `hosts`에서 | 모델 서버 주소. 비우면 설정된 주소를 씁니다. |
| `--allow-commit-mismatch` (공통) | `boolean` |  |  | 켜고 끄는 스위치 | --host와 함께 쓰며, 이 체크아웃과 호스트의 커밋이 달라도 올립니다. 쓰지 않으면 두 커밋을 보여 주고 멈춥니다. |

### `analysis official-local-coverage` { #analysis-official-local-coverage }

조례에 위임하는 법령 조문별 자치법규가 연결된 지자체 수

종류: 단계 (manifest가 있는 실행을 만듦); 자원 등급: `cpu`

<a href="../command-flow/#analysis.official-local-coverage">명령 흐름</a>

조례에 위임하는 법령 조문별 자치법규가 연결된 지자체 수. 앞선 실행의 산출물을 읽습니다: `laws` (--input-run으로 다른 실행을 지정하지 않으면 해당 산출 단계의 현재 실행). 쓰는 산출물: `official_local_coverage`.

**예시**

```bash
lawlean-cli analysis official-local-coverage
lawlean-cli analysis official-local-coverage --job
```

| 옵션 | 타입 | 기본값 | 필수 | 값 | 설명 |
|---|---|---|---|---|---|
| `--snapshot` | `string` |  |  | 자유 입력 (path) | 이전 실행이 기록한 캐시 파일만 읽습니다(실행 ID, 디렉터리 또는 파일). |
| `--laws` (반복 가능) | `string` |  |  | `laws`에서; `@파일` 가능 | 이 법령만 봅니다 (uid 또는 제명). |
| `--sample` | `integer` |  |  | 자유 입력 (number) | 직접 판정할 표본 행 수를 sample.jsonl에 씁니다 (고정 시드). |
| `--input-run` (반복 가능) (공통) | `string` |  |  | `runs`에서 | 해당 산출 단계의 현재 실행 대신 이 실행의 산출물을 입력으로 씁니다. 여러 개면 반복. |
| `--preset` (공통) | `string` |  |  | `presets`에서 | 저장해 둔 이 매개변수 묶음에서 시작합니다. |
| `--job` (공통) | `boolean` |  |  | 켜고 끄는 스위치 | 여기서 실행하지 않고 데몬의 대기열에 올립니다. |
| `--params-file` (공통) | `path` |  |  | 자유 입력 (path) | 옵션을 이 JSON 파일에서 읽습니다. 옵션 이름을 키로 하는 객체이며, 데몬 작업의 params와 같은 키를 씁니다. 명령줄에 준 플래그가 파일보다 우선합니다. |
| `--print-params` (공통) | `boolean` |  |  | 켜고 끄는 스위치 | 실제로 적용될 옵션을 --params-file 형식의 JSON으로 출력하고, 실행하지 않고 끝냅니다. |
| `--print-run-id` (공통) | `boolean` |  |  | 켜고 끄는 스위치 | 표준 출력에는 새 실행 id만 쓰고, 진행 상황과 로그는 모두 표준 오류로 보냅니다 (셸 스크립트에서 `RUN=$(lawlean-cli ... --print-run-id)`). 명령이 실패하면 0이 아닌 값으로 끝납니다. |
| `--host` (공통) | `string` |  |  | `hosts`에서 | 모델 서버 주소. 비우면 설정된 주소를 씁니다. |
| `--allow-commit-mismatch` (공통) | `boolean` |  |  | 켜고 끄는 스위치 | --host와 함께 쓰며, 이 체크아웃과 호스트의 커밋이 달라도 올립니다. 쓰지 않으면 두 커밋을 보여 주고 멈춥니다. |

### `analysis official-notice-delegation` { #analysis-official-notice-delegation }

행정규칙(고시) 위임이 admrule-kr에 연결되는 정도

종류: 단계 (manifest가 있는 실행을 만듦); 자원 등급: `cpu`

<a href="../command-flow/#analysis.official-notice-delegation">명령 흐름</a>

행정규칙(고시) 위임이 admrule-kr에 연결되는 정도. 앞선 실행의 산출물을 읽습니다: `edges`, `laws` (--input-run으로 다른 실행을 지정하지 않으면 해당 산출 단계의 현재 실행). 쓰는 산출물: `official_notice_delegation`.

**예시**

```bash
lawlean-cli analysis official-notice-delegation
lawlean-cli analysis official-notice-delegation --job
```

| 옵션 | 타입 | 기본값 | 필수 | 값 | 설명 |
|---|---|---|---|---|---|
| `--snapshot` | `string` |  |  | 자유 입력 (path) | 이전 실행이 기록한 캐시 파일만 읽습니다(실행 ID, 디렉터리 또는 파일). |
| `--laws` (반복 가능) | `string` |  |  | `laws`에서; `@파일` 가능 | 이 법령만 봅니다 (uid 또는 제명). |
| `--sample` | `integer` |  |  | 자유 입력 (number) | 직접 판정할 표본 행 수를 sample.jsonl에 씁니다 (고정 시드). |
| `--input-run` (반복 가능) (공통) | `string` |  |  | `runs`에서 | 해당 산출 단계의 현재 실행 대신 이 실행의 산출물을 입력으로 씁니다. 여러 개면 반복. |
| `--preset` (공통) | `string` |  |  | `presets`에서 | 저장해 둔 이 매개변수 묶음에서 시작합니다. |
| `--job` (공통) | `boolean` |  |  | 켜고 끄는 스위치 | 여기서 실행하지 않고 데몬의 대기열에 올립니다. |
| `--params-file` (공통) | `path` |  |  | 자유 입력 (path) | 옵션을 이 JSON 파일에서 읽습니다. 옵션 이름을 키로 하는 객체이며, 데몬 작업의 params와 같은 키를 씁니다. 명령줄에 준 플래그가 파일보다 우선합니다. |
| `--print-params` (공통) | `boolean` |  |  | 켜고 끄는 스위치 | 실제로 적용될 옵션을 --params-file 형식의 JSON으로 출력하고, 실행하지 않고 끝냅니다. |
| `--print-run-id` (공통) | `boolean` |  |  | 켜고 끄는 스위치 | 표준 출력에는 새 실행 id만 쓰고, 진행 상황과 로그는 모두 표준 오류로 보냅니다 (셸 스크립트에서 `RUN=$(lawlean-cli ... --print-run-id)`). 명령이 실패하면 0이 아닌 값으로 끝납니다. |
| `--host` (공통) | `string` |  |  | `hosts`에서 | 모델 서버 주소. 비우면 설정된 주소를 씁니다. |
| `--allow-commit-mismatch` (공통) | `boolean` |  |  | 켜고 끄는 스위치 | --host와 함께 쓰며, 이 체크아웃과 호스트의 커밋이 달라도 올립니다. 쓰지 않으면 두 커밋을 보여 주고 멈춥니다. |

### `analysis official-oldnew-agreement` { #analysis-official-oldnew-agreement }

우리 이력 차이와 법제처 신구조문 대비표의 일치도

종류: 단계 (manifest가 있는 실행을 만듦); 자원 등급: `cpu`

<a href="../command-flow/#analysis.official-oldnew-agreement">명령 흐름</a>

우리 이력 차이와 법제처 신구조문 대비표의 일치도. 앞선 실행의 산출물을 읽습니다: `laws` (--input-run으로 다른 실행을 지정하지 않으면 해당 산출 단계의 현재 실행). 쓰는 산출물: `official_oldnew_agreement`.

**예시**

```bash
lawlean-cli analysis official-oldnew-agreement
lawlean-cli analysis official-oldnew-agreement --job
```

| 옵션 | 타입 | 기본값 | 필수 | 값 | 설명 |
|---|---|---|---|---|---|
| `--laws` (반복 가능) | `string` |  |  | `laws`에서; `@파일` 가능 | 이 법령만 봅니다(uid, 법령ID 또는 제명). |
| `--sample` | `integer` |  |  | 자유 입력 (number) | 직접 판정할 표본을 분류마다 이 개수만큼 sample.jsonl에 씁니다(기본값 30, 0이면 쓰지 않음). |
| `--workers` | `integer` |  |  | 자유 입력 (number) | 저장된 본문을 읽는 프로세스 수입니다(0이면 8과 CPU 수 중 작은 값, 1이면 프로세스 하나). 결과는 값과 관계없이 같습니다. |
| `--snapshot` | `string` |  |  | 자유 입력 (path) | 이전 실행이 기록한 캐시 파일만 읽습니다(실행 ID, 디렉터리 또는 파일). |
| `--input-run` (반복 가능) (공통) | `string` |  |  | `runs`에서 | 해당 산출 단계의 현재 실행 대신 이 실행의 산출물을 입력으로 씁니다. 여러 개면 반복. |
| `--preset` (공통) | `string` |  |  | `presets`에서 | 저장해 둔 이 매개변수 묶음에서 시작합니다. |
| `--job` (공통) | `boolean` |  |  | 켜고 끄는 스위치 | 여기서 실행하지 않고 데몬의 대기열에 올립니다. |
| `--params-file` (공통) | `path` |  |  | 자유 입력 (path) | 옵션을 이 JSON 파일에서 읽습니다. 옵션 이름을 키로 하는 객체이며, 데몬 작업의 params와 같은 키를 씁니다. 명령줄에 준 플래그가 파일보다 우선합니다. |
| `--print-params` (공통) | `boolean` |  |  | 켜고 끄는 스위치 | 실제로 적용될 옵션을 --params-file 형식의 JSON으로 출력하고, 실행하지 않고 끝냅니다. |
| `--print-run-id` (공통) | `boolean` |  |  | 켜고 끄는 스위치 | 표준 출력에는 새 실행 id만 쓰고, 진행 상황과 로그는 모두 표준 오류로 보냅니다 (셸 스크립트에서 `RUN=$(lawlean-cli ... --print-run-id)`). 명령이 실패하면 0이 아닌 값으로 끝납니다. |
| `--host` (공통) | `string` |  |  | `hosts`에서 | 모델 서버 주소. 비우면 설정된 주소를 씁니다. |
| `--allow-commit-mismatch` (공통) | `boolean` |  |  | 켜고 끄는 스위치 | --host와 함께 쓰며, 이 체크아웃과 호스트의 커밋이 달라도 올립니다. 쓰지 않으면 두 커밋을 보여 주고 멈춥니다. |

### `analysis official-ordinance-basis` { #analysis-official-ordinance-basis }

법령 근거가 보이지 않는 의무·벌칙 조례 조문

종류: 단계 (manifest가 있는 실행을 만듦); 자원 등급: `cpu`

<a href="../command-flow/#analysis.official-ordinance-basis">명령 흐름</a>

법령 근거가 보이지 않는 의무·벌칙 조례 조문. 앞선 실행의 산출물을 읽습니다: `docs_ordinance`, `laws`, `units_ordinance` (--input-run으로 다른 실행을 지정하지 않으면 해당 산출 단계의 현재 실행). 쓰는 산출물: `official_local_ordinance_basis`.

**예시**

```bash
lawlean-cli analysis official-ordinance-basis
lawlean-cli analysis official-ordinance-basis --job
```

| 옵션 | 타입 | 기본값 | 필수 | 값 | 설명 |
|---|---|---|---|---|---|
| `--snapshot` | `string` |  |  | 자유 입력 (path) | 이전 실행이 기록한 캐시 파일만 읽습니다(실행 ID, 디렉터리 또는 파일). |
| `--laws` (반복 가능) | `string` |  |  | `laws`에서; `@파일` 가능 | 이 행정규칙·조례만 봅니다(uid 또는 제명). |
| `--sample` | `integer` |  |  | 자유 입력 (number) | 직접 판정할 표본 행 수를 분류마다 sample.jsonl에 씁니다(고정 시드, 기본값 30, 0이면 쓰지 않음). |
| `--input-run` (반복 가능) (공통) | `string` |  |  | `runs`에서 | 해당 산출 단계의 현재 실행 대신 이 실행의 산출물을 입력으로 씁니다. 여러 개면 반복. |
| `--preset` (공통) | `string` |  |  | `presets`에서 | 저장해 둔 이 매개변수 묶음에서 시작합니다. |
| `--job` (공통) | `boolean` |  |  | 켜고 끄는 스위치 | 여기서 실행하지 않고 데몬의 대기열에 올립니다. |
| `--params-file` (공통) | `path` |  |  | 자유 입력 (path) | 옵션을 이 JSON 파일에서 읽습니다. 옵션 이름을 키로 하는 객체이며, 데몬 작업의 params와 같은 키를 씁니다. 명령줄에 준 플래그가 파일보다 우선합니다. |
| `--print-params` (공통) | `boolean` |  |  | 켜고 끄는 스위치 | 실제로 적용될 옵션을 --params-file 형식의 JSON으로 출력하고, 실행하지 않고 끝냅니다. |
| `--print-run-id` (공통) | `boolean` |  |  | 켜고 끄는 스위치 | 표준 출력에는 새 실행 id만 쓰고, 진행 상황과 로그는 모두 표준 오류로 보냅니다 (셸 스크립트에서 `RUN=$(lawlean-cli ... --print-run-id)`). 명령이 실패하면 0이 아닌 값으로 끝납니다. |
| `--host` (공통) | `string` |  |  | `hosts`에서 | 모델 서버 주소. 비우면 설정된 주소를 씁니다. |
| `--allow-commit-mismatch` (공통) | `boolean` |  |  | 켜고 끄는 스위치 | --host와 함께 쓰며, 이 체크아웃과 호스트의 커밋이 달라도 올립니다. 쓰지 않으면 두 커밋을 보여 주고 멈춥니다. |

### `analysis official-ordinance-delegation` { #analysis-official-ordinance-delegation }

법령 조문과 법제처가 연결한 조례 조문을 조례 본문과 대조

종류: 단계 (manifest가 있는 실행을 만듦); 자원 등급: `cpu`

<a href="../command-flow/#analysis.official-ordinance-delegation">명령 흐름</a>

법령 조문과 법제처가 연결한 조례 조문을 조례 본문과 대조. 앞선 실행의 산출물을 읽습니다: `laws`, `units_ordinance` (--input-run으로 다른 실행을 지정하지 않으면 해당 산출 단계의 현재 실행). 쓰는 산출물: `official_ordinance_delegation`.

**예시**

```bash
lawlean-cli analysis official-ordinance-delegation
lawlean-cli analysis official-ordinance-delegation --job
```

| 옵션 | 타입 | 기본값 | 필수 | 값 | 설명 |
|---|---|---|---|---|---|
| `--snapshot` | `string` |  |  | 자유 입력 (path) | 이전 실행이 기록한 캐시 파일만 읽습니다(실행 ID, 디렉터리 또는 파일). |
| `--laws` (반복 가능) | `string` |  |  | `laws`에서; `@파일` 가능 | 이 법령만 봅니다 (uid 또는 제명). |
| `--sample` | `integer` |  |  | 자유 입력 (number) | 직접 판정할 표본 행 수를 sample.jsonl에 씁니다 (고정 시드). |
| `--input-run` (반복 가능) (공통) | `string` |  |  | `runs`에서 | 해당 산출 단계의 현재 실행 대신 이 실행의 산출물을 입력으로 씁니다. 여러 개면 반복. |
| `--preset` (공통) | `string` |  |  | `presets`에서 | 저장해 둔 이 매개변수 묶음에서 시작합니다. |
| `--job` (공통) | `boolean` |  |  | 켜고 끄는 스위치 | 여기서 실행하지 않고 데몬의 대기열에 올립니다. |
| `--params-file` (공통) | `path` |  |  | 자유 입력 (path) | 옵션을 이 JSON 파일에서 읽습니다. 옵션 이름을 키로 하는 객체이며, 데몬 작업의 params와 같은 키를 씁니다. 명령줄에 준 플래그가 파일보다 우선합니다. |
| `--print-params` (공통) | `boolean` |  |  | 켜고 끄는 스위치 | 실제로 적용될 옵션을 --params-file 형식의 JSON으로 출력하고, 실행하지 않고 끝냅니다. |
| `--print-run-id` (공통) | `boolean` |  |  | 켜고 끄는 스위치 | 표준 출력에는 새 실행 id만 쓰고, 진행 상황과 로그는 모두 표준 오류로 보냅니다 (셸 스크립트에서 `RUN=$(lawlean-cli ... --print-run-id)`). 명령이 실패하면 0이 아닌 값으로 끝납니다. |
| `--host` (공통) | `string` |  |  | `hosts`에서 | 모델 서버 주소. 비우면 설정된 주소를 씁니다. |
| `--allow-commit-mismatch` (공통) | `boolean` |  |  | 켜고 끄는 스위치 | --host와 함께 쓰며, 이 체크아웃과 호스트의 커밋이 달라도 올립니다. 쓰지 않으면 두 커밋을 보여 주고 멈춥니다. |

### `analysis official-ordinance-deviation` { #analysis-official-ordinance-deviation }

같은 이름 조례의 숫자를 지자체 간 비교한 편차

종류: 단계 (manifest가 있는 실행을 만듦); 자원 등급: `cpu`

<a href="../command-flow/#analysis.official-ordinance-deviation">명령 흐름</a>

같은 이름 조례의 숫자를 지자체 간 비교한 편차. 앞선 실행의 산출물을 읽습니다: `docs_ordinance`, `laws`, `units_ordinance` (--input-run으로 다른 실행을 지정하지 않으면 해당 산출 단계의 현재 실행). 쓰는 산출물: `official_local_standard_deviation`.

**예시**

```bash
lawlean-cli analysis official-ordinance-deviation
lawlean-cli analysis official-ordinance-deviation --job
```

| 옵션 | 타입 | 기본값 | 필수 | 값 | 설명 |
|---|---|---|---|---|---|
| `--snapshot` | `string` |  |  | 자유 입력 (path) | 이전 실행이 기록한 캐시 파일만 읽습니다(실행 ID, 디렉터리 또는 파일). |
| `--laws` (반복 가능) | `string` |  |  | `laws`에서; `@파일` 가능 | 이 행정규칙·조례만 봅니다(uid 또는 제명). |
| `--sample` | `integer` |  |  | 자유 입력 (number) | 직접 판정할 표본 행 수를 분류마다 sample.jsonl에 씁니다(고정 시드, 기본값 30, 0이면 쓰지 않음). |
| `--input-run` (반복 가능) (공통) | `string` |  |  | `runs`에서 | 해당 산출 단계의 현재 실행 대신 이 실행의 산출물을 입력으로 씁니다. 여러 개면 반복. |
| `--preset` (공통) | `string` |  |  | `presets`에서 | 저장해 둔 이 매개변수 묶음에서 시작합니다. |
| `--job` (공통) | `boolean` |  |  | 켜고 끄는 스위치 | 여기서 실행하지 않고 데몬의 대기열에 올립니다. |
| `--params-file` (공통) | `path` |  |  | 자유 입력 (path) | 옵션을 이 JSON 파일에서 읽습니다. 옵션 이름을 키로 하는 객체이며, 데몬 작업의 params와 같은 키를 씁니다. 명령줄에 준 플래그가 파일보다 우선합니다. |
| `--print-params` (공통) | `boolean` |  |  | 켜고 끄는 스위치 | 실제로 적용될 옵션을 --params-file 형식의 JSON으로 출력하고, 실행하지 않고 끝냅니다. |
| `--print-run-id` (공통) | `boolean` |  |  | 켜고 끄는 스위치 | 표준 출력에는 새 실행 id만 쓰고, 진행 상황과 로그는 모두 표준 오류로 보냅니다 (셸 스크립트에서 `RUN=$(lawlean-cli ... --print-run-id)`). 명령이 실패하면 0이 아닌 값으로 끝납니다. |
| `--host` (공통) | `string` |  |  | `hosts`에서 | 모델 서버 주소. 비우면 설정된 주소를 씁니다. |
| `--allow-commit-mismatch` (공통) | `boolean` |  |  | 켜고 끄는 스위치 | --host와 함께 쓰며, 이 체크아웃과 호스트의 커밋이 달라도 올립니다. 쓰지 않으면 두 커밋을 보여 주고 멈춥니다. |

### `analysis official-ordinance-reasons` { #analysis-official-ordinance-reasons }

자치법규 제개정 이유의 규칙 기반 분류

종류: 단계 (manifest가 있는 실행을 만듦); 자원 등급: `cpu`

<a href="../command-flow/#analysis.official-ordinance-reasons">명령 흐름</a>

자치법규 제개정 이유의 규칙 기반 분류. 앞선 실행의 산출물을 읽습니다: `laws` (--input-run으로 다른 실행을 지정하지 않으면 해당 산출 단계의 현재 실행). 쓰는 산출물: `official_ordinance_reasons`.

**예시**

```bash
lawlean-cli analysis official-ordinance-reasons
lawlean-cli analysis official-ordinance-reasons --job
```

| 옵션 | 타입 | 기본값 | 필수 | 값 | 설명 |
|---|---|---|---|---|---|
| `--snapshot` | `string` |  |  | 자유 입력 (path) | 이전 실행이 기록한 캐시 파일만 읽습니다(실행 ID, 디렉터리 또는 파일). |
| `--laws` (반복 가능) | `string` |  |  | `laws`에서; `@파일` 가능 | 이 법령만 봅니다 (uid 또는 제명). |
| `--sample` | `integer` |  |  | 자유 입력 (number) | 직접 판정할 표본 행 수를 sample.jsonl에 씁니다 (고정 시드). |
| `--input-run` (반복 가능) (공통) | `string` |  |  | `runs`에서 | 해당 산출 단계의 현재 실행 대신 이 실행의 산출물을 입력으로 씁니다. 여러 개면 반복. |
| `--preset` (공통) | `string` |  |  | `presets`에서 | 저장해 둔 이 매개변수 묶음에서 시작합니다. |
| `--job` (공통) | `boolean` |  |  | 켜고 끄는 스위치 | 여기서 실행하지 않고 데몬의 대기열에 올립니다. |
| `--params-file` (공통) | `path` |  |  | 자유 입력 (path) | 옵션을 이 JSON 파일에서 읽습니다. 옵션 이름을 키로 하는 객체이며, 데몬 작업의 params와 같은 키를 씁니다. 명령줄에 준 플래그가 파일보다 우선합니다. |
| `--print-params` (공통) | `boolean` |  |  | 켜고 끄는 스위치 | 실제로 적용될 옵션을 --params-file 형식의 JSON으로 출력하고, 실행하지 않고 끝냅니다. |
| `--print-run-id` (공통) | `boolean` |  |  | 켜고 끄는 스위치 | 표준 출력에는 새 실행 id만 쓰고, 진행 상황과 로그는 모두 표준 오류로 보냅니다 (셸 스크립트에서 `RUN=$(lawlean-cli ... --print-run-id)`). 명령이 실패하면 0이 아닌 값으로 끝납니다. |
| `--host` (공통) | `string` |  |  | `hosts`에서 | 모델 서버 주소. 비우면 설정된 주소를 씁니다. |
| `--allow-commit-mismatch` (공통) | `boolean` |  |  | 켜고 끄는 스위치 | --host와 함께 쓰며, 이 체크아웃과 호스트의 커밋이 달라도 올립니다. 쓰지 않으면 두 커밋을 보여 주고 멈춥니다. |

### `analysis official-outside-definitions` { #analysis-official-outside-definitions }

해당 법령에는 정의가 없고 다른 법령에만 정의된 용어 (D3)

종류: 단계 (manifest가 있는 실행을 만듦); 자원 등급: `cpu`

<a href="../command-flow/#analysis.official-outside-definitions">명령 흐름</a>

해당 법령에는 정의가 없고 다른 법령에만 정의된 용어 (D3). 앞선 실행의 산출물을 읽습니다: `laws`, `terms`, `units` (--input-run으로 다른 실행을 지정하지 않으면 해당 산출 단계의 현재 실행). 쓰는 산출물: `tool_output`.

**예시**

```bash
lawlean-cli analysis official-outside-definitions
lawlean-cli analysis official-outside-definitions --job
```

| 옵션 | 타입 | 기본값 | 필수 | 값 | 설명 |
|---|---|---|---|---|---|
| `--cache` | `string` |  |  | 자유 입력 (path) | law.go.kr 캐시 디렉터리입니다. 기본값은 data/collection/lawgo-api입니다. |
| `--snapshot` | `string` |  |  | `runs`에서 | 이 분석의 이전 실행과 같은 캐시 파일을 읽습니다 (실행 ID 또는 디렉터리). |
| `--date` | `string` |  |  | 자유 입력 (text) | 기준일 YYYY-MM-DD. 기본값은 2026-12-09입니다. |
| `--laws` (반복 가능) | `string` |  |  | `laws`에서; `@파일` 가능 | 이 법령만 봅니다 (uid 또는 제명). |
| `--sample` | `integer` |  |  | 자유 입력 (number) | 직접 판정할 표본 행 수를 sample.jsonl에 씁니다 (고정 시드). |
| `--settle` | `number` |  |  | 자유 입력 (number) | 이 초 수 안에 쓰인 캐시 파일은 건너뜁니다 (수집기가 쓰는 중일 수 있습니다). |
| `--input-run` (반복 가능) (공통) | `string` |  |  | `runs`에서 | 해당 산출 단계의 현재 실행 대신 이 실행의 산출물을 입력으로 씁니다. 여러 개면 반복. |
| `--preset` (공통) | `string` |  |  | `presets`에서 | 저장해 둔 이 매개변수 묶음에서 시작합니다. |
| `--job` (공통) | `boolean` |  |  | 켜고 끄는 스위치 | 여기서 실행하지 않고 데몬의 대기열에 올립니다. |
| `--params-file` (공통) | `path` |  |  | 자유 입력 (path) | 옵션을 이 JSON 파일에서 읽습니다. 옵션 이름을 키로 하는 객체이며, 데몬 작업의 params와 같은 키를 씁니다. 명령줄에 준 플래그가 파일보다 우선합니다. |
| `--print-params` (공통) | `boolean` |  |  | 켜고 끄는 스위치 | 실제로 적용될 옵션을 --params-file 형식의 JSON으로 출력하고, 실행하지 않고 끝냅니다. |
| `--print-run-id` (공통) | `boolean` |  |  | 켜고 끄는 스위치 | 표준 출력에는 새 실행 id만 쓰고, 진행 상황과 로그는 모두 표준 오류로 보냅니다 (셸 스크립트에서 `RUN=$(lawlean-cli ... --print-run-id)`). 명령이 실패하면 0이 아닌 값으로 끝납니다. |
| `--host` (공통) | `string` |  |  | `hosts`에서 | 모델 서버 주소. 비우면 설정된 주소를 씁니다. |
| `--allow-commit-mismatch` (공통) | `boolean` |  |  | 켜고 끄는 스위치 | --host와 함께 쓰며, 이 체크아웃과 호스트의 커밋이 달라도 올립니다. 쓰지 않으면 두 커밋을 보여 주고 멈춥니다. |

### `analysis official-parallel-articles` { #analysis-official-parallel-articles }

한영 대응 조문, 대응률, 명명용 용어집 후보

종류: 단계 (manifest가 있는 실행을 만듦); 자원 등급: `cpu`

<a href="../command-flow/#analysis.official-parallel-articles">명령 흐름</a>

한영 대응 조문, 대응률, 명명용 용어집 후보. 앞선 실행의 산출물을 읽습니다: `laws`, `units` (--input-run으로 다른 실행을 지정하지 않으면 해당 산출 단계의 현재 실행). 쓰는 산출물: `official_parallel_articles`.

**예시**

```bash
lawlean-cli analysis official-parallel-articles
lawlean-cli analysis official-parallel-articles --job
```

| 옵션 | 타입 | 기본값 | 필수 | 값 | 설명 |
|---|---|---|---|---|---|
| `--snapshot` | `string` |  |  | 자유 입력 (path) | 이전 실행이 기록한 캐시 파일만 읽습니다(실행 ID, 디렉터리 또는 파일). |
| `--laws` (반복 가능) | `string` |  |  | `laws`에서; `@파일` 가능 | 이 법령만 봅니다 (uid 또는 제명). |
| `--sample` | `integer` |  |  | 자유 입력 (number) | 직접 판정할 표본 행 수를 sample.jsonl에 씁니다 (고정 시드). |
| `--input-run` (반복 가능) (공통) | `string` |  |  | `runs`에서 | 해당 산출 단계의 현재 실행 대신 이 실행의 산출물을 입력으로 씁니다. 여러 개면 반복. |
| `--preset` (공통) | `string` |  |  | `presets`에서 | 저장해 둔 이 매개변수 묶음에서 시작합니다. |
| `--job` (공통) | `boolean` |  |  | 켜고 끄는 스위치 | 여기서 실행하지 않고 데몬의 대기열에 올립니다. |
| `--params-file` (공통) | `path` |  |  | 자유 입력 (path) | 옵션을 이 JSON 파일에서 읽습니다. 옵션 이름을 키로 하는 객체이며, 데몬 작업의 params와 같은 키를 씁니다. 명령줄에 준 플래그가 파일보다 우선합니다. |
| `--print-params` (공통) | `boolean` |  |  | 켜고 끄는 스위치 | 실제로 적용될 옵션을 --params-file 형식의 JSON으로 출력하고, 실행하지 않고 끝냅니다. |
| `--print-run-id` (공통) | `boolean` |  |  | 켜고 끄는 스위치 | 표준 출력에는 새 실행 id만 쓰고, 진행 상황과 로그는 모두 표준 오류로 보냅니다 (셸 스크립트에서 `RUN=$(lawlean-cli ... --print-run-id)`). 명령이 실패하면 0이 아닌 값으로 끝납니다. |
| `--host` (공통) | `string` |  |  | `hosts`에서 | 모델 서버 주소. 비우면 설정된 주소를 씁니다. |
| `--allow-commit-mismatch` (공통) | `boolean` |  |  | 켜고 끄는 스위치 | --host와 함께 쓰며, 이 체크아웃과 호스트의 커밋이 달라도 올립니다. 쓰지 않으면 두 커밋을 보여 주고 멈춥니다. |

### `analysis official-redelegation` { #analysis-official-redelegation }

법률은 시행령까지만 정하고 시행령이 다시 위임하는 조문

종류: 단계 (manifest가 있는 실행을 만듦); 자원 등급: `cpu`

<a href="../command-flow/#analysis.official-redelegation">명령 흐름</a>

법률은 시행령까지만 정하고 시행령이 다시 위임하는 조문. 앞선 실행의 산출물을 읽습니다: `edges`, `laws` (--input-run으로 다른 실행을 지정하지 않으면 해당 산출 단계의 현재 실행). 쓰는 산출물: `official_redelegation`.

**예시**

```bash
lawlean-cli analysis official-redelegation
lawlean-cli analysis official-redelegation --job
```

| 옵션 | 타입 | 기본값 | 필수 | 값 | 설명 |
|---|---|---|---|---|---|
| `--snapshot` | `string` |  |  | 자유 입력 (path) | 이전 실행이 기록한 캐시 파일만 읽습니다(실행 ID, 디렉터리 또는 파일). |
| `--laws` (반복 가능) | `string` |  |  | `laws`에서; `@파일` 가능 | 이 법령만 봅니다 (uid 또는 제명). |
| `--sample` | `integer` |  |  | 자유 입력 (number) | 직접 판정할 표본 행 수를 sample.jsonl에 씁니다 (고정 시드). |
| `--input-run` (반복 가능) (공통) | `string` |  |  | `runs`에서 | 해당 산출 단계의 현재 실행 대신 이 실행의 산출물을 입력으로 씁니다. 여러 개면 반복. |
| `--preset` (공통) | `string` |  |  | `presets`에서 | 저장해 둔 이 매개변수 묶음에서 시작합니다. |
| `--job` (공통) | `boolean` |  |  | 켜고 끄는 스위치 | 여기서 실행하지 않고 데몬의 대기열에 올립니다. |
| `--params-file` (공통) | `path` |  |  | 자유 입력 (path) | 옵션을 이 JSON 파일에서 읽습니다. 옵션 이름을 키로 하는 객체이며, 데몬 작업의 params와 같은 키를 씁니다. 명령줄에 준 플래그가 파일보다 우선합니다. |
| `--print-params` (공통) | `boolean` |  |  | 켜고 끄는 스위치 | 실제로 적용될 옵션을 --params-file 형식의 JSON으로 출력하고, 실행하지 않고 끝냅니다. |
| `--print-run-id` (공통) | `boolean` |  |  | 켜고 끄는 스위치 | 표준 출력에는 새 실행 id만 쓰고, 진행 상황과 로그는 모두 표준 오류로 보냅니다 (셸 스크립트에서 `RUN=$(lawlean-cli ... --print-run-id)`). 명령이 실패하면 0이 아닌 값으로 끝납니다. |
| `--host` (공통) | `string` |  |  | `hosts`에서 | 모델 서버 주소. 비우면 설정된 주소를 씁니다. |
| `--allow-commit-mismatch` (공통) | `boolean` |  |  | 켜고 끄는 스위치 | --host와 함께 쓰며, 이 체크아웃과 호스트의 커밋이 달라도 올립니다. 쓰지 않으면 두 커밋을 보여 주고 멈춥니다. |

### `analysis official-relation-types` { #analysis-official-relation-types }

법령 간 관계 유형과 인용 그래프 비교

종류: 단계 (manifest가 있는 실행을 만듦); 자원 등급: `cpu`

<a href="../command-flow/#analysis.official-relation-types">명령 흐름</a>

법령 간 관계 유형과 인용 그래프 비교. 앞선 실행의 산출물을 읽습니다: `law_graph`, `laws` (--input-run으로 다른 실행을 지정하지 않으면 해당 산출 단계의 현재 실행). 쓰는 산출물: `official_relation_types`.

**예시**

```bash
lawlean-cli analysis official-relation-types
lawlean-cli analysis official-relation-types --job
```

| 옵션 | 타입 | 기본값 | 필수 | 값 | 설명 |
|---|---|---|---|---|---|
| `--snapshot` | `string` |  |  | 자유 입력 (path) | 이전 실행이 기록한 캐시 파일만 읽습니다(실행 ID, 디렉터리 또는 파일). |
| `--laws` (반복 가능) | `string` |  |  | `laws`에서; `@파일` 가능 | 이 법령만 봅니다 (uid 또는 제명). |
| `--sample` | `integer` |  |  | 자유 입력 (number) | 직접 판정할 표본 행 수를 sample.jsonl에 씁니다 (고정 시드). |
| `--input-run` (반복 가능) (공통) | `string` |  |  | `runs`에서 | 해당 산출 단계의 현재 실행 대신 이 실행의 산출물을 입력으로 씁니다. 여러 개면 반복. |
| `--preset` (공통) | `string` |  |  | `presets`에서 | 저장해 둔 이 매개변수 묶음에서 시작합니다. |
| `--job` (공통) | `boolean` |  |  | 켜고 끄는 스위치 | 여기서 실행하지 않고 데몬의 대기열에 올립니다. |
| `--params-file` (공통) | `path` |  |  | 자유 입력 (path) | 옵션을 이 JSON 파일에서 읽습니다. 옵션 이름을 키로 하는 객체이며, 데몬 작업의 params와 같은 키를 씁니다. 명령줄에 준 플래그가 파일보다 우선합니다. |
| `--print-params` (공통) | `boolean` |  |  | 켜고 끄는 스위치 | 실제로 적용될 옵션을 --params-file 형식의 JSON으로 출력하고, 실행하지 않고 끝냅니다. |
| `--print-run-id` (공통) | `boolean` |  |  | 켜고 끄는 스위치 | 표준 출력에는 새 실행 id만 쓰고, 진행 상황과 로그는 모두 표준 오류로 보냅니다 (셸 스크립트에서 `RUN=$(lawlean-cli ... --print-run-id)`). 명령이 실패하면 0이 아닌 값으로 끝납니다. |
| `--host` (공통) | `string` |  |  | `hosts`에서 | 모델 서버 주소. 비우면 설정된 주소를 씁니다. |
| `--allow-commit-mismatch` (공통) | `boolean` |  |  | 켜고 끄는 스위치 | --host와 함께 쓰며, 이 체크아웃과 호스트의 커밋이 달라도 올립니다. 쓰지 않으면 두 커밋을 보여 주고 멈춥니다. |

### `analysis official-renames` { #analysis-official-renames }

법령의 옛 제명을 아직 인용하는 곳 (C2)

종류: 단계 (manifest가 있는 실행을 만듦); 자원 등급: `cpu`

<a href="../command-flow/#analysis.official-renames">명령 흐름</a>

법령의 옛 제명을 아직 인용하는 곳 (C2). 앞선 실행의 산출물을 읽습니다: `edges`, `laws`, `units` (--input-run으로 다른 실행을 지정하지 않으면 해당 산출 단계의 현재 실행). 쓰는 산출물: `tool_output`.

**예시**

```bash
lawlean-cli analysis official-renames
lawlean-cli analysis official-renames --job
```

| 옵션 | 타입 | 기본값 | 필수 | 값 | 설명 |
|---|---|---|---|---|---|
| `--cache` | `string` |  |  | 자유 입력 (path) | law.go.kr 캐시 디렉터리입니다. 기본값은 data/collection/lawgo-api입니다. |
| `--snapshot` | `string` |  |  | `runs`에서 | 이 분석의 이전 실행과 같은 캐시 파일을 읽습니다 (실행 ID 또는 디렉터리). |
| `--date` | `string` |  |  | 자유 입력 (text) | 기준일 YYYY-MM-DD. 기본값은 2026-12-09입니다. |
| `--laws` (반복 가능) | `string` |  |  | `laws`에서; `@파일` 가능 | 이 법령만 봅니다 (uid 또는 제명). |
| `--sample` | `integer` |  |  | 자유 입력 (number) | 직접 판정할 표본 행 수를 sample.jsonl에 씁니다 (고정 시드). |
| `--settle` | `number` |  |  | 자유 입력 (number) | 이 초 수 안에 쓰인 캐시 파일은 건너뜁니다 (수집기가 쓰는 중일 수 있습니다). |
| `--input-run` (반복 가능) (공통) | `string` |  |  | `runs`에서 | 해당 산출 단계의 현재 실행 대신 이 실행의 산출물을 입력으로 씁니다. 여러 개면 반복. |
| `--preset` (공통) | `string` |  |  | `presets`에서 | 저장해 둔 이 매개변수 묶음에서 시작합니다. |
| `--job` (공통) | `boolean` |  |  | 켜고 끄는 스위치 | 여기서 실행하지 않고 데몬의 대기열에 올립니다. |
| `--params-file` (공통) | `path` |  |  | 자유 입력 (path) | 옵션을 이 JSON 파일에서 읽습니다. 옵션 이름을 키로 하는 객체이며, 데몬 작업의 params와 같은 키를 씁니다. 명령줄에 준 플래그가 파일보다 우선합니다. |
| `--print-params` (공통) | `boolean` |  |  | 켜고 끄는 스위치 | 실제로 적용될 옵션을 --params-file 형식의 JSON으로 출력하고, 실행하지 않고 끝냅니다. |
| `--print-run-id` (공통) | `boolean` |  |  | 켜고 끄는 스위치 | 표준 출력에는 새 실행 id만 쓰고, 진행 상황과 로그는 모두 표준 오류로 보냅니다 (셸 스크립트에서 `RUN=$(lawlean-cli ... --print-run-id)`). 명령이 실패하면 0이 아닌 값으로 끝납니다. |
| `--host` (공통) | `string` |  |  | `hosts`에서 | 모델 서버 주소. 비우면 설정된 주소를 씁니다. |
| `--allow-commit-mismatch` (공통) | `boolean` |  |  | 켜고 끄는 스위치 | --host와 함께 쓰며, 이 체크아웃과 호스트의 커밋이 달라도 올립니다. 쓰지 않으면 두 커밋을 보여 주고 멈춥니다. |

### `analysis official-renumbering` { #analysis-official-renumbering }

이동된 조문의 옛 번호를 그대로 인용하는 곳

종류: 단계 (manifest가 있는 실행을 만듦); 자원 등급: `cpu`

<a href="../command-flow/#analysis.official-renumbering">명령 흐름</a>

이동된 조문의 옛 번호를 그대로 인용하는 곳. 앞선 실행의 산출물을 읽습니다: `edges`, `laws`, `units` (--input-run으로 다른 실행을 지정하지 않으면 해당 산출 단계의 현재 실행). 쓰는 산출물: `official_renumbering`.

**예시**

```bash
lawlean-cli analysis official-renumbering
lawlean-cli analysis official-renumbering --job
```

| 옵션 | 타입 | 기본값 | 필수 | 값 | 설명 |
|---|---|---|---|---|---|
| `--date` | `string` |  |  | 자유 입력 (text) | 기준일(YYYYMMDD). 기본값은 코퍼스 고정일입니다. |
| `--versions` | `string` |  |  | 다음 중 하나 `latest`, `all` | 법령마다 읽을 본문. 시행 중인 버전 또는 저장된 모든 버전입니다. |
| `--laws` (반복 가능) | `string` |  |  | `laws`에서; `@파일` 가능 | 이 법령만 봅니다 (uid 또는 제명). |
| `--sample` | `integer` |  |  | 자유 입력 (number) | 직접 판정할 표본 행 수를 sample.jsonl에 씁니다 (고정 시드). |
| `--snapshot` | `string` |  |  | 자유 입력 (path) | 이전 실행이 기록한 캐시 파일만 읽습니다(실행 ID, 디렉터리 또는 파일). |
| `--input-run` (반복 가능) (공통) | `string` |  |  | `runs`에서 | 해당 산출 단계의 현재 실행 대신 이 실행의 산출물을 입력으로 씁니다. 여러 개면 반복. |
| `--preset` (공통) | `string` |  |  | `presets`에서 | 저장해 둔 이 매개변수 묶음에서 시작합니다. |
| `--job` (공통) | `boolean` |  |  | 켜고 끄는 스위치 | 여기서 실행하지 않고 데몬의 대기열에 올립니다. |
| `--params-file` (공통) | `path` |  |  | 자유 입력 (path) | 옵션을 이 JSON 파일에서 읽습니다. 옵션 이름을 키로 하는 객체이며, 데몬 작업의 params와 같은 키를 씁니다. 명령줄에 준 플래그가 파일보다 우선합니다. |
| `--print-params` (공통) | `boolean` |  |  | 켜고 끄는 스위치 | 실제로 적용될 옵션을 --params-file 형식의 JSON으로 출력하고, 실행하지 않고 끝냅니다. |
| `--print-run-id` (공통) | `boolean` |  |  | 켜고 끄는 스위치 | 표준 출력에는 새 실행 id만 쓰고, 진행 상황과 로그는 모두 표준 오류로 보냅니다 (셸 스크립트에서 `RUN=$(lawlean-cli ... --print-run-id)`). 명령이 실패하면 0이 아닌 값으로 끝납니다. |
| `--host` (공통) | `string` |  |  | `hosts`에서 | 모델 서버 주소. 비우면 설정된 주소를 씁니다. |
| `--allow-commit-mismatch` (공통) | `boolean` |  |  | 켜고 끄는 스위치 | --host와 함께 쓰며, 이 체크아웃과 호스트의 커밋이 달라도 올립니다. 쓰지 않으면 두 커밋을 보여 주고 멈춥니다. |

### `analysis official-repealed` { #analysis-official-repealed }

현행 법령 목록에 없는 고정 법령의 사유와 날짜

종류: 단계 (manifest가 있는 실행을 만듦); 자원 등급: `cpu`

<a href="../command-flow/#analysis.official-repealed">명령 흐름</a>

현행 법령 목록에 없는 고정 법령의 사유와 날짜. 앞선 실행의 산출물을 읽습니다: `laws` (--input-run으로 다른 실행을 지정하지 않으면 해당 산출 단계의 현재 실행). 쓰는 산출물: `official_repealed`.

**예시**

```bash
lawlean-cli analysis official-repealed
lawlean-cli analysis official-repealed --job
```

| 옵션 | 타입 | 기본값 | 필수 | 값 | 설명 |
|---|---|---|---|---|---|
| `--date` | `string` |  |  | 자유 입력 (text) | 기준일(YYYYMMDD). 기본값은 코퍼스 고정일입니다. |
| `--snapshot` | `string` |  |  | 자유 입력 (path) | 이전 실행이 기록한 캐시 파일만 읽습니다(실행 ID, 디렉터리 또는 파일). |
| `--laws` (반복 가능) | `string` |  |  | `laws`에서; `@파일` 가능 | 이 법령만 봅니다 (uid 또는 제명). |
| `--sample` | `integer` |  |  | 자유 입력 (number) | 직접 판정할 표본 행 수를 sample.jsonl에 씁니다 (고정 시드). |
| `--input-run` (반복 가능) (공통) | `string` |  |  | `runs`에서 | 해당 산출 단계의 현재 실행 대신 이 실행의 산출물을 입력으로 씁니다. 여러 개면 반복. |
| `--preset` (공통) | `string` |  |  | `presets`에서 | 저장해 둔 이 매개변수 묶음에서 시작합니다. |
| `--job` (공통) | `boolean` |  |  | 켜고 끄는 스위치 | 여기서 실행하지 않고 데몬의 대기열에 올립니다. |
| `--params-file` (공통) | `path` |  |  | 자유 입력 (path) | 옵션을 이 JSON 파일에서 읽습니다. 옵션 이름을 키로 하는 객체이며, 데몬 작업의 params와 같은 키를 씁니다. 명령줄에 준 플래그가 파일보다 우선합니다. |
| `--print-params` (공통) | `boolean` |  |  | 켜고 끄는 스위치 | 실제로 적용될 옵션을 --params-file 형식의 JSON으로 출력하고, 실행하지 않고 끝냅니다. |
| `--print-run-id` (공통) | `boolean` |  |  | 켜고 끄는 스위치 | 표준 출력에는 새 실행 id만 쓰고, 진행 상황과 로그는 모두 표준 오류로 보냅니다 (셸 스크립트에서 `RUN=$(lawlean-cli ... --print-run-id)`). 명령이 실패하면 0이 아닌 값으로 끝납니다. |
| `--host` (공통) | `string` |  |  | `hosts`에서 | 모델 서버 주소. 비우면 설정된 주소를 씁니다. |
| `--allow-commit-mismatch` (공통) | `boolean` |  |  | 켜고 끄는 스위치 | --host와 함께 쓰며, 이 체크아웃과 호스트의 커밋이 달라도 올립니다. 쓰지 않으면 두 커밋을 보여 주고 멈춥니다. |

### `analysis official-review-deadline` { #analysis-official-review-deadline }

행정규칙 재검토기한 조항(주기형·고정형)과 기한이 지난 규칙

종류: 단계 (manifest가 있는 실행을 만듦); 자원 등급: `cpu`

<a href="../command-flow/#analysis.official-review-deadline">명령 흐름</a>

행정규칙 재검토기한 조항(주기형·고정형)과 기한이 지난 규칙. 앞선 실행의 산출물을 읽습니다: `docs_admrule`, `laws`, `units_admrule` (--input-run으로 다른 실행을 지정하지 않으면 해당 산출 단계의 현재 실행). 쓰는 산출물: `official_local_review_deadline`.

**예시**

```bash
lawlean-cli analysis official-review-deadline
lawlean-cli analysis official-review-deadline --job
```

| 옵션 | 타입 | 기본값 | 필수 | 값 | 설명 |
|---|---|---|---|---|---|
| `--date` | `string` |  |  | 자유 입력 (text) | 기준일(YYYYMMDD). 기본값은 코퍼스 고정일입니다. |
| `--snapshot` | `string` |  |  | 자유 입력 (path) | 이전 실행이 기록한 캐시 파일만 읽습니다(실행 ID, 디렉터리 또는 파일). |
| `--laws` (반복 가능) | `string` |  |  | `laws`에서; `@파일` 가능 | 이 행정규칙·조례만 봅니다(uid 또는 제명). |
| `--sample` | `integer` |  |  | 자유 입력 (number) | 직접 판정할 표본 행 수를 분류마다 sample.jsonl에 씁니다(고정 시드, 기본값 30, 0이면 쓰지 않음). |
| `--input-run` (반복 가능) (공통) | `string` |  |  | `runs`에서 | 해당 산출 단계의 현재 실행 대신 이 실행의 산출물을 입력으로 씁니다. 여러 개면 반복. |
| `--preset` (공통) | `string` |  |  | `presets`에서 | 저장해 둔 이 매개변수 묶음에서 시작합니다. |
| `--job` (공통) | `boolean` |  |  | 켜고 끄는 스위치 | 여기서 실행하지 않고 데몬의 대기열에 올립니다. |
| `--params-file` (공통) | `path` |  |  | 자유 입력 (path) | 옵션을 이 JSON 파일에서 읽습니다. 옵션 이름을 키로 하는 객체이며, 데몬 작업의 params와 같은 키를 씁니다. 명령줄에 준 플래그가 파일보다 우선합니다. |
| `--print-params` (공통) | `boolean` |  |  | 켜고 끄는 스위치 | 실제로 적용될 옵션을 --params-file 형식의 JSON으로 출력하고, 실행하지 않고 끝냅니다. |
| `--print-run-id` (공통) | `boolean` |  |  | 켜고 끄는 스위치 | 표준 출력에는 새 실행 id만 쓰고, 진행 상황과 로그는 모두 표준 오류로 보냅니다 (셸 스크립트에서 `RUN=$(lawlean-cli ... --print-run-id)`). 명령이 실패하면 0이 아닌 값으로 끝납니다. |
| `--host` (공통) | `string` |  |  | `hosts`에서 | 모델 서버 주소. 비우면 설정된 주소를 씁니다. |
| `--allow-commit-mismatch` (공통) | `boolean` |  |  | 켜고 끄는 스위치 | --host와 함께 쓰며, 이 체크아웃과 호스트의 커밋이 달라도 올립니다. 쓰지 않으면 두 커밋을 보여 주고 멈춥니다. |

### `analysis official-rule-amendments` { #analysis-official-rule-amendments }

행정규칙의 최근 개정 신구조문 대비 분류(일부 데이터)

종류: 단계 (manifest가 있는 실행을 만듦); 자원 등급: `cpu`

<a href="../command-flow/#analysis.official-rule-amendments">명령 흐름</a>

행정규칙의 최근 개정 신구조문 대비 분류(일부 데이터). 앞선 실행의 산출물을 읽습니다: `laws` (--input-run으로 다른 실행을 지정하지 않으면 해당 산출 단계의 현재 실행). 쓰는 산출물: `official_rule_amendments`.

**예시**

```bash
lawlean-cli analysis official-rule-amendments
lawlean-cli analysis official-rule-amendments --job
```

| 옵션 | 타입 | 기본값 | 필수 | 값 | 설명 |
|---|---|---|---|---|---|
| `--laws` (반복 가능) | `string` |  |  | `laws`에서; `@파일` 가능 | 이 법령만 봅니다 (uid 또는 제명). |
| `--sample` | `integer` |  |  | 자유 입력 (number) | 직접 판정할 표본 행 수를 sample.jsonl에 씁니다 (고정 시드). |
| `--snapshot` | `string` |  |  | 자유 입력 (path) | 이전 실행이 기록한 캐시 파일만 읽습니다(실행 ID, 디렉터리 또는 파일). |
| `--input-run` (반복 가능) (공통) | `string` |  |  | `runs`에서 | 해당 산출 단계의 현재 실행 대신 이 실행의 산출물을 입력으로 씁니다. 여러 개면 반복. |
| `--preset` (공통) | `string` |  |  | `presets`에서 | 저장해 둔 이 매개변수 묶음에서 시작합니다. |
| `--job` (공통) | `boolean` |  |  | 켜고 끄는 스위치 | 여기서 실행하지 않고 데몬의 대기열에 올립니다. |
| `--params-file` (공통) | `path` |  |  | 자유 입력 (path) | 옵션을 이 JSON 파일에서 읽습니다. 옵션 이름을 키로 하는 객체이며, 데몬 작업의 params와 같은 키를 씁니다. 명령줄에 준 플래그가 파일보다 우선합니다. |
| `--print-params` (공통) | `boolean` |  |  | 켜고 끄는 스위치 | 실제로 적용될 옵션을 --params-file 형식의 JSON으로 출력하고, 실행하지 않고 끝냅니다. |
| `--print-run-id` (공통) | `boolean` |  |  | 켜고 끄는 스위치 | 표준 출력에는 새 실행 id만 쓰고, 진행 상황과 로그는 모두 표준 오류로 보냅니다 (셸 스크립트에서 `RUN=$(lawlean-cli ... --print-run-id)`). 명령이 실패하면 0이 아닌 값으로 끝납니다. |
| `--host` (공통) | `string` |  |  | `hosts`에서 | 모델 서버 주소. 비우면 설정된 주소를 씁니다. |
| `--allow-commit-mismatch` (공통) | `boolean` |  |  | 켜고 끄는 스위치 | --host와 함께 쓰며, 이 체크아웃과 호스트의 커밋이 달라도 올립니다. 쓰지 않으면 두 커밋을 보여 주고 멈춥니다. |

### `analysis official-rule-owners` { #analysis-official-rule-owners }

행정규칙의 소관부처와 담당부서

종류: 단계 (manifest가 있는 실행을 만듦); 자원 등급: `cpu`

<a href="../command-flow/#analysis.official-rule-owners">명령 흐름</a>

행정규칙의 소관부처와 담당부서. 앞선 실행의 산출물을 읽습니다: `laws` (--input-run으로 다른 실행을 지정하지 않으면 해당 산출 단계의 현재 실행). 쓰는 산출물: `official_rule_owners`.

**예시**

```bash
lawlean-cli analysis official-rule-owners
lawlean-cli analysis official-rule-owners --job
```

| 옵션 | 타입 | 기본값 | 필수 | 값 | 설명 |
|---|---|---|---|---|---|
| `--laws` (반복 가능) | `string` |  |  | `laws`에서; `@파일` 가능 | 이 법령만 봅니다 (uid 또는 제명). |
| `--sample` | `integer` |  |  | 자유 입력 (number) | 직접 판정할 표본 행 수를 sample.jsonl에 씁니다 (고정 시드). |
| `--snapshot` | `string` |  |  | 자유 입력 (path) | 이전 실행이 기록한 캐시 파일만 읽습니다(실행 ID, 디렉터리 또는 파일). |
| `--input-run` (반복 가능) (공통) | `string` |  |  | `runs`에서 | 해당 산출 단계의 현재 실행 대신 이 실행의 산출물을 입력으로 씁니다. 여러 개면 반복. |
| `--preset` (공통) | `string` |  |  | `presets`에서 | 저장해 둔 이 매개변수 묶음에서 시작합니다. |
| `--job` (공통) | `boolean` |  |  | 켜고 끄는 스위치 | 여기서 실행하지 않고 데몬의 대기열에 올립니다. |
| `--params-file` (공통) | `path` |  |  | 자유 입력 (path) | 옵션을 이 JSON 파일에서 읽습니다. 옵션 이름을 키로 하는 객체이며, 데몬 작업의 params와 같은 키를 씁니다. 명령줄에 준 플래그가 파일보다 우선합니다. |
| `--print-params` (공통) | `boolean` |  |  | 켜고 끄는 스위치 | 실제로 적용될 옵션을 --params-file 형식의 JSON으로 출력하고, 실행하지 않고 끝냅니다. |
| `--print-run-id` (공통) | `boolean` |  |  | 켜고 끄는 스위치 | 표준 출력에는 새 실행 id만 쓰고, 진행 상황과 로그는 모두 표준 오류로 보냅니다 (셸 스크립트에서 `RUN=$(lawlean-cli ... --print-run-id)`). 명령이 실패하면 0이 아닌 값으로 끝납니다. |
| `--host` (공통) | `string` |  |  | `hosts`에서 | 모델 서버 주소. 비우면 설정된 주소를 씁니다. |
| `--allow-commit-mismatch` (공통) | `boolean` |  |  | 켜고 끄는 스위치 | --host와 함께 쓰며, 이 체크아웃과 호스트의 커밋이 달라도 올립니다. 쓰지 않으면 두 커밋을 보여 주고 멈춥니다. |

### `analysis official-rule-pins` { #analysis-official-rule-pins }

목록보다 오래된 행정규칙·자치법규 고정본

종류: 단계 (manifest가 있는 실행을 만듦); 자원 등급: `cpu`

<a href="../command-flow/#analysis.official-rule-pins">명령 흐름</a>

목록보다 오래된 행정규칙·자치법규 고정본. 앞선 실행의 산출물을 읽습니다: `docs_admrule`, `docs_ordinance`, `laws` (--input-run으로 다른 실행을 지정하지 않으면 해당 산출 단계의 현재 실행). 쓰는 산출물: `official_rule_pins`.

**예시**

```bash
lawlean-cli analysis official-rule-pins
lawlean-cli analysis official-rule-pins --job
```

| 옵션 | 타입 | 기본값 | 필수 | 값 | 설명 |
|---|---|---|---|---|---|
| `--laws` (반복 가능) | `string` |  |  | `laws`에서; `@파일` 가능 | 이 법령만 봅니다 (uid 또는 제명). |
| `--sample` | `integer` |  |  | 자유 입력 (number) | 직접 판정할 표본 행 수를 sample.jsonl에 씁니다 (고정 시드). |
| `--snapshot` | `string` |  |  | 자유 입력 (path) | 이전 실행이 기록한 캐시 파일만 읽습니다(실행 ID, 디렉터리 또는 파일). |
| `--input-run` (반복 가능) (공통) | `string` |  |  | `runs`에서 | 해당 산출 단계의 현재 실행 대신 이 실행의 산출물을 입력으로 씁니다. 여러 개면 반복. |
| `--preset` (공통) | `string` |  |  | `presets`에서 | 저장해 둔 이 매개변수 묶음에서 시작합니다. |
| `--job` (공통) | `boolean` |  |  | 켜고 끄는 스위치 | 여기서 실행하지 않고 데몬의 대기열에 올립니다. |
| `--params-file` (공통) | `path` |  |  | 자유 입력 (path) | 옵션을 이 JSON 파일에서 읽습니다. 옵션 이름을 키로 하는 객체이며, 데몬 작업의 params와 같은 키를 씁니다. 명령줄에 준 플래그가 파일보다 우선합니다. |
| `--print-params` (공통) | `boolean` |  |  | 켜고 끄는 스위치 | 실제로 적용될 옵션을 --params-file 형식의 JSON으로 출력하고, 실행하지 않고 끝냅니다. |
| `--print-run-id` (공통) | `boolean` |  |  | 켜고 끄는 스위치 | 표준 출력에는 새 실행 id만 쓰고, 진행 상황과 로그는 모두 표준 오류로 보냅니다 (셸 스크립트에서 `RUN=$(lawlean-cli ... --print-run-id)`). 명령이 실패하면 0이 아닌 값으로 끝납니다. |
| `--host` (공통) | `string` |  |  | `hosts`에서 | 모델 서버 주소. 비우면 설정된 주소를 씁니다. |
| `--allow-commit-mismatch` (공통) | `boolean` |  |  | 켜고 끄는 스위치 | --host와 함께 쓰며, 이 체크아웃과 호스트의 커밋이 달라도 올립니다. 쓰지 않으면 두 커밋을 보여 주고 멈춥니다. |

### `analysis official-term-conflicts` { #analysis-official-term-conflicts }

법령용어사전에서 정의가 서로 다른 용어 (D2)

종류: 단계 (manifest가 있는 실행을 만듦); 자원 등급: `cpu`

<a href="../command-flow/#analysis.official-term-conflicts">명령 흐름</a>

법령용어사전에서 정의가 서로 다른 용어 (D2). 앞선 실행의 산출물을 읽습니다: `laws` (--input-run으로 다른 실행을 지정하지 않으면 해당 산출 단계의 현재 실행). 쓰는 산출물: `tool_output`.

**예시**

```bash
lawlean-cli analysis official-term-conflicts
lawlean-cli analysis official-term-conflicts --job
```

| 옵션 | 타입 | 기본값 | 필수 | 값 | 설명 |
|---|---|---|---|---|---|
| `--cache` | `string` |  |  | 자유 입력 (path) | law.go.kr 캐시 디렉터리입니다. 기본값은 data/collection/lawgo-api입니다. |
| `--snapshot` | `string` |  |  | `runs`에서 | 이 분석의 이전 실행과 같은 캐시 파일을 읽습니다 (실행 ID 또는 디렉터리). |
| `--date` | `string` |  |  | 자유 입력 (text) | 기준일 YYYY-MM-DD. 기본값은 2026-12-09입니다. |
| `--laws` (반복 가능) | `string` |  |  | `laws`에서; `@파일` 가능 | 이 법령만 봅니다 (uid 또는 제명). |
| `--sample` | `integer` |  |  | 자유 입력 (number) | 직접 판정할 표본 행 수를 sample.jsonl에 씁니다 (고정 시드). |
| `--settle` | `number` |  |  | 자유 입력 (number) | 이 초 수 안에 쓰인 캐시 파일은 건너뜁니다 (수집기가 쓰는 중일 수 있습니다). |
| `--input-run` (반복 가능) (공통) | `string` |  |  | `runs`에서 | 해당 산출 단계의 현재 실행 대신 이 실행의 산출물을 입력으로 씁니다. 여러 개면 반복. |
| `--preset` (공통) | `string` |  |  | `presets`에서 | 저장해 둔 이 매개변수 묶음에서 시작합니다. |
| `--job` (공통) | `boolean` |  |  | 켜고 끄는 스위치 | 여기서 실행하지 않고 데몬의 대기열에 올립니다. |
| `--params-file` (공통) | `path` |  |  | 자유 입력 (path) | 옵션을 이 JSON 파일에서 읽습니다. 옵션 이름을 키로 하는 객체이며, 데몬 작업의 params와 같은 키를 씁니다. 명령줄에 준 플래그가 파일보다 우선합니다. |
| `--print-params` (공통) | `boolean` |  |  | 켜고 끄는 스위치 | 실제로 적용될 옵션을 --params-file 형식의 JSON으로 출력하고, 실행하지 않고 끝냅니다. |
| `--print-run-id` (공통) | `boolean` |  |  | 켜고 끄는 스위치 | 표준 출력에는 새 실행 id만 쓰고, 진행 상황과 로그는 모두 표준 오류로 보냅니다 (셸 스크립트에서 `RUN=$(lawlean-cli ... --print-run-id)`). 명령이 실패하면 0이 아닌 값으로 끝납니다. |
| `--host` (공통) | `string` |  |  | `hosts`에서 | 모델 서버 주소. 비우면 설정된 주소를 씁니다. |
| `--allow-commit-mismatch` (공통) | `boolean` |  |  | 켜고 끄는 스위치 | --host와 함께 쓰며, 이 체크아웃과 호스트의 커밋이 달라도 올립니다. 쓰지 않으면 두 커밋을 보여 주고 멈춥니다. |

### `analysis official-term-scope` { #analysis-official-term-scope }

정의 범위 밖에서 쓰인 정의어(공식 용어-조문 연결 대비)

종류: 단계 (manifest가 있는 실행을 만듦); 자원 등급: `cpu`

<a href="../command-flow/#analysis.official-term-scope">명령 흐름</a>

정의 범위 밖에서 쓰인 정의어(공식 용어-조문 연결 대비). 앞선 실행의 산출물을 읽습니다: `laws`, `terms`, `units` (--input-run으로 다른 실행을 지정하지 않으면 해당 산출 단계의 현재 실행). 쓰는 산출물: `official_term_scope`.

**예시**

```bash
lawlean-cli analysis official-term-scope
lawlean-cli analysis official-term-scope --job
```

| 옵션 | 타입 | 기본값 | 필수 | 값 | 설명 |
|---|---|---|---|---|---|
| `--snapshot` | `string` |  |  | 자유 입력 (path) | 이전 실행이 기록한 캐시 파일만 읽습니다(실행 ID, 디렉터리 또는 파일). |
| `--laws` (반복 가능) | `string` |  |  | `laws`에서; `@파일` 가능 | 이 법령만 봅니다 (uid 또는 제명). |
| `--sample` | `integer` |  |  | 자유 입력 (number) | 직접 판정할 표본 행 수를 sample.jsonl에 씁니다 (고정 시드). |
| `--input-run` (반복 가능) (공통) | `string` |  |  | `runs`에서 | 해당 산출 단계의 현재 실행 대신 이 실행의 산출물을 입력으로 씁니다. 여러 개면 반복. |
| `--preset` (공통) | `string` |  |  | `presets`에서 | 저장해 둔 이 매개변수 묶음에서 시작합니다. |
| `--job` (공통) | `boolean` |  |  | 켜고 끄는 스위치 | 여기서 실행하지 않고 데몬의 대기열에 올립니다. |
| `--params-file` (공통) | `path` |  |  | 자유 입력 (path) | 옵션을 이 JSON 파일에서 읽습니다. 옵션 이름을 키로 하는 객체이며, 데몬 작업의 params와 같은 키를 씁니다. 명령줄에 준 플래그가 파일보다 우선합니다. |
| `--print-params` (공통) | `boolean` |  |  | 켜고 끄는 스위치 | 실제로 적용될 옵션을 --params-file 형식의 JSON으로 출력하고, 실행하지 않고 끝냅니다. |
| `--print-run-id` (공통) | `boolean` |  |  | 켜고 끄는 스위치 | 표준 출력에는 새 실행 id만 쓰고, 진행 상황과 로그는 모두 표준 오류로 보냅니다 (셸 스크립트에서 `RUN=$(lawlean-cli ... --print-run-id)`). 명령이 실패하면 0이 아닌 값으로 끝납니다. |
| `--host` (공통) | `string` |  |  | `hosts`에서 | 모델 서버 주소. 비우면 설정된 주소를 씁니다. |
| `--allow-commit-mismatch` (공통) | `boolean` |  |  | 켜고 끄는 스위치 | --host와 함께 쓰며, 이 체크아웃과 호스트의 커밋이 달라도 올립니다. 쓰지 않으면 두 커밋을 보여 주고 멈춥니다. |

### `analysis official-term-translations` { #analysis-official-term-translations }

같은 법령용어의 영문본 간 번역 차이

종류: 단계 (manifest가 있는 실행을 만듦); 자원 등급: `cpu`

<a href="../command-flow/#analysis.official-term-translations">명령 흐름</a>

같은 법령용어의 영문본 간 번역 차이. 앞선 실행의 산출물을 읽습니다: `laws`, `terms` (--input-run으로 다른 실행을 지정하지 않으면 해당 산출 단계의 현재 실행). 쓰는 산출물: `official_term_translations`.

**예시**

```bash
lawlean-cli analysis official-term-translations
lawlean-cli analysis official-term-translations --job
```

| 옵션 | 타입 | 기본값 | 필수 | 값 | 설명 |
|---|---|---|---|---|---|
| `--snapshot` | `string` |  |  | 자유 입력 (path) | 이전 실행이 기록한 캐시 파일만 읽습니다(실행 ID, 디렉터리 또는 파일). |
| `--laws` (반복 가능) | `string` |  |  | `laws`에서; `@파일` 가능 | 이 법령만 봅니다 (uid 또는 제명). |
| `--sample` | `integer` |  |  | 자유 입력 (number) | 직접 판정할 표본 행 수를 sample.jsonl에 씁니다 (고정 시드). |
| `--input-run` (반복 가능) (공통) | `string` |  |  | `runs`에서 | 해당 산출 단계의 현재 실행 대신 이 실행의 산출물을 입력으로 씁니다. 여러 개면 반복. |
| `--preset` (공통) | `string` |  |  | `presets`에서 | 저장해 둔 이 매개변수 묶음에서 시작합니다. |
| `--job` (공통) | `boolean` |  |  | 켜고 끄는 스위치 | 여기서 실행하지 않고 데몬의 대기열에 올립니다. |
| `--params-file` (공통) | `path` |  |  | 자유 입력 (path) | 옵션을 이 JSON 파일에서 읽습니다. 옵션 이름을 키로 하는 객체이며, 데몬 작업의 params와 같은 키를 씁니다. 명령줄에 준 플래그가 파일보다 우선합니다. |
| `--print-params` (공통) | `boolean` |  |  | 켜고 끄는 스위치 | 실제로 적용될 옵션을 --params-file 형식의 JSON으로 출력하고, 실행하지 않고 끝냅니다. |
| `--print-run-id` (공통) | `boolean` |  |  | 켜고 끄는 스위치 | 표준 출력에는 새 실행 id만 쓰고, 진행 상황과 로그는 모두 표준 오류로 보냅니다 (셸 스크립트에서 `RUN=$(lawlean-cli ... --print-run-id)`). 명령이 실패하면 0이 아닌 값으로 끝납니다. |
| `--host` (공통) | `string` |  |  | `hosts`에서 | 모델 서버 주소. 비우면 설정된 주소를 씁니다. |
| `--allow-commit-mismatch` (공통) | `boolean` |  |  | 켜고 끄는 스위치 | --host와 함께 쓰며, 이 체크아웃과 호스트의 커밋이 달라도 올립니다. 쓰지 않으면 두 커밋을 보여 주고 멈춥니다. |

### `analysis official-unknown-words` { #analysis-official-unknown-words }

법령에 없는 단어가 공식 법령용어인지 일상용어인지 분류 (D5)

종류: 단계 (manifest가 있는 실행을 만듦); 자원 등급: `cpu`

<a href="../command-flow/#analysis.official-unknown-words">명령 흐름</a>

법령에 없는 단어가 공식 법령용어인지 일상용어인지 분류 (D5). 앞선 실행의 산출물을 읽습니다: `laws` (--input-run으로 다른 실행을 지정하지 않으면 해당 산출 단계의 현재 실행). 쓰는 산출물: `tool_output`.

**예시**

```bash
lawlean-cli analysis official-unknown-words
lawlean-cli analysis official-unknown-words --job
```

| 옵션 | 타입 | 기본값 | 필수 | 값 | 설명 |
|---|---|---|---|---|---|
| `--cache` | `string` |  |  | 자유 입력 (path) | law.go.kr 캐시 디렉터리입니다. 기본값은 data/collection/lawgo-api입니다. |
| `--snapshot` | `string` |  |  | `runs`에서 | 이 분석의 이전 실행과 같은 캐시 파일을 읽습니다 (실행 ID 또는 디렉터리). |
| `--date` | `string` |  |  | 자유 입력 (text) | 기준일 YYYY-MM-DD. 기본값은 2026-12-09입니다. |
| `--laws` (반복 가능) | `string` |  |  | `laws`에서; `@파일` 가능 | 이 법령만 봅니다 (uid 또는 제명). |
| `--sample` | `integer` |  |  | 자유 입력 (number) | 직접 판정할 표본 행 수를 sample.jsonl에 씁니다 (고정 시드). |
| `--settle` | `number` |  |  | 자유 입력 (number) | 이 초 수 안에 쓰인 캐시 파일은 건너뜁니다 (수집기가 쓰는 중일 수 있습니다). |
| `--findings` | `string` |  |  | `runs`에서 | 분류할 근거 검사 결과(grounding.jsonl)가 있는 실행(ID 또는 디렉터리) 또는 파일입니다. |
| `--input-run` (반복 가능) (공통) | `string` |  |  | `runs`에서 | 해당 산출 단계의 현재 실행 대신 이 실행의 산출물을 입력으로 씁니다. 여러 개면 반복. |
| `--preset` (공통) | `string` |  |  | `presets`에서 | 저장해 둔 이 매개변수 묶음에서 시작합니다. |
| `--job` (공통) | `boolean` |  |  | 켜고 끄는 스위치 | 여기서 실행하지 않고 데몬의 대기열에 올립니다. |
| `--params-file` (공통) | `path` |  |  | 자유 입력 (path) | 옵션을 이 JSON 파일에서 읽습니다. 옵션 이름을 키로 하는 객체이며, 데몬 작업의 params와 같은 키를 씁니다. 명령줄에 준 플래그가 파일보다 우선합니다. |
| `--print-params` (공통) | `boolean` |  |  | 켜고 끄는 스위치 | 실제로 적용될 옵션을 --params-file 형식의 JSON으로 출력하고, 실행하지 않고 끝냅니다. |
| `--print-run-id` (공통) | `boolean` |  |  | 켜고 끄는 스위치 | 표준 출력에는 새 실행 id만 쓰고, 진행 상황과 로그는 모두 표준 오류로 보냅니다 (셸 스크립트에서 `RUN=$(lawlean-cli ... --print-run-id)`). 명령이 실패하면 0이 아닌 값으로 끝납니다. |
| `--host` (공통) | `string` |  |  | `hosts`에서 | 모델 서버 주소. 비우면 설정된 주소를 씁니다. |
| `--allow-commit-mismatch` (공통) | `boolean` |  |  | 켜고 끄는 스위치 | --host와 함께 쓰며, 이 체크아웃과 호스트의 커밋이 달라도 올립니다. 쓰지 않으면 두 커밋을 보여 주고 멈춥니다. |

### `analysis open-texture` { #analysis-open-texture }

개방적 구조(open texture) 목록

종류: 단계 (manifest가 있는 실행을 만듦); 자원 등급: `cpu`

<a href="../command-flow/#analysis.open-texture">명령 흐름</a>

개방적 구조(open texture) 목록. 앞선 실행의 산출물을 읽습니다: `units` (--input-run으로 다른 실행을 지정하지 않으면 해당 산출 단계의 현재 실행). 쓰는 산출물: `analysis`.

**예시**

```bash
lawlean-cli analysis open-texture
lawlean-cli analysis open-texture --job
```

| 옵션 | 타입 | 기본값 | 필수 | 값 | 설명 |
|---|---|---|---|---|---|
| `--corpus` (반복 가능) | `string` |  |  | 다음 중 하나 `law`, `admrule`, `ordinance` | 훑을 말뭉치. 비우면 전체. |
| `--verbose` (공통) | `integer` |  |  | 자유 입력 (number) | 더 자세히 출력합니다. |
| `--quiet` (공통) | `boolean` |  |  | 켜고 끄는 스위치 | 경고와 오류만 출력합니다. |
| `--input-run` (반복 가능) (공통) | `string` |  |  | `runs`에서 | 해당 산출 단계의 현재 실행 대신 이 실행의 산출물을 입력으로 씁니다. 여러 개면 반복. |
| `--preset` (공통) | `string` |  |  | `presets`에서 | 저장해 둔 이 매개변수 묶음에서 시작합니다. |
| `--job` (공통) | `boolean` |  |  | 켜고 끄는 스위치 | 여기서 실행하지 않고 데몬의 대기열에 올립니다. |
| `--params-file` (공통) | `path` |  |  | 자유 입력 (path) | 옵션을 이 JSON 파일에서 읽습니다. 옵션 이름을 키로 하는 객체이며, 데몬 작업의 params와 같은 키를 씁니다. 명령줄에 준 플래그가 파일보다 우선합니다. |
| `--print-params` (공통) | `boolean` |  |  | 켜고 끄는 스위치 | 실제로 적용될 옵션을 --params-file 형식의 JSON으로 출력하고, 실행하지 않고 끝냅니다. |
| `--print-run-id` (공통) | `boolean` |  |  | 켜고 끄는 스위치 | 표준 출력에는 새 실행 id만 쓰고, 진행 상황과 로그는 모두 표준 오류로 보냅니다 (셸 스크립트에서 `RUN=$(lawlean-cli ... --print-run-id)`). 명령이 실패하면 0이 아닌 값으로 끝납니다. |
| `--host` (공통) | `string` |  |  | `hosts`에서 | 모델 서버 주소. 비우면 설정된 주소를 씁니다. |
| `--allow-commit-mismatch` (공통) | `boolean` |  |  | 켜고 끄는 스위치 | --host와 함께 쓰며, 이 체크아웃과 호스트의 커밋이 달라도 올립니다. 쓰지 않으면 두 커밋을 보여 주고 멈춥니다. |

### `analysis predicates` { #analysis-predicates }

절 끝 술어와 행위 계열

종류: 단계 (manifest가 있는 실행을 만듦); 자원 등급: `cpu`

<a href="../command-flow/#analysis.predicates">명령 흐름</a>

절 끝 술어와 행위 계열. 앞선 실행의 산출물을 읽습니다: `laws`, `units` (--input-run으로 다른 실행을 지정하지 않으면 해당 산출 단계의 현재 실행). 쓰는 산출물: `predicates`.

**예시**

```bash
lawlean-cli analysis predicates
lawlean-cli analysis predicates --job
```

| 옵션 | 타입 | 기본값 | 필수 | 값 | 설명 |
|---|---|---|---|---|---|
| `--law` (반복 가능) (공통) | `string` |  |  | `laws`에서; `@파일` 가능 | 작업할 법령. uid나 제목으로 지정하며 여러 개면 반복. |
| `--min-freq` | `integer` |  |  | 자유 입력 (number) | 항목이 목록에 오르기 위한 최소 빈도. |
| `--examples` | `integer` |  |  | 자유 입력 (number) | 술어마다 남기는 예문 수. |
| `--verbose` (공통) | `integer` |  |  | 자유 입력 (number) | 더 자세히 출력합니다. |
| `--quiet` (공통) | `boolean` |  |  | 켜고 끄는 스위치 | 경고와 오류만 출력합니다. |
| `--input-run` (반복 가능) (공통) | `string` |  |  | `runs`에서 | 해당 산출 단계의 현재 실행 대신 이 실행의 산출물을 입력으로 씁니다. 여러 개면 반복. |
| `--preset` (공통) | `string` |  |  | `presets`에서 | 저장해 둔 이 매개변수 묶음에서 시작합니다. |
| `--job` (공통) | `boolean` |  |  | 켜고 끄는 스위치 | 여기서 실행하지 않고 데몬의 대기열에 올립니다. |
| `--params-file` (공통) | `path` |  |  | 자유 입력 (path) | 옵션을 이 JSON 파일에서 읽습니다. 옵션 이름을 키로 하는 객체이며, 데몬 작업의 params와 같은 키를 씁니다. 명령줄에 준 플래그가 파일보다 우선합니다. |
| `--print-params` (공통) | `boolean` |  |  | 켜고 끄는 스위치 | 실제로 적용될 옵션을 --params-file 형식의 JSON으로 출력하고, 실행하지 않고 끝냅니다. |
| `--print-run-id` (공통) | `boolean` |  |  | 켜고 끄는 스위치 | 표준 출력에는 새 실행 id만 쓰고, 진행 상황과 로그는 모두 표준 오류로 보냅니다 (셸 스크립트에서 `RUN=$(lawlean-cli ... --print-run-id)`). 명령이 실패하면 0이 아닌 값으로 끝납니다. |
| `--host` (공통) | `string` |  |  | `hosts`에서 | 모델 서버 주소. 비우면 설정된 주소를 씁니다. |
| `--allow-commit-mismatch` (공통) | `boolean` |  |  | 켜고 끄는 스위치 | --host와 함께 쓰며, 이 체크아웃과 호스트의 커밋이 달라도 올립니다. 쓰지 않으면 두 커밋을 보여 주고 멈춥니다. |

### `analysis prefilter` { #analysis-prefilter }

고정 말뭉치에 대한 규칙 경로 (T0 사전 필터)

종류: 도구 (명령 하나 뒤의 스크립트); 자원 등급: `cpu`

<a href="../command-flow/#analysis.prefilter">명령 흐름</a>

**예시**

```bash
lawlean-cli analysis prefilter
```

| 옵션 | 타입 | 기본값 | 필수 | 값 | 설명 |
|---|---|---|---|---|---|
| `--corpus` (반복 가능) | `string` |  |  | 다음 중 하나 `admrule-kr`, `legalize-kr`, `ordinance-kr` | 기본: 셋 모두 |
| `--workers` (공통) | `integer` | `8` |  | 자유 입력 (number) | 병렬 작업자 수. |
| `--sample` | `integer` | `100` |  | 자유 입력 (number) | 전체 대신 이 크기의 무작위 표본을 씁니다. |
| `--seed` (공통) | `integer` | `20261212` |  | 자유 입력 (number) | 무작위 표본의 시드. 같은 실행을 되풀이할 수 있게 합니다. |
| `--verbose -v` (공통) | `integer` | `0` |  | 자유 입력 (number) | 더 자세히 출력합니다. |
| `--no-tui` (공통) | `boolean` | `false` |  | 켜고 끄는 스위치 | 전체 화면 대시보드 대신 일반 줄로 출력합니다. |
| `--quiet -q` (공통) | `boolean` | `false` |  | 켜고 끄는 스위치 | 경고와 오류만 출력합니다. |
| `--job` (공통) | `boolean` |  |  | 켜고 끄는 스위치 | 여기서 실행하지 않고 데몬의 대기열에 올립니다. |
| `--params-file` (공통) | `path` |  |  | 자유 입력 (path) | 옵션을 이 JSON 파일에서 읽습니다. 옵션 이름을 키로 하는 객체이며, 데몬 작업의 params와 같은 키를 씁니다. 명령줄에 준 플래그가 파일보다 우선합니다. |
| `--print-params` (공통) | `boolean` |  |  | 켜고 끄는 스위치 | 실제로 적용될 옵션을 --params-file 형식의 JSON으로 출력하고, 실행하지 않고 끝냅니다. |
| `--print-run-id` (공통) | `boolean` |  |  | 켜고 끄는 스위치 | 표준 출력에는 새 실행 id만 쓰고, 진행 상황과 로그는 모두 표준 오류로 보냅니다 (셸 스크립트에서 `RUN=$(lawlean-cli ... --print-run-id)`). 명령이 실패하면 0이 아닌 값으로 끝납니다. |
| `--host` (공통) | `string` |  |  | `hosts`에서 | 모델 서버 주소. 비우면 설정된 주소를 씁니다. |
| `--allow-commit-mismatch` (공통) | `boolean` |  |  | 켜고 끄는 스위치 | --host와 함께 쓰며, 이 체크아웃과 호스트의 커밋이 달라도 올립니다. 쓰지 않으면 두 커밋을 보여 주고 멈춥니다. |

### `analysis q5-compare` { #analysis-q5-compare }

말뭉치 전체에서 sym 답 비교 (Q5)

종류: 도구 (명령 하나 뒤의 스크립트); 자원 등급: `cpu`

<a href="../command-flow/#analysis.q5-compare">명령 흐름</a>

**예시**

```bash
lawlean-cli analysis q5-compare --sym <SYM> --out <OUT>
```

| 옵션 | 타입 | 기본값 | 필수 | 값 | 설명 |
|---|---|---|---|---|---|
| `--sym` | `path` |  | 예 | `sym_runs`에서 | sym(심볼릭 IR) 답이 든 실행 또는 디렉터리. |
| `--out` (공통) | `path` |  | 예 | 자유 입력 (path) | 결과를 쓸 디렉터리. 파이프라인 스크립트에서는 입력을 읽는 곳이기도 합니다. |
| `--workers` (공통) | `integer` | `8` |  | 자유 입력 (number) | 병렬 작업자 수. |
| `--sample` | `integer` | `25` |  | 자유 입력 (number) | 전체 대신 이 크기의 무작위 표본을 씁니다. |
| `--job` (공통) | `boolean` |  |  | 켜고 끄는 스위치 | 여기서 실행하지 않고 데몬의 대기열에 올립니다. |
| `--params-file` (공통) | `path` |  |  | 자유 입력 (path) | 옵션을 이 JSON 파일에서 읽습니다. 옵션 이름을 키로 하는 객체이며, 데몬 작업의 params와 같은 키를 씁니다. 명령줄에 준 플래그가 파일보다 우선합니다. |
| `--print-params` (공통) | `boolean` |  |  | 켜고 끄는 스위치 | 실제로 적용될 옵션을 --params-file 형식의 JSON으로 출력하고, 실행하지 않고 끝냅니다. |
| `--print-run-id` (공통) | `boolean` |  |  | 켜고 끄는 스위치 | 표준 출력에는 새 실행 id만 쓰고, 진행 상황과 로그는 모두 표준 오류로 보냅니다 (셸 스크립트에서 `RUN=$(lawlean-cli ... --print-run-id)`). 명령이 실패하면 0이 아닌 값으로 끝납니다. |
| `--host` (공통) | `string` |  |  | `hosts`에서 | 모델 서버 주소. 비우면 설정된 주소를 씁니다. |
| `--allow-commit-mismatch` (공통) | `boolean` |  |  | 켜고 끄는 스위치 | --host와 함께 쓰며, 이 체크아웃과 호스트의 커밋이 달라도 올립니다. 쓰지 않으면 두 커밋을 보여 주고 멈춥니다. |

### `analysis q5-corpus` { #analysis-q5-corpus }

Q5를 위한 말뭉치 측정

종류: 도구 (명령 하나 뒤의 스크립트); 자원 등급: `cpu`

<a href="../command-flow/#analysis.q5-corpus">명령 흐름</a>

**예시**

```bash
lawlean-cli analysis q5-corpus --out <OUT>
```

| 옵션 | 타입 | 기본값 | 필수 | 값 | 설명 |
|---|---|---|---|---|---|
| `--out` (공통) | `path` |  | 예 | 자유 입력 (path) | 결과를 쓸 디렉터리. 파이프라인 스크립트에서는 입력을 읽는 곳이기도 합니다. |
| `--workers` (공통) | `integer` | `8` |  | 자유 입력 (number) | 병렬 작업자 수. |
| `--sample` | `integer` | `100` |  | 자유 입력 (number) | 전체 대신 이 크기의 무작위 표본을 씁니다. |
| `--job` (공통) | `boolean` |  |  | 켜고 끄는 스위치 | 여기서 실행하지 않고 데몬의 대기열에 올립니다. |
| `--params-file` (공통) | `path` |  |  | 자유 입력 (path) | 옵션을 이 JSON 파일에서 읽습니다. 옵션 이름을 키로 하는 객체이며, 데몬 작업의 params와 같은 키를 씁니다. 명령줄에 준 플래그가 파일보다 우선합니다. |
| `--print-params` (공통) | `boolean` |  |  | 켜고 끄는 스위치 | 실제로 적용될 옵션을 --params-file 형식의 JSON으로 출력하고, 실행하지 않고 끝냅니다. |
| `--print-run-id` (공통) | `boolean` |  |  | 켜고 끄는 스위치 | 표준 출력에는 새 실행 id만 쓰고, 진행 상황과 로그는 모두 표준 오류로 보냅니다 (셸 스크립트에서 `RUN=$(lawlean-cli ... --print-run-id)`). 명령이 실패하면 0이 아닌 값으로 끝납니다. |
| `--host` (공통) | `string` |  |  | `hosts`에서 | 모델 서버 주소. 비우면 설정된 주소를 씁니다. |
| `--allow-commit-mismatch` (공통) | `boolean` |  |  | 켜고 끄는 스위치 | --host와 함께 쓰며, 이 체크아웃과 호스트의 커밋이 달라도 올립니다. 쓰지 않으면 두 커밋을 보여 주고 멈춥니다. |

### `analysis quantities` { #analysis-quantities }

sym 답의 숫자를 유형 있는 값으로 (N1.1)

종류: 도구 (명령 하나 뒤의 스크립트); 자원 등급: `cpu`

<a href="../command-flow/#analysis.quantities">명령 흐름</a>

환경 변수: `LAWLEAN_LAWS`

**예시**

```bash
lawlean-cli analysis quantities --sym <SYM>
```

| 옵션 | 타입 | 기본값 | 필수 | 값 | 설명 |
|---|---|---|---|---|---|
| `--sym` | `path` |  | 예 | `sym_runs`에서 | answers.jsonl이 있는 sym 실행 디렉터리를 지정합니다. |
| `--out` | `path` |  |  | 자유 입력 (path) | 답을 만든 파이프라인 산출 디렉터리 |
| `--sanctions` | `path` |  |  | 자유 입력 (path) | extract_rules 실행의 sanctions.jsonl (규칙상 상한) |
| `--lean-dir` | `path` |  |  | `lean_dirs`에서 | 빌드된 Lake 프로젝트 (lake build Lawlean.Sym) |
| `--compile` | `boolean` | `false` |  | 켜고 끄는 스위치 | 개인정보 보호법(PIPA)과 --sample-laws로 뽑은 다른 그룹을 컴파일합니다 |
| `--sample-laws` | `integer` | `20` |  | 자유 입력 (number) | 무작위로 뽑은 이 개수의 법령을 씁니다. |
| `--max-lean-kb` | `integer` | `400` |  | 자유 입력 (number) | 컴파일 표본에서 더 큰 그룹은 건너뜁니다 |
| `--sample` | `integer` | `50` |  | 자유 입력 (number) | 전체 대신 이 크기의 무작위 표본을 씁니다. |
| `--seed` (공통) | `integer` | `20261213` |  | 자유 입력 (number) | 무작위 표본의 시드. 같은 실행을 되풀이할 수 있게 합니다. |
| `--labels` | `path` |  |  | 자유 입력 (path) | 점검에 쓸 라벨 파일. |
| `--runs` | `path` |  |  | `out_dirs`에서 | 실행들이 있는 디렉터리 (기본: out/runs). |
| `--to` | `path` |  |  | 자유 입력 (path) | 새 실행 디렉터리 대신 이 디렉터리에 씁니다 |
| `--workers` (공통) | `integer` | `6` |  | 자유 입력 (number) | 병렬 작업자 수. |
| `--timeout` | `integer` | `1800` |  | 자유 입력 (number) | 한 단계를 포기하기까지의 시간(초). |
| `--no-tui` (공통) | `boolean` | `false` |  | 켜고 끄는 스위치 | 전체 화면 대시보드 대신 일반 줄로 출력합니다. |
| `--job` (공통) | `boolean` |  |  | 켜고 끄는 스위치 | 여기서 실행하지 않고 데몬의 대기열에 올립니다. |
| `--params-file` (공통) | `path` |  |  | 자유 입력 (path) | 옵션을 이 JSON 파일에서 읽습니다. 옵션 이름을 키로 하는 객체이며, 데몬 작업의 params와 같은 키를 씁니다. 명령줄에 준 플래그가 파일보다 우선합니다. |
| `--print-params` (공통) | `boolean` |  |  | 켜고 끄는 스위치 | 실제로 적용될 옵션을 --params-file 형식의 JSON으로 출력하고, 실행하지 않고 끝냅니다. |
| `--print-run-id` (공통) | `boolean` |  |  | 켜고 끄는 스위치 | 표준 출력에는 새 실행 id만 쓰고, 진행 상황과 로그는 모두 표준 오류로 보냅니다 (셸 스크립트에서 `RUN=$(lawlean-cli ... --print-run-id)`). 명령이 실패하면 0이 아닌 값으로 끝납니다. |
| `--host` (공통) | `string` |  |  | `hosts`에서 | 모델 서버 주소. 비우면 설정된 주소를 씁니다. |
| `--allow-commit-mismatch` (공통) | `boolean` |  |  | 켜고 끄는 스위치 | --host와 함께 쓰며, 이 체크아웃과 호스트의 커밋이 달라도 올립니다. 쓰지 않으면 두 커밋을 보여 주고 멈춥니다. |

### `analysis quantity-anchor` { #analysis-quantity-anchor }

조문의 숫자와 IR·Lean의 숫자를 단위별·법령별로 맞대어 봄 (XK6 1단계)

종류: 도구 (명령 하나 뒤의 스크립트); 자원 등급: `cpu`

<a href="../command-flow/#analysis.quantity-anchor">명령 흐름</a>

**예시**

```bash
lawlean-cli analysis quantity-anchor --graph <GRAPH> --sym <SYM>
```

| 옵션 | 타입 | 기본값 | 필수 | 값 | 설명 |
|---|---|---|---|---|---|
| `--graph` | `string` |  | 예 | `runs`에서 | 그래프 실행 (out/runs 아래의 ID 또는 디렉터리) |
| `--sym` | `path` |  | 예 | `sym_runs`에서 | answers.jsonl이 있는 sym 실행 디렉터리를 지정합니다. |
| `--no-tui --plain` | `boolean` | `false` |  | 켜고 끄는 스위치 | 상태 줄로 출력합니다 (기본값. 단계 래퍼를 위해 남겨 둠) |
| `--job` (공통) | `boolean` |  |  | 켜고 끄는 스위치 | 여기서 실행하지 않고 데몬의 대기열에 올립니다. |
| `--params-file` (공통) | `path` |  |  | 자유 입력 (path) | 옵션을 이 JSON 파일에서 읽습니다. 옵션 이름을 키로 하는 객체이며, 데몬 작업의 params와 같은 키를 씁니다. 명령줄에 준 플래그가 파일보다 우선합니다. |
| `--print-params` (공통) | `boolean` |  |  | 켜고 끄는 스위치 | 실제로 적용될 옵션을 --params-file 형식의 JSON으로 출력하고, 실행하지 않고 끝냅니다. |
| `--print-run-id` (공통) | `boolean` |  |  | 켜고 끄는 스위치 | 표준 출력에는 새 실행 id만 쓰고, 진행 상황과 로그는 모두 표준 오류로 보냅니다 (셸 스크립트에서 `RUN=$(lawlean-cli ... --print-run-id)`). 명령이 실패하면 0이 아닌 값으로 끝납니다. |
| `--host` (공통) | `string` |  |  | `hosts`에서 | 모델 서버 주소. 비우면 설정된 주소를 씁니다. |
| `--allow-commit-mismatch` (공통) | `boolean` |  |  | 켜고 끄는 스위치 | --host와 함께 쓰며, 이 체크아웃과 호스트의 커밋이 달라도 올립니다. 쓰지 않으면 두 커밋을 보여 주고 멈춥니다. |

### `analysis reader-bundle` { #analysis-reader-bundle }

조문 읽기 묶음: 준용 대상, 용어, 위임 사슬, 부칙, 결정 (RE1)

종류: 도구 (명령 하나 뒤의 스크립트); 자원 등급: `cpu`

<a href="../command-flow/#analysis.reader-bundle">명령 흐름</a>

**예시**

```bash
lawlean-cli analysis reader-bundle --graph <GRAPH> --extract-rules <EXTRACT_RULES>
```

| 옵션 | 타입 | 기본값 | 필수 | 값 | 설명 |
|---|---|---|---|---|---|
| `--graph` | `path` |  | 예 | `runs`에서 | 그래프 실행 (`units`, `laws`, `edges`, `parsed/`) |
| `--analyses` | `path` |  |  | `runs`에서 | 분석 실행(03단계): hub_laws.csv와 기준일 |
| `--today` | `string` |  |  | 자유 입력 (date) | 시행 여부의 기준일. YYYY-MM-DD (기본: 분석 실행의 날짜) |
| `--no-tui --plain` (공통) | `boolean` | `false` |  | 켜고 끄는 스위치 | 화면 대신 상태 줄을 출력합니다. |
| `--extract-rules` | `path` |  | 예 | `runs`에서 | extract_rules 실행 (준용 치환이 든 mutatis.jsonl) |
| `--budget` | `integer` | `20000` |  | 자유 입력 (number) | 묶음 하나의 최대 크기 (바이트) |
| `--law` (반복 가능) | `string` |  |  | `laws`에서; `@파일` 가능 | 만들 법령 uid. 여러 개면 반복 (기본: 모든 법령) |
| `--sample` | `integer` | `0` |  | 자유 입력 (number) | 판정용으로 시드를 정해 뽑은 조문을 원문과 함께 이만큼 더 씁니다 |
| `--article` (반복 가능) | `string` |  |  | 자유 입력 (text); `@파일` 가능 | 판정용으로 원문과 함께 쓸 조문 uid. 여러 개면 반복 |
| `--seed` | `integer` | `7` |  | 자유 입력 (number) | 표본의 시드. |
| `--ccourt` | `path` |  |  | `runs`에서 | 01c_ccourt의 ccourt.jsonl (헌법재판소 결정). 수집했다면 |
| `--judgements` | `path` |  |  | 자유 입력 (path) | 표본에 대한 수작업 판정이 든 json (실행에 기록) |
| `--job` (공통) | `boolean` |  |  | 켜고 끄는 스위치 | 여기서 실행하지 않고 데몬의 대기열에 올립니다. |
| `--params-file` (공통) | `path` |  |  | 자유 입력 (path) | 옵션을 이 JSON 파일에서 읽습니다. 옵션 이름을 키로 하는 객체이며, 데몬 작업의 params와 같은 키를 씁니다. 명령줄에 준 플래그가 파일보다 우선합니다. |
| `--print-params` (공통) | `boolean` |  |  | 켜고 끄는 스위치 | 실제로 적용될 옵션을 --params-file 형식의 JSON으로 출력하고, 실행하지 않고 끝냅니다. |
| `--print-run-id` (공통) | `boolean` |  |  | 켜고 끄는 스위치 | 표준 출력에는 새 실행 id만 쓰고, 진행 상황과 로그는 모두 표준 오류로 보냅니다 (셸 스크립트에서 `RUN=$(lawlean-cli ... --print-run-id)`). 명령이 실패하면 0이 아닌 값으로 끝납니다. |
| `--host` (공통) | `string` |  |  | `hosts`에서 | 모델 서버 주소. 비우면 설정된 주소를 씁니다. |
| `--allow-commit-mismatch` (공통) | `boolean` |  |  | 켜고 끄는 스위치 | --host와 함께 쓰며, 이 체크아웃과 호스트의 커밋이 달라도 올립니다. 쓰지 않으면 두 커밋을 보여 주고 멈춥니다. |

### `analysis reader-impact` { #analysis-reader-impact }

개정 영향 색인: 조문마다 무엇이 어느 깊이까지 의존하는지 (RE3)

종류: 도구 (명령 하나 뒤의 스크립트); 자원 등급: `cpu`

<a href="../command-flow/#analysis.reader-impact">명령 흐름</a>

**예시**

```bash
lawlean-cli analysis reader-impact --graph <GRAPH>
```

| 옵션 | 타입 | 기본값 | 필수 | 값 | 설명 |
|---|---|---|---|---|---|
| `--graph` | `path` |  | 예 | `runs`에서 | 그래프 실행 (`units`, `laws`, `edges`, `parsed/`) |
| `--analyses` | `path` |  |  | `runs`에서 | 분석 실행(03단계): hub_laws.csv와 기준일 |
| `--today` | `string` |  |  | 자유 입력 (date) | 시행 여부의 기준일. YYYY-MM-DD (기본: 분석 실행의 날짜) |
| `--no-tui --plain` (공통) | `boolean` | `false` |  | 켜고 끄는 스위치 | 화면 대신 상태 줄을 출력합니다. |
| `--max-depth` | `integer` | `3` |  | 자유 입력 (number) | 종속 대상을 몇 단계까지 따라갈지 |
| `--cap` | `integer` | `300` |  | 자유 입력 (number) | 조문마다 나열하는 항목의 최대 수 |
| `--check` (반복 가능) | `string` |  |  | 자유 입력 (text); `@파일` 가능 | 별도 스캔과 대조할 조문 uid. 여러 개면 반복 |
| `--job` (공통) | `boolean` |  |  | 켜고 끄는 스위치 | 여기서 실행하지 않고 데몬의 대기열에 올립니다. |
| `--params-file` (공통) | `path` |  |  | 자유 입력 (path) | 옵션을 이 JSON 파일에서 읽습니다. 옵션 이름을 키로 하는 객체이며, 데몬 작업의 params와 같은 키를 씁니다. 명령줄에 준 플래그가 파일보다 우선합니다. |
| `--print-params` (공통) | `boolean` |  |  | 켜고 끄는 스위치 | 실제로 적용될 옵션을 --params-file 형식의 JSON으로 출력하고, 실행하지 않고 끝냅니다. |
| `--print-run-id` (공통) | `boolean` |  |  | 켜고 끄는 스위치 | 표준 출력에는 새 실행 id만 쓰고, 진행 상황과 로그는 모두 표준 오류로 보냅니다 (셸 스크립트에서 `RUN=$(lawlean-cli ... --print-run-id)`). 명령이 실패하면 0이 아닌 값으로 끝납니다. |
| `--host` (공통) | `string` |  |  | `hosts`에서 | 모델 서버 주소. 비우면 설정된 주소를 씁니다. |
| `--allow-commit-mismatch` (공통) | `boolean` |  |  | 켜고 끄는 스위치 | --host와 함께 쓰며, 이 체크아웃과 호스트의 커밋이 달라도 올립니다. 쓰지 않으면 두 커밋을 보여 주고 멈춥니다. |

### `analysis reader-lint` { #analysis-reader-lint }

초안 점검: 붙여 넣은 초안의 복잡도, 문체, 약칭, 위임 범위, 인용 (RE5)

종류: 도구 (명령 하나 뒤의 스크립트); 자원 등급: `cpu`

<a href="../command-flow/#analysis.reader-lint">명령 흐름</a>

**예시**

```bash
lawlean-cli analysis reader-lint <FILE> --graph <GRAPH>
```

| 옵션 | 타입 | 기본값 | 필수 | 값 | 설명 |
|---|---|---|---|---|---|
| `file` (위치 인자) (반복 가능) | `path` |  | 예 | 자유 입력 (path) | 점검할 초안 텍스트 파일(여러 개 가능): 조 제목, 원숫자 항, 숫자 호, 가나다 목. |
| `--graph` | `path` |  | 예 | `runs`에서 | 초안의 인용을 해소하는 데 쓰는 그래프 실행 (laws와 parsed/ 파일). |
| `--complexity-run` | `path` |  |  | 자유 입력 (path) | 복잡도 한계(95번째 백분위수)를 주는 조문 지표가 든 복잡도 실행. 기본값은 대체되지 않은 가장 최근 실행입니다. |
| `--kind` | `string` | `statute` |  | 다음 중 하나 `ministerial`, `ordinance`, `presidential`, `statute` | 초안의 종류: `statute`, `presidential`, `ministerial`, `ordinance`. 법률에서 벌칙이나 의무 곁의 포괄 위임은 검토 후보로 봅니다. |
| `--parent` | `string` |  |  | 자유 입력 (text) | 초안이 시행령이나 시행규칙일 때 모법의 제목. 약식 인용을 해소하는 데 씁니다. |
| `--show` | `boolean` | `false` |  | 켜고 끄는 스위치 | 실행이 끝나면 점검 결과를 화면에 출력합니다. |
| `--no-tui --plain` (공통) | `boolean` | `false` |  | 켜고 끄는 스위치 | 화면 대신 상태 줄을 출력합니다. |
| `--job` (공통) | `boolean` |  |  | 켜고 끄는 스위치 | 여기서 실행하지 않고 데몬의 대기열에 올립니다. |
| `--params-file` (공통) | `path` |  |  | 자유 입력 (path) | 옵션을 이 JSON 파일에서 읽습니다. 옵션 이름을 키로 하는 객체이며, 데몬 작업의 params와 같은 키를 씁니다. 명령줄에 준 플래그가 파일보다 우선합니다. |
| `--print-params` (공통) | `boolean` |  |  | 켜고 끄는 스위치 | 실제로 적용될 옵션을 --params-file 형식의 JSON으로 출력하고, 실행하지 않고 끝냅니다. |
| `--print-run-id` (공통) | `boolean` |  |  | 켜고 끄는 스위치 | 표준 출력에는 새 실행 id만 쓰고, 진행 상황과 로그는 모두 표준 오류로 보냅니다 (셸 스크립트에서 `RUN=$(lawlean-cli ... --print-run-id)`). 명령이 실패하면 0이 아닌 값으로 끝납니다. |
| `--host` (공통) | `string` |  |  | `hosts`에서 | 모델 서버 주소. 비우면 설정된 주소를 씁니다. |
| `--allow-commit-mismatch` (공통) | `boolean` |  |  | 켜고 끄는 스위치 | --host와 함께 쓰며, 이 체크아웃과 호스트의 커밋이 달라도 올립니다. 쓰지 않으면 두 커밋을 보여 주고 멈춥니다. |

### `analysis reader-obligations` { #analysis-reader-obligations }

주체별 의무 시트: 신고, 기한, 서식, 벌칙 (RE2)

종류: 도구 (명령 하나 뒤의 스크립트); 자원 등급: `cpu`

<a href="../command-flow/#analysis.reader-obligations">명령 흐름</a>

**예시**

```bash
lawlean-cli analysis reader-obligations --graph <GRAPH> --extract-rules <EXTRACT_RULES>
```

| 옵션 | 타입 | 기본값 | 필수 | 값 | 설명 |
|---|---|---|---|---|---|
| `--graph` | `path` |  | 예 | `runs`에서 | 그래프 실행 (`units`, `laws`, `edges`, `parsed/`) |
| `--analyses` | `path` |  |  | `runs`에서 | 분석 실행(03단계): hub_laws.csv와 기준일 |
| `--today` | `string` |  |  | 자유 입력 (date) | 시행 여부의 기준일. YYYY-MM-DD (기본: 분석 실행의 날짜) |
| `--no-tui --plain` (공통) | `boolean` | `false` |  | 켜고 끄는 스위치 | 화면 대신 상태 줄을 출력합니다. |
| `--extract-rules` | `path` |  | 예 | `runs`에서 | extract_rules 실행 (sanctions.jsonl) |
| `--law` (반복 가능) | `string` |  |  | `laws`에서; `@파일` 가능 | 만들 법령 uid. 여러 개면 반복 (기본: 모든 법령) |
| `--export` | `string` | `md` |  | 다음 중 하나 `md`, `docx`, `both`, `none` | JSON 옆에 쓸 시트 파일 |
| `--actors` | `path` |  |  | 자유 입력 (path) | 주체 표 (기본: vocab/actors.tsv) |
| `--filings` | `path` |  |  | 자유 입력 (path) | 신고 등 제출 명사 표 (기본: vocab/filings.tsv) |
| `--job` (공통) | `boolean` |  |  | 켜고 끄는 스위치 | 여기서 실행하지 않고 데몬의 대기열에 올립니다. |
| `--params-file` (공통) | `path` |  |  | 자유 입력 (path) | 옵션을 이 JSON 파일에서 읽습니다. 옵션 이름을 키로 하는 객체이며, 데몬 작업의 params와 같은 키를 씁니다. 명령줄에 준 플래그가 파일보다 우선합니다. |
| `--print-params` (공통) | `boolean` |  |  | 켜고 끄는 스위치 | 실제로 적용될 옵션을 --params-file 형식의 JSON으로 출력하고, 실행하지 않고 끝냅니다. |
| `--print-run-id` (공통) | `boolean` |  |  | 켜고 끄는 스위치 | 표준 출력에는 새 실행 id만 쓰고, 진행 상황과 로그는 모두 표준 오류로 보냅니다 (셸 스크립트에서 `RUN=$(lawlean-cli ... --print-run-id)`). 명령이 실패하면 0이 아닌 값으로 끝납니다. |
| `--host` (공통) | `string` |  |  | `hosts`에서 | 모델 서버 주소. 비우면 설정된 주소를 씁니다. |
| `--allow-commit-mismatch` (공통) | `boolean` |  |  | 켜고 끄는 스위치 | --host와 함께 쓰며, 이 체크아웃과 호스트의 커밋이 달라도 올립니다. 쓰지 않으면 두 커밋을 보여 주고 멈춥니다. |

### `analysis reader-similar` { #analysis-reader-similar }

비슷한 조항 찾기: 가장 가까운 상투 문구 군집 구성원과 군집의 다수 문언 (RE4)

종류: 도구 (명령 하나 뒤의 스크립트); 자원 등급: `cpu`

<a href="../command-flow/#analysis.reader-similar">명령 흐름</a>

**예시**

```bash
lawlean-cli analysis reader-similar --graph <GRAPH>
```

| 옵션 | 타입 | 기본값 | 필수 | 값 | 설명 |
|---|---|---|---|---|---|
| `--graph` | `path` |  | 예 | `runs`에서 | 그래프 실행 (`units`, `laws`, `edges`, `parsed/`) |
| `--no-tui --plain` (공통) | `boolean` | `false` |  | 켜고 끄는 스위치 | 화면 대신 상태 줄을 출력합니다. |
| `--article` (반복 가능) | `string` |  |  | 자유 입력 (text); `@파일` 가능 | 찾아볼 조문 또는 단위 uid. 여러 번 지정할 수 있습니다 |
| `--text` (반복 가능) | `string` |  |  | 자유 입력 (text); `@파일` 가능 | 찾아볼 조항 텍스트. 여러 번 지정할 수 있습니다 |
| `--queries` | `path` |  |  | 자유 입력 (path) | 한 줄에 uid 하나 또는 텍스트 하나가 든 파일 |
| `--boilerplate` | `path` |  |  | 자유 입력 (path) | 채택된 survey_boilerplate 실행. 군집이 그대로 재현되는지 확인합니다 |
| `--seed` | `integer` | `20261213` |  | 자유 입력 (number) | MinHash 시드 (채택된 PA6 실행은 20261213을 썼습니다) |
| `--index-cache` | `path` |  |  | 자유 입력 (path) | 만든 색인을 실행 사이에 보관하는 디렉터리 |
| `--judgements` | `path` |  |  | 자유 입력 (path) | 질의를 손으로 판정한 json (실행에 보관하며 정밀도는 counts에 기록합니다) |
| `--job` (공통) | `boolean` |  |  | 켜고 끄는 스위치 | 여기서 실행하지 않고 데몬의 대기열에 올립니다. |
| `--params-file` (공통) | `path` |  |  | 자유 입력 (path) | 옵션을 이 JSON 파일에서 읽습니다. 옵션 이름을 키로 하는 객체이며, 데몬 작업의 params와 같은 키를 씁니다. 명령줄에 준 플래그가 파일보다 우선합니다. |
| `--print-params` (공통) | `boolean` |  |  | 켜고 끄는 스위치 | 실제로 적용될 옵션을 --params-file 형식의 JSON으로 출력하고, 실행하지 않고 끝냅니다. |
| `--print-run-id` (공통) | `boolean` |  |  | 켜고 끄는 스위치 | 표준 출력에는 새 실행 id만 쓰고, 진행 상황과 로그는 모두 표준 오류로 보냅니다 (셸 스크립트에서 `RUN=$(lawlean-cli ... --print-run-id)`). 명령이 실패하면 0이 아닌 값으로 끝납니다. |
| `--host` (공통) | `string` |  |  | `hosts`에서 | 모델 서버 주소. 비우면 설정된 주소를 씁니다. |
| `--allow-commit-mismatch` (공통) | `boolean` |  |  | 켜고 끄는 스위치 | --host와 함께 쓰며, 이 체크아웃과 호스트의 커밋이 달라도 올립니다. 쓰지 않으면 두 커밋을 보여 주고 멈춥니다. |

### `analysis signal-validation` { #analysis-signal-validation }

검토 신호(복잡도·포괄위임·관용구 이탈·깨진 인용·용어 충돌)가 외부 증거(해석례·개정·결정)와 맞는지 순위상관과 리프트로 측정 (N8)

종류: 단계 (manifest가 있는 실행을 만듦); 자원 등급: `cpu`

<a href="../command-flow/#analysis.signal-validation">명령 흐름</a>

검토 신호(복잡도·포괄위임·관용구 이탈·깨진 인용·용어 충돌)가 외부 증거(해석례·개정·결정)와 맞는지 순위상관과 리프트로 측정 (N8). 앞선 실행의 산출물을 읽습니다: `laws`, `units` (--input-run으로 다른 실행을 지정하지 않으면 해당 산출 단계의 현재 실행). 쓰는 산출물: `tool_output`.

**예시**

```bash
lawlean-cli analysis signal-validation
lawlean-cli analysis signal-validation --job
```

| 옵션 | 타입 | 기본값 | 필수 | 값 | 설명 |
|---|---|---|---|---|---|
| `--cache` | `string` |  |  | 자유 입력 (path) | law.go.kr 캐시 디렉터리입니다. 기본값은 data/collection/lawgo-api입니다. |
| `--snapshot` | `string` |  |  | `runs`에서 | 이 분석의 이전 실행과 같은 캐시 파일을 읽습니다 (실행 ID 또는 디렉터리). |
| `--date` | `string` |  |  | 자유 입력 (text) | 기준일 YYYY-MM-DD. 기본값은 2026-12-09입니다. |
| `--laws` (반복 가능) | `string` |  |  | `laws`에서; `@파일` 가능 | 이 법령만 봅니다 (uid 또는 제명). |
| `--sample` | `integer` |  |  | 자유 입력 (number) | 분류마다 직접 판정할 표본 행 수를 sample.jsonl에 씁니다 (고정 시드). 기본값은 30이고 0이면 쓰지 않습니다. |
| `--settle` | `number` |  |  | 자유 입력 (number) | 이 초 수 안에 쓰인 캐시 파일은 건너뜁니다 (수집기가 쓰는 중일 수 있습니다). |
| `--complexity` | `string` |  |  | `runs`에서 | 조문 복잡도 실행(PA2) (실행 ID 또는 디렉터리). 기본값은 그 단계의 현재 실행입니다. |
| `--delegation-scope` | `string` |  |  | `runs`에서 | 위임 범위 실행(PA7) (실행 ID 또는 디렉터리). 기본값은 그 단계의 현재 실행입니다. |
| `--boilerplate` | `string` |  |  | `runs`에서 | 관용구 실행(PA6) (실행 ID 또는 디렉터리). 기본값은 그 단계의 현재 실행입니다. |
| `--verify` | `string` |  |  | `runs`에서 | 인용 점검 실행(verify_refs) (실행 ID 또는 디렉터리). 기본값은 그 단계의 현재 실행입니다. |
| `--term-conflicts` | `string` |  |  | `runs`에서 | 용어 충돌 실행(`official-term-conflicts`) (실행 ID 또는 디렉터리). 기본값은 그 단계의 현재 실행입니다. |
| `--interp-index` | `string` |  |  | `runs`에서 | 해석례 색인 실행(E1) (실행 ID 또는 디렉터리). 기본값은 그 단계의 현재 실행입니다. |
| `--amendment-content` | `string` |  |  | `runs`에서 | 최근 개정 신구조문 실행(B6) (실행 ID 또는 디렉터리). 기본값은 그 단계의 현재 실행입니다. |
| `--hist-n1` | `string` |  |  | 자유 입력 (text) | 개정이 인용한 헌법불합치·위헌 결정 표(N1): 실행 ID, 디렉터리 또는 rows 파일. 없으면 건너뜁니다. |
| `--hist-n7` | `string` |  |  | 자유 입력 (text) | 개정 이력 통계 표(N7): 실행 ID, 디렉터리 또는 rows 파일. 없으면 건너뜁니다. |
| `--years` | `integer` |  |  | 자유 입력 (number) | 개정 결과를 보는 기준일 이전 기간(년). 기본값은 5입니다. |
| `--scope` | `string` |  |  | 다음 중 하나 `in_force`, `all` | 대상 법령. 기준일에 시행 중인 법령 또는 고정된 모든 법령입니다. 기본값은 in_force입니다. |
| `--reps` | `integer` |  |  | 자유 입력 (number) | 95% 구간을 위한 부트스트랩 반복 수. 기본값은 200입니다. |
| `--seed` | `integer` |  |  | 자유 입력 (number) | 부트스트랩과 표본 추출의 시드. 기본값은 20261219입니다. |
| `--input-run` (반복 가능) (공통) | `string` |  |  | `runs`에서 | 해당 산출 단계의 현재 실행 대신 이 실행의 산출물을 입력으로 씁니다. 여러 개면 반복. |
| `--preset` (공통) | `string` |  |  | `presets`에서 | 저장해 둔 이 매개변수 묶음에서 시작합니다. |
| `--job` (공통) | `boolean` |  |  | 켜고 끄는 스위치 | 여기서 실행하지 않고 데몬의 대기열에 올립니다. |
| `--params-file` (공통) | `path` |  |  | 자유 입력 (path) | 옵션을 이 JSON 파일에서 읽습니다. 옵션 이름을 키로 하는 객체이며, 데몬 작업의 params와 같은 키를 씁니다. 명령줄에 준 플래그가 파일보다 우선합니다. |
| `--print-params` (공통) | `boolean` |  |  | 켜고 끄는 스위치 | 실제로 적용될 옵션을 --params-file 형식의 JSON으로 출력하고, 실행하지 않고 끝냅니다. |
| `--print-run-id` (공통) | `boolean` |  |  | 켜고 끄는 스위치 | 표준 출력에는 새 실행 id만 쓰고, 진행 상황과 로그는 모두 표준 오류로 보냅니다 (셸 스크립트에서 `RUN=$(lawlean-cli ... --print-run-id)`). 명령이 실패하면 0이 아닌 값으로 끝납니다. |
| `--host` (공통) | `string` |  |  | `hosts`에서 | 모델 서버 주소. 비우면 설정된 주소를 씁니다. |
| `--allow-commit-mismatch` (공통) | `boolean` |  |  | 켜고 끄는 스위치 | --host와 함께 쓰며, 이 체크아웃과 호스트의 커밋이 달라도 올립니다. 쓰지 않으면 두 커밋을 보여 주고 멈춥니다. |

### `analysis structure-baseline` { #analysis-structure-baseline }

본문·항을 규칙(Kiwi 절 분리)으로 조건·예외·효과·종결 유형으로 나누어 IR 규범 필드와 단위별로 맞대고, 선택 재실행 후보를 냄 (XK8)

종류: 도구 (명령 하나 뒤의 스크립트); 자원 등급: `cpu`

<a href="../command-flow/#analysis.structure-baseline">명령 흐름</a>

**예시**

```bash
lawlean-cli analysis structure-baseline --graph <GRAPH> --sym <SYM>
```

| 옵션 | 타입 | 기본값 | 필수 | 값 | 설명 |
|---|---|---|---|---|---|
| `--graph` | `string` |  | 예 | `runs`에서 | 그래프 실행 (out/runs 아래의 ID 또는 디렉터리) |
| `--sym` | `path` |  | 예 | `sym_runs`에서 | answers.jsonl이 있는 sym 실행 디렉터리를 지정합니다. |
| `--laws` | `string` |  |  | `laws`에서 | 작업할 법령 uid. 쉼표로 구분. |
| `--no-tui --plain` | `boolean` | `false` |  | 켜고 끄는 스위치 | 상태 줄로 출력합니다 (기본값. 단계 래퍼를 위해 남겨 둠) |
| `--job` (공통) | `boolean` |  |  | 켜고 끄는 스위치 | 여기서 실행하지 않고 데몬의 대기열에 올립니다. |
| `--params-file` (공통) | `path` |  |  | 자유 입력 (path) | 옵션을 이 JSON 파일에서 읽습니다. 옵션 이름을 키로 하는 객체이며, 데몬 작업의 params와 같은 키를 씁니다. 명령줄에 준 플래그가 파일보다 우선합니다. |
| `--print-params` (공통) | `boolean` |  |  | 켜고 끄는 스위치 | 실제로 적용될 옵션을 --params-file 형식의 JSON으로 출력하고, 실행하지 않고 끝냅니다. |
| `--print-run-id` (공통) | `boolean` |  |  | 켜고 끄는 스위치 | 표준 출력에는 새 실행 id만 쓰고, 진행 상황과 로그는 모두 표준 오류로 보냅니다 (셸 스크립트에서 `RUN=$(lawlean-cli ... --print-run-id)`). 명령이 실패하면 0이 아닌 값으로 끝납니다. |
| `--host` (공통) | `string` |  |  | `hosts`에서 | 모델 서버 주소. 비우면 설정된 주소를 씁니다. |
| `--allow-commit-mismatch` (공통) | `boolean` |  |  | 켜고 끄는 스위치 | --host와 함께 쓰며, 이 체크아웃과 호스트의 커밋이 달라도 올립니다. 쓰지 않으면 두 커밋을 보여 주고 멈춥니다. |

### `analysis survey-abbrev` { #analysis-survey-abbrev }

정의된 용어와 약칭의 일관성 검토 후보 (PA4)

종류: 도구 (명령 하나 뒤의 스크립트); 자원 등급: `cpu`

<a href="../command-flow/#analysis.survey-abbrev">명령 흐름</a>

**예시**

```bash
lawlean-cli analysis survey-abbrev --graph <GRAPH>
```

| 옵션 | 타입 | 기본값 | 필수 | 값 | 설명 |
|---|---|---|---|---|---|
| `--graph` | `string` |  | 예 | `runs`에서 | 그래프 실행 (out/runs 아래의 ID 또는 디렉터리) |
| `--seed` | `integer` | `20261213` |  | 자유 입력 (number) | 모든 표본 추출 단계의 시드 |
| `--judgements` | `path` |  |  | 자유 입력 (path) | 30행 표본에 대한 수작업 판정이 든 json 파일 |
| `--no-tui --plain` | `boolean` | `false` |  | 켜고 끄는 스위치 | 상태 줄로 출력합니다 (기본값. 단계 래퍼를 위해 남겨 둠) |
| `--job` (공통) | `boolean` |  |  | 켜고 끄는 스위치 | 여기서 실행하지 않고 데몬의 대기열에 올립니다. |
| `--params-file` (공통) | `path` |  |  | 자유 입력 (path) | 옵션을 이 JSON 파일에서 읽습니다. 옵션 이름을 키로 하는 객체이며, 데몬 작업의 params와 같은 키를 씁니다. 명령줄에 준 플래그가 파일보다 우선합니다. |
| `--print-params` (공통) | `boolean` |  |  | 켜고 끄는 스위치 | 실제로 적용될 옵션을 --params-file 형식의 JSON으로 출력하고, 실행하지 않고 끝냅니다. |
| `--print-run-id` (공통) | `boolean` |  |  | 켜고 끄는 스위치 | 표준 출력에는 새 실행 id만 쓰고, 진행 상황과 로그는 모두 표준 오류로 보냅니다 (셸 스크립트에서 `RUN=$(lawlean-cli ... --print-run-id)`). 명령이 실패하면 0이 아닌 값으로 끝납니다. |
| `--host` (공통) | `string` |  |  | `hosts`에서 | 모델 서버 주소. 비우면 설정된 주소를 씁니다. |
| `--allow-commit-mismatch` (공통) | `boolean` |  |  | 켜고 끄는 스위치 | --host와 함께 쓰며, 이 체크아웃과 호스트의 커밋이 달라도 올립니다. 쓰지 않으면 두 커밋을 보여 주고 멈춥니다. |

### `analysis survey-bodies` { #analysis-survey-bodies }

법령이 만든 기구의 목록, 이를 인용하는 곳, 비슷한 이름 (PA9)

종류: 도구 (명령 하나 뒤의 스크립트); 자원 등급: `cpu`

<a href="../command-flow/#analysis.survey-bodies">명령 흐름</a>

**예시**

```bash
lawlean-cli analysis survey-bodies --graph <GRAPH>
```

| 옵션 | 타입 | 기본값 | 필수 | 값 | 설명 |
|---|---|---|---|---|---|
| `--graph` | `string` |  | 예 | `runs`에서 | 그래프 실행 (out/runs 아래의 ID 또는 디렉터리) |
| `--seed` | `integer` | `20261213` |  | 자유 입력 (number) | 모든 표본 추출 단계의 시드 |
| `--judgements` | `path` |  |  | 자유 입력 (path) | 30행 표본에 대한 수작업 판정이 든 json 파일 |
| `--no-tui --plain` | `boolean` | `false` |  | 켜고 끄는 스위치 | 상태 줄로 출력합니다 (기본값. 단계 래퍼를 위해 남겨 둠) |
| `--job` (공통) | `boolean` |  |  | 켜고 끄는 스위치 | 여기서 실행하지 않고 데몬의 대기열에 올립니다. |
| `--params-file` (공통) | `path` |  |  | 자유 입력 (path) | 옵션을 이 JSON 파일에서 읽습니다. 옵션 이름을 키로 하는 객체이며, 데몬 작업의 params와 같은 키를 씁니다. 명령줄에 준 플래그가 파일보다 우선합니다. |
| `--print-params` (공통) | `boolean` |  |  | 켜고 끄는 스위치 | 실제로 적용될 옵션을 --params-file 형식의 JSON으로 출력하고, 실행하지 않고 끝냅니다. |
| `--print-run-id` (공통) | `boolean` |  |  | 켜고 끄는 스위치 | 표준 출력에는 새 실행 id만 쓰고, 진행 상황과 로그는 모두 표준 오류로 보냅니다 (셸 스크립트에서 `RUN=$(lawlean-cli ... --print-run-id)`). 명령이 실패하면 0이 아닌 값으로 끝납니다. |
| `--host` (공통) | `string` |  |  | `hosts`에서 | 모델 서버 주소. 비우면 설정된 주소를 씁니다. |
| `--allow-commit-mismatch` (공통) | `boolean` |  |  | 켜고 끄는 스위치 | --host와 함께 쓰며, 이 체크아웃과 호스트의 커밋이 달라도 올립니다. 쓰지 않으면 두 커밋을 보여 주고 멈춥니다. |

### `analysis survey-boilerplate` { #analysis-survey-boilerplate }

상투 문구 군집(shingle과 MinHash), 벗어난 문구, 주의 의무 단서가 없는 양벌규정 (PA6)

종류: 도구 (명령 하나 뒤의 스크립트); 자원 등급: `cpu`

<a href="../command-flow/#analysis.survey-boilerplate">명령 흐름</a>

**예시**

```bash
lawlean-cli analysis survey-boilerplate --graph <GRAPH>
```

| 옵션 | 타입 | 기본값 | 필수 | 값 | 설명 |
|---|---|---|---|---|---|
| `--graph` | `string` |  | 예 | `runs`에서 | 그래프 실행 (out/runs 아래의 ID 또는 디렉터리) |
| `--seed` | `integer` | `20261213` |  | 자유 입력 (number) | 모든 표본 추출 단계의 시드 |
| `--judgements` | `path` |  |  | 자유 입력 (path) | 30행 표본에 대한 수작업 판정이 든 json 파일 |
| `--no-tui --plain` | `boolean` | `false` |  | 켜고 끄는 스위치 | 상태 줄로 출력합니다 (기본값. 단계 래퍼를 위해 남겨 둠) |
| `--job` (공통) | `boolean` |  |  | 켜고 끄는 스위치 | 여기서 실행하지 않고 데몬의 대기열에 올립니다. |
| `--params-file` (공통) | `path` |  |  | 자유 입력 (path) | 옵션을 이 JSON 파일에서 읽습니다. 옵션 이름을 키로 하는 객체이며, 데몬 작업의 params와 같은 키를 씁니다. 명령줄에 준 플래그가 파일보다 우선합니다. |
| `--print-params` (공통) | `boolean` |  |  | 켜고 끄는 스위치 | 실제로 적용될 옵션을 --params-file 형식의 JSON으로 출력하고, 실행하지 않고 끝냅니다. |
| `--print-run-id` (공통) | `boolean` |  |  | 켜고 끄는 스위치 | 표준 출력에는 새 실행 id만 쓰고, 진행 상황과 로그는 모두 표준 오류로 보냅니다 (셸 스크립트에서 `RUN=$(lawlean-cli ... --print-run-id)`). 명령이 실패하면 0이 아닌 값으로 끝납니다. |
| `--host` (공통) | `string` |  |  | `hosts`에서 | 모델 서버 주소. 비우면 설정된 주소를 씁니다. |
| `--allow-commit-mismatch` (공통) | `boolean` |  |  | 켜고 끄는 스위치 | --host와 함께 쓰며, 이 체크아웃과 호스트의 커밋이 달라도 올립니다. 쓰지 않으면 두 커밋을 보여 주고 멈춥니다. |

### `analysis survey-complexity` { #analysis-survey-complexity }

법령, 부처, 연도별 조문 복잡도 지표와 종합 점수 (PA2)

종류: 도구 (명령 하나 뒤의 스크립트); 자원 등급: `cpu`

<a href="../command-flow/#analysis.survey-complexity">명령 흐름</a>

**예시**

```bash
lawlean-cli analysis survey-complexity --graph <GRAPH>
```

| 옵션 | 타입 | 기본값 | 필수 | 값 | 설명 |
|---|---|---|---|---|---|
| `--graph` | `string` |  | 예 | `runs`에서 | 그래프 실행 (out/runs 아래의 ID 또는 디렉터리) |
| `--seed` | `integer` | `20261213` |  | 자유 입력 (number) | 모든 표본 추출 단계의 시드 |
| `--judgements` | `path` |  |  | 자유 입력 (path) | 30행 표본에 대한 수작업 판정이 든 json 파일 |
| `--no-tui --plain` | `boolean` | `false` |  | 켜고 끄는 스위치 | 상태 줄로 출력합니다 (기본값. 단계 래퍼를 위해 남겨 둠) |
| `--job` (공통) | `boolean` |  |  | 켜고 끄는 스위치 | 여기서 실행하지 않고 데몬의 대기열에 올립니다. |
| `--params-file` (공통) | `path` |  |  | 자유 입력 (path) | 옵션을 이 JSON 파일에서 읽습니다. 옵션 이름을 키로 하는 객체이며, 데몬 작업의 params와 같은 키를 씁니다. 명령줄에 준 플래그가 파일보다 우선합니다. |
| `--print-params` (공통) | `boolean` |  |  | 켜고 끄는 스위치 | 실제로 적용될 옵션을 --params-file 형식의 JSON으로 출력하고, 실행하지 않고 끝냅니다. |
| `--print-run-id` (공통) | `boolean` |  |  | 켜고 끄는 스위치 | 표준 출력에는 새 실행 id만 쓰고, 진행 상황과 로그는 모두 표준 오류로 보냅니다 (셸 스크립트에서 `RUN=$(lawlean-cli ... --print-run-id)`). 명령이 실패하면 0이 아닌 값으로 끝납니다. |
| `--host` (공통) | `string` |  |  | `hosts`에서 | 모델 서버 주소. 비우면 설정된 주소를 씁니다. |
| `--allow-commit-mismatch` (공통) | `boolean` |  |  | 켜고 끄는 스위치 | --host와 함께 쓰며, 이 체크아웃과 호스트의 커밋이 달라도 올립니다. 쓰지 않으면 두 커밋을 보여 주고 멈춥니다. |

### `analysis survey-delegation-scope` { #analysis-survey-delegation-scope }

위임의 범위 유형: 명시, 일부, 포괄, 절차 (PA7)

종류: 도구 (명령 하나 뒤의 스크립트); 자원 등급: `cpu`

<a href="../command-flow/#analysis.survey-delegation-scope">명령 흐름</a>

**예시**

```bash
lawlean-cli analysis survey-delegation-scope --graph <GRAPH> --rules <RULES>
```

| 옵션 | 타입 | 기본값 | 필수 | 값 | 설명 |
|---|---|---|---|---|---|
| `--graph` | `string` |  | 예 | `runs`에서 | 그래프 실행 (out/runs 아래의 ID 또는 디렉터리) |
| `--rules` | `string` |  | 예 | `runs`에서 | 규칙 기록이 든 extract_rules 실행 (out/runs 아래의 ID 또는 디렉터리) |
| `--seed` | `integer` | `20261213` |  | 자유 입력 (number) | 모든 표본 추출 단계의 시드 |
| `--judgements` | `path` |  |  | 자유 입력 (path) | 30행 표본에 대한 수작업 판정이 든 json 파일 |
| `--no-tui --plain` | `boolean` | `false` |  | 켜고 끄는 스위치 | 상태 줄로 출력합니다 (기본값. 단계 래퍼를 위해 남겨 둠) |
| `--job` (공통) | `boolean` |  |  | 켜고 끄는 스위치 | 여기서 실행하지 않고 데몬의 대기열에 올립니다. |
| `--params-file` (공통) | `path` |  |  | 자유 입력 (path) | 옵션을 이 JSON 파일에서 읽습니다. 옵션 이름을 키로 하는 객체이며, 데몬 작업의 params와 같은 키를 씁니다. 명령줄에 준 플래그가 파일보다 우선합니다. |
| `--print-params` (공통) | `boolean` |  |  | 켜고 끄는 스위치 | 실제로 적용될 옵션을 --params-file 형식의 JSON으로 출력하고, 실행하지 않고 끝냅니다. |
| `--print-run-id` (공통) | `boolean` |  |  | 켜고 끄는 스위치 | 표준 출력에는 새 실행 id만 쓰고, 진행 상황과 로그는 모두 표준 오류로 보냅니다 (셸 스크립트에서 `RUN=$(lawlean-cli ... --print-run-id)`). 명령이 실패하면 0이 아닌 값으로 끝납니다. |
| `--host` (공통) | `string` |  |  | `hosts`에서 | 모델 서버 주소. 비우면 설정된 주소를 씁니다. |
| `--allow-commit-mismatch` (공통) | `boolean` |  |  | 켜고 끄는 스위치 | --host와 함께 쓰며, 이 체크아웃과 호스트의 커밋이 달라도 올립니다. 쓰지 않으면 두 커밋을 보여 주고 멈춥니다. |

### `analysis survey-holders` { #analysis-survey-holders }

인접 항·조문 사이에서 권리·의무 주체가 달라지는 곳(국민/누구든지, 형사피고인/형사피의자) 검토 후보 (FN7)

종류: 도구 (명령 하나 뒤의 스크립트); 자원 등급: `cpu`

<a href="../command-flow/#analysis.survey-holders">명령 흐름</a>

**예시**

```bash
lawlean-cli analysis survey-holders --graph <GRAPH>
```

| 옵션 | 타입 | 기본값 | 필수 | 값 | 설명 |
|---|---|---|---|---|---|
| `--graph` | `string` |  | 예 | `runs`에서 | 그래프 실행 (out/runs 아래의 ID 또는 디렉터리) |
| `--seed` | `integer` | `20261213` |  | 자유 입력 (number) | 모든 표본 추출 단계의 시드 |
| `--judgements` | `path` |  |  | 자유 입력 (path) | 30행 표본에 대한 수작업 판정이 든 json 파일 |
| `--no-tui --plain` | `boolean` | `false` |  | 켜고 끄는 스위치 | 상태 줄로 출력합니다 (기본값. 단계 래퍼를 위해 남겨 둠) |
| `--job` (공통) | `boolean` |  |  | 켜고 끄는 스위치 | 여기서 실행하지 않고 데몬의 대기열에 올립니다. |
| `--params-file` (공통) | `path` |  |  | 자유 입력 (path) | 옵션을 이 JSON 파일에서 읽습니다. 옵션 이름을 키로 하는 객체이며, 데몬 작업의 params와 같은 키를 씁니다. 명령줄에 준 플래그가 파일보다 우선합니다. |
| `--print-params` (공통) | `boolean` |  |  | 켜고 끄는 스위치 | 실제로 적용될 옵션을 --params-file 형식의 JSON으로 출력하고, 실행하지 않고 끝냅니다. |
| `--print-run-id` (공통) | `boolean` |  |  | 켜고 끄는 스위치 | 표준 출력에는 새 실행 id만 쓰고, 진행 상황과 로그는 모두 표준 오류로 보냅니다 (셸 스크립트에서 `RUN=$(lawlean-cli ... --print-run-id)`). 명령이 실패하면 0이 아닌 값으로 끝납니다. |
| `--host` (공통) | `string` |  |  | `hosts`에서 | 모델 서버 주소. 비우면 설정된 주소를 씁니다. |
| `--allow-commit-mismatch` (공통) | `boolean` |  |  | 켜고 끄는 스위치 | --host와 함께 쓰며, 이 체크아웃과 호스트의 커밋이 달라도 올립니다. 쓰지 않으면 두 커밋을 보여 주고 멈춥니다. |

### `analysis survey-legal-checks` { #analysis-survey-legal-checks }

그래프 실행에 대한 03d 단계: 기간, 간주, 준용, 경과 규정, 법원 주석 (PA8의 입력)

종류: 도구 (명령 하나 뒤의 스크립트); 자원 등급: `cpu`

<a href="../command-flow/#analysis.survey-legal-checks">명령 흐름</a>

**예시**

```bash
lawlean-cli analysis survey-legal-checks --graph <GRAPH>
```

| 옵션 | 타입 | 기본값 | 필수 | 값 | 설명 |
|---|---|---|---|---|---|
| `--graph` | `string` |  | 예 | `runs`에서 | 그래프 실행 (out/runs 아래의 ID 또는 디렉터리) |
| `--seed` | `integer` | `20261213` |  | 자유 입력 (number) | 모든 표본 추출 단계의 시드 |
| `--judgements` | `path` |  |  | 자유 입력 (path) | 30행 표본에 대한 수작업 판정이 든 json 파일 |
| `--no-tui --plain` | `boolean` | `false` |  | 켜고 끄는 스위치 | 상태 줄로 출력합니다 (기본값. 단계 래퍼를 위해 남겨 둠) |
| `--job` (공통) | `boolean` |  |  | 켜고 끄는 스위치 | 여기서 실행하지 않고 데몬의 대기열에 올립니다. |
| `--params-file` (공통) | `path` |  |  | 자유 입력 (path) | 옵션을 이 JSON 파일에서 읽습니다. 옵션 이름을 키로 하는 객체이며, 데몬 작업의 params와 같은 키를 씁니다. 명령줄에 준 플래그가 파일보다 우선합니다. |
| `--print-params` (공통) | `boolean` |  |  | 켜고 끄는 스위치 | 실제로 적용될 옵션을 --params-file 형식의 JSON으로 출력하고, 실행하지 않고 끝냅니다. |
| `--print-run-id` (공통) | `boolean` |  |  | 켜고 끄는 스위치 | 표준 출력에는 새 실행 id만 쓰고, 진행 상황과 로그는 모두 표준 오류로 보냅니다 (셸 스크립트에서 `RUN=$(lawlean-cli ... --print-run-id)`). 명령이 실패하면 0이 아닌 값으로 끝납니다. |
| `--host` (공통) | `string` |  |  | `hosts`에서 | 모델 서버 주소. 비우면 설정된 주소를 씁니다. |
| `--allow-commit-mismatch` (공통) | `boolean` |  |  | 켜고 끄는 스위치 | --host와 함께 쓰며, 이 체크아웃과 호스트의 커밋이 달라도 올립니다. 쓰지 않으면 두 커밋을 보여 주고 멈춥니다. |

### `analysis survey-network` { #analysis-survey-network }

법령과 조문 네트워크: 연결 정도, PageRank, k-core, 매개 중심성, 공동체, 읽기 부담 (PA1)

종류: 도구 (명령 하나 뒤의 스크립트); 자원 등급: `cpu`

<a href="../command-flow/#analysis.survey-network">명령 흐름</a>

**예시**

```bash
lawlean-cli analysis survey-network --graph <GRAPH>
```

| 옵션 | 타입 | 기본값 | 필수 | 값 | 설명 |
|---|---|---|---|---|---|
| `--graph` | `string` |  | 예 | `runs`에서 | 그래프 실행 (out/runs 아래의 ID 또는 디렉터리) |
| `--analyses` | `string` |  |  | `runs`에서 | hub_laws 교차 확인에 쓸 분석 실행 (out/runs 아래의 ID 또는 디렉터리) |
| `--seed` | `integer` | `20261213` |  | 자유 입력 (number) | 모든 표본 추출 단계의 시드 |
| `--judgements` | `path` |  |  | 자유 입력 (path) | 30행 표본에 대한 수작업 판정이 든 json 파일 |
| `--no-tui --plain` | `boolean` | `false` |  | 켜고 끄는 스위치 | 상태 줄로 출력합니다 (기본값. 단계 래퍼를 위해 남겨 둠) |
| `--job` (공통) | `boolean` |  |  | 켜고 끄는 스위치 | 여기서 실행하지 않고 데몬의 대기열에 올립니다. |
| `--params-file` (공통) | `path` |  |  | 자유 입력 (path) | 옵션을 이 JSON 파일에서 읽습니다. 옵션 이름을 키로 하는 객체이며, 데몬 작업의 params와 같은 키를 씁니다. 명령줄에 준 플래그가 파일보다 우선합니다. |
| `--print-params` (공통) | `boolean` |  |  | 켜고 끄는 스위치 | 실제로 적용될 옵션을 --params-file 형식의 JSON으로 출력하고, 실행하지 않고 끝냅니다. |
| `--print-run-id` (공통) | `boolean` |  |  | 켜고 끄는 스위치 | 표준 출력에는 새 실행 id만 쓰고, 진행 상황과 로그는 모두 표준 오류로 보냅니다 (셸 스크립트에서 `RUN=$(lawlean-cli ... --print-run-id)`). 명령이 실패하면 0이 아닌 값으로 끝납니다. |
| `--host` (공통) | `string` |  |  | `hosts`에서 | 모델 서버 주소. 비우면 설정된 주소를 씁니다. |
| `--allow-commit-mismatch` (공통) | `boolean` |  |  | 켜고 끄는 스위치 | --host와 함께 쓰며, 이 체크아웃과 호스트의 커밋이 달라도 올립니다. 쓰지 않으면 두 커밋을 보여 주고 멈춥니다. |

### `analysis survey-penalty` { #analysis-survey-penalty }

벌칙 기록의 비례성. 잠정이며 비율표는 소유자가 확인해야 합니다 (PA5)

종류: 도구 (명령 하나 뒤의 스크립트); 자원 등급: `cpu`

<a href="../command-flow/#analysis.survey-penalty">명령 흐름</a>

**예시**

```bash
lawlean-cli analysis survey-penalty --graph <GRAPH> --rules <RULES>
```

| 옵션 | 타입 | 기본값 | 필수 | 값 | 설명 |
|---|---|---|---|---|---|
| `--graph` | `string` |  | 예 | `runs`에서 | 그래프 실행 (out/runs 아래의 ID 또는 디렉터리) |
| `--rules` | `string` |  | 예 | `runs`에서 | 규칙 기록이 든 extract_rules 실행 (out/runs 아래의 ID 또는 디렉터리) |
| `--seed` | `integer` | `20261213` |  | 자유 입력 (number) | 모든 표본 추출 단계의 시드 |
| `--judgements` | `path` |  |  | 자유 입력 (path) | 30행 표본에 대한 수작업 판정이 든 json 파일 |
| `--no-tui --plain` | `boolean` | `false` |  | 켜고 끄는 스위치 | 상태 줄로 출력합니다 (기본값. 단계 래퍼를 위해 남겨 둠) |
| `--job` (공통) | `boolean` |  |  | 켜고 끄는 스위치 | 여기서 실행하지 않고 데몬의 대기열에 올립니다. |
| `--params-file` (공통) | `path` |  |  | 자유 입력 (path) | 옵션을 이 JSON 파일에서 읽습니다. 옵션 이름을 키로 하는 객체이며, 데몬 작업의 params와 같은 키를 씁니다. 명령줄에 준 플래그가 파일보다 우선합니다. |
| `--print-params` (공통) | `boolean` |  |  | 켜고 끄는 스위치 | 실제로 적용될 옵션을 --params-file 형식의 JSON으로 출력하고, 실행하지 않고 끝냅니다. |
| `--print-run-id` (공통) | `boolean` |  |  | 켜고 끄는 스위치 | 표준 출력에는 새 실행 id만 쓰고, 진행 상황과 로그는 모두 표준 오류로 보냅니다 (셸 스크립트에서 `RUN=$(lawlean-cli ... --print-run-id)`). 명령이 실패하면 0이 아닌 값으로 끝납니다. |
| `--host` (공통) | `string` |  |  | `hosts`에서 | 모델 서버 주소. 비우면 설정된 주소를 씁니다. |
| `--allow-commit-mismatch` (공통) | `boolean` |  |  | 켜고 끄는 스위치 | --host와 함께 쓰며, 이 체크아웃과 호스트의 커밋이 달라도 올립니다. 쓰지 않으면 두 커밋을 보여 주고 멈춥니다. |

### `analysis survey-procedure-periods` { #analysis-survey-procedure-periods }

같은 절차인데 기간이 다른 경우를 절차 명사별로, 벗어난 값과 함께 (PA8)

종류: 도구 (명령 하나 뒤의 스크립트); 자원 등급: `cpu`

<a href="../command-flow/#analysis.survey-procedure-periods">명령 흐름</a>

**예시**

```bash
lawlean-cli analysis survey-procedure-periods --graph <GRAPH> --legal <LEGAL>
```

| 옵션 | 타입 | 기본값 | 필수 | 값 | 설명 |
|---|---|---|---|---|---|
| `--graph` | `string` |  | 예 | `runs`에서 | 그래프 실행 (out/runs 아래의 ID 또는 디렉터리) |
| `--legal` | `string` |  | 예 | 자유 입력 (text) | legal/periods.jsonl이 든 legal-checks 실행 (out/runs 아래의 ID 또는 디렉터리) |
| `--seed` | `integer` | `20261213` |  | 자유 입력 (number) | 모든 표본 추출 단계의 시드 |
| `--judgements` | `path` |  |  | 자유 입력 (path) | 30행 표본에 대한 수작업 판정이 든 json 파일 |
| `--no-tui --plain` | `boolean` | `false` |  | 켜고 끄는 스위치 | 상태 줄로 출력합니다 (기본값. 단계 래퍼를 위해 남겨 둠) |
| `--job` (공통) | `boolean` |  |  | 켜고 끄는 스위치 | 여기서 실행하지 않고 데몬의 대기열에 올립니다. |
| `--params-file` (공통) | `path` |  |  | 자유 입력 (path) | 옵션을 이 JSON 파일에서 읽습니다. 옵션 이름을 키로 하는 객체이며, 데몬 작업의 params와 같은 키를 씁니다. 명령줄에 준 플래그가 파일보다 우선합니다. |
| `--print-params` (공통) | `boolean` |  |  | 켜고 끄는 스위치 | 실제로 적용될 옵션을 --params-file 형식의 JSON으로 출력하고, 실행하지 않고 끝냅니다. |
| `--print-run-id` (공통) | `boolean` |  |  | 켜고 끄는 스위치 | 표준 출력에는 새 실행 id만 쓰고, 진행 상황과 로그는 모두 표준 오류로 보냅니다 (셸 스크립트에서 `RUN=$(lawlean-cli ... --print-run-id)`). 명령이 실패하면 0이 아닌 값으로 끝납니다. |
| `--host` (공통) | `string` |  |  | `hosts`에서 | 모델 서버 주소. 비우면 설정된 주소를 씁니다. |
| `--allow-commit-mismatch` (공통) | `boolean` |  |  | 켜고 끄는 스위치 | --host와 함께 쓰며, 이 체크아웃과 호스트의 커밋이 달라도 올립니다. 쓰지 않으면 두 커밋을 보여 주고 멈춥니다. |

### `analysis survey-style` { #analysis-survey-style }

근거 있는 규칙표로 본 법령과 부처별 쉬운 법령 문체 규칙 적중 수 (PA3)

종류: 도구 (명령 하나 뒤의 스크립트); 자원 등급: `cpu`

<a href="../command-flow/#analysis.survey-style">명령 흐름</a>

**예시**

```bash
lawlean-cli analysis survey-style --graph <GRAPH>
```

| 옵션 | 타입 | 기본값 | 필수 | 값 | 설명 |
|---|---|---|---|---|---|
| `--graph` | `string` |  | 예 | `runs`에서 | 그래프 실행 (out/runs 아래의 ID 또는 디렉터리) |
| `--seed` | `integer` | `20261213` |  | 자유 입력 (number) | 모든 표본 추출 단계의 시드 |
| `--judgements` | `path` |  |  | 자유 입력 (path) | 30행 표본에 대한 수작업 판정이 든 json 파일 |
| `--no-tui --plain` | `boolean` | `false` |  | 켜고 끄는 스위치 | 상태 줄로 출력합니다 (기본값. 단계 래퍼를 위해 남겨 둠) |
| `--job` (공통) | `boolean` |  |  | 켜고 끄는 스위치 | 여기서 실행하지 않고 데몬의 대기열에 올립니다. |
| `--params-file` (공통) | `path` |  |  | 자유 입력 (path) | 옵션을 이 JSON 파일에서 읽습니다. 옵션 이름을 키로 하는 객체이며, 데몬 작업의 params와 같은 키를 씁니다. 명령줄에 준 플래그가 파일보다 우선합니다. |
| `--print-params` (공통) | `boolean` |  |  | 켜고 끄는 스위치 | 실제로 적용될 옵션을 --params-file 형식의 JSON으로 출력하고, 실행하지 않고 끝냅니다. |
| `--print-run-id` (공통) | `boolean` |  |  | 켜고 끄는 스위치 | 표준 출력에는 새 실행 id만 쓰고, 진행 상황과 로그는 모두 표준 오류로 보냅니다 (셸 스크립트에서 `RUN=$(lawlean-cli ... --print-run-id)`). 명령이 실패하면 0이 아닌 값으로 끝납니다. |
| `--host` (공통) | `string` |  |  | `hosts`에서 | 모델 서버 주소. 비우면 설정된 주소를 씁니다. |
| `--allow-commit-mismatch` (공통) | `boolean` |  |  | 켜고 끄는 스위치 | --host와 함께 쓰며, 이 체크아웃과 호스트의 커밋이 달라도 올립니다. 쓰지 않으면 두 커밋을 보여 주고 멈춥니다. |

### `analysis sym-analyze` { #analysis-sym-analyze }

복구한 sym 실행의 낱말, 인용, 폐포, 근거 분석 (Q2)

종류: 도구 (명령 하나 뒤의 스크립트); 자원 등급: `cpu`

<a href="../command-flow/#analysis.sym-analyze">명령 흐름</a>

**예시**

```bash
lawlean-cli analysis sym-analyze --run <RUN> --out <OUT>
```

| 옵션 | 타입 | 기본값 | 필수 | 값 | 설명 |
|---|---|---|---|---|---|
| `--run` | `path` |  | 예 | `runs`에서 | 입력을 읽을 실행 (또는 실행 디렉터리). |
| `--out` (공통) | `path` |  | 예 | 자유 입력 (path) | 결과를 쓸 디렉터리. 파이프라인 스크립트에서는 입력을 읽는 곳이기도 합니다. |
| `--tasks` | `string` | `grounding,citations,closure,words,glossary` |  | 자유 입력 (text) | 실행할 분석. 쉼표로 구분하며 비우면 전체. |
| `--job` (공통) | `boolean` |  |  | 켜고 끄는 스위치 | 여기서 실행하지 않고 데몬의 대기열에 올립니다. |
| `--params-file` (공통) | `path` |  |  | 자유 입력 (path) | 옵션을 이 JSON 파일에서 읽습니다. 옵션 이름을 키로 하는 객체이며, 데몬 작업의 params와 같은 키를 씁니다. 명령줄에 준 플래그가 파일보다 우선합니다. |
| `--print-params` (공통) | `boolean` |  |  | 켜고 끄는 스위치 | 실제로 적용될 옵션을 --params-file 형식의 JSON으로 출력하고, 실행하지 않고 끝냅니다. |
| `--print-run-id` (공통) | `boolean` |  |  | 켜고 끄는 스위치 | 표준 출력에는 새 실행 id만 쓰고, 진행 상황과 로그는 모두 표준 오류로 보냅니다 (셸 스크립트에서 `RUN=$(lawlean-cli ... --print-run-id)`). 명령이 실패하면 0이 아닌 값으로 끝납니다. |
| `--host` (공통) | `string` |  |  | `hosts`에서 | 모델 서버 주소. 비우면 설정된 주소를 씁니다. |
| `--allow-commit-mismatch` (공통) | `boolean` |  |  | 켜고 끄는 스위치 | --host와 함께 쓰며, 이 체크아웃과 호스트의 커밋이 달라도 올립니다. 쓰지 않으면 두 커밋을 보여 주고 멈춥니다. |

### `analysis tax-chain` { #analysis-tax-chain }

시범 세법의 세액 계산 사슬: 수량 노드, 연산·위임·인용·덧씌움 간선, 정확한 세율표, 검토 후보 점검 (TX1, TX2)

종류: 도구 (명령 하나 뒤의 스크립트); 자원 등급: `cpu`

<a href="../command-flow/#analysis.tax-chain">명령 흐름</a>

**예시**

```bash
lawlean-cli analysis tax-chain
```

| 옵션 | 타입 | 기본값 | 필수 | 값 | 설명 |
|---|---|---|---|---|---|
| `--data` | `path` |  |  | `data_dirs`에서 | 고정 말뭉치 디렉터리(legalize-kr/ 포함). 읽기 전용입니다. |
| `--no-tui --plain` (공통) | `boolean` | `false` |  | 켜고 끄는 스위치 | 화면 대신 상태 줄을 출력합니다. |
| `--status` | `string` | `in_force` |  | 다음 중 하나 `all`, `in_force`, `not_yet_effective` | 읽을 본문: `in_force`(기본, 이후 시행 판은 따로 나열하고 읽지 않음), `all`(고정본 그대로), `not_yet_effective`(시행 전 본문만). |
| `--today` | `string` |  |  | 자유 입력 (date) | 시행 여부를 가르는 기준일 YYYY-MM-DD(기본은 말뭉치 고정일 2026-12-09). |
| `--overlay` | `path` |  |  | 자유 입력 (path) | 현행 본문 덧씌움 디렉터리(기본 <data>/collection/inforce-20261209). 고정본의 시행일이 기준일보다 늦을 때 씁니다. |
| `--job` (공통) | `boolean` |  |  | 켜고 끄는 스위치 | 여기서 실행하지 않고 데몬의 대기열에 올립니다. |
| `--params-file` (공통) | `path` |  |  | 자유 입력 (path) | 옵션을 이 JSON 파일에서 읽습니다. 옵션 이름을 키로 하는 객체이며, 데몬 작업의 params와 같은 키를 씁니다. 명령줄에 준 플래그가 파일보다 우선합니다. |
| `--print-params` (공통) | `boolean` |  |  | 켜고 끄는 스위치 | 실제로 적용될 옵션을 --params-file 형식의 JSON으로 출력하고, 실행하지 않고 끝냅니다. |
| `--print-run-id` (공통) | `boolean` |  |  | 켜고 끄는 스위치 | 표준 출력에는 새 실행 id만 쓰고, 진행 상황과 로그는 모두 표준 오류로 보냅니다 (셸 스크립트에서 `RUN=$(lawlean-cli ... --print-run-id)`). 명령이 실패하면 0이 아닌 값으로 끝납니다. |
| `--host` (공통) | `string` |  |  | `hosts`에서 | 모델 서버 주소. 비우면 설정된 주소를 씁니다. |
| `--allow-commit-mismatch` (공통) | `boolean` |  |  | 켜고 끄는 스위치 | --host와 함께 쓰며, 이 체크아웃과 호스트의 커밋이 달라도 올립니다. 쓰지 않으면 두 커밋을 보여 주고 멈춥니다. |

### `analysis tax-lean-spec` { #analysis-tax-lean-spec }

소득세법 제55조 세율표의 Lean 상수를 말뭉치 본문에서 생성하거나 대조 (TX3)

종류: 도구 (명령 하나 뒤의 스크립트); 자원 등급: `cpu`

<a href="../command-flow/#analysis.tax-lean-spec">명령 흐름</a>

**예시**

```bash
lawlean-cli analysis tax-lean-spec
```

| 옵션 | 타입 | 기본값 | 필수 | 값 | 설명 |
|---|---|---|---|---|---|
| `--data` | `path` |  |  | `data_dirs`에서 | 고정 말뭉치 디렉터리(legalize-kr/ 포함). 읽기 전용입니다. |
| `--check` | `boolean` | `false` |  | 켜고 끄는 스위치 | 저장된 Lean 파일을 다시 만든 글과 대조하며, 다르면 1로 끝납니다. |
| `--out-file` | `path` |  |  | 자유 입력 (path) | 쓸 Lean 파일(기본 lean/Lawlean/Tax/Generated/Article55.lean). |
| `--job` (공통) | `boolean` |  |  | 켜고 끄는 스위치 | 여기서 실행하지 않고 데몬의 대기열에 올립니다. |
| `--params-file` (공통) | `path` |  |  | 자유 입력 (path) | 옵션을 이 JSON 파일에서 읽습니다. 옵션 이름을 키로 하는 객체이며, 데몬 작업의 params와 같은 키를 씁니다. 명령줄에 준 플래그가 파일보다 우선합니다. |
| `--print-params` (공통) | `boolean` |  |  | 켜고 끄는 스위치 | 실제로 적용될 옵션을 --params-file 형식의 JSON으로 출력하고, 실행하지 않고 끝냅니다. |
| `--print-run-id` (공통) | `boolean` |  |  | 켜고 끄는 스위치 | 표준 출력에는 새 실행 id만 쓰고, 진행 상황과 로그는 모두 표준 오류로 보냅니다 (셸 스크립트에서 `RUN=$(lawlean-cli ... --print-run-id)`). 명령이 실패하면 0이 아닌 값으로 끝납니다. |
| `--host` (공통) | `string` |  |  | `hosts`에서 | 모델 서버 주소. 비우면 설정된 주소를 씁니다. |
| `--allow-commit-mismatch` (공통) | `boolean` |  |  | 켜고 끄는 스위치 | --host와 함께 쓰며, 이 체크아웃과 호스트의 커밋이 달라도 올립니다. 쓰지 않으면 두 커밋을 보여 주고 멈춥니다. |

### `analysis tax-ops` { #analysis-tax-ops }

시범 세법과 관련 법령의 산술 표현 형태, 범위 집계, 독립 판정용 표본 (TX0)

종류: 도구 (명령 하나 뒤의 스크립트); 자원 등급: `cpu`

<a href="../command-flow/#analysis.tax-ops">명령 흐름</a>

**예시**

```bash
lawlean-cli analysis tax-ops
```

| 옵션 | 타입 | 기본값 | 필수 | 값 | 설명 |
|---|---|---|---|---|---|
| `--data` | `path` |  |  | `data_dirs`에서 | 고정 말뭉치 디렉터리(legalize-kr/ 포함). 읽기 전용입니다. |
| `--no-tui --plain` (공통) | `boolean` | `false` |  | 켜고 끄는 스위치 | 화면 대신 상태 줄을 출력합니다. |
| `--no-companions` | `boolean` | `false` |  | 켜고 끄는 스위치 | 관련 법령 없이 시범 대상인 소득세법만 읽습니다. |
| `--sample-n` | `integer` | `20` |  | 자유 입력 (number) | 독립 판정자에게 줄 표본의 문장 수입니다. |
| `--seed` | `integer` | `20261219` |  | 자유 입력 (number) | 표본의 시드. |
| `--job` (공통) | `boolean` |  |  | 켜고 끄는 스위치 | 여기서 실행하지 않고 데몬의 대기열에 올립니다. |
| `--params-file` (공통) | `path` |  |  | 자유 입력 (path) | 옵션을 이 JSON 파일에서 읽습니다. 옵션 이름을 키로 하는 객체이며, 데몬 작업의 params와 같은 키를 씁니다. 명령줄에 준 플래그가 파일보다 우선합니다. |
| `--print-params` (공통) | `boolean` |  |  | 켜고 끄는 스위치 | 실제로 적용될 옵션을 --params-file 형식의 JSON으로 출력하고, 실행하지 않고 끝냅니다. |
| `--print-run-id` (공통) | `boolean` |  |  | 켜고 끄는 스위치 | 표준 출력에는 새 실행 id만 쓰고, 진행 상황과 로그는 모두 표준 오류로 보냅니다 (셸 스크립트에서 `RUN=$(lawlean-cli ... --print-run-id)`). 명령이 실패하면 0이 아닌 값으로 끝납니다. |
| `--host` (공통) | `string` |  |  | `hosts`에서 | 모델 서버 주소. 비우면 설정된 주소를 씁니다. |
| `--allow-commit-mismatch` (공통) | `boolean` |  |  | 켜고 끄는 스위치 | --host와 함께 쓰며, 이 체크아웃과 호스트의 커밋이 달라도 올립니다. 쓰지 않으면 두 커밋을 보여 주고 멈춥니다. |

### `analysis temporal` { #analysis-temporal }

개정 이력을 따르는 시간축 (전체 이력 필요)

종류: 단계 (manifest가 있는 실행을 만듦); 자원 등급: `cpu`

<a href="../command-flow/#analysis.temporal">명령 흐름</a>

개정 이력을 따르는 시간축 (전체 이력 필요). 앞선 실행의 산출물을 읽습니다: `edges`, `laws`, `units` (--input-run으로 다른 실행을 지정하지 않으면 해당 산출 단계의 현재 실행). 쓰는 산출물: `analysis`.

**예시**

```bash
lawlean-cli analysis temporal --history-git <HISTORY_GIT>
lawlean-cli analysis temporal --history-git <HISTORY_GIT> --job
```

| 옵션 | 타입 | 기본값 | 필수 | 값 | 설명 |
|---|---|---|---|---|---|
| `--cmd` | `string` | `drift` |  | 다음 중 하나 `drift`, `snapshot`, `diff` | `drift`: 개정이 종속 법령에 반영되지 않은 법령, `snapshot`: 한 날짜의 상태, `diff`: 두 날짜 사이의 변경. |
| `--history-git` | `string` |  | 예 | 자유 입력 (text) | 법령 말뭉치의 bare git 이력 (고정 커밋의 얕은 복제가 아니라 전체 이력이 필요합니다). |
| `--at` | `string` |  |  | 자유 입력 (date) | 살펴볼 날짜. YYYY-MM-DD 형식. |
| `--at2` | `string` |  |  | 자유 입력 (date) | 비교할 두 번째 날짜. YYYY-MM-DD 형식. |
| `--law` (반복 가능) (공통) | `string` |  |  | `laws`에서; `@파일` 가능 | 작업할 법령. uid나 제목으로 지정하며 여러 개면 반복. |
| `--verbose` (공통) | `integer` |  |  | 자유 입력 (number) | 더 자세히 출력합니다. |
| `--quiet` (공통) | `boolean` |  |  | 켜고 끄는 스위치 | 경고와 오류만 출력합니다. |
| `--max-versions` | `integer` |  |  | 자유 입력 (number) | `drift`에서 거슬러 올라가 볼 판본 수입니다. |
| `--workers` | `integer` |  |  | 자유 입력 (number) | `drift`의 프로세스 수입니다(0이면 8과 CPU 수 중 작은 값). |
| `--input-run` (반복 가능) (공통) | `string` |  |  | `runs`에서 | 해당 산출 단계의 현재 실행 대신 이 실행의 산출물을 입력으로 씁니다. 여러 개면 반복. |
| `--preset` (공통) | `string` |  |  | `presets`에서 | 저장해 둔 이 매개변수 묶음에서 시작합니다. |
| `--job` (공통) | `boolean` |  |  | 켜고 끄는 스위치 | 여기서 실행하지 않고 데몬의 대기열에 올립니다. |
| `--params-file` (공통) | `path` |  |  | 자유 입력 (path) | 옵션을 이 JSON 파일에서 읽습니다. 옵션 이름을 키로 하는 객체이며, 데몬 작업의 params와 같은 키를 씁니다. 명령줄에 준 플래그가 파일보다 우선합니다. |
| `--print-params` (공통) | `boolean` |  |  | 켜고 끄는 스위치 | 실제로 적용될 옵션을 --params-file 형식의 JSON으로 출력하고, 실행하지 않고 끝냅니다. |
| `--print-run-id` (공통) | `boolean` |  |  | 켜고 끄는 스위치 | 표준 출력에는 새 실행 id만 쓰고, 진행 상황과 로그는 모두 표준 오류로 보냅니다 (셸 스크립트에서 `RUN=$(lawlean-cli ... --print-run-id)`). 명령이 실패하면 0이 아닌 값으로 끝납니다. |
| `--host` (공통) | `string` |  |  | `hosts`에서 | 모델 서버 주소. 비우면 설정된 주소를 씁니다. |
| `--allow-commit-mismatch` (공통) | `boolean` |  |  | 켜고 끄는 스위치 | --host와 함께 쓰며, 이 체크아웃과 호스트의 커밋이 달라도 올립니다. 쓰지 않으면 두 커밋을 보여 주고 멈춥니다. |

### `analysis term-clusters` { #analysis-term-clusters }

빈출 용어와 군집

종류: 단계 (manifest가 있는 실행을 만듦); 자원 등급: `cpu`

<a href="../command-flow/#analysis.term-clusters">명령 흐름</a>

빈출 용어와 군집. 앞선 실행의 산출물을 읽습니다: `laws`, `units` (--input-run으로 다른 실행을 지정하지 않으면 해당 산출 단계의 현재 실행). 쓰는 산출물: `term_clusters`.

**예시**

```bash
lawlean-cli analysis term-clusters
lawlean-cli analysis term-clusters --job
```

| 옵션 | 타입 | 기본값 | 필수 | 값 | 설명 |
|---|---|---|---|---|---|
| `--law` (반복 가능) (공통) | `string` |  |  | `laws`에서; `@파일` 가능 | 작업할 법령. uid나 제목으로 지정하며 여러 개면 반복. |
| `--top` | `integer` |  |  | 자유 입력 (number) | 빈도가 높은 순서로 남길 용어 수. |
| `--min-freq` | `integer` |  |  | 자유 입력 (number) | 항목이 목록에 오르기 위한 최소 빈도. |
| `--min-variety` | `integer` |  |  | 자유 입력 (number) | 용어가 목록에 오르기 위한 서로 다른 문맥의 최소 수. |
| `--verbose` (공통) | `integer` |  |  | 자유 입력 (number) | 더 자세히 출력합니다. |
| `--quiet` (공통) | `boolean` |  |  | 켜고 끄는 스위치 | 경고와 오류만 출력합니다. |
| `--input-run` (반복 가능) (공통) | `string` |  |  | `runs`에서 | 해당 산출 단계의 현재 실행 대신 이 실행의 산출물을 입력으로 씁니다. 여러 개면 반복. |
| `--preset` (공통) | `string` |  |  | `presets`에서 | 저장해 둔 이 매개변수 묶음에서 시작합니다. |
| `--job` (공통) | `boolean` |  |  | 켜고 끄는 스위치 | 여기서 실행하지 않고 데몬의 대기열에 올립니다. |
| `--params-file` (공통) | `path` |  |  | 자유 입력 (path) | 옵션을 이 JSON 파일에서 읽습니다. 옵션 이름을 키로 하는 객체이며, 데몬 작업의 params와 같은 키를 씁니다. 명령줄에 준 플래그가 파일보다 우선합니다. |
| `--print-params` (공통) | `boolean` |  |  | 켜고 끄는 스위치 | 실제로 적용될 옵션을 --params-file 형식의 JSON으로 출력하고, 실행하지 않고 끝냅니다. |
| `--print-run-id` (공통) | `boolean` |  |  | 켜고 끄는 스위치 | 표준 출력에는 새 실행 id만 쓰고, 진행 상황과 로그는 모두 표준 오류로 보냅니다 (셸 스크립트에서 `RUN=$(lawlean-cli ... --print-run-id)`). 명령이 실패하면 0이 아닌 값으로 끝납니다. |
| `--host` (공통) | `string` |  |  | `hosts`에서 | 모델 서버 주소. 비우면 설정된 주소를 씁니다. |
| `--allow-commit-mismatch` (공통) | `boolean` |  |  | 켜고 끄는 스위치 | --host와 함께 쓰며, 이 체크아웃과 호스트의 커밋이 달라도 올립니다. 쓰지 않으면 두 커밋을 보여 주고 멈춥니다. |

### `analysis term-types` { #analysis-term-types }

규칙 기반 용어 유형

종류: 단계 (manifest가 있는 실행을 만듦); 자원 등급: `cpu`

<a href="../command-flow/#analysis.term-types">명령 흐름</a>

규칙 기반 용어 유형. 앞선 실행의 산출물을 읽습니다: `laws`, `term_clusters` (--input-run으로 다른 실행을 지정하지 않으면 해당 산출 단계의 현재 실행). 쓰는 산출물: `term_types`.

**예시**

```bash
lawlean-cli analysis term-types
lawlean-cli analysis term-types --job
```

| 옵션 | 타입 | 기본값 | 필수 | 값 | 설명 |
|---|---|---|---|---|---|
| `--min-margin` | `number` |  |  | 자유 입력 (number) | 1위 유형과 2위 유형 사이 점수 차이의 최솟값. |
| `--verbose` (공통) | `integer` |  |  | 자유 입력 (number) | 더 자세히 출력합니다. |
| `--quiet` (공통) | `boolean` |  |  | 켜고 끄는 스위치 | 경고와 오류만 출력합니다. |
| `--input-run` (반복 가능) (공통) | `string` |  |  | `runs`에서 | 해당 산출 단계의 현재 실행 대신 이 실행의 산출물을 입력으로 씁니다. 여러 개면 반복. |
| `--preset` (공통) | `string` |  |  | `presets`에서 | 저장해 둔 이 매개변수 묶음에서 시작합니다. |
| `--job` (공통) | `boolean` |  |  | 켜고 끄는 스위치 | 여기서 실행하지 않고 데몬의 대기열에 올립니다. |
| `--params-file` (공통) | `path` |  |  | 자유 입력 (path) | 옵션을 이 JSON 파일에서 읽습니다. 옵션 이름을 키로 하는 객체이며, 데몬 작업의 params와 같은 키를 씁니다. 명령줄에 준 플래그가 파일보다 우선합니다. |
| `--print-params` (공통) | `boolean` |  |  | 켜고 끄는 스위치 | 실제로 적용될 옵션을 --params-file 형식의 JSON으로 출력하고, 실행하지 않고 끝냅니다. |
| `--print-run-id` (공통) | `boolean` |  |  | 켜고 끄는 스위치 | 표준 출력에는 새 실행 id만 쓰고, 진행 상황과 로그는 모두 표준 오류로 보냅니다 (셸 스크립트에서 `RUN=$(lawlean-cli ... --print-run-id)`). 명령이 실패하면 0이 아닌 값으로 끝납니다. |
| `--host` (공통) | `string` |  |  | `hosts`에서 | 모델 서버 주소. 비우면 설정된 주소를 씁니다. |
| `--allow-commit-mismatch` (공통) | `boolean` |  |  | 켜고 끄는 스위치 | --host와 함께 쓰며, 이 체크아웃과 호스트의 커밋이 달라도 올립니다. 쓰지 않으면 두 커밋을 보여 주고 멈춥니다. |

### `analysis terms-apply` { #analysis-terms-apply }

용어 관계: 조사 실행의 후보에 결과 열(설명됨, 잠정, 열린 관계, 관계 없음)을 더함. 어떤 후보도 버리지 않음

종류: 도구 (명령 하나 뒤의 스크립트); 자원 등급: `cpu`

<a href="../command-flow/#analysis.terms-apply">명령 흐름</a>

**예시**

```bash
lawlean-cli analysis terms-apply --run <RUN> --holders <HOLDERS>
```

| 옵션 | 타입 | 기본값 | 필수 | 값 | 설명 |
|---|---|---|---|---|---|
| `--run` | `string` |  | 예 | `runs`에서 | 적용할 데이터와 폐포가 든 용어 실행. |
| `--holders` | `string` |  | 예 | 자유 입력 (text) | candidates.tsv와 low_priority.tsv에 결과 열을 더할 주체 조사 실행. |
| `--allow-conflicts` | `boolean` | `false` |  | 켜고 끄는 스위치 | 용어 실행에 일관성 충돌이 있어도 적용합니다. |
| `--no-tui --plain` | `boolean` | `false` |  | 켜고 끄는 스위치 | 대시보드 대신 일반 줄로 출력합니다. |
| `--job` (공통) | `boolean` |  |  | 켜고 끄는 스위치 | 여기서 실행하지 않고 데몬의 대기열에 올립니다. |
| `--params-file` (공통) | `path` |  |  | 자유 입력 (path) | 옵션을 이 JSON 파일에서 읽습니다. 옵션 이름을 키로 하는 객체이며, 데몬 작업의 params와 같은 키를 씁니다. 명령줄에 준 플래그가 파일보다 우선합니다. |
| `--print-params` (공통) | `boolean` |  |  | 켜고 끄는 스위치 | 실제로 적용될 옵션을 --params-file 형식의 JSON으로 출력하고, 실행하지 않고 끝냅니다. |
| `--print-run-id` (공통) | `boolean` |  |  | 켜고 끄는 스위치 | 표준 출력에는 새 실행 id만 쓰고, 진행 상황과 로그는 모두 표준 오류로 보냅니다 (셸 스크립트에서 `RUN=$(lawlean-cli ... --print-run-id)`). 명령이 실패하면 0이 아닌 값으로 끝납니다. |
| `--host` (공통) | `string` |  |  | `hosts`에서 | 모델 서버 주소. 비우면 설정된 주소를 씁니다. |
| `--allow-commit-mismatch` (공통) | `boolean` |  |  | 켜고 끄는 스위치 | --host와 함께 쓰며, 이 체크아웃과 호스트의 커밋이 달라도 올립니다. 쓰지 않으면 두 커밋을 보여 주고 멈춥니다. |

### `analysis terms-build` { #analysis-terms-build }

용어 관계: 데이터 파일(vocab/terms)을 고정된 그래프에 맞춰 점검하고, 근거 경로가 있는 폐포를 만들어 용어 실행으로 씀

종류: 도구 (명령 하나 뒤의 스크립트); 자원 등급: `cpu`

<a href="../command-flow/#analysis.terms-build">명령 흐름</a>

**예시**

```bash
lawlean-cli analysis terms-build --graph <GRAPH>
```

| 옵션 | 타입 | 기본값 | 필수 | 값 | 설명 |
|---|---|---|---|---|---|
| `--graph` | `string` |  | 예 | `runs`에서 | laws.jsonl과 units.jsonl이 있는 그래프 실행. 용어 데이터의 모든 인용을 해당 단위의 글과 대조합니다. |
| `--data` | `path` |  |  | `data_dirs`에서 | terms.tsv, relations.jsonl, anchors.tsv, families.tsv, policy.json이 있는 디렉터리(기본값 vocab/terms). |
| `--no-tui --plain` | `boolean` | `false` |  | 켜고 끄는 스위치 | 대시보드 대신 일반 줄로 출력합니다. |
| `--job` (공통) | `boolean` |  |  | 켜고 끄는 스위치 | 여기서 실행하지 않고 데몬의 대기열에 올립니다. |
| `--params-file` (공통) | `path` |  |  | 자유 입력 (path) | 옵션을 이 JSON 파일에서 읽습니다. 옵션 이름을 키로 하는 객체이며, 데몬 작업의 params와 같은 키를 씁니다. 명령줄에 준 플래그가 파일보다 우선합니다. |
| `--print-params` (공통) | `boolean` |  |  | 켜고 끄는 스위치 | 실제로 적용될 옵션을 --params-file 형식의 JSON으로 출력하고, 실행하지 않고 끝냅니다. |
| `--print-run-id` (공통) | `boolean` |  |  | 켜고 끄는 스위치 | 표준 출력에는 새 실행 id만 쓰고, 진행 상황과 로그는 모두 표준 오류로 보냅니다 (셸 스크립트에서 `RUN=$(lawlean-cli ... --print-run-id)`). 명령이 실패하면 0이 아닌 값으로 끝납니다. |
| `--host` (공통) | `string` |  |  | `hosts`에서 | 모델 서버 주소. 비우면 설정된 주소를 씁니다. |
| `--allow-commit-mismatch` (공통) | `boolean` |  |  | 켜고 끄는 스위치 | --host와 함께 쓰며, 이 체크아웃과 호스트의 커밋이 달라도 올립니다. 쓰지 않으면 두 커밋을 보여 주고 멈춥니다. |

### `analysis terms-check` { #analysis-terms-check }

용어 관계: 용어 실행의 일관성 점검 C0-C8(엄격한 부분집합 순환, 서로소와 부분집합 충돌, 범위, 출처, 해석). 충돌이 있으면 종료 코드 1

종류: 도구 (명령 하나 뒤의 스크립트); 자원 등급: `cpu`

<a href="../command-flow/#analysis.terms-check">명령 흐름</a>

**예시**

```bash
lawlean-cli analysis terms-check --run <RUN>
```

| 옵션 | 타입 | 기본값 | 필수 | 값 | 설명 |
|---|---|---|---|---|---|
| `--run` | `string` |  | 예 | `runs`에서 | 점검할 용어 실행(out/runs 아래의 id 또는 디렉터리). |
| `--graph` | `string` |  |  | `runs`에서 | C6 출처 점검에 쓸 그래프 실행(기본값: 용어 실행을 만들 때 읽은 그래프 실행). |
| `--no-tui --plain` | `boolean` | `false` |  | 켜고 끄는 스위치 | 대시보드 대신 일반 줄로 출력합니다. |
| `--job` (공통) | `boolean` |  |  | 켜고 끄는 스위치 | 여기서 실행하지 않고 데몬의 대기열에 올립니다. |
| `--params-file` (공통) | `path` |  |  | 자유 입력 (path) | 옵션을 이 JSON 파일에서 읽습니다. 옵션 이름을 키로 하는 객체이며, 데몬 작업의 params와 같은 키를 씁니다. 명령줄에 준 플래그가 파일보다 우선합니다. |
| `--print-params` (공통) | `boolean` |  |  | 켜고 끄는 스위치 | 실제로 적용될 옵션을 --params-file 형식의 JSON으로 출력하고, 실행하지 않고 끝냅니다. |
| `--print-run-id` (공통) | `boolean` |  |  | 켜고 끄는 스위치 | 표준 출력에는 새 실행 id만 쓰고, 진행 상황과 로그는 모두 표준 오류로 보냅니다 (셸 스크립트에서 `RUN=$(lawlean-cli ... --print-run-id)`). 명령이 실패하면 0이 아닌 값으로 끝납니다. |
| `--host` (공통) | `string` |  |  | `hosts`에서 | 모델 서버 주소. 비우면 설정된 주소를 씁니다. |
| `--allow-commit-mismatch` (공통) | `boolean` |  |  | 켜고 끄는 스위치 | --host와 함께 쓰며, 이 체크아웃과 호스트의 커밋이 달라도 올립니다. 쓰지 않으면 두 커밋을 보여 주고 멈춥니다. |

### `analysis terms-lean` { #analysis-terms-lean }

용어 관계: Lean 모듈 Lawlean.Terms 생성(관계는 상태별 가정 묶음, 이견이 있는 해석은 별도 명제). 원하면 빌드까지 실행

종류: 도구 (명령 하나 뒤의 스크립트); 자원 등급: `lean`

<a href="../command-flow/#analysis.terms-lean">명령 흐름</a>

**예시**

```bash
lawlean-cli analysis terms-lean --run <RUN>
```

| 옵션 | 타입 | 기본값 | 필수 | 값 | 설명 |
|---|---|---|---|---|---|
| `--run` | `string` |  | 예 | `runs`에서 | Lean 모듈을 만들 때 데이터를 읽을 용어 실행. |
| `--install` | `boolean` | `false` |  | 켜고 끄는 스위치 | 만든 파일을 Lean 프로젝트(lean/Lawlean/Terms)에도 씁니다. |
| `--lean-dir` | `path` |  |  | `lean_dirs`에서 | Lean 프로젝트 디렉터리(기본값: 이 저장소의 lean/). |
| `--build` | `boolean` | `false` |  | 켜고 끄는 스위치 | Lean 프로젝트에서 `lake build Lawlean.Terms`를 실행하고 결과를 기록합니다. |
| `--no-tui --plain` | `boolean` | `false` |  | 켜고 끄는 스위치 | 대시보드 대신 일반 줄로 출력합니다. |
| `--job` (공통) | `boolean` |  |  | 켜고 끄는 스위치 | 여기서 실행하지 않고 데몬의 대기열에 올립니다. |
| `--params-file` (공통) | `path` |  |  | 자유 입력 (path) | 옵션을 이 JSON 파일에서 읽습니다. 옵션 이름을 키로 하는 객체이며, 데몬 작업의 params와 같은 키를 씁니다. 명령줄에 준 플래그가 파일보다 우선합니다. |
| `--print-params` (공통) | `boolean` |  |  | 켜고 끄는 스위치 | 실제로 적용될 옵션을 --params-file 형식의 JSON으로 출력하고, 실행하지 않고 끝냅니다. |
| `--print-run-id` (공통) | `boolean` |  |  | 켜고 끄는 스위치 | 표준 출력에는 새 실행 id만 쓰고, 진행 상황과 로그는 모두 표준 오류로 보냅니다 (셸 스크립트에서 `RUN=$(lawlean-cli ... --print-run-id)`). 명령이 실패하면 0이 아닌 값으로 끝납니다. |
| `--host` (공통) | `string` |  |  | `hosts`에서 | 모델 서버 주소. 비우면 설정된 주소를 씁니다. |
| `--allow-commit-mismatch` (공통) | `boolean` |  |  | 켜고 끄는 스위치 | --host와 함께 쓰며, 이 체크아웃과 호스트의 커밋이 달라도 올립니다. 쓰지 않으면 두 커밋을 보여 주고 멈춥니다. |

### `analysis terms-status` { #analysis-terms-status }

용어 관계: 유형과 상태별 개수, 열린 관계, 작업 목록의 앞부분

종류: 도구 (명령 하나 뒤의 스크립트); 자원 등급: `cpu`

<a href="../command-flow/#analysis.terms-status">명령 흐름</a>

**예시**

```bash
lawlean-cli analysis terms-status
```

| 옵션 | 타입 | 기본값 | 필수 | 값 | 설명 |
|---|---|---|---|---|---|
| `--run` | `string` |  |  | `runs`에서 | 요약할 용어 실행(기본값: vocab/terms의 데이터 파일). |
| `--data` | `path` |  |  | `data_dirs`에서 | 실행을 주지 않을 때 요약할 데이터 디렉터리. |
| `--json` | `boolean` | `false` |  | 켜고 끄는 스위치 | 기계가 읽을 수 있는 JSON으로 출력합니다. |
| `--no-tui --plain` | `boolean` | `false` |  | 켜고 끄는 스위치 | 대시보드 대신 일반 줄로 출력합니다. |
| `--job` (공통) | `boolean` |  |  | 켜고 끄는 스위치 | 여기서 실행하지 않고 데몬의 대기열에 올립니다. |
| `--params-file` (공통) | `path` |  |  | 자유 입력 (path) | 옵션을 이 JSON 파일에서 읽습니다. 옵션 이름을 키로 하는 객체이며, 데몬 작업의 params와 같은 키를 씁니다. 명령줄에 준 플래그가 파일보다 우선합니다. |
| `--print-params` (공통) | `boolean` |  |  | 켜고 끄는 스위치 | 실제로 적용될 옵션을 --params-file 형식의 JSON으로 출력하고, 실행하지 않고 끝냅니다. |
| `--print-run-id` (공통) | `boolean` |  |  | 켜고 끄는 스위치 | 표준 출력에는 새 실행 id만 쓰고, 진행 상황과 로그는 모두 표준 오류로 보냅니다 (셸 스크립트에서 `RUN=$(lawlean-cli ... --print-run-id)`). 명령이 실패하면 0이 아닌 값으로 끝납니다. |
| `--host` (공통) | `string` |  |  | `hosts`에서 | 모델 서버 주소. 비우면 설정된 주소를 씁니다. |
| `--allow-commit-mismatch` (공통) | `boolean` |  |  | 켜고 끄는 스위치 | --host와 함께 쓰며, 이 체크아웃과 호스트의 커밋이 달라도 올립니다. 쓰지 않으면 두 커밋을 보여 주고 멈춥니다. |

### `analysis terms-treaty-lean` { #analysis-terms-treaty-lean }

조약 확장: 조약 확장 실행에서 Lean 모듈 Lawlean.Treaty 생성(조약 조항은 해석할 단위, 기록마다 holdsByTreaty와 판정, 국내법적 효력은 열린 가설). 원하면 빌드까지 실행

종류: 도구 (명령 하나 뒤의 스크립트); 자원 등급: `lean`

<a href="../command-flow/#analysis.terms-treaty-lean">명령 흐름</a>

**예시**

```bash
lawlean-cli analysis terms-treaty-lean --run <RUN>
```

| 옵션 | 타입 | 기본값 | 필수 | 값 | 설명 |
|---|---|---|---|---|---|
| `--run` | `string` |  | 예 | `runs`에서 | Lean 모듈을 만들 원본인 treaty_ext 실행입니다. extension.jsonl, treaties.tsv, rights.tsv를 읽습니다. |
| `--install` | `boolean` | `false` |  | 켜고 끄는 스위치 | 생성한 파일을 Lean 프로젝트(lean/Lawlean/Treaty/Gen)에도 씁니다. |
| `--lean-dir` | `path` |  |  | `lean_dirs`에서 | Lean 프로젝트 디렉터리(기본값: 이 저장소의 lean/). |
| `--build` | `boolean` | `false` |  | 켜고 끄는 스위치 | Lean 프로젝트에서 `lake build Lawlean.Treaty`를 실행하고 결과를 기록합니다. |
| `--no-tui --plain` | `boolean` | `false` |  | 켜고 끄는 스위치 | 대시보드 대신 일반 줄로 출력합니다. |
| `--job` (공통) | `boolean` |  |  | 켜고 끄는 스위치 | 여기서 실행하지 않고 데몬의 대기열에 올립니다. |
| `--params-file` (공통) | `path` |  |  | 자유 입력 (path) | 옵션을 이 JSON 파일에서 읽습니다. 옵션 이름을 키로 하는 객체이며, 데몬 작업의 params와 같은 키를 씁니다. 명령줄에 준 플래그가 파일보다 우선합니다. |
| `--print-params` (공통) | `boolean` |  |  | 켜고 끄는 스위치 | 실제로 적용될 옵션을 --params-file 형식의 JSON으로 출력하고, 실행하지 않고 끝냅니다. |
| `--print-run-id` (공통) | `boolean` |  |  | 켜고 끄는 스위치 | 표준 출력에는 새 실행 id만 쓰고, 진행 상황과 로그는 모두 표준 오류로 보냅니다 (셸 스크립트에서 `RUN=$(lawlean-cli ... --print-run-id)`). 명령이 실패하면 0이 아닌 값으로 끝납니다. |
| `--host` (공통) | `string` |  |  | `hosts`에서 | 모델 서버 주소. 비우면 설정된 주소를 씁니다. |
| `--allow-commit-mismatch` (공통) | `boolean` |  |  | 켜고 끄는 스위치 | --host와 함께 쓰며, 이 체크아웃과 호스트의 커밋이 달라도 올립니다. 쓰지 않으면 두 커밋을 보여 주고 멈춥니다. |

### `analysis translation-status` { #analysis-translation-status }

단위별 번역 상태(유형 있음, 구조만, 불투명, 미분할, 건너뜀)와 숫자 정합 범위 (XK9)

종류: 도구 (명령 하나 뒤의 스크립트); 자원 등급: `cpu`

<a href="../command-flow/#analysis.translation-status">명령 흐름</a>

**예시**

```bash
lawlean-cli analysis translation-status --graph <GRAPH> --sym <SYM>
```

| 옵션 | 타입 | 기본값 | 필수 | 값 | 설명 |
|---|---|---|---|---|---|
| `--graph` | `string` |  | 예 | `runs`에서 | 그래프 실행 (out/runs 아래의 ID 또는 디렉터리) |
| `--sym` | `path` |  | 예 | `sym_runs`에서 | answers.jsonl이 있는 sym 실행 디렉터리를 지정합니다. |
| `--no-tui --plain` | `boolean` | `false` |  | 켜고 끄는 스위치 | 상태 줄로 출력합니다 (기본값. 단계 래퍼를 위해 남겨 둠) |
| `--job` (공통) | `boolean` |  |  | 켜고 끄는 스위치 | 여기서 실행하지 않고 데몬의 대기열에 올립니다. |
| `--params-file` (공통) | `path` |  |  | 자유 입력 (path) | 옵션을 이 JSON 파일에서 읽습니다. 옵션 이름을 키로 하는 객체이며, 데몬 작업의 params와 같은 키를 씁니다. 명령줄에 준 플래그가 파일보다 우선합니다. |
| `--print-params` (공통) | `boolean` |  |  | 켜고 끄는 스위치 | 실제로 적용될 옵션을 --params-file 형식의 JSON으로 출력하고, 실행하지 않고 끝냅니다. |
| `--print-run-id` (공통) | `boolean` |  |  | 켜고 끄는 스위치 | 표준 출력에는 새 실행 id만 쓰고, 진행 상황과 로그는 모두 표준 오류로 보냅니다 (셸 스크립트에서 `RUN=$(lawlean-cli ... --print-run-id)`). 명령이 실패하면 0이 아닌 값으로 끝납니다. |
| `--host` (공통) | `string` |  |  | `hosts`에서 | 모델 서버 주소. 비우면 설정된 주소를 씁니다. |
| `--allow-commit-mismatch` (공통) | `boolean` |  |  | 켜고 끄는 스위치 | --host와 함께 쓰며, 이 체크아웃과 호스트의 커밋이 달라도 올립니다. 쓰지 않으면 두 커밋을 보여 주고 멈춥니다. |

### `analysis treaty-implementation` { #analysis-treaty-implementation }

조약을 이행하는 법령의 연결표 (G2)

종류: 단계 (manifest가 있는 실행을 만듦); 자원 등급: `cpu`

<a href="../command-flow/#analysis.treaty-implementation">명령 흐름</a>

조약을 이행하는 법령의 연결표 (G2). 앞선 실행의 산출물을 읽습니다: `laws`, `units` (--input-run으로 다른 실행을 지정하지 않으면 해당 산출 단계의 현재 실행). 쓰는 산출물: `tool_output`.

**예시**

```bash
lawlean-cli analysis treaty-implementation
lawlean-cli analysis treaty-implementation --job
```

| 옵션 | 타입 | 기본값 | 필수 | 값 | 설명 |
|---|---|---|---|---|---|
| `--cache` | `string` |  |  | 자유 입력 (path) | law.go.kr 캐시 디렉터리입니다. 기본값은 data/collection/lawgo-api입니다. |
| `--snapshot` | `string` |  |  | `runs`에서 | 이 분석의 이전 실행과 같은 캐시 파일을 읽습니다 (실행 ID 또는 디렉터리). |
| `--date` | `string` |  |  | 자유 입력 (text) | 기준일 YYYY-MM-DD. 기본값은 2026-12-09입니다. |
| `--laws` (반복 가능) | `string` |  |  | `laws`에서; `@파일` 가능 | 이 법령만 봅니다 (uid 또는 제명). |
| `--sample` | `integer` |  |  | 자유 입력 (number) | 직접 판정할 표본 행 수를 sample.jsonl에 씁니다 (고정 시드). |
| `--settle` | `number` |  |  | 자유 입력 (number) | 이 초 수 안에 쓰인 캐시 파일은 건너뜁니다 (수집기가 쓰는 중일 수 있습니다). |
| `--input-run` (반복 가능) (공통) | `string` |  |  | `runs`에서 | 해당 산출 단계의 현재 실행 대신 이 실행의 산출물을 입력으로 씁니다. 여러 개면 반복. |
| `--preset` (공통) | `string` |  |  | `presets`에서 | 저장해 둔 이 매개변수 묶음에서 시작합니다. |
| `--job` (공통) | `boolean` |  |  | 켜고 끄는 스위치 | 여기서 실행하지 않고 데몬의 대기열에 올립니다. |
| `--params-file` (공통) | `path` |  |  | 자유 입력 (path) | 옵션을 이 JSON 파일에서 읽습니다. 옵션 이름을 키로 하는 객체이며, 데몬 작업의 params와 같은 키를 씁니다. 명령줄에 준 플래그가 파일보다 우선합니다. |
| `--print-params` (공통) | `boolean` |  |  | 켜고 끄는 스위치 | 실제로 적용될 옵션을 --params-file 형식의 JSON으로 출력하고, 실행하지 않고 끝냅니다. |
| `--print-run-id` (공통) | `boolean` |  |  | 켜고 끄는 스위치 | 표준 출력에는 새 실행 id만 쓰고, 진행 상황과 로그는 모두 표준 오류로 보냅니다 (셸 스크립트에서 `RUN=$(lawlean-cli ... --print-run-id)`). 명령이 실패하면 0이 아닌 값으로 끝납니다. |
| `--host` (공통) | `string` |  |  | `hosts`에서 | 모델 서버 주소. 비우면 설정된 주소를 씁니다. |
| `--allow-commit-mismatch` (공통) | `boolean` |  |  | 켜고 끄는 스위치 | --host와 함께 쓰며, 이 체크아웃과 호스트의 커밋이 달라도 올립니다. 쓰지 않으면 두 커밋을 보여 주고 멈춥니다. |

### `analysis treaty-refs` { #analysis-treaty-refs }

법령에 인용된 조약명과 조문을 law.go.kr 조약 기록에 대조 (G1)

종류: 단계 (manifest가 있는 실행을 만듦); 자원 등급: `cpu`

<a href="../command-flow/#analysis.treaty-refs">명령 흐름</a>

법령에 인용된 조약명과 조문을 law.go.kr 조약 기록에 대조 (G1). 앞선 실행의 산출물을 읽습니다: `laws`, `units` (--input-run으로 다른 실행을 지정하지 않으면 해당 산출 단계의 현재 실행). 쓰는 산출물: `tool_output`.

**예시**

```bash
lawlean-cli analysis treaty-refs
lawlean-cli analysis treaty-refs --job
```

| 옵션 | 타입 | 기본값 | 필수 | 값 | 설명 |
|---|---|---|---|---|---|
| `--cache` | `string` |  |  | 자유 입력 (path) | law.go.kr 캐시 디렉터리입니다. 기본값은 data/collection/lawgo-api입니다. |
| `--snapshot` | `string` |  |  | `runs`에서 | 이 분석의 이전 실행과 같은 캐시 파일을 읽습니다 (실행 ID 또는 디렉터리). |
| `--date` | `string` |  |  | 자유 입력 (text) | 기준일 YYYY-MM-DD. 기본값은 2026-12-09입니다. |
| `--laws` (반복 가능) | `string` |  |  | `laws`에서; `@파일` 가능 | 이 법령만 봅니다 (uid 또는 제명). |
| `--sample` | `integer` |  |  | 자유 입력 (number) | 직접 판정할 표본 행 수를 sample.jsonl에 씁니다 (고정 시드). |
| `--settle` | `number` |  |  | 자유 입력 (number) | 이 초 수 안에 쓰인 캐시 파일은 건너뜁니다 (수집기가 쓰는 중일 수 있습니다). |
| `--input-run` (반복 가능) (공통) | `string` |  |  | `runs`에서 | 해당 산출 단계의 현재 실행 대신 이 실행의 산출물을 입력으로 씁니다. 여러 개면 반복. |
| `--preset` (공통) | `string` |  |  | `presets`에서 | 저장해 둔 이 매개변수 묶음에서 시작합니다. |
| `--job` (공통) | `boolean` |  |  | 켜고 끄는 스위치 | 여기서 실행하지 않고 데몬의 대기열에 올립니다. |
| `--params-file` (공통) | `path` |  |  | 자유 입력 (path) | 옵션을 이 JSON 파일에서 읽습니다. 옵션 이름을 키로 하는 객체이며, 데몬 작업의 params와 같은 키를 씁니다. 명령줄에 준 플래그가 파일보다 우선합니다. |
| `--print-params` (공통) | `boolean` |  |  | 켜고 끄는 스위치 | 실제로 적용될 옵션을 --params-file 형식의 JSON으로 출력하고, 실행하지 않고 끝냅니다. |
| `--print-run-id` (공통) | `boolean` |  |  | 켜고 끄는 스위치 | 표준 출력에는 새 실행 id만 쓰고, 진행 상황과 로그는 모두 표준 오류로 보냅니다 (셸 스크립트에서 `RUN=$(lawlean-cli ... --print-run-id)`). 명령이 실패하면 0이 아닌 값으로 끝납니다. |
| `--host` (공통) | `string` |  |  | `hosts`에서 | 모델 서버 주소. 비우면 설정된 주소를 씁니다. |
| `--allow-commit-mismatch` (공통) | `boolean` |  |  | 켜고 끄는 스위치 | --host와 함께 쓰며, 이 체크아웃과 호스트의 커밋이 달라도 올립니다. 쓰지 않으면 두 커밋을 보여 주고 멈춥니다. |

### `analysis unit-cycles` { #analysis-unit-cycles }

조문 및 단위 수준의 순환

종류: 단계 (manifest가 있는 실행을 만듦); 자원 등급: `cpu`

<a href="../command-flow/#analysis.unit-cycles">명령 흐름</a>

조문 및 단위 수준의 순환. 앞선 실행의 산출물을 읽습니다: `edges`, `law_graph`, `laws`, `term_uses`, `terms` (--input-run으로 다른 실행을 지정하지 않으면 해당 산출 단계의 현재 실행). 쓰는 산출물: `analysis`.

**예시**

```bash
lawlean-cli analysis unit-cycles
lawlean-cli analysis unit-cycles --job
```

| 옵션 | 타입 | 기본값 | 필수 | 값 | 설명 |
|---|---|---|---|---|---|
| `--verbose` (공통) | `integer` |  |  | 자유 입력 (number) | 더 자세히 출력합니다. |
| `--quiet` (공통) | `boolean` |  |  | 켜고 끄는 스위치 | 경고와 오류만 출력합니다. |
| `--input-run` (반복 가능) (공통) | `string` |  |  | `runs`에서 | 해당 산출 단계의 현재 실행 대신 이 실행의 산출물을 입력으로 씁니다. 여러 개면 반복. |
| `--preset` (공통) | `string` |  |  | `presets`에서 | 저장해 둔 이 매개변수 묶음에서 시작합니다. |
| `--job` (공통) | `boolean` |  |  | 켜고 끄는 스위치 | 여기서 실행하지 않고 데몬의 대기열에 올립니다. |
| `--params-file` (공통) | `path` |  |  | 자유 입력 (path) | 옵션을 이 JSON 파일에서 읽습니다. 옵션 이름을 키로 하는 객체이며, 데몬 작업의 params와 같은 키를 씁니다. 명령줄에 준 플래그가 파일보다 우선합니다. |
| `--print-params` (공통) | `boolean` |  |  | 켜고 끄는 스위치 | 실제로 적용될 옵션을 --params-file 형식의 JSON으로 출력하고, 실행하지 않고 끝냅니다. |
| `--print-run-id` (공통) | `boolean` |  |  | 켜고 끄는 스위치 | 표준 출력에는 새 실행 id만 쓰고, 진행 상황과 로그는 모두 표준 오류로 보냅니다 (셸 스크립트에서 `RUN=$(lawlean-cli ... --print-run-id)`). 명령이 실패하면 0이 아닌 값으로 끝납니다. |
| `--host` (공통) | `string` |  |  | `hosts`에서 | 모델 서버 주소. 비우면 설정된 주소를 씁니다. |
| `--allow-commit-mismatch` (공통) | `boolean` |  |  | 켜고 끄는 스위치 | --host와 함께 쓰며, 이 체크아웃과 호스트의 커밋이 달라도 올립니다. 쓰지 않으면 두 커밋을 보여 주고 멈춥니다. |

### `analysis verbs` { #analysis-verbs }

법률 동사 어휘 후보 (Q1.3)

종류: 도구 (명령 하나 뒤의 스크립트); 자원 등급: `cpu`

<a href="../command-flow/#analysis.verbs">명령 흐름</a>

**예시**

```bash
lawlean-cli analysis verbs
```

| 옵션 | 타입 | 기본값 | 필수 | 값 | 설명 |
|---|---|---|---|---|---|
| `--out` (공통) | `path` |  |  | 자유 입력 (path) | 결과를 쓸 디렉터리. 파이프라인 스크립트에서는 입력을 읽는 곳이기도 합니다. |
| `--top` | `integer` | `200` |  | 자유 입력 (number) | 순위가 높은 항목을 몇 개 남길지. |
| `--workers` (공통) | `integer` | `6` |  | 자유 입력 (number) | 병렬 작업자 수. |
| `--tsv` | `path` |  |  | 자유 입력 (path) | 쓸 TSV 파일 경로. |
| `--verbose -v` (공통) | `integer` | `0` |  | 자유 입력 (number) | 더 자세히 출력합니다. |
| `--no-tui` (공통) | `boolean` | `false` |  | 켜고 끄는 스위치 | 전체 화면 대시보드 대신 일반 줄로 출력합니다. |
| `--quiet -q` (공통) | `boolean` | `false` |  | 켜고 끄는 스위치 | 경고와 오류만 출력합니다. |
| `--job` (공통) | `boolean` |  |  | 켜고 끄는 스위치 | 여기서 실행하지 않고 데몬의 대기열에 올립니다. |
| `--params-file` (공통) | `path` |  |  | 자유 입력 (path) | 옵션을 이 JSON 파일에서 읽습니다. 옵션 이름을 키로 하는 객체이며, 데몬 작업의 params와 같은 키를 씁니다. 명령줄에 준 플래그가 파일보다 우선합니다. |
| `--print-params` (공통) | `boolean` |  |  | 켜고 끄는 스위치 | 실제로 적용될 옵션을 --params-file 형식의 JSON으로 출력하고, 실행하지 않고 끝냅니다. |
| `--print-run-id` (공통) | `boolean` |  |  | 켜고 끄는 스위치 | 표준 출력에는 새 실행 id만 쓰고, 진행 상황과 로그는 모두 표준 오류로 보냅니다 (셸 스크립트에서 `RUN=$(lawlean-cli ... --print-run-id)`). 명령이 실패하면 0이 아닌 값으로 끝납니다. |
| `--host` (공통) | `string` |  |  | `hosts`에서 | 모델 서버 주소. 비우면 설정된 주소를 씁니다. |
| `--allow-commit-mismatch` (공통) | `boolean` |  |  | 켜고 끄는 스위치 | --host와 함께 쓰며, 이 체크아웃과 호스트의 커밋이 달라도 올립니다. 쓰지 않으면 두 커밋을 보여 주고 멈춥니다. |
