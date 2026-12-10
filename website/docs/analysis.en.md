---
template: home.html
title: Analysis
description: "What rule-based analysis of the whole Korean statute corpus reveals: citation graph, cycles, consistency findings, open texture, and model accuracy."
hide: [navigation, toc, footer]
---

<section class="lx-hero">
<div class="lx-hero-in lx-one">
<div>
<p class="lx-eyebrow">Corpus analysis · snapshot 2026-12-09</p>
<h1 class="lx-title">5,786 Korean statutes,<br><span class="lx-grad">analysed by rule</span></h1>
<p class="lx-lede">Results of parsing, linking and checking the statute corpus with deterministic rules, before any Lean proof. Each figure names the script or CSV it comes from.</p>
<div class="lx-toc"><a href="#vanished">Vanished laws</a><a href="#cases">Two laws up close</a><a href="#graph">Citation graph</a><a href="#cycles">Cycles</a><a href="#consistency">Consistency</a><a href="#terms">Defined terms</a><a href="#open-texture">Open texture</a><a href="#models">Model accuracy</a><a href="#lean">Toward Lean</a></div>
<!-- DOI hidden until the dataset is uploaded -->
</div>
</div>
</section>

<section class="lx-strip">
<div><b>5,786</b><span>statutes</span></div>
<div><b>208,178</b><span>articles (조)</span></div>
<div><b>422,063</b><span>paragraphs (항)</span></div>
<div><b>502,817</b><span>subparagraphs (호)</span></div>
<div><b>0</b><span>parse errors</span></div>
</section>

<section class="lx-section" id="vanished">
<h2 class="lx-h2">Provisions that cite laws which no longer exist</h2>
<p class="lx-sub">Matching every law name against the corpus turns up current text (supplementary provisions excluded) that still cites repealed or renamed laws. Some citations name the old version explicitly, as with 「임대주택법」 and 「국토이용관리법」. Others, like 「문화재보호법」, just keep the old name.</p>
<div class="lx-case">
<div class="lx-case-text">
<p class="lx-tag">Example · 「문화재보호법」</p>
<h3>One name split into two Acts, linked by two supplementary clauses</h3>
<p>Act No. 19590 (promulgated 2023-08-08) turned 「문화재보호법」 into the Act on the Preservation and Utilization of Cultural Heritage, and natural monuments and scenic sites moved to the Act on Natural Heritage. The 3 Acts and 9 Enforcement Rules that still use the old name only reach a current provision through Article 10 of the first Act’s supplementary provisions or Article 9 of the second’s.</p>
<p>Article 2 of the Wildlife Protection and Management Act (“animals designated as natural monuments under Article 25 of 「문화재보호법」”) most likely goes through the Natural Heritage side, while Article 2 of the Fine Arts Promotion Act (“cultural heritage subject to 「문화재보호법」”) goes through the Cultural Heritage side. Which side applies depends on what the cited article was about, so rules alone can only propose candidates here.</p>
</div>
<div class="lx-case-side">
<div class="lx-cite"><b>Cultural Heritage Act, suppl. Art. 10</b><span>종전의 「문화재보호법」 또는 그 규정을 인용한 경우에 이 법 가운데 그에 해당하는 규정이 있으면 … 이 법의 해당 규정을 인용한 것으로 본다.</span></div>
<div class="lx-cite"><b>Natural Heritage Act, suppl. Art. 9</b><span>종전의 「문화재보호법」에 따른 천연기념물 또는 명승 … 을 인용한 경우 이 법 중 그에 해당하는 규정이 있는 때에는 …</span></div>
</div>
</div>
<table class="lx-score lx-van">
<thead><tr><th>Old name cited</th><th>What happened</th><th>Current law</th><th class="num">Citing laws (Acts)</th><th class="num">Version stated / citations</th></tr></thead>
<tbody>
<tr><td>「주식회사의 외부감사에 관한 법률」</td><td>renamed</td><td>주식회사 등의 외부감사에 관한 법률</td><td class='num'>21 (6)</td><td class='num'>0 / 27</td></tr>
<tr><td>「문화재보호법」</td><td>renamed and split</td><td>문화유산의 보존 및 활용에 관한 법률 · 자연유산의 보존 및 활용에 관한 법률</td><td class='num'>12 (3)</td><td class='num'>0 / 14</td></tr>
<tr><td>「임대주택법」</td><td>replaced</td><td>민간임대주택에 관한 특별법 · 공공주택 특별법</td><td class='num'>7 (2)</td><td class='num'>8 / 20</td></tr>
<tr><td>「항공법」</td><td>split into three</td><td>항공사업법 · 항공안전법 · 공항시설법</td><td class='num'>6 (1)</td><td class='num'>0 / 6</td></tr>
<tr><td>「사회보호법」</td><td>repealed</td><td>—</td><td class='num'>6 (5)</td><td class='num'>5 / 6</td></tr>
<tr><td>「저탄소 녹색성장 기본법」</td><td>replaced</td><td>기후위기 대응을 위한 탄소중립ㆍ녹색성장 기본법</td><td class='num'>3 (2)</td><td class='num'>0 / 6</td></tr>
<tr><td>「국토이용관리법」</td><td>replaced</td><td>국토의 계획 및 이용에 관한 법률</td><td class='num'>4 (2)</td><td class='num'>8 / 8</td></tr>
</tbody>
</table>
<p class="lx-cap">Current text, supplementary provisions excluded. “Version stated” counts only citations with a marker such as 종전의 (former) or 개정되기 전의 것 (as before amendment) right next to them. Later mentions covered by 이하 같다 (“the same applies below”) are not counted, which understates 「임대주택법」. Of the 7 laws citing 「임대주택법」, only Article 44-2 of the Enforcement Rule of the Restriction of Special Taxation Act gives no version. Source: <code>unresolved_names.json</code>, checked against the source text.</p>
</section>

<section class="lx-section" id="cases">
<h2 class="lx-h2">Two laws up close</h2>
<p class="lx-sub">To see whether a law can be read on its own, each article is marked by what it needs from outside. One square is one article; hover for its number and title. Terms defined elsewhere are machine-found candidates and include some wrong matches.</p>
<div class="lx-split">
<div class="lx-chart">
<h4>공익법인의 설립ㆍ운영에 관한 법률 (Public Interest Corporations Act, 20 articles)</h4>
<div class="lx-dep"><i class="d-ext" title="제1조 (목적): Cites another Act explicitly"></i><i class="d-self" title="제2조 (적용 범위): No outside dependency found"></i><i class="d-implicit" title="제3조 (정관의 준칙 등): Uses a term defined elsewhere (candidate)"></i><i class="d-ext" title="제4조 (설립허가 기준): Cites another Act explicitly"></i><i class="d-implicit" title="제5조 (임원 등): Uses a term defined elsewhere (candidate)"></i><i class="d-implicit" title="제6조 (이사회): Uses a term defined elsewhere (candidate)"></i><i class="d-implicit" title="제7조 (이사회의 기능): Uses a term defined elsewhere (candidate)"></i><i class="d-implicit" title="제8조 (이사회의 소집): Uses a term defined elsewhere (candidate)"></i><i class="d-implicit" title="제9조 (의결정족수 등): Uses a term defined elsewhere (candidate)"></i><i class="d-implicit" title="제10조 (감사의 직무): Uses a term defined elsewhere (candidate)"></i><i class="d-ext" title="제11조 (재산): Cites another Act explicitly"></i><i class="d-deleg" title="제12조 (예산 및 결산 등): Delegates to a decree, 정관 or notice, or applies mutatis mutandis"></i><i class="d-implicit" title="제13조 (잔여재산의 귀속): Uses a term defined elsewhere (candidate)"></i><i class="d-implicit" title="제14조 (감독): Uses a term defined elsewhere (candidate)"></i><i class="d-ext" title="제15조 (조세 감면 등): Cites another Act explicitly"></i><i class="d-self" title="제16조 (설립허가의 취소): No outside dependency found"></i><i class="d-implicit" title="제16조의2 (청문): Uses a term defined elsewhere (candidate)"></i><i class="d-implicit" title="제17조 (감사 등): Uses a term defined elsewhere (candidate)"></i><i class="d-deleg" title="제18조 (권한의 위임): Delegates to a decree, 정관 or notice, or applies mutatis mutandis"></i><i class="d-implicit" title="제19조 (벌칙): Uses a term defined elsewhere (candidate)"></i></div><div class="lx-dep-legend"><span><i class="d-ext"></i>Cites another Act explicitly <b>4</b></span><span><i class="d-implicit"></i>Uses a term defined elsewhere (candidate) <b>12</b></span><span><i class="d-deleg"></i>Delegates to a decree, 정관 or notice, or applies mutatis mutandis <b>2</b></span><span><i class="d-self"></i>No outside dependency found <b>2</b></span></div>
<ul class="lx-points">
<li>Article 1 says the Act supplements “the provisions of the Civil Act on the establishment and operation of corporations”, so the Civil Act’s whole chapter on corporations sits underneath without an article number. Only Article 4(1) cites a specific Civil Act article (Art. 32).</li>
<li>이사 and 감사 (directors and auditors; Civil Act Arts. 57, 66), grounds for dissolution (Art. 77), incorporated associations and foundations, and adults under guardianship appear without definitions. The rules found Civil Act candidates for 8 terms.</li>
<li>“공익법인” is defined narrowly in Article 2, but “공익법인등” in Article 16 of the Inheritance and Gift Tax Act includes religious work. A religious body can count as 공익법인등 for tax purposes without being a 공익법인 under this Act.</li>
<li>13 delegations go to the Enforcement Decree and 5 to the corporation’s own articles of association (정관), so some rules can only be read together with each corporation’s own charter. 110 laws cite this Act.</li>
</ul>
</div>
<div class="lx-chart">
<h4>개인정보 보호법 (Personal Information Protection Act, 129 articles)</h4>
<div class="lx-dep"><i class="d-self" title="제1조 (목적): No outside dependency found"></i><i class="d-ext" title="제2조 (정의): Cites another Act explicitly"></i><i class="d-self" title="제3조 (개인정보 보호 원칙): No outside dependency found"></i><i class="d-self" title="제4조 (정보주체의 권리): No outside dependency found"></i><i class="d-self" title="제5조 (국가 등의 책무): No outside dependency found"></i><i class="d-self" title="제6조 (다른 법률과의 관계): No outside dependency found"></i><i class="d-ext" title="제7조 (개인정보 보호위원회): Cites another Act explicitly"></i><i class="d-ext" title="제7조의2 (보호위원회의 구성 등): Cites another Act explicitly"></i><i class="d-self" title="제7조의3 (위원장): No outside dependency found"></i><i class="d-self" title="제7조의4 (위원의 임기): No outside dependency found"></i><i class="d-self" title="제7조의5 (위원의 신분보장): No outside dependency found"></i><i class="d-deleg" title="제7조의6 (겸직금지 등): Delegates to a decree, 정관 or notice, or applies mutatis mutandis"></i><i class="d-ext" title="제7조의7 (결격사유): Cites another Act explicitly"></i><i class="d-self" title="제7조의8 (보호위원회의 소관 사무): No outside dependency found"></i><i class="d-self" title="제7조의9 (보호위원회의 심의ㆍ의결 사항 등): No outside dependency found"></i><i class="d-self" title="제7조의10 (회의): No outside dependency found"></i><i class="d-implicit" title="제7조의11 (위원의 제척ㆍ기피ㆍ회피): Uses a term defined elsewhere (candidate)"></i><i class="d-self" title="제7조의12 (소위원회): No outside dependency found"></i><i class="d-deleg" title="제7조의13 (사무처): Delegates to a decree, 정관 or notice, or applies mutatis mutandis"></i><i class="d-self" title="제7조의14 (운영 등): No outside dependency found"></i><i class="d-deleg" title="제8조의2 (개인정보 침해요인 평가): Delegates to a decree, 정관 or notice, or applies mutatis mutandis"></i><i class="d-self" title="제9조 (기본계획): No outside dependency found"></i><i class="d-deleg" title="제10조 (시행계획): Delegates to a decree, 정관 or notice, or applies mutatis mutandis"></i><i class="d-deleg" title="제11조 (자료제출 요구 등): Delegates to a decree, 정관 or notice, or applies mutatis mutandis"></i><i class="d-deleg" title="제11조의2 (개인정보 보호수준 평가): Delegates to a decree, 정관 or notice, or applies mutatis mutandis"></i><i class="d-self" title="제12조 (개인정보 보호지침): No outside dependency found"></i><i class="d-self" title="제13조 (자율규제의 촉진 및 지원): No outside dependency found"></i><i class="d-self" title="제13조의2 (개인정보 보호의 날): No outside dependency found"></i><i class="d-self" title="제14조 (국제협력): No outside dependency found"></i><i class="d-deleg" title="제15조 (개인정보의 수집ㆍ이용): Delegates to a decree, 정관 or notice, or applies mutatis mutandis"></i><i class="d-self" title="제16조 (개인정보의 수집 제한): No outside dependency found"></i><i class="d-deleg" title="제17조 (개인정보의 제공): Delegates to a decree, 정관 or notice, or applies mutatis mutandis"></i><i class="d-deleg" title="제18조 (개인정보의 목적 외 이용ㆍ제공 제한): Delegates to a decree, 정관 or notice, or applies mutatis mutandis"></i><i class="d-self" title="제19조 (개인정보를 제공받은 자의 이용ㆍ제공 제한): No outside dependency found"></i><i class="d-deleg" title="제20조 (정보주체 이외로부터 수집한 개인정보의 수집 출처 등 통지): Delegates to a decree, 정관 or notice, or applies mutatis mutandis"></i><i class="d-deleg" title="제20조의2 (개인정보 이용ㆍ제공 내역의 통지): Delegates to a decree, 정관 or notice, or applies mutatis mutandis"></i><i class="d-deleg" title="제21조 (개인정보의 파기): Delegates to a decree, 정관 or notice, or applies mutatis mutandis"></i><i class="d-ext" title="제22조 (동의를 받는 방법): Cites another Act explicitly"></i><i class="d-implicit" title="제22조의2 (아동의 개인정보 보호): Uses a term defined elsewhere (candidate)"></i><i class="d-deleg" title="제23조 (민감정보의 처리 제한): Delegates to a decree, 정관 or notice, or applies mutatis mutandis"></i><i class="d-deleg" title="제24조 (고유식별정보의 처리 제한): Delegates to a decree, 정관 or notice, or applies mutatis mutandis"></i><i class="d-deleg" title="제24조의2 (주민등록번호 처리의 제한): Delegates to a decree, 정관 or notice, or applies mutatis mutandis"></i><i class="d-ext" title="제25조 (고정형 영상정보처리기기의 설치ㆍ운영 제한): Cites another Act explicitly"></i><i class="d-deleg" title="제25조의2 (이동형 영상정보처리기기의 운영 제한): Delegates to a decree, 정관 or notice, or applies mutatis mutandis"></i><i class="d-deleg" title="제26조 (업무위탁에 따른 개인정보의 처리 제한): Delegates to a decree, 정관 or notice, or applies mutatis mutandis"></i><i class="d-implicit" title="제27조 (영업양도 등에 따른 개인정보의 이전 제한): Uses a term defined elsewhere (candidate)"></i><i class="d-self" title="제28조 (개인정보취급자에 대한 감독): No outside dependency found"></i><i class="d-self" title="제28조의2 (가명정보의 처리 등): No outside dependency found"></i><i class="d-deleg" title="제28조의3 (가명정보의 결합 제한): Delegates to a decree, 정관 or notice, or applies mutatis mutandis"></i><i class="d-deleg" title="제28조의4 (가명정보에 대한 안전조치의무 등): Delegates to a decree, 정관 or notice, or applies mutatis mutandis"></i><i class="d-self" title="제28조의5 (가명정보 처리 시 금지의무 등): No outside dependency found"></i><i class="d-self" title="제28조의7 (적용범위): No outside dependency found"></i><i class="d-implicit" title="제28조의8 (개인정보의 국외 이전): Uses a term defined elsewhere (candidate)"></i><i class="d-deleg" title="제28조의9 (개인정보의 국외 이전 중지 명령): Delegates to a decree, 정관 or notice, or applies mutatis mutandis"></i><i class="d-self" title="제28조의10 (상호주의): No outside dependency found"></i><i class="d-deleg" title="제28조의11 (준용규정): Delegates to a decree, 정관 or notice, or applies mutatis mutandis"></i><i class="d-deleg" title="제28조의12 (인공지능기술 개발을 위한 개인정보의 이용): Delegates to a decree, 정관 or notice, or applies mutatis mutandis"></i><i class="d-deleg" title="제28조의13 (인공지능기술 개발을 위한 개인정보 처리에 대한 관리ㆍ감독): Delegates to a decree, 정관 or notice, or applies mutatis mutandis"></i><i class="d-deleg" title="제28조의14 (인공지능기술 개발을 위한 개인정보 처리 제한): Delegates to a decree, 정관 or notice, or applies mutatis mutandis"></i><i class="d-self" title="제28조의15 (이용 특례에 따른 적용의 일부 제외): No outside dependency found"></i><i class="d-deleg" title="제29조 (안전조치의무): Delegates to a decree, 정관 or notice, or applies mutatis mutandis"></i><i class="d-deleg" title="제30조 (개인정보 처리방침의 수립 및 공개): Delegates to a decree, 정관 or notice, or applies mutatis mutandis"></i><i class="d-deleg" title="제30조의2 (개인정보 처리방침의 평가 및 개선권고): Delegates to a decree, 정관 or notice, or applies mutatis mutandis"></i><i class="d-self" title="제30조의3 (사업주 또는 대표자의 책임): No outside dependency found"></i><i class="d-implicit" title="제31조 (개인정보 보호책임자의 지정 등): Uses a term defined elsewhere (candidate)"></i><i class="d-implicit" title="제31조의2 (국내대리인의 지정): Uses a term defined elsewhere (candidate)"></i><i class="d-ext" title="제32조 (개인정보파일의 등록 및 공개): Cites another Act explicitly"></i><i class="d-deleg" title="제32조의2 (개인정보 보호 인증): Delegates to a decree, 정관 or notice, or applies mutatis mutandis"></i><i class="d-ext" title="제33조 (개인정보 영향평가): Cites another Act explicitly"></i><i class="d-deleg" title="제34조 (개인정보 유출등의 통지ㆍ신고): Delegates to a decree, 정관 or notice, or applies mutatis mutandis"></i><i class="d-implicit" title="제34조의2 (노출된 개인정보의 삭제ㆍ차단): Uses a term defined elsewhere (candidate)"></i><i class="d-ext" title="제35조 (개인정보의 열람): Cites another Act explicitly"></i><i class="d-ext" title="제35조의2 (개인정보의 전송 요구): Cites another Act explicitly"></i><i class="d-ext" title="제35조의3 (개인정보관리 전문기관): Cites another Act explicitly"></i><i class="d-deleg" title="제35조의4 (개인정보 전송 관리 및 지원): Delegates to a decree, 정관 or notice, or applies mutatis mutandis"></i><i class="d-deleg" title="제36조 (개인정보의 정정ㆍ삭제): Delegates to a decree, 정관 or notice, or applies mutatis mutandis"></i><i class="d-deleg" title="제37조 (개인정보의 처리정지 등): Delegates to a decree, 정관 or notice, or applies mutatis mutandis"></i><i class="d-ext" title="제37조의2 (자동화된 결정에 대한 정보주체의 권리 등): Cites another Act explicitly"></i><i class="d-implicit" title="제38조 (권리행사의 방법 및 절차): Uses a term defined elsewhere (candidate)"></i><i class="d-implicit" title="제39조 (손해배상책임): Uses a term defined elsewhere (candidate)"></i><i class="d-implicit" title="제39조의2 (법정손해배상의 청구): Uses a term defined elsewhere (candidate)"></i><i class="d-ext" title="제39조의3 (자료의 제출): Cites another Act explicitly"></i><i class="d-implicit" title="제39조의4 (비밀유지명령): Uses a term defined elsewhere (candidate)"></i><i class="d-implicit" title="제39조의5 (비밀유지명령의 취소): Uses a term defined elsewhere (candidate)"></i><i class="d-ext" title="제39조의6 (소송기록 열람 등의 청구 통지 등): Cites another Act explicitly"></i><i class="d-ext" title="제39조의7 (손해배상의 보장): Cites another Act explicitly"></i><i class="d-implicit" title="제40조 (설치 및 구성): Uses a term defined elsewhere (candidate)"></i><i class="d-implicit" title="제41조 (위원의 신분보장): Uses a term defined elsewhere (candidate)"></i><i class="d-implicit" title="제42조 (위원의 제척ㆍ기피ㆍ회피): Uses a term defined elsewhere (candidate)"></i><i class="d-implicit" title="제43조 (조정의 신청 등): Uses a term defined elsewhere (candidate)"></i><i class="d-self" title="제44조 (처리기간): No outside dependency found"></i><i class="d-deleg" title="제45조 (자료의 요청 및 사실조사 등): Delegates to a decree, 정관 or notice, or applies mutatis mutandis"></i><i class="d-implicit" title="제45조의2 (진술의 원용 제한): Uses a term defined elsewhere (candidate)"></i><i class="d-implicit" title="제46조 (조정 전 합의 권고): Uses a term defined elsewhere (candidate)"></i><i class="d-implicit" title="제47조 (분쟁의 조정): Uses a term defined elsewhere (candidate)"></i><i class="d-implicit" title="제48조 (조정의 거부 및 중지): Uses a term defined elsewhere (candidate)"></i><i class="d-implicit" title="제49조 (집단분쟁조정): Uses a term defined elsewhere (candidate)"></i><i class="d-ext" title="제50조 (조정절차 등): Cites another Act explicitly"></i><i class="d-self" title="제50조의2 (개선의견의 통보): No outside dependency found"></i><i class="d-ext" title="제51조 (단체소송의 대상 등): Cites another Act explicitly"></i><i class="d-implicit" title="제52조 (전속관할): Uses a term defined elsewhere (candidate)"></i><i class="d-self" title="제53조 (소송대리인의 선임): No outside dependency found"></i><i class="d-self" title="제54조 (소송허가신청): No outside dependency found"></i><i class="d-self" title="제55조 (소송허가요건 등): No outside dependency found"></i><i class="d-implicit" title="제56조 (확정판결의 효력): Uses a term defined elsewhere (candidate)"></i><i class="d-ext" title="제57조 (「민사소송법」의 적용 등): Cites another Act explicitly"></i><i class="d-self" title="제58조 (적용의 일부 제외): No outside dependency found"></i><i class="d-self" title="제58조의2 (적용제외): No outside dependency found"></i><i class="d-self" title="제59조 (금지행위): No outside dependency found"></i><i class="d-self" title="제60조 (비밀유지 등): No outside dependency found"></i><i class="d-self" title="제61조 (의견제시 및 개선권고): No outside dependency found"></i><i class="d-ext" title="제62조 (침해 사실의 신고 등): Cites another Act explicitly"></i><i class="d-implicit" title="제63조 (자료제출 요구 및 검사): Uses a term defined elsewhere (candidate)"></i><i class="d-deleg" title="제63조의2 (사전 실태점검): Delegates to a decree, 정관 or notice, or applies mutatis mutandis"></i><i class="d-self" title="제64조 (시정조치 등): No outside dependency found"></i><i class="d-implicit" title="제64조의2 (과징금의 부과): Uses a term defined elsewhere (candidate)"></i><i class="d-implicit" title="제65조 (고발 및 징계권고): Uses a term defined elsewhere (candidate)"></i><i class="d-deleg" title="제66조 (결과의 공표): Delegates to a decree, 정관 or notice, or applies mutatis mutandis"></i><i class="d-implicit" title="제67조 (연차보고): Uses a term defined elsewhere (candidate)"></i><i class="d-implicit" title="제68조 (권한의 위임ㆍ위탁): Uses a term defined elsewhere (candidate)"></i><i class="d-ext" title="제69조 (벌칙 적용 시의 공무원 의제): Cites another Act explicitly"></i><i class="d-implicit" title="제70조 (벌칙): Uses a term defined elsewhere (candidate)"></i><i class="d-implicit" title="제71조 (벌칙): Uses a term defined elsewhere (candidate)"></i><i class="d-implicit" title="제72조 (벌칙): Uses a term defined elsewhere (candidate)"></i><i class="d-implicit" title="제73조 (벌칙): Uses a term defined elsewhere (candidate)"></i><i class="d-implicit" title="제74조 (양벌규정): Uses a term defined elsewhere (candidate)"></i><i class="d-self" title="제74조의2 (몰수ㆍ추징 등): No outside dependency found"></i><i class="d-implicit" title="제75조 (과태료): Uses a term defined elsewhere (candidate)"></i><i class="d-self" title="제76조 (과태료에 관한 규정 적용의 특례): No outside dependency found"></i></div><div class="lx-dep-legend"><span><i class="d-ext"></i>Cites another Act explicitly <b>20</b></span><span><i class="d-implicit"></i>Uses a term defined elsewhere (candidate) <b>34</b></span><span><i class="d-deleg"></i>Delegates to a decree, 정관 or notice, or applies mutatis mutandis <b>35</b></span><span><i class="d-self"></i>No outside dependency found <b>40</b></span></div>
<ul class="lx-points">
<li>It cites 27 other laws explicitly, but never 「민법」. Article 39 (liability for damages) still rests on the Civil Act’s concepts of damage and fault; the rules proposed Civil Act Article 393 (scope of damages) as a candidate.</li>
<li>친족 (relatives) in Articles 7-11 and 42 leads to Civil Act Article 777. For “judicial settlement” in Article 47(5) the rules proposed Civil Act Article 731 (settlement), though the Civil Procedure Act looks like the closer match. The candidate linking 가공 (processing) in Article 2 to Civil Act Article 259 (processing of movables) is a false match.</li>
<li>“공공기관” (public institution) in Article 2 includes the National Assembly and the courts. 32 laws define the same word, in 22 different ways, and the Public Institutions Act uses a different scope.</li>
<li>Of 5 mutatis mutandis provisions, Article 28-11 applies Articles 28-8 and 28-9 while reading “personal information controller” as “the recipient of the transferred information”. Substitutions like this need separate handling in Lean.</li>
</ul>
</div>
</div>
<p class="lx-cap">→ <a href="../docs/pipeline/graph/">2. Reference graph</a> · <code>scripts/03g_implicit_terms.py</code> · <a href="../docs/lean/example/">Example — Personal Information Protection Act</a></p>
</section>

<section class="lx-section" id="graph">
<h2 class="lx-h2">The citation graph</h2>
<p class="lx-sub">Expressions that point to other provisions (「Act」 Article N, “the same Act”, “this Act”, “as prescribed by Presidential Decree”) are resolved by rules into one graph of laws, articles and defined terms.</p>
<div class="lx-kv">
<div><b>763,016</b><span>references resolved to a law (97.7%)</span></div>
<div><b>109,669</b><span>delegation edges</span></div>
<div><b>48,622</b><span>annex / form edges</span></div>
<div><b>13,138</b><span>mutatis mutandis edges</span></div>
<div><b>93,275</b><span>defined terms (main, abbreviation, delegated)</span></div>
<div><b>588,108</b><span>defined-term uses</span></div>
</div>
<div class="lx-chart">
<h4>Most-cited laws, by citations from other laws (top 10)</h4>
<div class="lx-bar" title="자본시장과 금융투자업에 관한 법률 (Financial Investment Services and Capital Markets Act): 5,045"><span>Financial Investment Services and Capital Markets Act</span><span class="lx-track"><span class="lx-fill" style="width:100.0%"></span></span><em>5,045</em></div>
<div class="lx-bar" title="조세특례제한법 (Restriction of Special Taxation Act): 4,090"><span>Restriction of Special Taxation Act</span><span class="lx-track"><span class="lx-fill" style="width:81.1%"></span></span><em>4,090</em></div>
<div class="lx-bar" title="형법 (Criminal Act): 3,698"><span>Criminal Act</span><span class="lx-track"><span class="lx-fill" style="width:73.3%"></span></span><em>3,698</em></div>
<div class="lx-bar" title="국토의 계획 및 이용에 관한 법률 (National Land Planning and Utilization Act): 3,607"><span>National Land Planning and Utilization Act</span><span class="lx-track"><span class="lx-fill" style="width:71.5%"></span></span><em>3,607</em></div>
<div class="lx-bar" title="민법 (Civil Act): 3,494"><span>Civil Act</span><span class="lx-track"><span class="lx-fill" style="width:69.3%"></span></span><em>3,494</em></div>
<div class="lx-bar" title="전자정부법 (Electronic Government Act): 3,377"><span>Electronic Government Act</span><span class="lx-track"><span class="lx-fill" style="width:66.9%"></span></span><em>3,377</em></div>
<div class="lx-bar" title="소득세법 (Income Tax Act): 3,351"><span>Income Tax Act</span><span class="lx-track"><span class="lx-fill" style="width:66.4%"></span></span><em>3,351</em></div>
<div class="lx-bar" title="건축법 (Building Act): 2,896"><span>Building Act</span><span class="lx-track"><span class="lx-fill" style="width:57.4%"></span></span><em>2,896</em></div>
<div class="lx-bar" title="상법 (Commercial Act): 2,720"><span>Commercial Act</span><span class="lx-track"><span class="lx-fill" style="width:53.9%"></span></span><em>2,720</em></div>
<div class="lx-bar" title="고등교육법 (Higher Education Act): 2,474"><span>Higher Education Act</span><span class="lx-track"><span class="lx-fill" style="width:49.0%"></span></span><em>2,474</em></div>
<p class="lx-cap">Source: <code>analysis/hub_laws.csv</code> · English titles are informal glosses; hover for the Korean title. → <a href="../docs/pipeline/graph/">2. Reference graph</a></p>
</div>
</section>

<section class="lx-section" id="cycles">
<h2 class="lx-h2">One loop of 2,290 laws</h2>
<p class="lx-sub">At law level, a cycle appears as soon as some article of A cites some article of B and back, so there is no Lean import order by law. At article and clause level the cycles are much smaller.</p>
<div class="lx-scale">
<div><span class="lx-orb" style="width:6.5rem;height:6.5rem"></span><b>2,290 laws</b><span>law graph · largest of 20 cyclic SCCs</span></div>
<div><span class="lx-orb" style="width:3.4rem;height:3.4rem"></span><b>6,536 articles</b><span>article graph · largest SCC (across 619 laws)</span></div>
<div><span class="lx-orb" style="width:1rem;height:1rem"></span><b>15 units</b><span>clause graph · largest SCC</span></div>
</div>
<p class="lx-cap">That is why vocabulary and norms are separate Lean layers. The defined-term graph has only 61 cycles, the largest of 8 terms. → <a href="../docs/lean/#two-layer">Lean design</a> · <a href="../docs/pipeline/graph/#cycles">Cycles by granularity</a></p>
</section>

<section class="lx-section" id="consistency">
<h2 class="lx-h2">Consistency problems found by rules alone</h2>
<p class="lx-sub">Candidates found from the graph alone, with no LLM. They are first-pass estimates and include false positives, so treat them as review lists rather than findings.</p>
<div class="lx-grid3">
<div class="lx-card"><span class="lx-big">12,924</span><h3>Broken references</h3><p>Citations of deleted or non-existent articles: candidates for missed amendments or drafting errors.</p><p class="lx-file">broken_refs.csv</p></div>
<div class="lx-card"><span class="lx-big">3,137</span><h3>Delegation gaps</h3><p>Of 61,792 delegating articles, those that no subordinate law cites.</p><p class="lx-file">delegation_gaps.csv</p></div>
<div class="lx-card"><span class="lx-big">10,942</span><h3>Unanchored subordinate law</h3><p>Parent articles cited by a subordinate law but carrying no delegation wording.</p><p class="lx-file">unanchored_subordinate.csv</p></div>
<div class="lx-card"><span class="lx-big">27,780</span><h3>Sanction map</h3><p>Penalty and fine articles linked to the duties they punish: ground truth for Lean <code>Sanction</code>.</p><p class="lx-file">sanction_map.csv</p></div>
<div class="lx-card"><span class="lx-big">28,095</span><h3>Unsanctioned duties</h3><p>Duty or prohibition wording in Acts with no sanction pointing at it: hortatory or binding?</p><p class="lx-file">unsanctioned_duties.csv</p></div>
<div class="lx-card"><span class="lx-big">331</span><h3>Pending amendments</h3><p>Amendments taking effect after the snapshot date: where versioning is needed.</p><p class="lx-file">pending_changes.csv</p></div>
</div>
<p class="lx-cap">→ <a href="../docs/pipeline/analyses/">3. Consistency analyses</a> · <a href="../docs/pipeline/corpora/">Cross-corpus analyses (rules, ordinances, case law)</a></p>
</section>

<section class="lx-section" id="terms">
<h2 class="lx-h2">Same term, different definitions</h2>
<p class="lx-sub">1,174 terms are defined differently in different laws, so in Lean every defined term sits inside its own law’s namespace.</p>
<div class="lx-split">
<div class="lx-card"><span class="lx-big">29</span><h3>definitions of 「유족」 (bereaved family)</h3><p>across 32 laws</p></div>
<div class="lx-card"><span class="lx-big">22</span><h3>definitions of 「공공기관」 (public institution)</h3><p>across 32 laws · <code>Lawlean.L011357.«공공기관»</code></p></div>
</div>
</section>

<section class="lx-section" id="open-texture">
<h2 class="lx-h2">Open texture</h2>
<p class="lx-sub">Phrases the law never defines (“deems necessary”, “without delay”, “justifiable grounds”) are not given a concrete meaning. They stay <code>opaque</code> in Lean, and interpretations taken from court decisions are recorded separately with their source.</p>
<div class="lx-chart">
<h4>Units containing each open-textured phrase (top 10 of 19)</h4>
<div class="lx-bar" title="필요하다고 인정 (deems necessary): 15,235"><span>deems necessary</span><span class="lx-track"><span class="lx-fill lx-teal" style="width:100.0%"></span></span><em>15,235</em></div>
<div class="lx-bar" title="필요한 경우 (where necessary): 10,799"><span>where necessary</span><span class="lx-track"><span class="lx-fill lx-teal" style="width:70.9%"></span></span><em>10,799</em></div>
<div class="lx-bar" title="지체 없이 (without delay): 9,297"><span>without delay</span><span class="lx-track"><span class="lx-fill lx-teal" style="width:61.0%"></span></span><em>9,297</em></div>
<div class="lx-bar" title="정당한 사유 (justifiable grounds): 5,376"><span>justifiable grounds</span><span class="lx-track"><span class="lx-fill lx-teal" style="width:35.3%"></span></span><em>5,376</em></div>
<div class="lx-bar" title="공익 (public interest): 4,293"><span>public interest</span><span class="lx-track"><span class="lx-fill lx-teal" style="width:28.2%"></span></span><em>4,293</em></div>
<div class="lx-bar" title="부득이한 (unavoidable): 4,280"><span>unavoidable</span><span class="lx-track"><span class="lx-fill lx-teal" style="width:28.1%"></span></span><em>4,280</em></div>
<div class="lx-bar" title="즉시 (immediately): 3,215"><span>immediately</span><span class="lx-track"><span class="lx-fill lx-teal" style="width:21.1%"></span></span><em>3,215</em></div>
<div class="lx-bar" title="중대한 (serious): 2,493"><span>serious</span><span class="lx-track"><span class="lx-fill lx-teal" style="width:16.4%"></span></span><em>2,493</em></div>
<div class="lx-bar" title="상당한 (considerable): 2,315"><span>considerable</span><span class="lx-track"><span class="lx-fill lx-teal" style="width:15.2%"></span></span><em>2,315</em></div>
<div class="lx-bar" title="신의 (good faith): 1,825"><span>good faith</span><span class="lx-track"><span class="lx-fill lx-teal" style="width:12.0%"></span></span><em>1,825</em></div>
<p class="lx-cap">Source: <code>analysis/open_texture.csv</code> → <a href="../docs/lean/open-texture/">Open texture & case law</a></p>
</div>
</section>

<section class="lx-section" id="models">
<h2 class="lx-h2">Model accuracy</h2>
<p class="lx-sub">Code first splits each sentence into norm slots; the model then classifies each norm’s role, kind, addressee and object. The gold set: 81 articles and 455 norms from the Personal Information Protection Act (48), its Enforcement Decree (16) and the State Compensation Act (17).</p>
<div class="lx-kv">
<div><b>81 / 455</b><span>gold articles / norms</span></div>
<div><b>9.6 req/min</b><span>qwen4 35B-A3B run locally, 8 workers</span></div>
<div><b>≈ 15 days</b><span>estimated for one pass over all articles</span></div>
</div>
<table class="lx-score">
<thead><tr><th>Axis</th><th>Claude Sonnet</th><th>Claude Haiku</th><th>qwen4 35B-A3B (local)</th></tr></thead>
<tbody>
<tr><td>role</td><td><span class="lx-cell"><i style="width:3.12rem"></i>0.78</span></td><td><span class="lx-cell"><i style="width:3.00rem"></i>0.75</span></td><td><span class="lx-cell"><i style="width:3.08rem"></i>0.77</span></td></tr>
<tr><td>kind</td><td><span class="lx-cell"><i style="width:3.92rem"></i>0.98</span></td><td><span class="lx-cell"><i style="width:3.92rem"></i>0.98</span></td><td><span class="lx-cell"><i style="width:3.84rem"></i>0.96</span></td></tr>
<tr><td>addressee class</td><td><span class="lx-cell"><i style="width:3.72rem"></i>0.93</span></td><td><span class="lx-cell"><i style="width:3.56rem"></i>0.89</span></td><td><span class="lx-cell"><i style="width:3.08rem"></i>0.77</span></td></tr>
<tr><td>object class</td><td><span class="lx-cell"><i style="width:2.44rem"></i>0.61</span></td><td><span class="lx-cell"><i style="width:2.48rem"></i>0.62</span></td><td><span class="lx-cell"><i style="width:2.16rem"></i>0.54</span></td></tr>
<tr><td>target class</td><td><span class="lx-cell"><i style="width:2.52rem"></i>0.63</span></td><td><span class="lx-cell"><i style="width:2.40rem"></i>0.60</span></td><td><span class="lx-cell"><i style="width:2.68rem"></i>0.67</span></td></tr>
<tr><td>reference recall</td><td>—</td><td>—</td><td><span class="lx-cell"><i style="width:3.68rem"></i>0.92</span></td></tr>
</tbody>
</table>
<p class="lx-cap">The model can be swapped for another provider with an OpenAI-compatible API, or for a locally hosted open model, which keeps the cost low. Figures are per-norm accuracy, measured 2026-12-09/10 against slightly different gold revisions, so treat it as indicative. Under the same setup nemotron-3.5 30B scored role 0.37, addressee class 0.46 and reference recall 0.27, far behind qwen4. → <a href="../docs/pipeline/bench/">LLM speed & accuracy</a></p>
</section>

<section class="lx-section" id="lean">
<h2 class="lx-h2">Toward Lean</h2>
<p class="lx-sub">Classification alone did not produce Lean with anything to prove, so we added a symbolic IR (sym) in which actor, recipient, object and content are variables.</p>
<div class="lx-grid3">
<div class="lx-card"><span class="lx-big">777</span><h3>single-use opaque predicates</h3><p>From translating the 429 v3 gold norms directly. Well-formed, but with nothing to prove.</p></div>
<div class="lx-card"><span class="lx-big">25 / 343</span><h3>predicates reused (qwen IR)</h3><p>qwen IR for 80 articles → 367 norms. Without shared predicates, norms cannot be related to each other.</p></div>
<div class="lx-card"><span class="lx-big">✓ lake build</span><h3>Symbolic IR example (PIPA)</h3><p>Defined terms, norms, sanctions and deemings emitted mechanically; builds with Lean v4.36.0, regression theorem included.</p></div>
</div>
<div class="lx-chart" style="margin-top:1rem">
<h4>Rule-first symbolic pipeline (in progress)</h4>
<div class="lx-pipe"><span>08 term clusters</span> <b>→</b> <span>09 predicates</span> <b>→</b> <span class="on">10 decompose</span> <b>→</b> <span>11 term types</span> <b>→</b> <span>12 base vocab</span> <b>→</b> <span class="on">13 sym run</span> <b>→</b> <span>14 sym axes</span> <b>→</b> <span>15 sym merge</span></div>
<p class="lx-cap">Work is currently on compound-sentence decomposition (10) and the corpus-wide symbolic run (13). Results will be added here when they are ready. → <a href="../docs/lean/">Lean design</a> · <a href="../docs/roadmap/">Roadmap</a></p>
</div>
</section>

<section class="lx-final">
<h2>Every stage can be rerun from the repository.</h2>
<div class="lx-cta lx-center">
<a class="lx-btn lx-btn-primary" href="../docs/getting-started/">Getting started</a>
<a class="lx-btn" href="../docs/viewer/">Browse in the viewer</a>
</div>
</section>
