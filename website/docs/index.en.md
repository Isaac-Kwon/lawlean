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
<h1 class="lx-title">Every Korean statute,<br><span class="lx-grad">machine-checkable.</span></h1>
<p class="lx-lede">Lawlean reads the whole body of Korean law (5,786 statutes, 208,178 articles, plus administrative rules, local ordinances and court decisions) and turns it into a reference graph, rule-based consistency checks and, step by step, Lean 4 logic that a computer can verify.</p>
<div class="lx-cta">
<a class="lx-btn lx-btn-primary" href="analysis/">Explore the analysis →</a>
<a class="lx-btn" href="docs/">Read the docs</a>
<a class="lx-btn lx-btn-ghost" href="https://github.com/Isaac-Kwon/lawlean">GitHub</a>
</div>
<p class="lx-doi"><a href="https://doi.org/10.5281/zenodo.25047670"><span>DOI</span>10.5281/zenodo.25047670</a> Dataset on Zenodo</p>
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

<section class="lx-section">
<h2 class="lx-h2">From text to proof, in stages</h2>
<p class="lx-sub">Rules do everything they can first. The language model only gets the residue, so every mistake can be traced.</p>
<div class="lx-steps">
<div class="lx-step"><i>1</i><h3>Enumerate</h3><p>Every 조·항·호·목 gets a stable ASCII ID like <code>L011357.A15.P1</code>, used as Lean name, file name and database key.</p></div>
<div class="lx-step"><i>2</i><h3>Link</h3><p>781k citations, 109k delegations and 93k defined terms are resolved into one graph of laws, articles and terms.</p></div>
<div class="lx-step"><i>3</i><h3>Check</h3><p>Broken references, missing delegated legislation, unsanctioned duties and clashing definitions, found without any LLM.</p></div>
<div class="lx-step"><i>4</i><h3>Formalize</h3><p>Sentences are split into norm slots, a local model fills the residue, and Lean 4 compiles the result and looks for conflicts.</p></div>
</div>
</section>

<section class="lx-section lx-alt">
<h2 class="lx-h2">What the corpus already tells us</h2>
<p class="lx-sub">First-pass findings from the rule-based stages, before any formal proof.</p>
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
<div class="lx-feat"><h3>Rules first, LLM last</h3><p>IDs, structure, references and the scope of defined terms come from reproducible scripts. A local model (qwen4 35B-A3B on a DGX Spark) only handles what rules cannot.</p></div>
<div class="lx-feat"><h3>Two layers break the cycle</h3><p>2,290 laws cite each other in a loop, so there is no import order by law. Vocabulary and norms live in separate Lean layers; at article and clause level the cycles are small.</p></div>
<div class="lx-feat"><h3>Unknown stays unknown</h3><p>“Justifiable grounds” or “without delay” are never given an arbitrary meaning. They stay <code>opaque</code>, and court decisions narrow them as sourced interpretations.</p></div>
<div class="lx-feat"><h3>Measured, not assumed</h3><p>A hand-checked gold set of 81 articles and 455 norms scores every model and prompt change, axis by axis.</p></div>
</div>
</section>

<section class="lx-section lx-alt">
<h2 class="lx-h2">Corpora</h2>
<div class="lx-chips">
<span>Statutes 법령</span><span>Enforcement decrees & rules 시행령·시행규칙</span><span>Administrative rules 행정규칙</span><span>Local ordinances 자치법규</span><span>Court decisions 판례</span><span>Constitutional Court 헌법재판소</span><span>Former editions 연혁</span>
</div>
<p class="lx-note">Dataset: Minjae Kwon, <a href="https://doi.org/10.5281/zenodo.25047670">Lawlean Dataset, Zenodo, doi:10.5281/zenodo.25047670</a> (citation in <a href="https://github.com/Isaac-Kwon/lawlean/blob/main/CITATION.cff">CITATION.cff</a>).</p>
<p class="lx-note">Source texts: the <a href="https://github.com/legalize-kr">legalize-kr</a> Markdown corpora. Korean statutes and decisions are public works free to reuse.</p>
</section>

<section class="lx-final">
<h2>Start with the numbers, or start with the code.</h2>
<div class="lx-cta lx-center">
<a class="lx-btn lx-btn-primary" href="analysis/">Analysis</a>
<a class="lx-btn" href="docs/getting-started/">Getting started</a>
</div>
</section>
