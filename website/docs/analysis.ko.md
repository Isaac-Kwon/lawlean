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
<h1 class="lx-title">법령 5,786건이<br><span class="lx-grad">스스로에 대해 말하는 것.</span></h1>
<p class="lx-lede">Lean 으로 무엇 하나 증명하기 전에도, 법령 코퍼스는 결정적인 규칙만으로 파싱하고 연결하고 검사할 수 있습니다. 아래는 그 1차 결과이며, 모든 수치는 그것을 만든 스크립트와 CSV 로 이어집니다.</p>
<div class="lx-toc"><a href="#graph">참조 관계도</a><a href="#cycles">순환</a><a href="#consistency">정합성</a><a href="#terms">정의어</a><a href="#open-texture">불확정 개념</a><a href="#models">모델 정확도</a><a href="#lean">Lean 으로</a></div>
<p class="lx-doi"><a href="https://doi.org/10.5281/zenodo.25047670"><span>DOI</span>10.5281/zenodo.25047670</a> Zenodo 데이터셋 (이 페이지의 원자료)</p>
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

<section class="lx-section" id="graph">
<h2 class="lx-h2">참조 관계도</h2>
<p class="lx-sub">조문이 다른 조문을 가리키는 모든 표현(「법」 제N조, 같은 법, 이 법, 대통령령으로 정하는…)을 규칙으로 해석해 법령·조문·정의어의 그래프를 만듭니다.</p>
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
<div class="lx-bar" title="자본시장과 금융투자업에 관한 법률 — Financial Investment Services and Capital Markets Act: 5,045"><span>자본시장과 금융투자업에 관한 법률</span><span class="lx-track"><span class="lx-fill" style="width:100.0%"></span></span><em>5,045</em></div>
<div class="lx-bar" title="조세특례제한법 — Restriction of Special Taxation Act: 4,090"><span>조세특례제한법</span><span class="lx-track"><span class="lx-fill" style="width:81.1%"></span></span><em>4,090</em></div>
<div class="lx-bar" title="형법 — Criminal Act: 3,698"><span>형법</span><span class="lx-track"><span class="lx-fill" style="width:73.3%"></span></span><em>3,698</em></div>
<div class="lx-bar" title="국토의 계획 및 이용에 관한 법률 — National Land Planning and Utilization Act: 3,607"><span>국토의 계획 및 이용에 관한 법률</span><span class="lx-track"><span class="lx-fill" style="width:71.5%"></span></span><em>3,607</em></div>
<div class="lx-bar" title="민법 — Civil Act: 3,494"><span>민법</span><span class="lx-track"><span class="lx-fill" style="width:69.3%"></span></span><em>3,494</em></div>
<div class="lx-bar" title="전자정부법 — Electronic Government Act: 3,377"><span>전자정부법</span><span class="lx-track"><span class="lx-fill" style="width:66.9%"></span></span><em>3,377</em></div>
<div class="lx-bar" title="소득세법 — Income Tax Act: 3,351"><span>소득세법</span><span class="lx-track"><span class="lx-fill" style="width:66.4%"></span></span><em>3,351</em></div>
<div class="lx-bar" title="건축법 — Building Act: 2,896"><span>건축법</span><span class="lx-track"><span class="lx-fill" style="width:57.4%"></span></span><em>2,896</em></div>
<div class="lx-bar" title="상법 — Commercial Act: 2,720"><span>상법</span><span class="lx-track"><span class="lx-fill" style="width:53.9%"></span></span><em>2,720</em></div>
<div class="lx-bar" title="고등교육법 — Higher Education Act: 2,474"><span>고등교육법</span><span class="lx-track"><span class="lx-fill" style="width:49.0%"></span></span><em>2,474</em></div>
<p class="lx-cap">출처: <code>analysis/hub_laws.csv</code> · 영문 명칭은 비공식 번역입니다. → <a href="../docs/pipeline/graph/">2. 관계도</a></p>
</div>
</section>

<section class="lx-section" id="cycles">
<h2 class="lx-h2">법령 2,290개가 하나의 고리</h2>
<p class="lx-sub">법령 단위로 보면 A 의 어느 조문이 B 를, B 의 어느 조문이 A 를 인용하기만 해도 순환이 됩니다. 그래서 법령 단위의 Lean import 순서는 존재하지 않습니다. 단위를 잘게 쪼개면 순환은 급격히 작아집니다.</p>
<div class="lx-scale">
<div><span class="lx-orb" style="width:6.5rem;height:6.5rem"></span><b>2,290 법령</b><span>법령 단위 · 순환 SCC 20개 중 최대</span></div>
<div><span class="lx-orb" style="width:3.4rem;height:3.4rem"></span><b>6,536 조문</b><span>조 단위 · 최대 SCC (법령 619개에 걸침)</span></div>
<div><span class="lx-orb" style="width:1rem;height:1rem"></span><b>15 단위</b><span>항·호·목 단위 · 최대 SCC</span></div>
</div>
<p class="lx-cap">그래서 정의어(용어층)와 규범(규범층)을 나눠 Lean 에 올립니다. 용어 그래프의 순환은 61개, 최대 8개 용어뿐입니다. → <a href="../docs/lean/#two-layer">Lean 설계</a> · <a href="../docs/pipeline/graph/#cycles">단위별 순환</a></p>
</section>

<section class="lx-section" id="consistency">
<h2 class="lx-h2">규칙만으로 찾은 정합성 문제</h2>
<p class="lx-sub">LLM 없이 관계도만으로 찾아낸 후보입니다. 오탐이 섞인 1차 추정치이며, 사람과 모델이 확인할 목록입니다.</p>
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
<h2 class="lx-h2">같은 말, 다른 뜻</h2>
<p class="lx-sub">1,174개 용어가 법령마다 다르게 정의됩니다. 그래서 Lean 에서 정의어는 항상 법령의 이름공간 안에 둡니다.</p>
<div class="lx-split">
<div class="lx-card"><span class="lx-big">29</span><h3>「유족」의 서로 다른 정의</h3><p>32개 법령에 걸쳐</p></div>
<div class="lx-card"><span class="lx-big">22</span><h3>「공공기관」의 서로 다른 정의</h3><p>32개 법령에 걸쳐 · <code>Lawlean.L011357.«공공기관»</code></p></div>
</div>
</section>

<section class="lx-section" id="open-texture">
<h2 class="lx-h2">불확정 개념</h2>
<p class="lx-sub">“필요하다고 인정”, “지체 없이”, “정당한 사유”처럼 법이 뜻을 정하지 않은 말은 임의로 구체화하지 않고 Lean 에서 <code>opaque</code> 로 둡니다. 판례는 이를 출처가 붙은 해석으로 좁힙니다.</p>
<div class="lx-chart">
<h4>불확정 개념이 나오는 조문 단위 수 (상위 10 / 19종)</h4>
<div class="lx-bar" title="필요하다고 인정 — deems necessary: 15,235"><span>필요하다고 인정</span><span class="lx-track"><span class="lx-fill lx-teal" style="width:100.0%"></span></span><em>15,235</em></div>
<div class="lx-bar" title="필요한 경우 — where necessary: 10,799"><span>필요한 경우</span><span class="lx-track"><span class="lx-fill lx-teal" style="width:70.9%"></span></span><em>10,799</em></div>
<div class="lx-bar" title="지체 없이 — without delay: 9,297"><span>지체 없이</span><span class="lx-track"><span class="lx-fill lx-teal" style="width:61.0%"></span></span><em>9,297</em></div>
<div class="lx-bar" title="정당한 사유 — justifiable grounds: 5,376"><span>정당한 사유</span><span class="lx-track"><span class="lx-fill lx-teal" style="width:35.3%"></span></span><em>5,376</em></div>
<div class="lx-bar" title="공익 — public interest: 4,293"><span>공익</span><span class="lx-track"><span class="lx-fill lx-teal" style="width:28.2%"></span></span><em>4,293</em></div>
<div class="lx-bar" title="부득이한 — unavoidable: 4,280"><span>부득이한</span><span class="lx-track"><span class="lx-fill lx-teal" style="width:28.1%"></span></span><em>4,280</em></div>
<div class="lx-bar" title="즉시 — immediately: 3,215"><span>즉시</span><span class="lx-track"><span class="lx-fill lx-teal" style="width:21.1%"></span></span><em>3,215</em></div>
<div class="lx-bar" title="중대한 — serious: 2,493"><span>중대한</span><span class="lx-track"><span class="lx-fill lx-teal" style="width:16.4%"></span></span><em>2,493</em></div>
<div class="lx-bar" title="상당한 — considerable: 2,315"><span>상당한</span><span class="lx-track"><span class="lx-fill lx-teal" style="width:15.2%"></span></span><em>2,315</em></div>
<div class="lx-bar" title="신의 — good faith: 1,825"><span>신의</span><span class="lx-track"><span class="lx-fill lx-teal" style="width:12.0%"></span></span><em>1,825</em></div>
<p class="lx-cap">출처: <code>analysis/open_texture.csv</code> → <a href="../docs/lean/open-texture/">불확정 개념과 판례</a></p>
</div>
</section>

<section class="lx-section" id="models">
<h2 class="lx-h2">모델은 얼마나 맞히나</h2>
<p class="lx-sub">문장을 코드가 규범 단위(slot)로 먼저 나누고, 모델은 각 규범의 역할·성격·수범자·대상을 분류합니다. 정답지는 개인정보 보호법(48조), 같은 법 시행령(16조), 국가배상법(17조)의 조문 81개, 규범 455개입니다.</p>
<div class="lx-kv">
<div><b>81 / 455</b><span>정답지 조문 / 규범</span></div>
<div><b>9.6 건/분</b><span>qwen4 35B-A3B, 동시 8, DGX Spark 한 대</span></div>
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
<p class="lx-cap">규범 단위 정확도. 정답지 개정 시점이 조금씩 다른 2026-12-09~10 측정값이라 대략적 비교용입니다. 같은 조건에서 nemotron-3.5 30B 는 역할 0.37, 수범자 분류 0.46, 참조 재현율 0.27 로 qwen4 에 크게 뒤졌습니다. → <a href="../docs/pipeline/bench/">LLM 속도와 정확도</a></p>
</section>

<section class="lx-section" id="lean">
<h2 class="lx-h2">Lean 으로 가는 길</h2>
<p class="lx-sub">분류 축만으로는 증명할 수 있는 Lean 이 나오지 않았습니다. 그래서 행위자·상대방·대상·내용을 변수로 가진 기호 IR(sym)을 도입했습니다.</p>
<div class="lx-grid3">
<div class="lx-card"><span class="lx-big">777</span><h3>일회용 opaque 술어</h3><p>v3 정답지 규범 429개를 그대로 옮긴 결과. 잘 형성됐지만 증명할 내용이 없음.</p></div>
<div class="lx-card"><span class="lx-big">25 / 343</span><h3>재사용된 술어 (qwen IR)</h3><p>qwen IR 80개 조문 → Norm 367개. 술어가 공유되지 않으면 규범끼리 맞물리지 않음.</p></div>
<div class="lx-card"><span class="lx-big">✓ lake build</span><h3>기호 IR 예시 (개인정보 보호법)</h3><p>정의어·규범·벌칙·의제를 기계적으로 Lean 으로 변환, 회귀 정리까지 Lean v4.36.0 에서 빌드.</p></div>
</div>
<div class="lx-chart" style="margin-top:1rem">
<h4>규칙 우선 기호화 파이프라인 (진행 중)</h4>
<div class="lx-pipe"><span>08 term clusters</span> <b>→</b> <span>09 predicates</span> <b>→</b> <span class="on">10 decompose</span> <b>→</b> <span>11 term types</span> <b>→</b> <span>12 base vocab</span> <b>→</b> <span class="on">13 sym run</span> <b>→</b> <span>14 sym axes</span> <b>→</b> <span>15 sym merge</span></div>
<p class="lx-cap">복합문 분해(10)와 전체 코퍼스 기호 IR 실행(13)이 핵심 단계입니다. 전체 실행 결과는 나오는 대로 이 페이지에 추가합니다. → <a href="../docs/lean/">Lean 설계</a> · <a href="../docs/roadmap/">로드맵</a></p>
</div>
</section>

<section class="lx-final">
<h2>직접 돌려 보세요. 모든 단계는 재현 가능합니다.</h2>
<div class="lx-cta lx-center">
<a class="lx-btn lx-btn-primary" href="../docs/getting-started/">시작하기</a>
<a class="lx-btn" href="../docs/viewer/">뷰어로 둘러보기</a>
</div>
</section>
