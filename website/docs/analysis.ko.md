---
template: home.html
title: 분석
description: "한국 법령 전체를 규칙 기반으로 분석한 결과: 참조 관계도, 순환, 정합성 문제, 불확정 개념, 모델 정확도."
hide: [navigation, toc, footer]
---

<section class="lx-hero">
<div class="lx-hero-in lx-one">
<div>
<p class="lx-eyebrow">코퍼스 분석 · 기준일 2026-12-09</p>
<h1 class="lx-title">법령 5,786건,<br><span class="lx-grad">규칙으로 분석한 결과</span></h1>
<p class="lx-lede">Lean 증명에 앞서, 법령 코퍼스를 규칙만으로 파싱·연결·검사한 결과입니다. 각 수치에는 출처가 된 스크립트나 CSV를 함께 적었습니다.</p>
<div class="lx-toc"><a href="#vanished">사라진 법령</a><a href="#cases">두 법률 자세히</a><a href="#graph">참조 관계도</a><a href="#cycles">순환</a><a href="#consistency">정합성</a><a href="#terms">정의어</a><a href="#open-texture">불확정 개념</a><a href="#models">모델 정확도</a><a href="#lean">Lean 현황</a></div>
<!-- DOI hidden until the dataset is uploaded -->
</div>
</div>
</section>

<section class="lx-strip">
<div><b>5,786</b><span>법령</span></div>
<div><b>208,178</b><span>조</span></div>
<div><b>422,063</b><span>항</span></div>
<div><b>502,817</b><span>호</span></div>
<div><b>0</b><span>파싱 오류</span></div>
</section>

<section class="lx-section" id="vanished">
<h2 class="lx-h2">사라진 법령을 인용하는 조문</h2>
<p class="lx-sub">법령 이름을 하나씩 대조하면, 폐지되거나 이름이 바뀐 법령을 아직 인용하는 본문(부칙 제외)이 나옵니다. 「임대주택법」이나 「국토이용관리법」처럼 ‘개정되기 전의 것’이라고 판본을 밝힌 인용도 있고, 「문화재보호법」처럼 판본 표시 없이 옛 이름만 남은 인용도 있습니다.</p>
<div class="lx-case">
<div class="lx-case-text">
<p class="lx-tag">사례 · 「문화재보호법」</p>
<h3>한 이름이 두 법률로 나뉘고, 연결은 부칙 두 곳에</h3>
<p>법률 제19590호(2023. 8. 8. 공포)로 「문화재보호법」은 「문화유산의 보존 및 활용에 관한 법률」이 되었고, 천연기념물·명승은 「자연유산의 보존 및 활용에 관한 법률」로 옮겨 갔습니다. 옛 이름을 그대로 쓰는 법률 3건, 시행규칙 9건의 인용은 문화유산법 부칙 제10조와 자연유산법 부칙 제9조를 거쳐야 새 조문으로 이어집니다.</p>
<p>야생생물 보호 및 관리에 관한 법률 제2조의 “「문화재보호법」 제25조에 따라 천연기념물로 지정된 동물”은 자연유산법 쪽 부칙으로, 미술진흥법 제2조의 “「문화재보호법」의 적용을 받는 문화재”는 문화유산법 쪽 부칙으로 읽어야 할 것으로 보입니다. 어느 쪽인지는 인용된 조문의 내용을 보고 정해야 해서, 규칙만으로는 후보까지만 낼 수 있습니다.</p>
</div>
<div class="lx-case-side">
<div class="lx-cite"><b>문화유산법 부칙 제10조</b><span>종전의 「문화재보호법」 또는 그 규정을 인용한 경우에 이 법 가운데 그에 해당하는 규정이 있으면 … 이 법의 해당 규정을 인용한 것으로 본다.</span></div>
<div class="lx-cite"><b>자연유산법 부칙 제9조</b><span>종전의 「문화재보호법」에 따른 천연기념물 또는 명승 … 을 인용한 경우 이 법 중 그에 해당하는 규정이 있는 때에는 …</span></div>
</div>
</div>
<table class="lx-score lx-van">
<thead><tr><th>인용된 옛 이름</th><th>변화</th><th>현행 법률</th><th class="num">인용 법령 (법률)</th><th class="num">판본 명시 / 인용</th></tr></thead>
<tbody>
<tr><td>「주식회사의 외부감사에 관한 법률」</td><td>제명 변경</td><td>주식회사 등의 외부감사에 관한 법률</td><td class='num'>21 (6)</td><td class='num'>0 / 27</td></tr>
<tr><td>「문화재보호법」</td><td>제명 변경, 분리</td><td>문화유산의 보존 및 활용에 관한 법률 · 자연유산의 보존 및 활용에 관한 법률</td><td class='num'>12 (3)</td><td class='num'>0 / 14</td></tr>
<tr><td>「임대주택법」</td><td>전부개정·분리</td><td>민간임대주택에 관한 특별법 · 공공주택 특별법</td><td class='num'>7 (2)</td><td class='num'>8 / 20</td></tr>
<tr><td>「항공법」</td><td>셋으로 분리</td><td>항공사업법 · 항공안전법 · 공항시설법</td><td class='num'>6 (1)</td><td class='num'>0 / 6</td></tr>
<tr><td>「사회보호법」</td><td>폐지</td><td>—</td><td class='num'>6 (5)</td><td class='num'>5 / 6</td></tr>
<tr><td>「저탄소 녹색성장 기본법」</td><td>대체</td><td>기후위기 대응을 위한 탄소중립ㆍ녹색성장 기본법</td><td class='num'>3 (2)</td><td class='num'>0 / 6</td></tr>
<tr><td>「국토이용관리법」</td><td>대체</td><td>국토의 계획 및 이용에 관한 법률</td><td class='num'>4 (2)</td><td class='num'>8 / 8</td></tr>
</tbody>
</table>
<p class="lx-cap">현행 본문 기준, 부칙 제외. ‘판본 명시’는 인용 바로 앞뒤에 ‘종전의’, ‘개정되기 전의 것’, ‘폐지되기 전’ 같은 표시가 있는 경우만 셌습니다. ‘이하 같다’로 이어지는 뒤쪽 인용은 세지 않아서 「임대주택법」은 실제보다 낮게 나옵니다. 「임대주택법」을 인용하는 7건 중 조세특례제한법 시행규칙 제44조의2만 판본 표시가 없습니다. 출처: <code>unresolved_names.json</code>, 원문 대조.</p>
</section>

<section class="lx-section" id="cases">
<h2 class="lx-h2">두 법률 자세히 보기</h2>
<p class="lx-sub">법령 하나를 떼어서 읽을 수 있는지 보려고, 조문마다 바깥 자료가 필요한지 표시했습니다. 칸 하나가 조문 하나이고, 마우스를 올리면 조문 번호와 제목이 나옵니다. 다른 법령에 정의된 용어는 자동으로 찾은 후보라서 틀린 것도 섞여 있습니다.</p>
<div class="lx-split">
<div class="lx-chart">
<h4>공익법인의 설립ㆍ운영에 관한 법률 (조문 20개)</h4>
<div class="lx-dep"><i class="d-ext" title="제1조 (목적): 다른 법률을 명시적으로 인용"></i><i class="d-self" title="제2조 (적용 범위): 찾은 외부 의존 없음"></i><i class="d-implicit" title="제3조 (정관의 준칙 등): 다른 법령에 정의된 용어 사용 (후보)"></i><i class="d-ext" title="제4조 (설립허가 기준): 다른 법률을 명시적으로 인용"></i><i class="d-implicit" title="제5조 (임원 등): 다른 법령에 정의된 용어 사용 (후보)"></i><i class="d-implicit" title="제6조 (이사회): 다른 법령에 정의된 용어 사용 (후보)"></i><i class="d-implicit" title="제7조 (이사회의 기능): 다른 법령에 정의된 용어 사용 (후보)"></i><i class="d-implicit" title="제8조 (이사회의 소집): 다른 법령에 정의된 용어 사용 (후보)"></i><i class="d-implicit" title="제9조 (의결정족수 등): 다른 법령에 정의된 용어 사용 (후보)"></i><i class="d-implicit" title="제10조 (감사의 직무): 다른 법령에 정의된 용어 사용 (후보)"></i><i class="d-ext" title="제11조 (재산): 다른 법률을 명시적으로 인용"></i><i class="d-deleg" title="제12조 (예산 및 결산 등): 하위법령·정관·고시 위임 또는 준용"></i><i class="d-implicit" title="제13조 (잔여재산의 귀속): 다른 법령에 정의된 용어 사용 (후보)"></i><i class="d-implicit" title="제14조 (감독): 다른 법령에 정의된 용어 사용 (후보)"></i><i class="d-ext" title="제15조 (조세 감면 등): 다른 법률을 명시적으로 인용"></i><i class="d-self" title="제16조 (설립허가의 취소): 찾은 외부 의존 없음"></i><i class="d-implicit" title="제16조의2 (청문): 다른 법령에 정의된 용어 사용 (후보)"></i><i class="d-implicit" title="제17조 (감사 등): 다른 법령에 정의된 용어 사용 (후보)"></i><i class="d-deleg" title="제18조 (권한의 위임): 하위법령·정관·고시 위임 또는 준용"></i><i class="d-implicit" title="제19조 (벌칙): 다른 법령에 정의된 용어 사용 (후보)"></i></div><div class="lx-dep-legend"><span><i class="d-ext"></i>다른 법률을 명시적으로 인용 <b>4</b></span><span><i class="d-implicit"></i>다른 법령에 정의된 용어 사용 (후보) <b>12</b></span><span><i class="d-deleg"></i>하위법령·정관·고시 위임 또는 준용 <b>2</b></span><span><i class="d-self"></i>찾은 외부 의존 없음 <b>2</b></span></div>
<ul class="lx-points">
<li>제1조가 “법인의 설립ㆍ운영 등에 관한 「민법」의 규정을 보완”한다고 밝혀서, 조문 번호 없이 민법의 법인 규정 전체가 바탕에 깔립니다. 민법을 조문 번호로 인용한 곳은 제4조제1항(민법 제32조) 한 곳뿐입니다.</li>
<li>이사·감사(민법 제57조, 제66조), 해산사유(제77조), 사단법인·재단법인, 피성년후견인·피한정후견인은 정의 없이 쓰입니다. 규칙은 8개 용어에서 민법 후보를 찾았습니다.</li>
<li>‘공익법인’은 제2조에서 좁게 정의되지만, 「상속세 및 증여세법」 제16조의 ‘공익법인등’은 종교 사업까지 포함합니다. 종교단체는 세법상 공익법인등일 수 있어도 이 법의 공익법인은 아닙니다.</li>
<li>시행령 위임 13곳, ‘정관으로 정하는’ 위임 5곳이 있습니다. 법인 스스로 만든 정관을 봐야 끝까지 읽히는 조문들입니다. 이 법을 인용하는 법령은 110건입니다.</li>
</ul>
</div>
<div class="lx-chart">
<h4>개인정보 보호법 (조문 129개)</h4>
<div class="lx-dep"><i class="d-self" title="제1조 (목적): 찾은 외부 의존 없음"></i><i class="d-ext" title="제2조 (정의): 다른 법률을 명시적으로 인용"></i><i class="d-self" title="제3조 (개인정보 보호 원칙): 찾은 외부 의존 없음"></i><i class="d-self" title="제4조 (정보주체의 권리): 찾은 외부 의존 없음"></i><i class="d-self" title="제5조 (국가 등의 책무): 찾은 외부 의존 없음"></i><i class="d-self" title="제6조 (다른 법률과의 관계): 찾은 외부 의존 없음"></i><i class="d-ext" title="제7조 (개인정보 보호위원회): 다른 법률을 명시적으로 인용"></i><i class="d-ext" title="제7조의2 (보호위원회의 구성 등): 다른 법률을 명시적으로 인용"></i><i class="d-self" title="제7조의3 (위원장): 찾은 외부 의존 없음"></i><i class="d-self" title="제7조의4 (위원의 임기): 찾은 외부 의존 없음"></i><i class="d-self" title="제7조의5 (위원의 신분보장): 찾은 외부 의존 없음"></i><i class="d-deleg" title="제7조의6 (겸직금지 등): 하위법령·정관·고시 위임 또는 준용"></i><i class="d-ext" title="제7조의7 (결격사유): 다른 법률을 명시적으로 인용"></i><i class="d-self" title="제7조의8 (보호위원회의 소관 사무): 찾은 외부 의존 없음"></i><i class="d-self" title="제7조의9 (보호위원회의 심의ㆍ의결 사항 등): 찾은 외부 의존 없음"></i><i class="d-self" title="제7조의10 (회의): 찾은 외부 의존 없음"></i><i class="d-implicit" title="제7조의11 (위원의 제척ㆍ기피ㆍ회피): 다른 법령에 정의된 용어 사용 (후보)"></i><i class="d-self" title="제7조의12 (소위원회): 찾은 외부 의존 없음"></i><i class="d-deleg" title="제7조의13 (사무처): 하위법령·정관·고시 위임 또는 준용"></i><i class="d-self" title="제7조의14 (운영 등): 찾은 외부 의존 없음"></i><i class="d-deleg" title="제8조의2 (개인정보 침해요인 평가): 하위법령·정관·고시 위임 또는 준용"></i><i class="d-self" title="제9조 (기본계획): 찾은 외부 의존 없음"></i><i class="d-deleg" title="제10조 (시행계획): 하위법령·정관·고시 위임 또는 준용"></i><i class="d-deleg" title="제11조 (자료제출 요구 등): 하위법령·정관·고시 위임 또는 준용"></i><i class="d-deleg" title="제11조의2 (개인정보 보호수준 평가): 하위법령·정관·고시 위임 또는 준용"></i><i class="d-self" title="제12조 (개인정보 보호지침): 찾은 외부 의존 없음"></i><i class="d-self" title="제13조 (자율규제의 촉진 및 지원): 찾은 외부 의존 없음"></i><i class="d-self" title="제13조의2 (개인정보 보호의 날): 찾은 외부 의존 없음"></i><i class="d-self" title="제14조 (국제협력): 찾은 외부 의존 없음"></i><i class="d-deleg" title="제15조 (개인정보의 수집ㆍ이용): 하위법령·정관·고시 위임 또는 준용"></i><i class="d-self" title="제16조 (개인정보의 수집 제한): 찾은 외부 의존 없음"></i><i class="d-deleg" title="제17조 (개인정보의 제공): 하위법령·정관·고시 위임 또는 준용"></i><i class="d-deleg" title="제18조 (개인정보의 목적 외 이용ㆍ제공 제한): 하위법령·정관·고시 위임 또는 준용"></i><i class="d-self" title="제19조 (개인정보를 제공받은 자의 이용ㆍ제공 제한): 찾은 외부 의존 없음"></i><i class="d-deleg" title="제20조 (정보주체 이외로부터 수집한 개인정보의 수집 출처 등 통지): 하위법령·정관·고시 위임 또는 준용"></i><i class="d-deleg" title="제20조의2 (개인정보 이용ㆍ제공 내역의 통지): 하위법령·정관·고시 위임 또는 준용"></i><i class="d-deleg" title="제21조 (개인정보의 파기): 하위법령·정관·고시 위임 또는 준용"></i><i class="d-ext" title="제22조 (동의를 받는 방법): 다른 법률을 명시적으로 인용"></i><i class="d-implicit" title="제22조의2 (아동의 개인정보 보호): 다른 법령에 정의된 용어 사용 (후보)"></i><i class="d-deleg" title="제23조 (민감정보의 처리 제한): 하위법령·정관·고시 위임 또는 준용"></i><i class="d-deleg" title="제24조 (고유식별정보의 처리 제한): 하위법령·정관·고시 위임 또는 준용"></i><i class="d-deleg" title="제24조의2 (주민등록번호 처리의 제한): 하위법령·정관·고시 위임 또는 준용"></i><i class="d-ext" title="제25조 (고정형 영상정보처리기기의 설치ㆍ운영 제한): 다른 법률을 명시적으로 인용"></i><i class="d-deleg" title="제25조의2 (이동형 영상정보처리기기의 운영 제한): 하위법령·정관·고시 위임 또는 준용"></i><i class="d-deleg" title="제26조 (업무위탁에 따른 개인정보의 처리 제한): 하위법령·정관·고시 위임 또는 준용"></i><i class="d-implicit" title="제27조 (영업양도 등에 따른 개인정보의 이전 제한): 다른 법령에 정의된 용어 사용 (후보)"></i><i class="d-self" title="제28조 (개인정보취급자에 대한 감독): 찾은 외부 의존 없음"></i><i class="d-self" title="제28조의2 (가명정보의 처리 등): 찾은 외부 의존 없음"></i><i class="d-deleg" title="제28조의3 (가명정보의 결합 제한): 하위법령·정관·고시 위임 또는 준용"></i><i class="d-deleg" title="제28조의4 (가명정보에 대한 안전조치의무 등): 하위법령·정관·고시 위임 또는 준용"></i><i class="d-self" title="제28조의5 (가명정보 처리 시 금지의무 등): 찾은 외부 의존 없음"></i><i class="d-self" title="제28조의7 (적용범위): 찾은 외부 의존 없음"></i><i class="d-implicit" title="제28조의8 (개인정보의 국외 이전): 다른 법령에 정의된 용어 사용 (후보)"></i><i class="d-deleg" title="제28조의9 (개인정보의 국외 이전 중지 명령): 하위법령·정관·고시 위임 또는 준용"></i><i class="d-self" title="제28조의10 (상호주의): 찾은 외부 의존 없음"></i><i class="d-deleg" title="제28조의11 (준용규정): 하위법령·정관·고시 위임 또는 준용"></i><i class="d-deleg" title="제28조의12 (인공지능기술 개발을 위한 개인정보의 이용): 하위법령·정관·고시 위임 또는 준용"></i><i class="d-deleg" title="제28조의13 (인공지능기술 개발을 위한 개인정보 처리에 대한 관리ㆍ감독): 하위법령·정관·고시 위임 또는 준용"></i><i class="d-deleg" title="제28조의14 (인공지능기술 개발을 위한 개인정보 처리 제한): 하위법령·정관·고시 위임 또는 준용"></i><i class="d-self" title="제28조의15 (이용 특례에 따른 적용의 일부 제외): 찾은 외부 의존 없음"></i><i class="d-deleg" title="제29조 (안전조치의무): 하위법령·정관·고시 위임 또는 준용"></i><i class="d-deleg" title="제30조 (개인정보 처리방침의 수립 및 공개): 하위법령·정관·고시 위임 또는 준용"></i><i class="d-deleg" title="제30조의2 (개인정보 처리방침의 평가 및 개선권고): 하위법령·정관·고시 위임 또는 준용"></i><i class="d-self" title="제30조의3 (사업주 또는 대표자의 책임): 찾은 외부 의존 없음"></i><i class="d-implicit" title="제31조 (개인정보 보호책임자의 지정 등): 다른 법령에 정의된 용어 사용 (후보)"></i><i class="d-implicit" title="제31조의2 (국내대리인의 지정): 다른 법령에 정의된 용어 사용 (후보)"></i><i class="d-ext" title="제32조 (개인정보파일의 등록 및 공개): 다른 법률을 명시적으로 인용"></i><i class="d-deleg" title="제32조의2 (개인정보 보호 인증): 하위법령·정관·고시 위임 또는 준용"></i><i class="d-ext" title="제33조 (개인정보 영향평가): 다른 법률을 명시적으로 인용"></i><i class="d-deleg" title="제34조 (개인정보 유출등의 통지ㆍ신고): 하위법령·정관·고시 위임 또는 준용"></i><i class="d-implicit" title="제34조의2 (노출된 개인정보의 삭제ㆍ차단): 다른 법령에 정의된 용어 사용 (후보)"></i><i class="d-ext" title="제35조 (개인정보의 열람): 다른 법률을 명시적으로 인용"></i><i class="d-ext" title="제35조의2 (개인정보의 전송 요구): 다른 법률을 명시적으로 인용"></i><i class="d-ext" title="제35조의3 (개인정보관리 전문기관): 다른 법률을 명시적으로 인용"></i><i class="d-deleg" title="제35조의4 (개인정보 전송 관리 및 지원): 하위법령·정관·고시 위임 또는 준용"></i><i class="d-deleg" title="제36조 (개인정보의 정정ㆍ삭제): 하위법령·정관·고시 위임 또는 준용"></i><i class="d-deleg" title="제37조 (개인정보의 처리정지 등): 하위법령·정관·고시 위임 또는 준용"></i><i class="d-ext" title="제37조의2 (자동화된 결정에 대한 정보주체의 권리 등): 다른 법률을 명시적으로 인용"></i><i class="d-implicit" title="제38조 (권리행사의 방법 및 절차): 다른 법령에 정의된 용어 사용 (후보)"></i><i class="d-implicit" title="제39조 (손해배상책임): 다른 법령에 정의된 용어 사용 (후보)"></i><i class="d-implicit" title="제39조의2 (법정손해배상의 청구): 다른 법령에 정의된 용어 사용 (후보)"></i><i class="d-ext" title="제39조의3 (자료의 제출): 다른 법률을 명시적으로 인용"></i><i class="d-implicit" title="제39조의4 (비밀유지명령): 다른 법령에 정의된 용어 사용 (후보)"></i><i class="d-implicit" title="제39조의5 (비밀유지명령의 취소): 다른 법령에 정의된 용어 사용 (후보)"></i><i class="d-ext" title="제39조의6 (소송기록 열람 등의 청구 통지 등): 다른 법률을 명시적으로 인용"></i><i class="d-ext" title="제39조의7 (손해배상의 보장): 다른 법률을 명시적으로 인용"></i><i class="d-implicit" title="제40조 (설치 및 구성): 다른 법령에 정의된 용어 사용 (후보)"></i><i class="d-implicit" title="제41조 (위원의 신분보장): 다른 법령에 정의된 용어 사용 (후보)"></i><i class="d-implicit" title="제42조 (위원의 제척ㆍ기피ㆍ회피): 다른 법령에 정의된 용어 사용 (후보)"></i><i class="d-implicit" title="제43조 (조정의 신청 등): 다른 법령에 정의된 용어 사용 (후보)"></i><i class="d-self" title="제44조 (처리기간): 찾은 외부 의존 없음"></i><i class="d-deleg" title="제45조 (자료의 요청 및 사실조사 등): 하위법령·정관·고시 위임 또는 준용"></i><i class="d-implicit" title="제45조의2 (진술의 원용 제한): 다른 법령에 정의된 용어 사용 (후보)"></i><i class="d-implicit" title="제46조 (조정 전 합의 권고): 다른 법령에 정의된 용어 사용 (후보)"></i><i class="d-implicit" title="제47조 (분쟁의 조정): 다른 법령에 정의된 용어 사용 (후보)"></i><i class="d-implicit" title="제48조 (조정의 거부 및 중지): 다른 법령에 정의된 용어 사용 (후보)"></i><i class="d-implicit" title="제49조 (집단분쟁조정): 다른 법령에 정의된 용어 사용 (후보)"></i><i class="d-ext" title="제50조 (조정절차 등): 다른 법률을 명시적으로 인용"></i><i class="d-self" title="제50조의2 (개선의견의 통보): 찾은 외부 의존 없음"></i><i class="d-ext" title="제51조 (단체소송의 대상 등): 다른 법률을 명시적으로 인용"></i><i class="d-implicit" title="제52조 (전속관할): 다른 법령에 정의된 용어 사용 (후보)"></i><i class="d-self" title="제53조 (소송대리인의 선임): 찾은 외부 의존 없음"></i><i class="d-self" title="제54조 (소송허가신청): 찾은 외부 의존 없음"></i><i class="d-self" title="제55조 (소송허가요건 등): 찾은 외부 의존 없음"></i><i class="d-implicit" title="제56조 (확정판결의 효력): 다른 법령에 정의된 용어 사용 (후보)"></i><i class="d-ext" title="제57조 (「민사소송법」의 적용 등): 다른 법률을 명시적으로 인용"></i><i class="d-self" title="제58조 (적용의 일부 제외): 찾은 외부 의존 없음"></i><i class="d-self" title="제58조의2 (적용제외): 찾은 외부 의존 없음"></i><i class="d-self" title="제59조 (금지행위): 찾은 외부 의존 없음"></i><i class="d-self" title="제60조 (비밀유지 등): 찾은 외부 의존 없음"></i><i class="d-self" title="제61조 (의견제시 및 개선권고): 찾은 외부 의존 없음"></i><i class="d-ext" title="제62조 (침해 사실의 신고 등): 다른 법률을 명시적으로 인용"></i><i class="d-implicit" title="제63조 (자료제출 요구 및 검사): 다른 법령에 정의된 용어 사용 (후보)"></i><i class="d-deleg" title="제63조의2 (사전 실태점검): 하위법령·정관·고시 위임 또는 준용"></i><i class="d-self" title="제64조 (시정조치 등): 찾은 외부 의존 없음"></i><i class="d-implicit" title="제64조의2 (과징금의 부과): 다른 법령에 정의된 용어 사용 (후보)"></i><i class="d-implicit" title="제65조 (고발 및 징계권고): 다른 법령에 정의된 용어 사용 (후보)"></i><i class="d-deleg" title="제66조 (결과의 공표): 하위법령·정관·고시 위임 또는 준용"></i><i class="d-implicit" title="제67조 (연차보고): 다른 법령에 정의된 용어 사용 (후보)"></i><i class="d-implicit" title="제68조 (권한의 위임ㆍ위탁): 다른 법령에 정의된 용어 사용 (후보)"></i><i class="d-ext" title="제69조 (벌칙 적용 시의 공무원 의제): 다른 법률을 명시적으로 인용"></i><i class="d-implicit" title="제70조 (벌칙): 다른 법령에 정의된 용어 사용 (후보)"></i><i class="d-implicit" title="제71조 (벌칙): 다른 법령에 정의된 용어 사용 (후보)"></i><i class="d-implicit" title="제72조 (벌칙): 다른 법령에 정의된 용어 사용 (후보)"></i><i class="d-implicit" title="제73조 (벌칙): 다른 법령에 정의된 용어 사용 (후보)"></i><i class="d-implicit" title="제74조 (양벌규정): 다른 법령에 정의된 용어 사용 (후보)"></i><i class="d-self" title="제74조의2 (몰수ㆍ추징 등): 찾은 외부 의존 없음"></i><i class="d-implicit" title="제75조 (과태료): 다른 법령에 정의된 용어 사용 (후보)"></i><i class="d-self" title="제76조 (과태료에 관한 규정 적용의 특례): 찾은 외부 의존 없음"></i></div><div class="lx-dep-legend"><span><i class="d-ext"></i>다른 법률을 명시적으로 인용 <b>20</b></span><span><i class="d-implicit"></i>다른 법령에 정의된 용어 사용 (후보) <b>34</b></span><span><i class="d-deleg"></i>하위법령·정관·고시 위임 또는 준용 <b>35</b></span><span><i class="d-self"></i>찾은 외부 의존 없음 <b>40</b></span></div>
<ul class="lx-points">
<li>다른 법령 27건을 명시적으로 인용하지만 「민법」은 없습니다. 그런데 제39조 손해배상책임은 민법의 손해·과실 개념 위에 서 있고, 규칙은 민법 제393조(손해배상의 범위)를 후보로 냈습니다.</li>
<li>제7조의11, 제42조의 ‘친족’은 민법 제777조로 이어집니다. 제47조제5항의 ‘재판상 화해’는 규칙이 민법 제731조(화해)를 후보로 냈지만, 민사소송법의 재판상 화해 쪽이 더 가까워 보입니다. 또 제2조의 ‘가공’을 민법 제259조(첨부의 가공)와 잇는 후보는 틀린 연결입니다.</li>
<li>제2조의 ‘공공기관’은 국회·법원까지 포함하는데, 같은 말을 정의한 법령이 32건, 정의는 22가지입니다. 「공공기관의 운영에 관한 법률」의 공공기관과는 범위가 다릅니다.</li>
<li>준용 조문 5곳 가운데 제28조의11은 제28조의8·제28조의9를 준용하면서 “개인정보처리자”를 “개인정보를 이전받은 자”로 바꿔 읽게 합니다. 이런 치환은 Lean으로 옮길 때 따로 처리해야 합니다.</li>
</ul>
</div>
</div>
<p class="lx-cap">→ <a href="../docs/pipeline/graph/">2. 관계도</a> · <code>scripts/03g_implicit_terms.py</code> · <a href="../docs/lean/example/">예시 — 개인정보 보호법</a></p>
</section>

<section class="lx-section" id="graph">
<h2 class="lx-h2">참조 관계도</h2>
<p class="lx-sub">「법」 제N조, 같은 법, 이 법, 대통령령으로 정하는… 처럼 다른 조문을 가리키는 표현을 규칙으로 해석해 법령·조문·정의어의 관계도를 만듭니다.</p>
<div class="lx-kv">
<div><b>763,016</b><span>법령까지 해소된 참조 (97.7%)</span></div>
<div><b>109,669</b><span>위임 연결</span></div>
<div><b>48,622</b><span>별표·서식 연결</span></div>
<div><b>13,138</b><span>준용 연결</span></div>
<div><b>93,275</b><span>정의어 (본 정의·약칭·위임 보충)</span></div>
<div><b>588,108</b><span>정의어 사용</span></div>
</div>
<div class="lx-chart">
<h4>다른 법령에서 가장 많이 인용되는 법령 (상위 10)</h4>
<div class="lx-bar" title="자본시장과 금융투자업에 관한 법률 (Financial Investment Services and Capital Markets Act): 5,045"><span>자본시장과 금융투자업에 관한 법률</span><span class="lx-track"><span class="lx-fill" style="width:100.0%"></span></span><em>5,045</em></div>
<div class="lx-bar" title="조세특례제한법 (Restriction of Special Taxation Act): 4,090"><span>조세특례제한법</span><span class="lx-track"><span class="lx-fill" style="width:81.1%"></span></span><em>4,090</em></div>
<div class="lx-bar" title="형법 (Criminal Act): 3,698"><span>형법</span><span class="lx-track"><span class="lx-fill" style="width:73.3%"></span></span><em>3,698</em></div>
<div class="lx-bar" title="국토의 계획 및 이용에 관한 법률 (National Land Planning and Utilization Act): 3,607"><span>국토의 계획 및 이용에 관한 법률</span><span class="lx-track"><span class="lx-fill" style="width:71.5%"></span></span><em>3,607</em></div>
<div class="lx-bar" title="민법 (Civil Act): 3,494"><span>민법</span><span class="lx-track"><span class="lx-fill" style="width:69.3%"></span></span><em>3,494</em></div>
<div class="lx-bar" title="전자정부법 (Electronic Government Act): 3,377"><span>전자정부법</span><span class="lx-track"><span class="lx-fill" style="width:66.9%"></span></span><em>3,377</em></div>
<div class="lx-bar" title="소득세법 (Income Tax Act): 3,351"><span>소득세법</span><span class="lx-track"><span class="lx-fill" style="width:66.4%"></span></span><em>3,351</em></div>
<div class="lx-bar" title="건축법 (Building Act): 2,896"><span>건축법</span><span class="lx-track"><span class="lx-fill" style="width:57.4%"></span></span><em>2,896</em></div>
<div class="lx-bar" title="상법 (Commercial Act): 2,720"><span>상법</span><span class="lx-track"><span class="lx-fill" style="width:53.9%"></span></span><em>2,720</em></div>
<div class="lx-bar" title="고등교육법 (Higher Education Act): 2,474"><span>고등교육법</span><span class="lx-track"><span class="lx-fill" style="width:49.0%"></span></span><em>2,474</em></div>
<p class="lx-cap">출처: <code>analysis/hub_laws.csv</code> · 영문 명칭은 비공식 번역입니다. → <a href="../docs/pipeline/graph/">2. 관계도</a></p>
</div>
</section>

<section class="lx-section" id="cycles">
<h2 class="lx-h2">법령 2,290개가 하나의 순환에</h2>
<p class="lx-sub">법령 단위에서는 A의 어느 조문이 B를, B의 어느 조문이 A를 인용하기만 해도 순환이 됩니다. 그래서 법령 단위로는 Lean import 순서를 정할 수 없습니다. 조문이나 호 단위로 보면 순환은 훨씬 작습니다.</p>
<div class="lx-scale">
<div><span class="lx-orb" style="width:6.5rem;height:6.5rem"></span><b>2,290 법령</b><span>법령 단위 · 순환 SCC 20개 중 최대</span></div>
<div><span class="lx-orb" style="width:3.4rem;height:3.4rem"></span><b>6,536 조문</b><span>조 단위 · 최대 SCC (법령 619개에 걸침)</span></div>
<div><span class="lx-orb" style="width:1rem;height:1rem"></span><b>15 단위</b><span>항·호·목 단위 · 최대 SCC</span></div>
</div>
<p class="lx-cap">그래서 정의어(용어층)와 규범(규범층)을 나눠 Lean에 올립니다. 정의어 그래프의 순환은 61개이고, 가장 큰 것도 용어 8개입니다. → <a href="../docs/lean/#two-layer">Lean 설계</a> · <a href="../docs/pipeline/graph/#cycles">단위별 순환</a></p>
</section>

<section class="lx-section" id="consistency">
<h2 class="lx-h2">규칙만으로 찾은 정합성 문제</h2>
<p class="lx-sub">LLM 없이 관계도만으로 찾은 후보입니다. 오탐이 섞인 1차 추정치이므로 확정된 오류가 아니라 검토 목록으로 봐야 합니다.</p>
<div class="lx-grid3">
<div class="lx-card"><span class="lx-big">12,924</span><h3>깨진 참조</h3><p>삭제된 조문이나 없는 번호를 가리키는 참조. 개정 누락이나 입법 오류 후보.</p><p class="lx-file">broken_refs.csv</p></div>
<div class="lx-card"><span class="lx-big">3,137</span><h3>하위법령 없는 위임</h3><p>위임 문구가 있는 61,792개 조문 중 이를 인용하는 하위법령이 없는 것.</p><p class="lx-file">delegation_gaps.csv</p></div>
<div class="lx-card"><span class="lx-big">10,942</span><h3>근거 없는 하위법령 인용</h3><p>하위법령이 인용하지만 상위법 조문에 위임 문구가 없는 경우.</p><p class="lx-file">unanchored_subordinate.csv</p></div>
<div class="lx-card"><span class="lx-big">27,780</span><h3>벌칙 지도</h3><p>벌칙·과태료 조문 → 그 위반 대상 조문. Lean <code>Sanction</code> 의 기준 자료.</p><p class="lx-file">sanction_map.csv</p></div>
<div class="lx-card"><span class="lx-big">28,095</span><h3>제재 없는 의무</h3><p>의무·금지 문구가 있으나 가리키는 벌칙이 없는 법률 조문. 훈시규정인지 분류 대상.</p><p class="lx-file">unsanctioned_duties.csv</p></div>
<div class="lx-card"><span class="lx-big">331</span><h3>시행 전 개정</h3><p>기준일 이후 시행되는 개정. 버전 관리가 필요한 지점.</p><p class="lx-file">pending_changes.csv</p></div>
</div>
<p class="lx-cap">→ <a href="../docs/pipeline/analyses/">3. 정합성 분석</a> · <a href="../docs/pipeline/corpora/">행정규칙·자치법규·판례 교차 분석</a></p>
</section>

<section class="lx-section" id="terms">
<h2 class="lx-h2">같은 용어, 다른 정의</h2>
<p class="lx-sub">1,174개 용어가 법령마다 다르게 정의되어 있습니다. 그래서 Lean에서는 정의어를 항상 해당 법령의 이름공간 안에 둡니다.</p>
<div class="lx-split">
<div class="lx-card"><span class="lx-big">29</span><h3>「유족」의 서로 다른 정의</h3><p>32개 법령에 걸쳐</p></div>
<div class="lx-card"><span class="lx-big">22</span><h3>「공공기관」의 서로 다른 정의</h3><p>32개 법령에 걸쳐 · <code>Lawlean.L011357.«공공기관»</code></p></div>
</div>
</section>

<section class="lx-section" id="open-texture">
<h2 class="lx-h2">불확정 개념</h2>
<p class="lx-sub">“필요하다고 인정”, “지체 없이”, “정당한 사유”처럼 법이 뜻을 정하지 않은 말은 임의로 구체화하지 않고 Lean에서 <code>opaque</code>로 둡니다. 판례에서 나온 해석은 출처와 함께 따로 기록합니다.</p>
<div class="lx-chart">
<h4>불확정 개념이 나오는 조문 단위 수 (상위 10 / 19종)</h4>
<div class="lx-bar" title="필요하다고 인정 (deems necessary): 15,235"><span>필요하다고 인정</span><span class="lx-track"><span class="lx-fill lx-teal" style="width:100.0%"></span></span><em>15,235</em></div>
<div class="lx-bar" title="필요한 경우 (where necessary): 10,799"><span>필요한 경우</span><span class="lx-track"><span class="lx-fill lx-teal" style="width:70.9%"></span></span><em>10,799</em></div>
<div class="lx-bar" title="지체 없이 (without delay): 9,297"><span>지체 없이</span><span class="lx-track"><span class="lx-fill lx-teal" style="width:61.0%"></span></span><em>9,297</em></div>
<div class="lx-bar" title="정당한 사유 (justifiable grounds): 5,376"><span>정당한 사유</span><span class="lx-track"><span class="lx-fill lx-teal" style="width:35.3%"></span></span><em>5,376</em></div>
<div class="lx-bar" title="공익 (public interest): 4,293"><span>공익</span><span class="lx-track"><span class="lx-fill lx-teal" style="width:28.2%"></span></span><em>4,293</em></div>
<div class="lx-bar" title="부득이한 (unavoidable): 4,280"><span>부득이한</span><span class="lx-track"><span class="lx-fill lx-teal" style="width:28.1%"></span></span><em>4,280</em></div>
<div class="lx-bar" title="즉시 (immediately): 3,215"><span>즉시</span><span class="lx-track"><span class="lx-fill lx-teal" style="width:21.1%"></span></span><em>3,215</em></div>
<div class="lx-bar" title="중대한 (serious): 2,493"><span>중대한</span><span class="lx-track"><span class="lx-fill lx-teal" style="width:16.4%"></span></span><em>2,493</em></div>
<div class="lx-bar" title="상당한 (considerable): 2,315"><span>상당한</span><span class="lx-track"><span class="lx-fill lx-teal" style="width:15.2%"></span></span><em>2,315</em></div>
<div class="lx-bar" title="신의 (good faith): 1,825"><span>신의</span><span class="lx-track"><span class="lx-fill lx-teal" style="width:12.0%"></span></span><em>1,825</em></div>
<p class="lx-cap">출처: <code>analysis/open_texture.csv</code> → <a href="../docs/lean/open-texture/">불확정 개념과 판례</a></p>
</div>
</section>

<section class="lx-section" id="models">
<h2 class="lx-h2">모델 정확도</h2>
<p class="lx-sub">코드가 먼저 문장을 규범 단위로 나누고, 모델은 각 규범의 역할·성격·수범자·대상을 분류합니다. 정답지는 개인정보 보호법(48조), 같은 법 시행령(16조), 국가배상법(17조)의 조문 81개, 규범 455개입니다.</p>
<div class="lx-kv">
<div><b>81 / 455</b><span>정답지 조문 / 규범</span></div>
<div><b>9.6 건/분</b><span>qwen4 35B-A3B 로컬 실행, 동시 8</span></div>
<div><b>≈ 15 일</b><span>법령 전체 조문 1회 처리 추정</span></div>
</div>
<table class="lx-score">
<thead><tr><th>축</th><th>Claude Sonnet</th><th>Claude Haiku</th><th>qwen4 35B-A3B (로컬)</th></tr></thead>
<tbody>
<tr><td>역할 (role)</td><td><span class="lx-cell"><i style="width:3.12rem"></i>0.78</span></td><td><span class="lx-cell"><i style="width:3.00rem"></i>0.75</span></td><td><span class="lx-cell"><i style="width:3.08rem"></i>0.77</span></td></tr>
<tr><td>규범 성격 (kind)</td><td><span class="lx-cell"><i style="width:3.92rem"></i>0.98</span></td><td><span class="lx-cell"><i style="width:3.92rem"></i>0.98</span></td><td><span class="lx-cell"><i style="width:3.84rem"></i>0.96</span></td></tr>
<tr><td>수범자 분류</td><td><span class="lx-cell"><i style="width:3.72rem"></i>0.93</span></td><td><span class="lx-cell"><i style="width:3.56rem"></i>0.89</span></td><td><span class="lx-cell"><i style="width:3.08rem"></i>0.77</span></td></tr>
<tr><td>대상 분류</td><td><span class="lx-cell"><i style="width:2.44rem"></i>0.61</span></td><td><span class="lx-cell"><i style="width:2.48rem"></i>0.62</span></td><td><span class="lx-cell"><i style="width:2.16rem"></i>0.54</span></td></tr>
<tr><td>목적어 분류</td><td><span class="lx-cell"><i style="width:2.52rem"></i>0.63</span></td><td><span class="lx-cell"><i style="width:2.40rem"></i>0.60</span></td><td><span class="lx-cell"><i style="width:2.68rem"></i>0.67</span></td></tr>
<tr><td>참조 재현율</td><td>—</td><td>—</td><td><span class="lx-cell"><i style="width:3.68rem"></i>0.92</span></td></tr>
</tbody>
</table>
<p class="lx-cap">모델은 OpenAI 호환 API를 쓰는 다른 제공자나 직접 돌리는 로컬 모델로 바꿀 수 있고, 로컬 모델을 쓰면 비용을 크게 줄일 수 있습니다. 표의 값은 규범 단위 정확도입니다. 정답지 개정 시점이 조금씩 다른 2026-12-09~10 측정값이라 대략적 비교용입니다. 같은 조건에서 nemotron-3.5 30B는 역할 0.37, 수범자 분류 0.46, 참조 재현율 0.27로 qwen4에 크게 뒤졌습니다. → <a href="../docs/pipeline/bench/">LLM 속도와 정확도</a></p>
</section>

<section class="lx-section" id="lean">
<h2 class="lx-h2">Lean 형식화 현황</h2>
<p class="lx-sub">분류 항목만으로는 증명할 내용이 있는 Lean 코드가 나오지 않았습니다. 그래서 행위자·상대방·대상·내용을 변수로 다루는 기호 IR(sym)을 도입했습니다.</p>
<div class="lx-grid3">
<div class="lx-card"><span class="lx-big">777</span><h3>일회용 opaque 술어</h3><p>v3 정답지 규범 429개를 그대로 옮긴 결과. 문법상 맞지만 증명할 내용이 없음.</p></div>
<div class="lx-card"><span class="lx-big">25 / 343</span><h3>재사용된 술어 (qwen IR)</h3><p>qwen IR 80개 조문 → Norm 367개. 술어를 공유하지 않으면 규범끼리 연결되지 않음.</p></div>
<div class="lx-card"><span class="lx-big">✓ lake build</span><h3>기호 IR 예시 (개인정보 보호법)</h3><p>정의어·규범·벌칙·의제를 기계적으로 Lean으로 변환, 회귀 정리까지 Lean v4.36.0에서 빌드.</p></div>
</div>
<div class="lx-chart" style="margin-top:1rem">
<h4>규칙 우선 기호화 파이프라인 (진행 중)</h4>
<div class="lx-pipe"><span>08 term clusters</span> <b>→</b> <span>09 predicates</span> <b>→</b> <span class="on">10 decompose</span> <b>→</b> <span>11 term types</span> <b>→</b> <span>12 base vocab</span> <b>→</b> <span class="on">13 sym run</span> <b>→</b> <span>14 sym axes</span> <b>→</b> <span>15 sym merge</span></div>
<p class="lx-cap">지금은 복합문 분해(10)와 전체 코퍼스 기호 IR 실행(13)을 진행하고 있습니다. 결과가 나오면 이 페이지에 추가할 예정입니다. → <a href="../docs/lean/">Lean 설계</a> · <a href="../docs/roadmap/">로드맵</a></p>
</div>
</section>

<section class="lx-final">
<h2>모든 단계는 저장소에서 그대로 다시 실행할 수 있습니다.</h2>
<div class="lx-cta lx-center">
<a class="lx-btn lx-btn-primary" href="../docs/getting-started/">시작하기</a>
<a class="lx-btn" href="../docs/viewer/">뷰어로 둘러보기</a>
</div>
</section>
