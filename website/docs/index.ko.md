---
template: home.html
title: Lawlean
description: 대한민국의 모든 법령을 연결하고, 분석하고, Lean 4 로 형식화합니다.
hide: [navigation, toc, footer]
---

<section class="lx-hero">
<div class="lx-hero-in">
<div class="lx-hero-text">
<p class="lx-eyebrow">한국 법령 × Lean 4</p>
<h1 class="lx-title">대한민국의 모든 법령을<br><span class="lx-grad">기계가 검증할 수 있게.</span></h1>
<p class="lx-lede">Lawlean 은 한국 법령 전체(법령 5,786건, 조문 208,178개, 그리고 행정규칙·자치법규·판례)를 읽어 참조 관계도와 규칙 기반 정합성 검사를 만들고, 단계적으로 컴퓨터가 검증할 수 있는 Lean 4 논리로 옮깁니다.</p>
<div class="lx-cta">
<a class="lx-btn lx-btn-primary" href="analysis/">분석 결과 보기 →</a>
<a class="lx-btn" href="docs/">문서 읽기</a>
<a class="lx-btn lx-btn-ghost" href="https://github.com/Isaac-Kwon/lawlean">GitHub</a>
</div>
<p class="lx-doi"><a href="https://doi.org/10.5281/zenodo.25047670"><span>DOI</span>10.5281/zenodo.25047670</a> Zenodo 데이터셋</p>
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

<section class="lx-section">
<h2 class="lx-h2">조문에서 증명까지, 단계별로</h2>
<p class="lx-sub">규칙으로 풀 수 있는 것은 모두 규칙으로 먼저 풉니다. 언어모델은 남은 부분만 받으므로 틀린 곳을 추적할 수 있습니다.</p>
<div class="lx-steps">
<div class="lx-step"><i>1</i><h3>열거</h3><p>모든 조·항·호·목에 <code>L011357.A15.P1</code> 같은 고정 ASCII ID 를 붙여 Lean 이름, 파일 이름, DB 키로 함께 씁니다.</p></div>
<div class="lx-step"><i>2</i><h3>연결</h3><p>인용 78만 건, 위임 10.9만 건, 정의어 9.3만 개를 법령·조문·용어의 관계도 하나로 엮습니다.</p></div>
<div class="lx-step"><i>3</i><h3>검사</h3><p>깨진 참조, 하위법령이 없는 위임, 제재 없는 의무, 서로 다른 정의를 LLM 없이 찾아냅니다.</p></div>
<div class="lx-step"><i>4</i><h3>형식화</h3><p>문장을 규범 단위로 나누고, 로컬 모델이 남은 부분을 채우고, Lean 4 가 컴파일하며 충돌을 찾습니다.</p></div>
</div>
</section>

<section class="lx-section lx-alt">
<h2 class="lx-h2">코퍼스가 이미 알려주는 것</h2>
<p class="lx-sub">형식 증명 이전, 규칙 기반 단계에서 나온 1차 결과입니다.</p>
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
<div class="lx-feat"><h3>규칙 먼저, LLM 은 마지막</h3><p>ID, 구조, 참조, 정의어의 범위는 재현 가능한 스크립트가 만듭니다. 로컬 모델(DGX Spark 의 qwen4 35B-A3B)은 규칙으로 안 되는 부분만 맡습니다.</p></div>
<div class="lx-feat"><h3>두 층으로 순환을 끊기</h3><p>법령 2,290개가 서로를 인용하며 고리를 이루므로 법령 단위의 import 순서가 없습니다. 용어층과 규범층을 나누면 해결되고, 조문·호 단위로 보면 순환은 작습니다.</p></div>
<div class="lx-feat"><h3>모르는 것은 모르는 채로</h3><p>“정당한 사유”, “지체 없이” 같은 말에 임의의 뜻을 주지 않습니다. <code>opaque</code> 로 두고, 판례가 출처 있는 해석으로 범위를 좁힙니다.</p></div>
<div class="lx-feat"><h3>가정하지 않고 측정하기</h3><p>사람이 확인한 정답지(조문 81개, 규범 455개)로 모델과 프롬프트 변경을 축별로 채점합니다.</p></div>
</div>
</section>

<section class="lx-section lx-alt">
<h2 class="lx-h2">대상 코퍼스</h2>
<div class="lx-chips">
<span>법령 Statutes</span><span>시행령·시행규칙 Decrees & rules</span><span>행정규칙 Administrative rules</span><span>자치법규 Local ordinances</span><span>판례 Court decisions</span><span>헌법재판소 Constitutional Court</span><span>연혁 Former editions</span>
</div>
<p class="lx-note">데이터셋: Minjae Kwon, <a href="https://doi.org/10.5281/zenodo.25047670">Lawlean Dataset, Zenodo, doi:10.5281/zenodo.25047670</a> (인용 정보는 <a href="https://github.com/Isaac-Kwon/lawlean/blob/main/CITATION.cff">CITATION.cff</a>).</p>
<p class="lx-note">원문: <a href="https://github.com/legalize-kr">legalize-kr</a> 의 Markdown 코퍼스. 법령과 판결문은 자유롭게 이용할 수 있는 공공저작물입니다.</p>
</section>

<section class="lx-final">
<h2>숫자부터 보셔도, 코드부터 보셔도 좋습니다.</h2>
<div class="lx-cta lx-center">
<a class="lx-btn lx-btn-primary" href="analysis/">분석</a>
<a class="lx-btn" href="docs/getting-started/">시작하기</a>
</div>
</section>
