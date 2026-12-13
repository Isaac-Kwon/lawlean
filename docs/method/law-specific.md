# Problems specific to statutes

Section numbers (§) follow the index in [INSTRUCTIONS.md](../../INSTRUCTIONS.md).

## 12. Law-specific problems / 법령이라서 생기는 문제

Lean side: `lean/Lawlean/Legal.lean`. Python side: `lawlean/graph/legal.py`, `scripts/03d_legal_checks.py`, `scripts/03e_temporal.py`, `scripts/06_conflicts.py`, `scripts/01c_ccourt.py`.

### 12.1 After a conflict is found / 충돌을 찾은 다음

Detection is not the end. Every candidate goes through (`06_conflicts.py collect` → `04 --task conflict` → `06_conflicts.py report`):

1. **Triage / 분류**: extraction error, formalization error (IR/Lean misread the text), no conflict (scopes don't overlap), or real conflict. Errors go back to IR/Lean regeneration.
2. **Resolution rules, in order / 해소 규칙 순서**: lex superior (`Tier`) → explicit override ("…에도 불구하고", "다른 법률에 특별한 규정이 있는 경우") → lex specialis (narrower scope, `MoreSpecific`) → lex posterior (later promulgation). `Legal.lean: Resolves a b r` states what it means for rule `r` to be applied correctly.
3. **Unresolved → "needs interpretation" / 해석 필요**: bundled with precedents citing either article.
4. **Counterexample / 반례**: the LLM writes the concrete fact pattern where both cannot hold (`Counterexample`).
5. Output for readers: `conflicts/report.md`, `report.csv`, `conflicts.json` (schema `lawlean.conflicts/v1`, for the viewer).

Candidate sources today: same term defined differently between laws that cite each other (03d), lower rules citing an upper article that has no delegation clause (03d), amendment drift (03e), LLM `issues`, Lean `Conflict` proofs (05, when available).

### 12.2 Time / 시간 (판본·시점)

> The corpora are now pinned as shallow clones without git history ([`corpus.lock.json`](../../corpus.lock.json)). The history-based features below are deferred while that holds.

- legalize-kr git history = version chain per law. Dates are promulgation dates (공포일); 시행일 is in each version's frontmatter. Before 1970 git dates collapse, so those results are flagged `ambiguous`.
- `03e_temporal.py drift`: for each reference to a unit that no longer exists, walk the target law's chain back, find the amendment that removed it, and check whether the citing law was amended afterwards. `drift_src_not_updated` = 정비 누락 (citing law never updated).
- `03e_temporal.py snapshot --at DATE`: the versions in force at a date → input for Lean `ConsistentAt ns d`.
- `03e_temporal.py diff --at A --at2 B [--law X]`: what changed between two dates, unit by unit for one law — use it to find the amendment that introduced a conflict.
- Precedents are tied to the version in force at the decision date (02c). If a version can't be found it is flagged (`version_note`), never silently replaced with the current text.
- 부칙 transitional rules ("종전의 규정에 따른다") → `legal/transitional.jsonl` → Lean `Transitional` (old rule for facts before the cut-over, new rule after).

### 12.3 Structures specific to statutes / 법령 특유 구조

| Structure | Korean | Extracted to | Lean |
|---|---|---|---|
| Mutatis mutandis | 준용 (+ "이 경우 'A'는 'B'로 본다" 치환) | `legal/mutatis.jsonl` | `Mutatis.toNorm` |
| Deeming (irrebuttable) | 간주 "…로 본다" | `legal/deeming.jsonl` kind=deeming | `Deeming` (axiom) |
| Presumption (rebuttable) | 추정 "…로 추정한다" | `legal/deeming.jsonl` kind=presumption | `Presumption` (with `rebut`) |
| Nested exceptions | 본문 < 단서 < 단서의 단서 | IR exceptions | `Defeasible.Outcome` |
| Delegation limits | 위임입법의 한계 | `legal/ultra_vires.csv` | `DelegationScope`, `UltraVires` |
| Periods | 기간 (민법 §157 초일 불산입, §160, §161 공휴일 순연) | `legal/periods.jsonl`, `lawlean.graph.legal.deadline()` | `Period`, `WithinPeriod` |
| Definition scope | 정의 범위 (이 법/장/조에서, 특정 조항 풀이) | `legal/term_scope_conflicts.csv` | per-law vocabulary namespace |
| Constitutional decisions | 위헌·헌법불합치·한정위헌 | `legal/cc_decisions.jsonl` (+ `01c_ccourt.py`) | `CCDecision.voidFrom` |
| General principles | 신의칙·권리남용·비례원칙 | caveat on conclusions | `GeneralPrincipleCaveat` |
| Territorial scope | 조례의 지역 | `Norm.jurisdiction` | `Norm.jurisdiction` |

Constitutional Court data / 헌재 결정례: legalize-kr and precedent-kr don't have it; statute text has only ~13 annotations. Use `01c_ccourt.py import --file <csv>` with a list you download, or `fetch --oc <id>` against open.law.go.kr (endpoint unverified from here, check the guide).

Formal conclusions are "formal" only: general principles (신의성실 등) can change the outcome in an individual case. Reports say so.

### 12.4 Cycles by granularity / 단위별 순환 (`03f_unit_cycles.py`)

The law-level cycle (about 2,282 laws, 95% 2,226 to 2,295; 2,295 listed; 1,596 without the 349 later-text laws) mostly comes from collapsing provisions together. Full corpus, current versions (corpus pinned 2026-12-09; run `20261213-005300-analyses-s6a1` on graph `20261212-220727-graph-2e1a`):

| graph | cyclic SCCs | largest | note |
|---|---|---|---|
| law | 20 | about 2,282 laws (2,295 listed) | any article of A cites any article of B and back |
| article (조) | 1,626 | about 6,291 articles (6,514 listed; 95% 5,747 to 6,508) / 621 laws | 7.3% of articles sit in some cycle |
| unit (항·호·목) | about 915 (952 listed; 95% 839 to 950; 447 are two paragraphs of one article) | 15 units | real provision-to-provision cycles are small |
| term definitions | 61 | 8 articles, never across laws | what Lean actually has to order |

Consequence for Lean: norms point to other provisions only by `Uid` (`excRefs`, `overrides`), so reference cycles don't block compilation. Definitional dependencies (term graph) do, and they form only 61 small groups inside single laws. Order the vocabulary layer per article (topological order of the term graph) and put each of the 61 groups in one `mutual` block. The vocab/norm split stays, but it no longer has to follow the law-level SCC.
법령 단위 큰 순환은 조문을 법령으로 묶어서 생긴 것이고, Lean 이 순서를 지켜야 하는 정의어 의존은 작은 순환 61개뿐이다.

### 12.5 Terms defined in other laws / 다른 법령의 정의 (`03g_implicit_terms.py`)
A provision often uses a term it neither defines nor cites, while another law defines or regulates it: 친족 (민법 제767조 정의, 제777조 범위), 증언·감정 (민사소송법·형사소송법의 증인·감정 절차). 03g records these as **candidates with a confidence**, never as references:
- `definition` (0.8): an article titled "X의 정의/범위/의의/개념/뜻/종류" in a general law (민법, 형법, 민사소송법, 형사소송법, 행정기본법, 행정절차법 …);
- `defined` (0.6 general law, 0.45 a law the target cites): a formal "X란 …을 말한다";
- `institution` (0.5 / 0.35): an article titled exactly X in a code, or X as the headword of ≥3 titles there (증언거부권, 감정인의 지정 …): X is regulated there, not defined.
The ir packet shows them as "[다른 법령의 정의 후보]"; the model adopts a fitting one in `defs.borrowed_from` or rejects it in `issues` ("암묵정의 거부: 당사자" when 행정기본법's 당사자 = 처분의 상대방 does not fit). Generic words (업무, 법원, 관계 …) are on a stop list. A term with no candidate (법률자문) stays an open-texture/primitive concept.
