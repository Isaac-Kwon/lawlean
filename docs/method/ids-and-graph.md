# Enumeration, IDs and the reference graph

Section numbers (§) follow the index in [INSTRUCTIONS.md](../../INSTRUCTIONS.md).

## 2. Stage 1: enumeration and IDs / 열거와 ID

### 2.1 Source layout (legalize-kr, observed 2026-12)
- `kr/{법령명 without spaces}/{법률|시행령|시행규칙|대통령령|○○부령…}.md`, with YAML frontmatter `법령ID`, `법령MST`, `법령구분`, `시행일자`, `상태`.
- Divisions: `# 제1편`, `## 제1장`, `### 제1절`, `#### 제1관`. Detect them by keyword, not by the number of `#` (a law without 편 has 장 at `##`).
- Article (조): `##### 제14조의2 (제목)`. Paragraph (항): `**①**` (from 16 on, `**<16>**`). Item (호): two-space indent `1\.` / `1의2\.`. Sub-item (목): four spaces `가\.`. Lower levels `1)`, `(1)` stay in the sub-item text.
- After `## 부칙` come the addenda blocks, one per amendment (transitional rules are extracted in §12.2).
- One directory can hold files with different 법령ID (`법률(법률).md`). Example: `국회에서의증언ㆍ감정등에관한법률/` holds both a law repealed in 1973 and the current one → name resolution prefers the latest promulgation.

### 2.2 ID scheme (stable keys)
```
L{법령ID}                    law          L001706 = 민법
  .A{조}[_{가지}]            article      L001706.A14_2 = 민법 제14조의2
  .P{항}                     paragraph
  .I{호}[_{가지}]            item         L011357.A2.I1_2 = 개인정보 보호법 제2조제1호의2
  .S{목}[_{가지}]            sub-item(가=1) L011357.A2.I1.S3 = 제2조제1호다목
L{법령ID}.B{공포번호}          addenda block of one amending act   L001327.B8793
  .A{조}[_{가지}]            article of that block               L001327.B8793.A2
```
- A 부칙 article is not a unit of the statute, so it has its own id, keyed by the promulgation number of the amending act (`부칙 <제8793호,…>`). A block without a number keeps `L{법령ID}.부칙`. `lawlean/corpus/buchik.py` builds and parses these ids; `scripts/pipa_build.py` uses the same shape.
- Citations of a 부칙 article by act number ("법률 제N호 X법 일부개정법률 부칙 제M조") are edges of kind `buchik_ref` in `edges.jsonl`, with `dst` of this form. They are not `ref` edges and are not counted in `law_edges.csv`. 헌법재판소 annotations inside a 부칙 take the 부칙 article as `target`.
- The key is `법령ID`, which survives amendments. `법령MST` changes with every amendment and is used only to mark versions (`L{법령ID}@{MST}`).
- IDs are ASCII so they work as Lean names, file names and DB keys. The Korean label is kept separately in `label_ko`.
- A full revision that renumbers articles can make the same ID point to different text → always record `법령MST` (version) next to formalized results.

### 2.3 Current counts (corpus pinned 2026-12-09)
Laws and rules 5,793 (1,766 Acts, 2,041 decrees, 1,986 other rules) / article headings 208,312 (about 195,800 not deleted) / paragraphs 422,494 / items 503,157 / sub-items 53,505. Parse errors 0, numbering reversals or duplicates 0, empty articles 258 (mostly deleted). Counted 2026-12-12 by the enumeration of the graph run `20261212-220727-graph-2e1a`. An earlier count of 5,786 laws came from an older working copy that differs from the pinned corpus.

---

## 3. Stage 2: name and reference graph / 이름·참조 관계도

### 3.1 Edge kinds (`edges.jsonl`)
| kind | meaning | example |
|---|---|---|
| `ref` | unit → unit reference | `제15조제1항제2호`, `「형법」 제283조`, `같은 항 제1호` |
| `delegation` | delegation to a lower instrument | `대통령령으로 정하는` → uid of the 시행령 |
| `mutatis` | 준용 (applies another provision with changes) | `…를 준용한다` (targets are the refs in the same sentence) |
| `attachment` | appended tables and forms | `별표 1`, `별지 제2호서식` |

`via` records how a reference was resolved: `ext` (「」), `same_law` (같은 법), `parent` (법/영), `this` (이 법), `internal`, `same_article`, `same_paragraph`, `relative` (전조·전항), `…+list` (inherited inside a list). `ambiguous=true` and `dst_missing` are the input of 4b (refcheck).

### 3.2 Resolution rules (`lawlean/graph/refs.py`)
1. 「법령명」 → normalize (drop spaces, `·`→`ㆍ`) and look up titles and former titles. With several matches, prefer in force and latest promulgation.
2. `법 제N조` inside a 시행령/시행규칙 → the parent statute; `영 제N조` inside a 시행규칙 → the 시행령. Alias declarations such as `「X」(이하 "법"이라 한다)` are handled.
3. Missing upper levels are filled from the previous reference inside a list (`제3조, 제5조 및 제7조`, `제15조제1항제2호 또는 제3호`, `부터/까지/내지`, parenthetical `(제3호는 제외한다)`), otherwise from the current position.
4. `같은 조/같은 항` → the previous target (the law is inherited too). `같은 법 시행령` → the 시행령 of the previous external law.
5. Numbers that are not article references are dropped: `별지 제N호서식`, `별표 N 제M호`, `같은 표`, `법률 제NNNN호`, `○○협정 제N조`.
6. In `「형법」 제2편제30장 … 중 제283조` the law is inherited across "중" after a division.

### 3.3 Defined terms (`terms.jsonl`)
- `main`: `"X"란 … 말한다` (definition articles). Scope: article title contains "정의" or text says "이 법에서" → whole law; "이 조에서 / 이 장에서" → that part. Definitions that only explain a phrase of one provision (`법 제N조에서 "X"란`) have scope `provision` (§12.3).
- `abbr`: `(이하 "X"라 한다)` short names. Without an explicit limit such as `이하 이 조에서`, the scope is **the rest of the law from that point [assumption: drafting practice]**.
- `delegation_fill`: a 시행령 sentence such as `"대통령령으로 정하는 기간"이란 …`. It is not a definition; it **fills a delegated matter** and is paired with the delegation edge.
- `term_uses.jsonl`: units in the same law where a defined term appears (longest match). Particles and homonyms are not filtered **[limitation]**.

### 3.4 Formalization order
- `law_order.json`: SCCs over inter-law references plus parent relations, ordered "dependencies first".
  The law graph has a **giant cycle of about 2,280 laws** (2,295 listed; estimate 2,282, 95% interval 2,226 to 2,295; 1,596 without the 349 later-text laws), so a Lean import DAG per law is impossible. Hence the **two-layer structure** of §5.2. §12.4 shows that at the level that matters for Lean (definitions) cycles are small.
- `article_order/{uid}.json`: the same computation over references between articles of one law. Term dependencies are handled in the vocabulary layer first and excluded here.

### 3.5 Current quality (full corpus)
Figures from graph run `20261212-220727-graph-2e1a` (pinned corpus, 2026-12-12) and its check against law.go.kr, run `20261212-221818-verify-refs-471e`. All flagged rows are review candidates.
- Of 787,205 reference edges (377,608 across laws, 409,597 within one law), 782,108 (99.4%) resolve to a law. The 5.1k unresolved include renamed or repealed laws (e.g. `재생에너지 개발ㆍ이용ㆍ보급 촉진법`), treaties, and laws missing from the repository → see `unresolved_names.json` and add a `--aliases` JSON.
- 6.7k references (0.9%) resolve to a law but not to a unit: some are real drafting errors or missed amendments, some are extractor limits → `analysis/broken_refs.csv` → refcheck, and `03e_temporal.py drift` tells which amendment broke them.
- Delegation edges: 87,606. Quoted wording of a parent's delegation (a decree repeating "대통령령으로 정하는") is no longer an edge (25,191 phrases). 78,855 edges match a delegation that law.go.kr lists from the same unit or article.
- Seeded samples of edges were judged by a model, not by a person: 97 of 100 reference edges and 40 of 40 API-confirmed delegation edges were right. The estimates are optimistic until a person checks them.
