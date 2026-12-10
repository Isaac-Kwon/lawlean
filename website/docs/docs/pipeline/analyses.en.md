# Stage 3: Consistency analyses

`scripts/03_analyses.py --out out [--today 2026-12-09]` → `out/analysis/`

Consistency problems in the statutes, and priority signals for formalization, that can be found from the graph alone without an LLM. The numbers below are **first-pass, rule-based estimates** for the full corpus (5,786 laws) as of 2026-12-09.

## Outputs

| File | What it finds | Count | Use |
|---|---|---:|---|
| `broken_refs.csv` | references to deleted articles or numbers that do not exist | 12,924 | candidates for missed amendments or drafting errors → refcheck |
| `delegation_gaps.csv` | delegation wording with no subordinate law citing that article | 3,137 (of 61,792 delegating articles) | candidates for missing delegated legislation |
| `unanchored_subordinate.csv` | parent-law articles cited by a subordinate law but with no delegation wording | 10,942 | check the legal basis (separate out executive orders) |
| `sanction_map.csv` | penalty / administrative fine articles → articles whose violation they punish | 27,780 edges | ground truth for Lean `Sanction` |
| `unsanctioned_duties.csv` | articles in Acts with duty/prohibition wording but no sanction pointing at them | 28,095 | to classify as hortatory vs. binding |
| `term_conflicts.csv` | the same term defined differently across laws | 1,174 terms | name clashes when merging vocabularies |
| `hub_laws.csv` | laws most cited by other laws | 300 | vocabulary-layer priority |
| `open_texture.csv` | frequency of open-textured concepts | 19 kinds | primitive design |
| `pilot_candidates.csv` | Acts with 10–40 articles, a definitions article, few external refs | 200 | pilot formalization targets |
| `pending_changes.csv` | effective date after the reference date | 331 | amendments not yet in force → versioning needed |

!!! warning "False positives"
    We expect many false positives in `delegation_gaps` and `unsanctioned_duties`: subordinate laws that restate content instead of citing "법 제N조", and sanctions that live in another law, are not filtered out.

## Most-cited laws (top 15)

English titles on this site are informal glosses; the Korean title is authoritative.

| Law | Cited |
|---|---:|
| 자본시장과 금융투자업에 관한 법률 (Financial Investment Services and Capital Markets Act) | 5,045 |
| 조세특례제한법 (Restriction of Special Taxation Act) | 4,090 |
| 형법 (Criminal Act) | 3,698 |
| 국토의 계획 및 이용에 관한 법률 (National Land Planning and Utilization Act) | 3,607 |
| 민법 (Civil Act) | 3,494 |
| 전자정부법 (Electronic Government Act) | 3,377 |
| 소득세법 (Income Tax Act) | 3,351 |
| 건축법 (Building Act) | 2,896 |
| 상법 (Commercial Act) | 2,720 |
| 고등교육법 (Higher Education Act) | 2,474 |
| 법인세법 (Corporate Tax Act) | 2,366 |
| 관세법 (Customs Act) | 2,352 |
| 공공기관의 운영에 관한 법률 (Act on the Management of Public Institutions) | 2,304 |
| 개인정보 보호법 시행령 (Enforcement Decree of the Personal Information Protection Act) | 1,946 |
| 산지관리법 (Mountainous Districts Management Act) | 1,778 |

## Open-textured concepts

Number of units in which each phrase appears. These become `opaque` predicates in Lean and are reviewed by people.

| Phrase | Units | Phrase | Units |
|---|---:|---|---:|
| 필요하다고 인정 (deems necessary) | 15,235 | 적절한 (appropriate) | 1,454 |
| 필요한 경우 (where necessary) | 10,799 | 현저히 (significantly) | 1,180 |
| 지체 없이 (without delay) | 9,297 | 합리적 (reasonable) | 870 |
| 정당한 사유 (justifiable grounds) | 5,376 | 정당한 이유 (justifiable reason) | 651 |
| 공익 (public interest) | 4,293 | 현저한 (considerable) | 632 |
| 부득이한 (unavoidable) | 4,280 | 충분한 (sufficient) | 578 |
| 즉시 (immediately) | 3,215 | 명백히 (clearly) | 525 |
| 중대한 (serious) | 2,493 | 선량한 풍속 (good morals) | 94 |
| 상당한 (reasonable / considerable) | 2,315 | 사회질서 (social order) | 73 |
| 신의 (good faith) | 1,825 | | |

## Example term conflicts

Some defined terms mean different things in different laws. **"유족"** (bereaved family) is defined in 29 different ways across 32 laws, and **"공공기관"** (public institution) in 22 ways across 32 laws. That is why defined terms in Lean always live inside the law's namespace (`Lawlean.L011357.«공공기관»`).

## Pilot candidates (fewest external dependencies first)

| Law | Articles | External refs |
|---|---:|---:|
| 지속가능발전 기본법 (Framework Act on Sustainable Development) | 22 | 0 |
| 보안관찰법 (Security Surveillance Act) | 27 | 0 |
| 경범죄 처벌법 (Punishment of Minor Offenses Act) | 10 | 0 |
| 국군조직법 (Armed Forces Organization Act) | 16 | 0 |
| 국방개혁에 관한 법률 (Act on Defense Reform) | 31 | 0 |
| 방조제 관리법 (Seawall Management Act) | 13 | 0 |
| 국가보훈 기본법 (Framework Act on Veterans Affairs) | 31 | 0 |
| 경제사회노동위원회법 (Economic, Social and Labor Council Act) | 20 | 0 |

## 3b. Cross-corpus analyses {#3b}

`scripts/03b_ext_analyses.py --out out` → `out/analysis_ext/`

| File | What it finds |
|---|---|
| `delegation_chain.csv` | for each delegating statute article: is it cited by an Enforcement Decree, Rule, administrative rule or ordinance? |
| `ordinance_coverage.csv` | for each "as prescribed by ordinance" (`조례로 정한다`) article: how many local governments enacted an ordinance, out of how many |
| `ordinance_coverage_by_gov.csv` | per local government: share of ordinance-delegating articles it cites |
| `admrule_notice_links.csv` | "determined and publicly notified" (`정하여 고시`) articles → administrative rules citing them |
| `stale_refs_lower.csv` | administrative rules and ordinances citing deleted or non-existent statute articles (unreflected amendments) |
| `ordinance_families.csv` | ordinances with the same title once the local government's name is removed (for comparing against model ordinances) |
| `precedent_article_citations.csv` | decisions per article, current vs. former editions |
| `precedent_law_citations.csv` | decisions per law and share citing former editions |
| `precedent_hubs.csv` | most-cited decisions |
| `precedent_open_texture.csv` | open-textured concepts appearing in holdings × article |

The open-texture registry built by stage 3c is described in [Open texture & case law](../lean/open-texture.md#3c).

## Analyses possible after the LLM and Lean stages

- **Norm conflict detection**: one law prohibits what another permits — prove or refute `Conflict` in Lean.
- **Interpretive difficulty**: depth of exception-of-exception chains, length of *mutatis mutandis* chains.
- **Amendment history** (git log): which articles change most, how long subordinate laws lag after an amendment.
- **Case-law links**: how courts actually decide open-textured concepts → [Roadmap](../roadmap.md).
