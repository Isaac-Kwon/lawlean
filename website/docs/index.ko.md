---
template: home.html
title: Lawlean
description: 대한민국의 모든 법령을 연결하고, 분석하고, Lean 4로 형식화합니다.
hide: [navigation, toc, footer]
---

<section class="lx-hero">
<div class="lx-hero-in">
<div class="lx-hero-text">
<p class="lx-eyebrow">한국 법령 × Lean 4</p>
<h1 class="lx-title">대한민국 법령을<br><span class="lx-grad">검증 가능한 논리로</span></h1>
<p class="lx-lede">Lawlean은 법령 5,786건(조문 208,178개)과 행정규칙·자치법규·판례를 읽어 조문 사이의 참조를 모두 연결하고, 규칙으로 정합성을 검사한 뒤, 조문을 Lean 4 코드로 옮깁니다.</p>
<div class="lx-cta">
<a class="lx-btn lx-btn-primary" href="analysis/">분석 결과 보기 →</a>
<a class="lx-btn" href="docs/">문서 읽기</a>
<a class="lx-btn lx-btn-ghost" href="https://github.com/Isaac-Kwon/lawlean">GitHub</a>
</div>
<!-- dataset not uploaded yet: <p class="lx-doi"><a href="https://doi.org/10.5281/zenodo.25047670"><span>DOI</span>10.5281/zenodo.25047670</a> Zenodo 데이터셋</p> -->
</div>
<div class="lx-hero-card" aria-label="예시: 개인정보 보호법 제15조제1항">
<div class="lx-card-head"><span class="lx-dot"></span><span class="lx-dot"></span><span class="lx-dot"></span><span class="lx-card-name">L011357.A15.P1</span></div>
<div class="lx-card-law">개인정보처리자는 다음 각 호의 어느 하나에 해당하는 경우에는 개인정보를 수집할 수 있으며…<small>개인정보 보호법 제15조제1항</small></div>
<pre class="lx-card-code"><code><span class="k">def</span> A15.P1 : Norm :=
  { src     := <span class="s">"L011357.A15.P1"</span>
    kind    := .permission
    subject := «개인정보처리자»
    cond    := A15.P1.I1 ∨ … ∨ A15.P1.I7
    act     := «수집» }</code></pre>
</div>
</div>
</section>

<section class="lx-strip">
<div><b>5,786</b><span>법령</span></div>
<div><b>208,178</b><span>조문</span></div>
<div><b>78만</b><span>법령 간 참조</span></div>
<div><b>97.7%</b><span>규칙만으로 해소</span></div>
<div><b>2,290</b><span>하나의 순환에 묶인 법령</span></div>
</section>

<section class="lx-section" id="finds">
<h2 class="lx-h2">찾아낼 수 있는 문제</h2>
<p class="lx-sub">법령을 한꺼번에 놓고 읽어야 보이는 문제들입니다. 아래 내용은 모두 언어모델 없이 규칙 기반 스크립트로 찾았습니다.</p>
<div class="lx-case">
<div class="lx-case-text">
<p class="lx-tag">사례 · 사라진 법령</p>
<h3>「문화재보호법」은 이름이 바뀌고 둘로 나뉘었지만, 아직 법령 12건이 이 이름을 인용합니다</h3>
<p>법률 제19590호(2023. 8. 8. 공포)로 「문화재보호법」의 제명이 「문화유산의 보존 및 활용에 관한 법률」로 바뀌었고, 천연기념물과 명승은 새로 만든 「자연유산의 보존 및 활용에 관한 법률」로 옮겨 갔습니다. 그런데 지금 시행 중인 법률 3건과 시행규칙 9건의 본문에는 여전히 「문화재보호법」이 적혀 있습니다. 미술진흥법 제2조, 야생생물 보호 및 관리에 관한 법률 제2조도 그중 하나입니다.</p>
<p>이 인용이 효력을 잃지는 않습니다. 두 새 법률의 부칙에 있는 ‘다른 법령과의 관계’ 조항(제10조, 제9조)이 종전 인용을 새 법의 해당 규정으로 바꿔 읽도록 하기 때문입니다. 다만 인용의 뜻을 알려면 사람이든 프로그램이든 이 부칙 조항부터 찾아야 합니다.</p>
<p class="lx-more"><a href="analysis/#vanished">폐지·개명된 법령 더 보기 →</a></p>
</div>
<div class="lx-case-side">
<div class="lx-cite"><b>미술진흥법 제2조</b><span>「문화재보호법」의 적용을 받는 문화재</span></div>
<div class="lx-cite"><b>야생생물 보호 및 관리에 관한 법률 제2조</b><span>「문화재보호법」 제25조에 따라 천연기념물로 지정된 동물</span></div>
<div class="lx-cite"><b>농촌공간 재구조화 및 재생지원에 관한 법률 제31조</b><span>「문화재보호법」 제35조제1항제1호ㆍ제2호ㆍ제4호에 따른 허가</span></div>
<div class="lx-cite lx-cite-more">외 시행규칙 9건 (법인세법, 건설기술 진흥법, 민방위기본법 등)</div>
</div>
</div>
<div class="lx-grid2 lx-problems">
<div class="lx-feat"><h3>인용하지 않은 민법 의존</h3><p>개인정보 보호법은 「민법」을 한 번도 인용하지 않습니다. 그런데 제39조(손해배상책임)의 손해와 과실은 민법의 개념을 그대로 쓰고, 제7조의11과 제42조의 ‘친족’도 민법 제777조의 범위를 따릅니다.</p></div>
<div class="lx-feat"><h3>같은 용어, 다른 범위</h3><p>공익법인법의 ‘공익법인’은 학자금·장학금·연구비 지원, 학술, 자선 사업을 하는 법인입니다. 「상속세 및 증여세법」 제16조의 ‘공익법인등’은 종교 사업까지 포함해 훨씬 넓습니다. 법령마다 정의가 다른 용어는 1,174개입니다.</p></div>
<div class="lx-feat"><h3>제한적·암묵적 인용</h3><p>공익법인법 제1조는 법인에 관한 「민법」의 규정을 보완한다고만 적습니다. 조문 번호 없이 민법의 법인 장 전체가 적용되는 셈입니다. 개인정보 보호법 제28조의11은 두 조문을 준용하면서 그 안의 용어를 바꿔 읽게 합니다.</p></div>
<div class="lx-feat"><h3>법령 하나만 떼어 읽을 수 있을까</h3><p>규칙으로 찾은 외부 의존이 없는 조문은 공익법인법 20개 중 2개, 개인정보 보호법 129개 중 40개였습니다. 나머지 조문은 다른 법률이나 하위법령, 다른 곳에서 정의된 용어를 함께 봐야 읽힙니다.</p><p class="lx-more"><a href="analysis/#cases">두 법률을 조문별로 보기 →</a></p></div>
</div>
</section>


<section class="lx-section">
<h2 class="lx-h2">처리 단계</h2>
<p class="lx-sub">ID와 구조, 참조는 스크립트가 처리합니다. 언어모델은 규칙으로 풀리지 않는 부분만 맡기 때문에, 오류가 어느 단계에서 생겼는지 추적할 수 있습니다.</p>
<div class="lx-steps">
<div class="lx-step"><i>1</i><h3>열거</h3><p>조·항·호·목마다 <code>L011357.A15.P1</code> 같은 고정 ID를 붙입니다. 이 ID가 그대로 Lean 이름, 파일 이름, DB 키가 됩니다.</p></div>
<div class="lx-step"><i>2</i><h3>연결</h3><p>인용 78만 건, 위임 10.9만 건, 정의어 9.3만 개를 하나의 관계도로 묶습니다.</p></div>
<div class="lx-step"><i>3</i><h3>검사</h3><p>깨진 참조, 하위법령이 없는 위임, 제재 없는 의무, 서로 다른 정의를 LLM 없이 찾습니다.</p></div>
<div class="lx-step"><i>4</i><h3>형식화</h3><p>문장을 규범 단위로 나누고, 남은 부분은 로컬 모델이 채우며, Lean 4로 컴파일해 충돌을 찾습니다.</p></div>
</div>
</section>

<section class="lx-section lx-alt">
<h2 class="lx-h2">코퍼스 전체 수치</h2>
<p class="lx-sub">2026-12-09 기준 규칙 기반 분석 결과입니다. 확정된 오류가 아니라 검토가 필요한 후보입니다.</p>
<div class="lx-findings">
<a href="analysis/#consistency"><b>12,924</b><span>삭제되었거나 존재하지 않는 조문을 가리키는 참조</span></a>
<a href="analysis/#consistency"><b>3,137</b><span>인용하는 하위법령이 없는 위임 조문</span></a>
<a href="analysis/#consistency"><b>27,780</b><span>벌칙 → 위반 대상 의무 연결</span></a>
<a href="analysis/#terms"><b>1,174</b><span>법령마다 다르게 정의된 용어</span></a>
</div>
<p class="lx-more"><a href="analysis/">전체 분석 보기 →</a></p>
</section>

<section class="lx-section">
<h2 class="lx-h2">설계 원칙</h2>
<div class="lx-grid2">
<div class="lx-feat"><h3>규칙 우선</h3><p>ID, 구조, 참조, 정의어의 적용 범위는 재현 가능한 스크립트로 만듭니다. 언어모델은 나머지만 처리하며, 다른 모델 제공자나 직접 돌리는 로컬 모델을 써서 비용을 줄일 수 있습니다.</p></div>
<div class="lx-feat"><h3>두 층 구조</h3><p>법령 2,290개가 서로 인용하며 하나의 순환을 이루기 때문에 법령 단위로는 import 순서를 정할 수 없습니다. 그래서 정의어와 규범을 Lean의 서로 다른 층에 둡니다. 조문·호 단위로 보면 순환은 작습니다.</p></div>
<div class="lx-feat"><h3>불확정 개념은 그대로</h3><p>“정당한 사유”, “지체 없이”처럼 법이 뜻을 정하지 않은 말에 임의로 의미를 붙이지 않습니다. <code>opaque</code>로 두고, 판례에서 나온 해석은 출처와 함께 따로 기록합니다.</p></div>
<div class="lx-feat"><h3>정답지로 측정</h3><p>사람이 확인한 정답지(조문 81개, 규범 455개)로 모델과 프롬프트를 바꿀 때마다 항목별로 채점합니다.</p></div>
</div>
</section>

<section class="lx-section lx-alt">
<h2 class="lx-h2">대상 코퍼스</h2>
<div class="lx-chips">
<span>법령 Statutes</span><span>시행령·시행규칙 Decrees & rules</span><span>행정규칙 Administrative rules</span><span>자치법규 Local ordinances</span><span>판례 Court decisions</span><span>헌법재판소 Constitutional Court</span><span>연혁 Former editions</span>
</div>
<!-- dataset not uploaded yet: <p class="lx-note">데이터셋: Minjae Kwon, <a href="https://doi.org/10.5281/zenodo.25047670">Lawlean Dataset, Zenodo, doi:10.5281/zenodo.25047670</a> (인용 정보는 <a href="https://github.com/Isaac-Kwon/lawlean/blob/main/CITATION.cff">CITATION.cff</a>).</p> -->
<p class="lx-note">원문: <a href="https://github.com/legalize-kr">legalize-kr</a>의 Markdown 코퍼스. 법령과 판결문은 자유 이용이 가능한 공공저작물입니다.</p>
</section>

<section class="lx-final">
<h2>데이터와 스크립트, Lean 코드는 모두 저장소에 공개되어 있습니다.</h2>
<div class="lx-cta lx-center">
<a class="lx-btn lx-btn-primary" href="analysis/">분석</a>
<a class="lx-btn" href="docs/getting-started/">시작하기</a>
</div>
</section>
