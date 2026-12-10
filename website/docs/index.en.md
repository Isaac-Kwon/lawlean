---
template: home.html
title: Lawlean
description: Every Korean statute, cross-referenced, analysed and formalized in Lean 4.
hide: [navigation, toc, footer]
---

<section class="lx-hero">
<div class="lx-hero-in">
<div class="lx-hero-text">
<p class="lx-eyebrow">Korean law × Lean 4</p>
<h1 class="lx-title">Korean statutes<br><span class="lx-grad">as checkable logic</span></h1>
<p class="lx-lede">Lawlean parses the Korean statute corpus (5,786 statutes, 208,178 articles) together with administrative rules, local ordinances and court decisions. It links every cross-reference, runs rule-based consistency checks, and translates provisions into Lean 4.</p>
<div class="lx-cta">
<a class="lx-btn lx-btn-primary" href="analysis/">Explore the analysis →</a>
<a class="lx-btn" href="docs/">Read the docs</a>
<a class="lx-btn lx-btn-ghost" href="https://github.com/Isaac-Kwon/lawlean">GitHub</a>
</div>
<!-- dataset not uploaded yet: <p class="lx-doi"><a href="https://doi.org/10.5281/zenodo.25047670"><span>DOI</span>10.5281/zenodo.25047670</a> Dataset on Zenodo</p> -->
</div>
<div class="lx-hero-card" aria-label="Example: Personal Information Protection Act, Article 15(1)">
<div class="lx-card-head"><span class="lx-dot"></span><span class="lx-dot"></span><span class="lx-dot"></span><span class="lx-card-name">L011357.A15.P1</span></div>
<div class="lx-card-law">개인정보처리자는 다음 각 호의 어느 하나에 해당하는 경우에는 개인정보를 수집할 수 있으며…<small>Personal Information Protection Act, Art. 15(1)</small></div>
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
<div><b>5,786</b><span>statutes</span></div>
<div><b>208,178</b><span>articles</span></div>
<div><b>781k</b><span>cross-references</span></div>
<div><b>97.7%</b><span>resolved by rules alone</span></div>
<div><b>2,290</b><span>laws in one citation cycle</span></div>
</section>

<section class="lx-section" id="finds">
<h2 class="lx-h2">What it finds</h2>
<p class="lx-sub">Problems that only appear when all statutes are read side by side. Everything below comes from rule-based scripts, without a language model.</p>
<div class="lx-case">
<div class="lx-case-text">
<p class="lx-tag">Example · a law that no longer exists</p>
<h3>「문화재보호법」 was renamed and split, but 12 laws and rules still cite it</h3>
<p>Act No. 19590 (promulgated 2023-08-08) renamed the Cultural Heritage Protection Act to the Act on the Preservation and Utilization of Cultural Heritage, and natural monuments moved to a new Act on Natural Heritage. The current text of 3 Acts and 9 Enforcement Rules still names 「문화재보호법」, including Article 2 of the Fine Arts Promotion Act and Article 2 of the Wildlife Protection and Management Act.</p>
<p>These citations still work, but only through the “relationship to other laws” clauses in the supplementary provisions of the two new Acts (Article 10 and Article 9), which redirect old citations to whichever new provision corresponds. To know what a citation means, a reader or a program has to find those clauses first.</p>
<p class="lx-more"><a href="analysis/#vanished">More repealed and renamed laws →</a></p>
</div>
<div class="lx-case-side">
<div class="lx-cite"><b>미술진흥법 제2조</b><span>「문화재보호법」의 적용을 받는 문화재</span></div>
<div class="lx-cite"><b>야생생물 보호 및 관리에 관한 법률 제2조</b><span>「문화재보호법」 제25조에 따라 천연기념물로 지정된 동물</span></div>
<div class="lx-cite"><b>농촌공간 재구조화 및 재생지원에 관한 법률 제31조</b><span>「문화재보호법」 제35조제1항제1호ㆍ제2호ㆍ제4호에 따른 허가</span></div>
<div class="lx-cite lx-cite-more">+ 9 Enforcement Rules (법인세법, 건설기술 진흥법, 민방위기본법 …)</div>
</div>
</div>
<div class="lx-grid2 lx-problems">
<div class="lx-feat"><h3>Hidden dependence on the Civil Act</h3><p>개인정보 보호법 never cites 「민법」. Yet Article 39 (damages) works with the Civil Act’s notions of damage and fault, and Articles 7-11 and 42 use 친족 (relatives) as Civil Act Article 777 defines it.</p></div>
<div class="lx-feat"><h3>Same term, different scope</h3><p>In 공익법인법, “공익법인” covers scholarships, research grants, learning and charity. 「상속세 및 증여세법」 Article 16 defines “공익법인등” far more widely, religious bodies included. 1,174 terms are defined differently across laws.</p></div>
<div class="lx-feat"><h3>Limited and implicit references</h3><p>공익법인법 Article 1 says it supplements the Civil Act’s rules on corporations, so that whole chapter applies without a single article number. 개인정보 보호법 Article 28-11 applies two articles <i>mutatis mutandis</i> and swaps the terms they use.</p></div>
<div class="lx-feat"><h3>Can a law be read on its own?</h3><p>The rules find no outside dependency in 2 of the 20 articles of 공익법인법, and in 40 of the 129 articles of 개인정보 보호법. The others lean on another Act, a decree, or a term defined somewhere else.</p><p class="lx-more"><a href="analysis/#cases">Both laws, article by article →</a></p></div>
</div>
</section>


<section class="lx-section">
<h2 class="lx-h2">Pipeline</h2>
<p class="lx-sub">Scripts handle IDs, structure and references. The language model only sees what the rules leave over, so an error can be traced back to the stage that caused it.</p>
<div class="lx-steps">
<div class="lx-step"><i>1</i><h3>Enumerate</h3><p>Each 조, 항, 호 and 목 gets a stable ASCII ID such as <code>L011357.A15.P1</code>. The same ID is the Lean name, the file name and the database key.</p></div>
<div class="lx-step"><i>2</i><h3>Link</h3><p>781k citations, 109k delegations and 93k defined terms, resolved into one graph of laws, articles and terms.</p></div>
<div class="lx-step"><i>3</i><h3>Check</h3><p>Broken references, missing delegated legislation, duties without sanctions and conflicting definitions. No LLM involved.</p></div>
<div class="lx-step"><i>4</i><h3>Formalize</h3><p>Sentences are split into individual norms, a local model fills in what rules cannot, and Lean 4 checks the result for conflicts.</p></div>
</div>
</section>

<section class="lx-section lx-alt">
<h2 class="lx-h2">Counts across the corpus</h2>
<p class="lx-sub">Rule-based results on the 2026-12-09 snapshot. These are candidates for review, not confirmed errors.</p>
<div class="lx-findings">
<a href="analysis/#consistency"><b>12,924</b><span>references to deleted or non-existent articles</span></a>
<a href="analysis/#consistency"><b>3,137</b><span>delegations with no subordinate law citing them</span></a>
<a href="analysis/#consistency"><b>27,780</b><span>penalty → violated-duty links mapped</span></a>
<a href="analysis/#terms"><b>1,174</b><span>terms defined differently across laws</span></a>
</div>
<p class="lx-more"><a href="analysis/">See the full analysis →</a></p>
</section>

<section class="lx-section">
<h2 class="lx-h2">Design principles</h2>
<div class="lx-grid2">
<div class="lx-feat"><h3>Rules first</h3><p>IDs, structure, references and the scope of defined terms come from reproducible scripts. A language model handles only the remainder. Any provider works, and running an open model locally keeps the cost down.</p></div>
<div class="lx-feat"><h3>Two layers</h3><p>2,290 laws cite each other in one large cycle, so there is no import order by law. Defined terms and norms go into separate Lean layers. At article and clause level the cycles are small.</p></div>
<div class="lx-feat"><h3>Open texture stays open</h3><p>Terms like “justifiable grounds” or “without delay” are not given a meaning the law does not give them. They stay <code>opaque</code>, and court decisions narrow them as interpretations with a cited source.</p></div>
<div class="lx-feat"><h3>Measured against a gold set</h3><p>81 articles and 455 hand-checked norms. Every model and prompt change is scored against them, axis by axis.</p></div>
</div>
</section>

<section class="lx-section lx-alt">
<h2 class="lx-h2">Corpora</h2>
<div class="lx-chips">
<span>Statutes 법령</span><span>Enforcement decrees & rules 시행령·시행규칙</span><span>Administrative rules 행정규칙</span><span>Local ordinances 자치법규</span><span>Court decisions 판례</span><span>Constitutional Court 헌법재판소</span><span>Former editions 연혁</span>
</div>
<!-- dataset not uploaded yet: <p class="lx-note">Dataset: Minjae Kwon, <a href="https://doi.org/10.5281/zenodo.25047670">Lawlean Dataset, Zenodo, doi:10.5281/zenodo.25047670</a> (citation in <a href="https://github.com/Isaac-Kwon/lawlean/blob/main/CITATION.cff">CITATION.cff</a>).</p> -->
<p class="lx-note">Source texts: the <a href="https://github.com/legalize-kr">legalize-kr</a> Markdown corpora. Korean statutes and court decisions are public works and free to reuse.</p>
</section>

<section class="lx-final">
<h2>Data, scripts and Lean sources are all in the repository.</h2>
<div class="lx-cta lx-center">
<a class="lx-btn lx-btn-primary" href="analysis/">Analysis</a>
<a class="lx-btn" href="docs/getting-started/">Getting started</a>
</div>
</section>
