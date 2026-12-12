# Gold review page · 정답 라벨 검토 페이지

`index.html` is a self-contained page: no server, no build, no network. Open it from disk (`file://`) or host it anywhere static. You load jsonl files into it, review, and export the reviewed jsonl.

`index.html` 하나로 동작합니다. 파일을 넣고 검토한 뒤 검토된 jsonl 을 내려받습니다. 서버·네트워크가 필요 없습니다.

## Browse model answers without gold · 정답 없이 답 보기

Drop a model answer file together with `OUT/units.jsonl` (answers first, or both at once) and open **Answers · 답 보기**. Works for `OUT/sym_run/<name>/answers.jsonl` (13_sym_run) and `OUT/sym/<stamp>/answers.jsonl` (sym_trial): accepted try or else the latest, errors, per-slot formulas (vars, subject, cond, act, exempt, alt, axes), new vocabulary, sanctions, deemings, every try. Also works for IR outputs (`{key, result}`: bench raw, `OUT/llm/ir/*.jsonl`) with kind/role/addressee/object per slot. Slots sit next to their units in the article text; click a chip or a row to match them. <kbd>[</kbd> <kbd>]</kbd> move between articles. If a gold file is also loaded, articles that have gold link to the review screen.

## Workflow · 사용 순서

1. Open `viewer/review/index.html` in a browser.
2. Type your name in **Reviewer** (top right).
3. Drop files (the type is detected from the content):
   - **Gold:** `gold/ir.compact.jsonl` (source for ir and classify), `gold/ir.jsonl` (provides the slot → unit map), `gold/classify.jsonl`, `gold/refcheck.jsonl`.
   - **Model outputs**, any number: `gold/baselines/<model>/*.jsonl`, `OUT/bench/raw_*/*.jsonl`, `OUT/llm/<task>/*.jsonl` (rows with `key` + `result`). Rename files if two have the same name, since the file name is part of the label.
   - **Article text** (for slot highlighting): `OUT/units.jsonl` works directly (~500 MB streams in ~5 s and only the gold articles are kept), or cut it first:
     `python viewer/review/extract_units.py --units OUT/units.jsonl gold/ir.jsonl gold/refcheck.jsonl > review_units.jsonl`
   - **Implicit-term candidates** (optional, 정의 후보): `OUT/implicit_terms.jsonl` from stage 03g. Shown under the article text as candidate definitions in other laws. They are name matches, not references: use them as a hint when filling `refs`, and check the text first (e.g. a term may be defined by an explicit cross-reference in the same law).
   - **Conventions** (optional): `gold/README.md`. Without it the page uses its built-in copy (2026-12-09).
4. Review: the list shows progress and where loaded models disagree with gold. Open an item.
5. **Export**: downloads `<name>.reviewed.jsonl` for every loaded gold file, plus `review_log.jsonl` (one line per reviewed item: `before`, `after`, reviewer, time, `changed`). Replace the files in `gold/` with the reviewed ones and commit.

Reviews are kept in the browser's local storage until you export (and after; "Clear saved reviews" on the Files page removes them), so a reload doesn't lose work.

## Keys · 단축키

| Key | Action |
|---|---|
| `j` / `k` (↓/↑) | next / previous slot |
| `1`–`9` `0` `-` `=` `\` | set the focused slot's kind: obligation, prohibition, permission, right, power, constitutive, declaration, delegation, sanction, definition, deeming, presumption, mutatis |
| `b` | refcheck: toggle broken |
| `e` | edit the focused slot's act (refcheck: target) |
| `Esc` | leave a field |
| `a` | accept (save as reviewed) and go to the next unreviewed item |
| `Ctrl/Cmd+S` | save (also inside fields) |
| `[` / `]` | previous / next item |
| `?` | keys and labeling conventions |

Click a model chip to copy its kind (or category). Click a highlighted sentence on the left to focus its slot.

## Category v2 · 조문 분류

The category list is the 14-value v2 role enum (gold/category_v2.md) with Korean labels. v1 values in gold or model files are converted on load (`convert_v1` rules) and model chips compare the converted value. The gold label's own scores are shown under the select; a dashed chip or `?` marks an ambiguous label, with its runner-up. If you change the category, export writes your label, keeps the old top-1 as the runner-up (`cat2` / `category_score.alt`) and drops the old scores, since they belonged to the previous label.

## Norm axes · 규범 축 (role, addressee, object)

Each slot has `role` (18 values), `to` (addressee 수범자, comma-separated) with `to_class`, and `obj` (object 대상) with `obj_class`; <kbd>r</kbd> jumps to the role field. The gold label's role scores and runner-up are shown next to the select, and IR model chips (click to copy) show each model's role. "Derived 집계" recomputes the article category, paragraph categories and role profile from the roles as you edit (same rule as `lawlean/llm/categories.py derive_categories`); **use 적용** copies the derived category into the category field. The full spec (`gold/norm_axes.md`) is built in under **?** → Norm axes, or drop a newer copy of the file on the Files page. Export writes `role/to/to_class/obj/obj_class` into compact rows (a changed role keeps the old one as `r2` and drops `rs`) and `role/addressee/addressee_class/object/object_class` into `ir.jsonl` norms, plus `norm_roles`.

## What export writes · 내보내는 내용

Every reviewed row gets `reviewed: true`, `reviewer`, `reviewed_at` (ISO time) and the edited `note`. If the label itself changed, also `labeler: "human"` and `labeler_original` (the previous labeler).

- `ir.compact.jsonl`: `answer.category`, `answer.ot`, and per slot `kind`, `subj`, `act`, `refs`, `issues_`. Conditions, exceptions, penalties are shown read-only.
- `ir.jsonl` / `classify.jsonl`: the same edits mirrored (`category`, `norm_kinds`, `refs`, norm `kind`/`subject`/`action`/`refs`, `open_texture`), so scores reflect the review even before `gold/build_gold.py` is rerun.
- `refcheck.jsonl`: `decisions` (target, broken, reason) and `broken`.

Rows you did not review are written back unchanged.
