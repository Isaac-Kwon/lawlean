# Ego network: parity with `scripts/07_visualize.py` (PV4)

The viewer's network page (`#/ego/<uid>`, `EgoView.svelte`, logic in `app/data/src/ego.ts`) and law map (`#/map`,
`MapView.svelte`, logic in `app/data/src/lawmap.ts`) replace the `ego` and `laws` commands of `07_visualize.py`.
`07_visualize.py` is marked deprecated; it is removed when every row below is "done" or "dropped on purpose".

## `07_visualize.py ego` (one law or article)

| 07 feature | Viewer | Status |
|---|---|---|
| centre is a law (`L…`) or an article (`L….A…`; a deeper unit uid works the article) | `#/ego/<law uid>`, `#/ego/<article uid>`; links from LawView, ArticleView and the map | done |
| references out and in | relations `Cites` and `Cited by` (article: from `article()` refs and `re/impact`; law: `lawmap` ref edges) | done |
| delegation | `Delegates to`, `Delegated by`; lower statute articles resting on an article (`basis`) | done |
| 준용 | article: targets of `re/bundles` mutatis (shown with their rule status) | done |
| lower rules: administrative rules and ordinances | article: `re/bundles` delegation and `re/impact` `lw` rows; nodes `R…` and `O…` | done; titles are not exported, the id is shown (contract gap) |
| bodies (기관) | article: `re/impact` `b`, read leniently | wired; the current data has none (`bodies` is null) |
| precedents | none: the analyses tree has no precedent edges | open (needs an export of `edges_precedent`) |
| `--depth N` | law: depth 1 or 2; article: depth 1, counts of deeper levels printed from `re/impact` `c` | done for law, partial for article |
| `--max-edges`, top edges only | at most 14 neighbours per relation, the rest folded into one `+N` node per relation | done (different rule, stated in the page) |
| articles folded into the 조 | neighbours are articles or laws, never units | done |
| colour and shape by corpus, line style by relation | shape by document kind (circle law, rounded box article, diamond administrative rule, hexagon ordinance, triangle body), line dash by relation, legend | done |
| node click shows details | every law and article node is a link to its own network; the title and kind are in the tooltip and the table | done |
| table of the edges (top 300) | table of every node with relation, kind, count | done |
| light and dark | all themes (light, dark, console, modern, mono); contrast tested | done |
| vis-network from a CDN | none: SVG drawn in-house, radial or force layout | done |
| standalone HTML file (`--html`) | the page is the viewer | dropped on purpose |
| not in 07: reading burden | dashed circle sized by the PA1 burden of the law (`pa/network/law_metrics.network.tsv`), with the numbers printed | new |

## `07_visualize.py laws` (law-to-law graph, top N)

| 07 feature | Viewer | Status |
|---|---|---|
| network of the N most cited laws | the map shows every law (domain, group, law boxes; folds), arcs by in-degree bin; search and the table sorted by "Cited by" give the top list | done |
| node size by citations | box size follows the number of articles; the citation count is the arc colour and the table column | changed on purpose |
| ranking files `top2000.md`, `ranking.csv`, `rank.svg`, histogram | `pa/network/top_laws.tsv` is exported; no viewer page yet | open (PV2 or a PA view) |
| strongly connected components, cycles, girth (`scc*`, `cycles*`, `law_girth.csv`) | none | open: stays in `lawlean.graph.citations.report` (run by `07_visualize.py laws`) |

## `07_visualize.py dashboard`

Not replaced by PV4. The charts move to PV3.
