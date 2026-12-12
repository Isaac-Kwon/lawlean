# Stage 2: Name & reference graph

`scripts/02_build_graph.py --out out [--aliases aliases.json]`

## Edge kinds (`edges.jsonl`)

| kind | Meaning | Example |
|---|---|---|
| `ref` | unit → unit reference | `제15조제1항제2호` (Art. 15(1)2), `「형법」 제283조` (Criminal Act Art. 283), `같은 항 제1호` (subpara. 1 of the same paragraph) |
| `delegation` | delegation to subordinate law | `대통령령으로 정하는` ("as prescribed by Presidential Decree") → the decree's law uid |
| `mutatis` | application *mutatis mutandis* | `…를 준용한다` (target is the ref in the same sentence) |
| `attachment` | annexed tables and forms | `별표 1` (Annex 1), `별지 제2호서식` (Form 2) |

`via` records how an edge was resolved: `ext` (「」), `same_law`, `parent` (법/영 = the Act / the Decree), `this` (이 법, this Act), `internal`, `same_article`, `same_paragraph`, `relative` (전조·전항, preceding article/paragraph), `…+list` (carried over in a list). Edges with `ambiguous=true` or `dst_missing` become input to [4b refcheck](llm.md).

## Resolution rules (`lawlean/graph/refs.py`)

1. **「Law title」** → normalize (drop spaces, `·`→`ㆍ`) and look up in the title and original-title index. With several matches, prefer the one in force and most recently promulgated.
2. **`법 제N조`** inside a decree or rule → the parent Act; **`영 제N조`** inside a rule → the Enforcement Decree. Abbreviation declarations such as `「X」(이하 "법"이라 한다)` ("hereinafter the Act") are handled too.
3. **Filling in missing higher units**: in a list (`제3조, 제5조 및 제7조`, `제15조제1항제2호 또는 제3호`, `부터/까지/내지` ranges, parentheticals like `(제3호는 제외한다)`), take them from the previous reference; otherwise from the current position.
4. **`같은 조` / `같은 항`** (the same article / paragraph) → the previous reference target, law included. `같은 법 시행령` (the Enforcement Decree of the same Act) → the decree of the previous external law.
5. **Drop numbers that are not provision references**: `별지 제N호서식`, `별표 N 제M호`, `같은 표`, `법률 제NNNN호` (Act No.), `○○협정 제N조` (treaty articles).
6. When a division is followed by "중" (`「형법」 제2편제30장 … 중 제283조`), the law carries over.

## Defined terms (`terms.jsonl`)

| Kind | Pattern | Scope |
|---|---|---|
| `main` | `"X"란 … 말한다` ("X" means …) | "정의" (definitions) in the article title or "이 법에서" (in this Act) → whole law. "이 조에서/이 장에서" (in this article/chapter) → that scope |
| `abbr` | `(이하 "X"라 한다)` (hereinafter "X") | unless narrowed (`이하 이 조에서`), **the rest of the law from that point** *[assumption: drafting practice]* |
| `delegation_fill` | a decree's `"대통령령으로 정하는 기간"이란 …` | not a definition but **a sentence filling in a delegated matter**; paired with the delegation edge |

`term_uses.jsonl` lists units in the same law where a defined term string appears (longest match). Particles and homonyms are not filtered.

## Formalization order

- `law_order.json`: groups laws into strongly connected components (SCC) by cross-references and parent relations, then sorts them dependencies-first.
- `article_order/{uid}.json`: the same computation on article-to-article refs inside one law. Defined-term dependencies are excluded because the vocabulary layer handles them first.

!!! warning "A cycle of 2,290 laws"
    The law graph has 20 cycles, the largest of which contains **2,290 laws**. That means there is no Lean import DAG at the level of laws, which is why we use the two-layer design (vocabulary / norms) described in [Lean design](../lean/index.md#two-layer). At finer granularity the cycles are small: see [Cycles by granularity](#cycles).

## Cycles by granularity (`03f_unit_cycles.py`) {#cycles}

The 2,290-law cycle mostly comes from collapsing provisions into laws: it appears as soon as *some* article of A cites *some* article of B and back. `scripts/03f_unit_cycles.py --out out` looks at three finer graphs (full corpus, current versions):

| Graph | Cyclic SCCs | Largest | Note |
|---|---:|---|---|
| law | 20 | 2,290 laws | any article of A cites any article of B and back |
| article (조) | 1,637 | 6,536 articles / 619 laws | 7.4% of articles sit in some cycle |
| unit (항·호·목) | 985 | 15 units | real provision-to-provision cycles are small |
| term definitions | 61 | 8 articles, never across laws | what Lean actually has to order |

Self-loops (an article citing itself) are not counted. Output: `analysis/unit_cycles.json`, `unit_cycles.md`, `article_cycles.csv`. What this means for Lean is in [Lean design](../lean/index.md#two-layer).

## Current quality (full corpus)

| Item | Count |
|---|---:|
| References resolved to a law | 763,016 (97.7%) |
| Law not resolved | 18,248 |
| Law resolved but target unit missing | 12,035 (1.5%) |
| Delegation edges | 109,669 |
| *Mutatis mutandis* edges | 13,138 |
| Annex/form edges | 48,622 |
| Defined terms (main / abbr / delegation_fill) | 14,903 / 58,453 / 19,919 |
| Defined-term uses | 588,108 |
| Distinct unresolved law titles | 741 |

Most unresolved names are renamed or repealed laws (e.g. `재생에너지 개발ㆍ이용ㆍ보급 촉진법`), treaties, and laws not in the repository. Check `unresolved_names.json` and add them with an `--aliases` JSON (`{"old title": "law ID"}`).

## Viewing in graph tools

`law_nodes.csv` and `law_edges.csv` are the graph aggregated per law and can be imported straight into Gephi or Neo4j.
