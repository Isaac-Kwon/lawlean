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
<h1 class="lx-title">What 5,786 Korean statutes<br><span class="lx-grad">say about themselves.</span></h1>
<p class="lx-lede">Before a single line of Lean is proved, the statute corpus can be parsed, linked and checked by deterministic rules. These are the first-pass numbers. Every figure links to the script and CSV that produced it.</p>
<div class="lx-toc"><a href="#graph">Citation graph</a><a href="#cycles">Cycles</a><a href="#consistency">Consistency</a><a href="#terms">Defined terms</a><a href="#open-texture">Open texture</a><a href="#models">Model accuracy</a><a href="#lean">Toward Lean</a></div>
<p class="lx-doi"><a href="https://doi.org/10.5281/zenodo.25047670"><span>DOI</span>10.5281/zenodo.25047670</a> Dataset on Zenodo (the data behind this page)</p>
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

<section class="lx-section" id="graph">
<h2 class="lx-h2">The citation graph</h2>
<p class="lx-sub">Every way an article points elsewhere (「Act」 Article N, “the same Act”, “this Act”, “as prescribed by Presidential Decree”…) is resolved by rules into one graph of laws, articles and defined terms.</p>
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
<div class="lx-bar" title="자본시장과 금융투자업에 관한 법률 — Financial Investment Services and Capital Markets Act: 5,045"><span>Financial Investment Services and Capital Markets Act</span><span class="lx-track"><span class="lx-fill" style="width:100.0%"></span></span><em>5,045</em></div>
<div class="lx-bar" title="조세특례제한법 — Restriction of Special Taxation Act: 4,090"><span>Restriction of Special Taxation Act</span><span class="lx-track"><span class="lx-fill" style="width:81.1%"></span></span><em>4,090</em></div>
<div class="lx-bar" title="형법 — Criminal Act: 3,698"><span>Criminal Act</span><span class="lx-track"><span class="lx-fill" style="width:73.3%"></span></span><em>3,698</em></div>
<div class="lx-bar" title="국토의 계획 및 이용에 관한 법률 — National Land Planning and Utilization Act: 3,607"><span>National Land Planning and Utilization Act</span><span class="lx-track"><span class="lx-fill" style="width:71.5%"></span></span><em>3,607</em></div>
<div class="lx-bar" title="민법 — Civil Act: 3,494"><span>Civil Act</span><span class="lx-track"><span class="lx-fill" style="width:69.3%"></span></span><em>3,494</em></div>
<div class="lx-bar" title="전자정부법 — Electronic Government Act: 3,377"><span>Electronic Government Act</span><span class="lx-track"><span class="lx-fill" style="width:66.9%"></span></span><em>3,377</em></div>
<div class="lx-bar" title="소득세법 — Income Tax Act: 3,351"><span>Income Tax Act</span><span class="lx-track"><span class="lx-fill" style="width:66.4%"></span></span><em>3,351</em></div>
<div class="lx-bar" title="건축법 — Building Act: 2,896"><span>Building Act</span><span class="lx-track"><span class="lx-fill" style="width:57.4%"></span></span><em>2,896</em></div>
<div class="lx-bar" title="상법 — Commercial Act: 2,720"><span>Commercial Act</span><span class="lx-track"><span class="lx-fill" style="width:53.9%"></span></span><em>2,720</em></div>
<div class="lx-bar" title="고등교육법 — Higher Education Act: 2,474"><span>Higher Education Act</span><span class="lx-track"><span class="lx-fill" style="width:49.0%"></span></span><em>2,474</em></div>
<p class="lx-cap">Source: <code>analysis/hub_laws.csv</code> · English titles are informal glosses; hover for the Korean title. → <a href="../docs/pipeline/graph/">2. Reference graph</a></p>
</div>
</section>

<section class="lx-section" id="cycles">
<h2 class="lx-h2">One loop of 2,290 laws</h2>
<p class="lx-sub">At law level, a cycle appears as soon as some article of A cites some article of B and back, so there is no Lean import order by law. Zoom in and the cycles collapse.</p>
<div class="lx-scale">
<div><span class="lx-orb" style="width:6.5rem;height:6.5rem"></span><b>2,290 laws</b><span>law graph · largest of 20 cyclic SCCs</span></div>
<div><span class="lx-orb" style="width:3.4rem;height:3.4rem"></span><b>6,536 articles</b><span>article graph · largest SCC (across 619 laws)</span></div>
<div><span class="lx-orb" style="width:1rem;height:1rem"></span><b>15 units</b><span>clause graph · largest SCC</span></div>
</div>
<p class="lx-cap">That is why vocabulary and norms are separate Lean layers. The defined-term graph has only 61 cycles, the largest of 8 terms. → <a href="../docs/lean/#two-layer">Lean design</a> · <a href="../docs/pipeline/graph/#cycles">Cycles by granularity</a></p>
</section>

<section class="lx-section" id="consistency">
<h2 class="lx-h2">Consistency problems found by rules alone</h2>
<p class="lx-sub">Candidates found from the graph alone, with no LLM. They are first-pass estimates with false positives: review lists for people and models, not verdicts.</p>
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
<h2 class="lx-h2">Same word, different meaning</h2>
<p class="lx-sub">1,174 terms are defined differently in different laws. That is why every defined term lives inside its law’s namespace in Lean.</p>
<div class="lx-split">
<div class="lx-card"><span class="lx-big">29</span><h3>definitions of 「유족」 (bereaved family)</h3><p>across 32 laws</p></div>
<div class="lx-card"><span class="lx-big">22</span><h3>definitions of 「공공기관」 (public institution)</h3><p>across 32 laws · <code>Lawlean.L011357.«공공기관»</code></p></div>
</div>
</section>

<section class="lx-section" id="open-texture">
<h2 class="lx-h2">Open texture</h2>
<p class="lx-sub">Phrases the law never defines (“deems necessary”, “without delay”, “justifiable grounds”) are not made concrete by guesswork: they stay <code>opaque</code> in Lean, and court decisions narrow them as sourced interpretations.</p>
<div class="lx-chart">
<h4>Units containing each open-textured phrase (top 10 of 19)</h4>
<div class="lx-bar" title="필요하다고 인정 — deems necessary: 15,235"><span>deems necessary</span><span class="lx-track"><span class="lx-fill lx-teal" style="width:100.0%"></span></span><em>15,235</em></div>
<div class="lx-bar" title="필요한 경우 — where necessary: 10,799"><span>where necessary</span><span class="lx-track"><span class="lx-fill lx-teal" style="width:70.9%"></span></span><em>10,799</em></div>
<div class="lx-bar" title="지체 없이 — without delay: 9,297"><span>without delay</span><span class="lx-track"><span class="lx-fill lx-teal" style="width:61.0%"></span></span><em>9,297</em></div>
<div class="lx-bar" title="정당한 사유 — justifiable grounds: 5,376"><span>justifiable grounds</span><span class="lx-track"><span class="lx-fill lx-teal" style="width:35.3%"></span></span><em>5,376</em></div>
<div class="lx-bar" title="공익 — public interest: 4,293"><span>public interest</span><span class="lx-track"><span class="lx-fill lx-teal" style="width:28.2%"></span></span><em>4,293</em></div>
<div class="lx-bar" title="부득이한 — unavoidable: 4,280"><span>unavoidable</span><span class="lx-track"><span class="lx-fill lx-teal" style="width:28.1%"></span></span><em>4,280</em></div>
<div class="lx-bar" title="즉시 — immediately: 3,215"><span>immediately</span><span class="lx-track"><span class="lx-fill lx-teal" style="width:21.1%"></span></span><em>3,215</em></div>
<div class="lx-bar" title="중대한 — serious: 2,493"><span>serious</span><span class="lx-track"><span class="lx-fill lx-teal" style="width:16.4%"></span></span><em>2,493</em></div>
<div class="lx-bar" title="상당한 — considerable: 2,315"><span>considerable</span><span class="lx-track"><span class="lx-fill lx-teal" style="width:15.2%"></span></span><em>2,315</em></div>
<div class="lx-bar" title="신의 — good faith: 1,825"><span>good faith</span><span class="lx-track"><span class="lx-fill lx-teal" style="width:12.0%"></span></span><em>1,825</em></div>
<p class="lx-cap">Source: <code>analysis/open_texture.csv</code> → <a href="../docs/lean/open-texture/">Open texture & case law</a></p>
</div>
</section>

<section class="lx-section" id="models">
<h2 class="lx-h2">How accurate are the models?</h2>
<p class="lx-sub">Code first splits each sentence into norm slots; the model then classifies each norm’s role, kind, addressee and object. The gold set: 81 articles and 455 norms from the Personal Information Protection Act (48), its Enforcement Decree (16) and the State Compensation Act (17).</p>
<div class="lx-kv">
<div><b>81 / 455</b><span>gold articles / norms</span></div>
<div><b>9.6 req/min</b><span>qwen4 35B-A3B, 8 workers, one DGX Spark</span></div>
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
<p class="lx-cap">Per-norm accuracy, measured 2026-12-09/10 against slightly different gold revisions, so treat it as indicative. Under the same setup nemotron-3.5 30B scored role 0.37, addressee class 0.46 and reference recall 0.27, far behind qwen4. → <a href="../docs/pipeline/bench/">LLM speed & accuracy</a></p>
</section>

<section class="lx-section" id="lean">
<h2 class="lx-h2">Toward Lean</h2>
<p class="lx-sub">Classification axes alone did not give provable Lean, so we introduced a symbolic IR (sym) whose events carry actor, recipient, object and content as variables.</p>
<div class="lx-grid3">
<div class="lx-card"><span class="lx-big">777</span><h3>single-use opaque predicates</h3><p>From translating the 429 v3 gold norms directly: well-formed, but nothing to prove.</p></div>
<div class="lx-card"><span class="lx-big">25 / 343</span><h3>predicates reused (qwen IR)</h3><p>qwen IR for 80 articles → 367 norms. Without shared predicates, norms never meet.</p></div>
<div class="lx-card"><span class="lx-big">✓ lake build</span><h3>Symbolic IR example (PIPA)</h3><p>Defined terms, norms, sanctions and deemings emitted mechanically; builds with Lean v4.36.0, regression theorem included.</p></div>
</div>
<div class="lx-chart" style="margin-top:1rem">
<h4>Rule-first symbolic pipeline (in progress)</h4>
<div class="lx-pipe"><span>08 term clusters</span> <b>→</b> <span>09 predicates</span> <b>→</b> <span class="on">10 decompose</span> <b>→</b> <span>11 term types</span> <b>→</b> <span>12 base vocab</span> <b>→</b> <span class="on">13 sym run</span> <b>→</b> <span>14 sym axes</span> <b>→</b> <span>15 sym merge</span></div>
<p class="lx-cap">Compound-sentence decomposition (10) and the corpus-wide symbolic run (13) are the key steps. Full-run results will be added here as they land. → <a href="../docs/lean/">Lean design</a> · <a href="../docs/roadmap/">Roadmap</a></p>
</div>
</section>

<section class="lx-final">
<h2>Run it yourself. Every stage is reproducible.</h2>
<div class="lx-cta lx-center">
<a class="lx-btn lx-btn-primary" href="../docs/getting-started/">Getting started</a>
<a class="lx-btn" href="../docs/viewer/">Browse in the viewer</a>
</div>
</section>
