# Stage 1: Enumeration

`scripts/01_enumerate.py --repo <legalize-kr> --out out [--only DIR ...]`

## Source layout (legalize-kr, observed 2026-12)

- Path: `kr/{law title without spaces}/{법률|시행령|시행규칙|대통령령|○○부령…}.md` (Act, Enforcement Decree, Enforcement Rule, Presidential Decree, Ministerial Ordinance …)
- YAML frontmatter: `법령ID` (law ID), `법령MST` (edition), `법령구분` (type), `시행일자` (effective date), `상태` (status)
- Divisions: `# 제1편` (part), `## 제1장` (chapter), `### 제1절` (section), `#### 제1관` (subsection). **Detect them by keyword, not by the number of `#`**: in a law without parts, chapters are `##`.
- Article: `##### 제14조의2 (title)` (Article 14-2)
- Paragraph: `**①**` (from the 16th on, `**<16>**`)
- Subparagraph: 2-space indent, `1\.` / `1의2\.`
- Item: 4-space indent, `가\.`. Deeper `1)` and `(1)` stay attached to the item text.
- After `## 부칙` come the addenda, one block per amendment. v0 leaves them out of the graph.

!!! info "Different laws in one directory"
    One directory can hold files with different law IDs (`법률(법률).md`). For example `국회에서의증언ㆍ감정등에관한법률/` contains both a law repealed in 1973 and the current one. Name resolution prefers the latest promulgation.

## Outputs

| File | Contents |
|---|---|
| `laws.jsonl` | one line per law: uid, law ID, title, type, parent law, article count … |
| `units.jsonl` | one line per article/paragraph/subparagraph/item: uid, parent uid, Korean label (`label_ko`), text … |
| `parsed/{uid}.json` | full parse tree per law (with addenda) |
| `enumerate_report.json` | parse anomaly stats (empty articles, out-of-order numbers, duplicate law IDs, subordinate laws without a parent) |

## Current numbers (2026-12-09)

5,786 laws / 208,178 articles / 422,063 paragraphs / 502,817 subparagraphs / 53,484 items. 0 parse errors, 0 out-of-order or duplicate numbers, 258 empty articles (mostly deleted).

23 subordinate laws have no parent found. Most are enforcement rules split per ministry, such as `○○부 소관 비상대비에 관한 법률 시행규칙`, or decrees whose parent act was renamed, such as `재생에너지 개발ㆍ이용ㆍ보급 촉진법 시행령`.
