# SPDX-License-Identifier: Apache-2.0
"""view.json of the parsing-only surveys (lawlean.view/v1, docs/contracts/view.md): steps, intermediate outputs and tables.

`build` turns what a survey run left in its directory plus the phases `Ctx.progress` saw into a view: one step per phase
that ran (in order) and a last step that wrote the files; every file an output (the per-law and sample tables are marked
intermediate); a counts view; a precision view when a sample was judged; and a table view per tsv with column labels in
English and Korean. Findings are review candidates, never errors (label `review_candidates`).

PA5 (penalty): every figure that depends on the conversion table is provisional and held from publication. Its tables, its
counts and its text view carry the label `held` ("held, waits on review"), and no preview row of a held table is copied into
the view. The label only describes the files; nothing here changes what the exporter publishes.
"""
from __future__ import annotations

import re
from dataclasses import dataclass, field
from pathlib import Path

from lawlean.platform import view

HELD = "held"
HELD_TEXT = ("held, waits on review", "보류, 검토 대기")
# key -> (English, Korean, type). `id` and `lawid` columns are checked against the values: a law id or a unit id is chosen by the rows.
_COLS = """
uid|Unit or law|조문 또는 법령|id
article|Article|조문|id
law_uid|Law ID|법령 ID|lawid
law|Law|법령|lawid
title|Title|제목|text
kind|Kind|종류|text
law_kind|Kind of law|법령 종류|text
ministry|Ministry|소관 부처|text
domain|Domain|분야|text
force|In force at the pin|기준일 시행 여부|text
promulgated|Promulgated|공포일|date
group|Sample group|표본 묶음|text
key|Key|키|text
verdict|Hand verdict|수작업 판정|text
reason|Reason|판정 이유|text
sentence|Sentence|문장|text
text|Text|본문|text
raw_text|Raw text|원문|text
snippet|Snippet|발췌|text
evidence_uid|Evidence unit|근거 조문|id
evidence|Evidence|근거 문장|text
metric|Metric|지표|text
rank|Rank|순위|int
value|Value|값|number
in_degree|In-degree|들어오는 인용 수|int
out_degree|Out-degree|나가는 인용 수|int
pagerank|PageRank|페이지랭크|number
kcore|k-core|k-코어|int
betweenness|Betweenness|매개 중심성|number
community|Community|공동체|text
community_size|Community size|공동체 크기|int
community_domain|Community domain|공동체 분야|text
community_share|Community share|공동체 비중|percent
size|Size|크기|int
domain_laws|Laws of the domain|분야 소속 법령 수|int
in_force|In force|시행 중|int
not_yet|Not yet in force|시행 전|int
not_yet_in_force|Not yet in force|시행 전|int
top_laws|Top laws|상위 법령|text
burden_laws|Reading burden: laws|읽기 부담 법령 수|int
burden_articles|Reading burden: articles|읽기 부담 조문 수|int
burden_depth|Reading depth|읽기 깊이|int
burden_d1|Articles at distance 1|거리 1 조문 수|int
burden_d2|Articles at distance 2|거리 2 조문 수|int
burden_d3|Articles at distance 3|거리 3 조문 수|int
burden_weighted|Weighted burden|가중 읽기 부담|number
own_domain_in_community|Own domain in community|자기 분야 비중|percent
mismatch|Domain mismatch|분야 불일치|bool
citing_laws|Citing laws|인용하는 법령 수|int
citing_articles|Citing articles|인용하는 조문 수|int
deleted|Deleted|삭제 여부|bool
example_citers|Example citers|인용 예시|text
branch|Branch article|가지 조문|bool
n_units|Units|단위 수|int
n_chars|Characters|글자 수|int
n_sentences|Sentences|문장 수|int
max_sentence_len|Longest sentence|가장 긴 문장|int
mean_sentence_len|Mean sentence length|평균 문장 길이|number
max_depth|Nesting depth|항목 깊이|int
dampi|Provisos|단서|int
igyeongu|Exceptions (이 경우)|이 경우 조항|int
danseo|Provisos (단서)|단서 조항|int
paren_depth|Parenthesis depth|괄호 깊이|int
quotes|Quotations|따옴표 수|int
quote_per_sentence|Quotations per sentence|문장당 따옴표|number
score|Complexity score|복잡도 점수|number
n_laws|Laws|법령 수|int
n_articles|Articles|조문 수|int
n_live|Live articles|현행 조문 수|int
deleted_shell_share|Deleted shell share|삭제 조문 비중|percent
branch_share|Branch article share|가지 조문 비중|percent
branch_density|Branch density|가지 조문 밀도|percent
year|Promulgation year|공포 연도|text
used_before_defined|Used before defined|정의 전 사용|int
before_definition_article|Before the defining article|정의 조문 이전|int
full_after_defined|Full form after definition|정의 후 전체 표기|int
abbr_never_used|Abbreviation never used|약칭 미사용|int
term_never_used|Term never used|용어 미사용|int
total|Total|합계|int
term|Term|용어|text
full_form|Full form|전체 표기|text
scope|Scope|적용 범위|text
n_hits|Hits|적중 수|int
article_title|Article title|조문 제목|text
instrument|Instrument|위임 형식|text
instrument_group|Instrument group|위임 형식 묶음|text
class|Scope class|범위 분류|text
rule|Rule|규칙|text
subtype|Subtype|세부 유형|text
what|Delegated matter|위임 사항|text
penal|Penal|벌칙 관련|bool
duty|Duty|의무|text
candidate|Review candidate|검토 후보|bool
candidates|Review candidates|검토 후보 수|int
stated|Stated|범위 명시|int
partial|Partly stated|일부 명시|int
blanket|Blanket|포괄|int
unclassified|Unclassified|미분류|int
n_delegations|Delegations|위임 수|int
n_stated|Stated|범위 명시|int
n_partial|Partly stated|일부 명시|int
n_blanket|Blanket|포괄|int
n_procedure|Procedure|절차|int
n_unclassified|Unclassified|미분류|int
blanket_share|Blanket share|포괄 비중|percent
noun|Procedure noun|절차 명사|text
found_in|Found in|발견 위치|text
role|Role|역할|text
amount|Amount|수량|number
unit|Unit|단위|text
days|Days|일수|number
outlier|Outlier|이상치|bool
side|Side|방향|text
surface|Surface form|표면 표기|text
n|Count|건수|int
laws|Laws|법령 수|int
n_in_force|In force|시행 중|int
n_not_yet|Not yet in force|시행 전|int
min|Minimum|최솟값|number
p50|Median|중앙값|number
p90|90th percentile|90분위|number
max|Maximum|최댓값|number
mode|Mode|최빈값|number
mode_share|Mode share|최빈값 비중|percent
lower_fence|Lower fence|하한 울타리|number
upper_fence|Upper fence|상한 울타리|number
open_texture|Open texture|열린 구조|bool
top_values|Top values|상위 값|text
procedure|Procedure|절차|text
n_periods|Periods|기간 수|int
n_assigned|Assigned|절차에 배정|int
n_outliers|Outliers|이상치 수|int
outlier_share|Outlier share|이상치 비중|percent
body_id|Body ID|기관 ID|text
body|Body|기관|text
creator_law_uid|Creating law ID|설치 법령 ID|lawid
creator_law|Creating law|설치 법령|lawid
creator_uid|Creating unit|설치 조문|id
creator_promulgated|Creator promulgated|설치 법령 공포일|date
how|How created|설치 방식|text
sub_body|Sub-body|하위 기관|bool
generic|Generic name|일반 명칭|bool
src_uid|Referring unit|인용 조문|id
src_article|Referring article|인용 조항 조문|id
src_law|Referring law|인용 법령|lawid
edge|Edge|관계|text
ambiguous|Ambiguous|모호|bool
n_creators|Creators|설치 근거 수|int
a|Name A|이름 A|text
b|Name B|이름 B|text
why|Why similar|유사 이유|text
a_laws|Laws of A|A의 법령|text
b_laws|Laws of B|B의 법령|text
a_uid|Unit of A|A의 조문|id
b_uid|Unit of B|B의 조문|id
bodies_created|Bodies created|설치한 기관 수|int
refs_out|References out|나가는 인용|int
refs_in_other_laws|References from other laws|타법의 인용|int
id|Rule|규칙|text
label|Label|이름|text
basis|Basis|근거|text
source|Source|출처|text
suggestion|Suggestion|제안|text
occurrences|Occurrences|출현 수|int
occurrences_in_force|Occurrences in force|시행 중 출현 수|int
occurrences_not_yet|Occurrences not yet in force|시행 전 출현 수|int
laws_in_force|Laws in force|시행 중 법령 수|int
laws_not_yet|Laws not yet in force|시행 전 법령 수|int
share_of_in_force_laws|Share of in-force laws|시행 중 법령 비중|percent
rules_hit|Rules hit|적중한 규칙 수|int
cluster|Cluster|군집|text
n_forms|Forms|형태 수|int
majority_laws|Laws with the majority form|다수 형태 법령 수|int
majority_share|Majority share|다수 형태 비중|percent
majority_form|Majority form|다수 형태|text
slots|Slots|가변 자리|text
fill_in_only_units|Fill-in-only units|채움만 다른 단위|int
form_laws|Laws with this form|이 형태의 법령 수|int
similarity|Similarity|유사도|number
numeric_change|Numeric change|숫자 차이|bool
diff|Difference|차이|text
raw_majority|Raw majority form|다수 형태 원문|text
exemption|Due-care proviso|면책 단서|bool
exemption_form|Proviso wording|단서 문구|text
deviant_units|Deviant units|이탈 단위 수|int
yangbeol_articles|양벌규정 articles|양벌규정 조문 수|int
yangbeol_without_exemption|양벌규정 without the proviso|단서 없는 양벌규정|int
sanction_records|Sanction records|벌칙 기록 수|int
max_prison_months|Longest term (months)|최장 징역(개월)|number
max_fine_won|Largest fine (won)|최대 벌금(원)|number
max_gwataeryo_won|Largest 과태료 (won)|최대 과태료(원)|number
cited|Cited duty articles|인용한 의무 조문|text
category|Category|구분|text
prison_months|Term (months)|징역(개월)|number
fine_won|Fine (won)|벌금(원)|number
ratio|Implied ratio (won per month)|환산 비율(월당 원)|number
severity|Severity|엄중도|number
type|Duty type|의무 유형|text
bin|Amount bin|금액 구간|text
table_row|Table row|환산표 행|text
won_per_month|Won per month|월당 원|number
band|Band|범위|text
records_with_both|Records with term and fine|징역과 벌금이 모두 있는 기록|int
inside_band|Inside the band|범위 안|int
outside_band|Outside the band|범위 밖|int
articles|Articles|조문 수|int
median_severity|Median severity|엄중도 중앙값|number
fence_low|Lower fence|하한 울타리|number
fence_high|Upper fence|상한 울타리|number
ref_article|Reference article|기준 조문|id
direction|Direction|방향|text
ref_cited|Reference cited|기준 조문의 인용|text
ref_prison_months|Reference term (months)|기준 징역(개월)|number
ref_fine_won|Reference fine (won)|기준 벌금(원)|number
ref_severity|Reference severity|기준 엄중도|number
condition|Condition|요건|text
head_sentence|Head sentence|첫 문장|text
"""
COLS: dict[str, tuple[str, str, str]] = {}
for _line in _COLS.strip().splitlines():
    _k, _en, _ko, _t = _line.split("|")
    COLS.setdefault(_k, (_en, _ko, _t))          # the first line of a key wins
RULE = re.compile(r"^(?:n_)?(S\d+)$")


def column(key: str, override: dict | None = None, values: list | None = None) -> dict:
    """Column spec of a tsv header key: English and Korean labels and a type; id columns get law_id or unit_id by the values."""
    if override and key in override:
        en, ko, typ = override[key]
    elif key in COLS:
        en, ko, typ = COLS[key]
    elif RULE.match(key):
        rid = RULE.match(key).group(1)
        en, ko, typ = f"Hits of rule {rid}", f"규칙 {rid} 적중", "int"
    else:
        en, ko, typ = key.replace("_", " "), key.replace("_", " "), "text"
    if typ in ("id", "lawid"):               # a unit id or a law id by the rows; with no rows the usual one of the key
        vals = [v for v in (values or []) if v not in (None, "")]
        if not vals:
            typ = "unit_id" if typ == "id" else "law_id"
        elif all(isinstance(v, str) and view.UNIT_ID.match(v) for v in vals):
            typ = "unit_id" if any(".A" in v for v in vals) else "law_id"
        else:
            typ = "text"
    return view.col(key, en, typ, ko)


@dataclass
class T:
    """What a result file is. `step` is the phase that made the data (the last step when it did not run); `held` marks PA5 files."""
    title: str
    ko: str
    step: str = ""
    intermediate: bool = False
    held: bool = False
    sort: str = ""
    cols: dict = field(default_factory=dict)


@dataclass
class Spec:
    title_ko: str
    steps: dict                       # phase -> (English, Korean)
    tables: dict                      # file name -> T
    held_counts: tuple = ()           # count keys that depend on held data (PA5)
    method: tuple = ()                # (English, Korean) text view, optional


UNIT = {"unit": ("Unit", "단위 조문", "id")}


def _law_metrics(en: str, ko: str, step: str = "") -> T:
    return T(f"Per-law metrics: {en}", f"법령별 지표: {ko}", step, intermediate=True, cols={"uid": ("Law", "법령", "law_id")})


def _samples(step: str = "") -> T:
    return T("Hand-judged sample (30 rows per group)", "수작업 판정 표본 (묶음당 30행)", step, intermediate=True)


SPECS: dict[str, Spec] = {
    "survey_network": Spec("법령 네트워크 구조", {
        "graph": ("Read the law graph", "법령 그래프 읽기"), "edges": ("Read the citation edges", "인용 간선 읽기"),
        "pagerank": ("PageRank", "페이지랭크"), "kcore": ("k-core", "k-코어"), "betweenness": ("Betweenness", "매개 중심성"),
        "communities": ("Communities", "공동체 탐지"), "burden": ("Reading burden", "읽기 부담"), "articles": ("Article-level network", "조문 단위 네트워크")},
        {"law_metrics.network.tsv": T("Per-law network metrics", "법령별 네트워크 지표", "burden", True, cols={"uid": ("Law", "법령", "law_id")}),
         "top_laws.tsv": T("Top laws per metric", "지표별 상위 법령", "burden", sort="rank", cols={"uid": ("Law", "법령", "law_id"), "article": ("Article", "조문", "id")}),
         "top_articles.tsv": T("Top articles per metric", "지표별 상위 조문", "articles", sort="rank"),
         "communities.tsv": T("Communities of laws", "법령 공동체", "communities", sort="-size"),
         "community_mismatch.tsv": T("Laws whose community differs from their domain (review candidates)", "공동체와 분야가 다른 법령 (검토 후보)", "communities")}),
    "survey_complexity": Spec("조문 복잡도", {
        "units": ("Read the units", "조문 단위 읽기"), "aggregate": ("Aggregate by law, ministry and year", "법령, 부처, 연도별 집계")},
        {"article_metrics.complexity.tsv": T("Per-article complexity metrics", "조문별 복잡도 지표", "units", True),
         "law_metrics.complexity.tsv": _law_metrics("complexity", "복잡도", "aggregate"),
         "by_ministry.tsv": T("By ministry", "부처별", "aggregate", cols={"key": ("Ministry", "소관 부처", "text")}),
         "trend_by_year.tsv": T("By promulgation year", "공포 연도별", "aggregate", cols={"key": ("Promulgation year", "공포 연도", "text")}),
         "top_articles.tsv": T("Most complex articles", "가장 복잡한 조문", "aggregate", sort="rank", cols={"law": ("Law", "법령", "text")})}),
    "survey_abbrev": Spec("약칭과 정의어 일관성", {"units": ("Read the units and match terms", "조문 읽기와 용어 대조")},
        {"items.tsv": T("Abbreviation and definition review candidates", "약칭과 정의어 검토 후보", "units", cols={"law": ("Law", "법령명", "text")}),
         "law_metrics.abbrev.tsv": _law_metrics("abbreviations", "약칭"),
         "samples.tsv": _samples(), "by_ministry.tsv": T("Candidates by ministry", "부처별 검토 후보", "units")}),
    "survey_delegation_scope": Spec("위임 범위 분류", {"units": ("Read the units and classify delegations", "조문 읽기와 위임 분류")},
        {"delegations.scope.tsv": T("Delegation clauses with their scope class", "위임 조항과 범위 분류", "units", cols={"law": ("Law", "법령명", "text")}),
         "law_metrics.delegation_scope.tsv": _law_metrics("delegation scope", "위임 범위"),
         "samples.tsv": _samples(), "by_ministry.tsv": T("Scope classes by ministry", "부처별 범위 분류", "units", cols={"procedure": ("Procedure", "절차", "int")})}),
    "survey_style": Spec("쉬운 법령 문체 규칙", {"units": ("Read the units and apply the style rules", "조문 읽기와 문체 규칙 적용")},
        {"rule_counts.tsv": T("Rule table with counts", "규칙표와 적중 수", "units"),
         "law_metrics.style.tsv": _law_metrics("style rules", "문체 규칙"), "samples.tsv": _samples(),
         "by_ministry.tsv": T("Rule hits by ministry", "부처별 규칙 적중", "units"),
         "by_promulgation_year.tsv": T("Rule hits by promulgation year", "공포 연도별 규칙 적중", "units")}),
    "survey_boilerplate": Spec("관용 문구 군집", {
        "units": ("Read the units", "조문 읽기"), "signatures": ("MinHash signatures", "최소 해시 서명"), "clustering": ("Cluster the forms", "형태 군집화")},
        {"clusters.tsv": T("Boilerplate clusters", "관용 문구 군집", "clustering", sort="-n_units"),
         "deviants.tsv": T("Units that deviate from their cluster (review candidates)", "군집에서 벗어난 단위 (검토 후보)", "clustering"),
         "yangbeol.tsv": T("양벌규정 articles", "양벌규정 조문", "units"),
         "yangbeol_deviants.tsv": T("양벌규정 without the due-care proviso (review candidates)", "면책 단서가 없는 양벌규정 (검토 후보)", "units"),
         "law_metrics.boilerplate.tsv": _law_metrics("boilerplate", "관용 문구"), "samples.tsv": _samples()}),
    "survey_procedure_periods": Spec("같은 절차의 기간 차이", {
        "periods": ("Read the periods of stage 03d", "03d 기간 읽기"), "units": ("Bind periods to procedures", "기간과 절차 연결"),
        "outliers": ("Find outliers per procedure", "절차별 이상치 찾기")},
        {"periods.items.tsv": T("Periods with their procedure", "기간과 절차", "units", cols={"law": ("Law", "법령명", "text")}),
         "distribution.tsv": T("Distribution per procedure", "절차별 분포", "outliers", sort="-n"),
         "outliers.tsv": T("Outlier periods (review candidates)", "이상 기간 (검토 후보)", "outliers", cols={"law": ("Law", "법령명", "text")}),
         "law_metrics.procedure_periods.tsv": _law_metrics("periods", "기간"), "samples.tsv": _samples()}),
    "survey_bodies": Spec("법률로 설치한 기관의 목록", {
        "creations": ("Find the bodies a statute creates", "설치 조항 찾기"), "units": ("Read the units", "조문 읽기"),
        "references": ("Find references to the bodies", "기관 인용 찾기"), "units2": ("Read the units again for references", "인용 확인을 위한 재독"),
        "duplicates": ("Duplicate and near-duplicate names", "중복 및 유사 이름")},
        {"bodies.tsv": T("Registry of bodies", "기관 목록", "creations", cols={"article": ("Article", "조문", "id"), "creator_law": ("Creating law", "설치 법령", "text")}),
         "body_edges.tsv": T("Creations and references of each body", "기관별 설치와 인용", "references", True, cols={"creator_law": ("Creating law", "설치 법령 ID", "id")}),
         "duplicate_names.tsv": T("Names created by several laws", "여러 법령이 설치한 같은 이름", "duplicates", cols={"laws": ("Laws", "법령", "text"), "articles": ("Articles", "조문", "text")}),
         "near_duplicate_names.tsv": T("Near-duplicate names (review candidates)", "유사한 이름 (검토 후보)", "duplicates"),
         "law_metrics.bodies.tsv": _law_metrics("bodies", "기관"), "samples.tsv": _samples()}),
    "survey_penalty": Spec("벌칙 비례성 (잠정, 보류)", {"records": ("Read the sanction records", "벌칙 기록 읽기"), "compare": ("Compare penalties within a duty", "같은 의무 안에서 벌칙 비교")},
        {"law_metrics.penalty.tsv": _law_metrics("penalty maxima (statutory facts)", "벌칙 최고액 (법문의 사실)", "compare"),
         "fine_caps.tsv": T("Distribution of the 과태료 caps", "과태료 상한 분포", "compare"),
         "scatter.provisional.tsv": T("Term against fine per record", "기록별 징역과 벌금", "compare", True, True, cols=UNIT),
         "types.provisional.tsv": T("Severity range per duty type", "의무 유형별 엄중도 범위", "compare", False, True),
         "outliers.provisional.tsv": T("Articles far from their duty type (review candidates)", "의무 유형에서 먼 조문 (검토 후보)", "compare", False, True),
         "ratio_outside.provisional.tsv": T("Records outside the ratio band", "비율 범위 밖의 기록", "compare", False, True, cols=UNIT),
         "ratio_sensitivity.provisional.tsv": T("Effect of the conversion table", "환산표 변경의 영향", "compare", False, True),
         "samples.provisional.tsv": T("Hand-judged sample (30 rows per group)", "수작업 판정 표본 (묶음당 30행)", "compare", True, True)},
        held_counts=("records_with_term_and_fine", "ratio_outside_band", "outlier_articles"),
        method=("Every figure that depends on the conversion table (won per month) is provisional and held from publication until the owner confirms the table. The statutory maxima in the per-law table and the 과태료 caps do not depend on it. Items are review candidates, not errors.",
                "환산표(월당 원)에 기대는 수치는 모두 잠정이며 소유자가 표를 확인할 때까지 공개하지 않는다. 법령별 최고액과 과태료 상한은 환산표와 무관하다. 항목은 검토 후보이며 오류가 아니다.")),
}
SKIP = (view.FILE, "manifest.json", "survey_manifest.json", "reader_manifest.json", "logs", "work", "progress")


def _read(path: Path, n: int) -> tuple[list[str], list[dict]]:
    if path.suffix.lower() != ".tsv":
        rows = list(view._iter_rows(path, n))
        return (list(rows[0]) if rows else []), rows
    with path.open(encoding="utf-8", newline="") as fh:
        head = fh.readline().rstrip("\n").split("\t")
        rows = []
        for line in fh:
            if line.strip():
                rows.append(dict(zip(head, line.rstrip("\n").split("\t"))))
                if len(rows) >= n:
                    break
    return head, rows


def _count(path: Path) -> int:
    if path.suffix.lower() == ".jsonl":
        return view._count_rows(path) or 0
    with path.open("rb") as fh:
        return max(0, sum(1 for _ in fh) - 1)


def _num(v: str):
    try:
        f = float(v)
    except ValueError:
        return v
    return int(f) if re.match(r"^-?\d+$", v) else f


def build(directory: Path, stage: str, title: str, counts: dict, descriptions: dict, precision: dict | None, phases: dict,
          summary: str = "", labels: tuple[str, ...] = ("review_candidates", "rule_based")) -> Path:
    """Write view.json of a survey run in `directory`. `phases` is {phase: {"done", "total"}} in the order they ran. A stage
    without a spec gets the generic view of `view.auto`."""
    spec = SPECS.get(stage)
    if spec is None:
        return view.auto(directory, stage, title, counts=counts, descriptions=descriptions, precision=precision, labels=list(labels), summary=summary)
    d = Path(directory)
    v = view.View(stage, title, spec.title_ko, summary=summary, labels=list(labels))
    held_any = any(t.held for n, t in spec.tables.items() if (d / n).is_file())
    if held_any:
        v.label("provisional")
        v.label(HELD, HELD_TEXT[0], HELD_TEXT[1], kind="provisional")
    seen = [p for p in phases if p in spec.steps]
    steps = {p: v.step(p, spec.steps[p][0], title_ko=spec.steps[p][1],
                       counts={k: val for k, val in (("done", phases[p].get("done", 0)), ("total", phases[p].get("total", 0))) if val}) for p in seen}
    flat = {k: val for k, val in view._flat(counts).items() if k not in spec.held_counts}
    held_flat = {k: val for k, val in view._flat(counts).items() if k in spec.held_counts}
    last = v.step("write", "Write the result tables", title_ko="결과 표 쓰기", counts=flat, note="held: the provisional tables wait on review" if held_any else "")
    steps["write"] = last
    files = sorted(p for p in d.iterdir() if p.is_file() and p.name not in SKIP and not p.name.endswith(".tmp") and not p.name.startswith("."))
    tables = []
    used: set[str] = set()
    for p in files:
        t = spec.tables.get(p.name)
        oid = re.sub(r"[^a-z0-9_]+", "_", p.stem.lower()).strip("_") or "file"
        oid = oid if view.ID.match(oid) else "f_" + oid
        while oid in used:
            oid += "_"
        used.add(oid)
        suffix = p.suffix.lower()
        kind = "table" if suffix in (".tsv", ".csv", ".jsonl") else "json" if suffix == ".json" else "file"
        sid = t.step if t and t.step in steps else "write"
        rows = _count(p) if kind == "table" else None
        label = (("[held] " if t and t.held else "") + t.title) if t else ""
        v.output(oid, p.name, kind, rows=rows, bytes=p.stat().st_size, step=sid, title=label,
                 intermediate=bool(t and t.intermediate) or p.name == "counts.json")
        steps[sid].setdefault("outputs", []).append(oid)
        if kind == "table":              # a file the spec does not know still gets its table, with the labels the dictionary has
            tables.append((oid, p, t or T(p.name, p.name), rows))
    if counts:
        v.counts("counts", "Counts", {k: val for k, val in counts.items() if k not in spec.held_counts}, descriptions, labels=None, title_ko="건수")
    if held_flat:
        v.counts("counts_held", "Counts that depend on the conversion table (held)", held_flat, descriptions,
                 labels=["provisional", HELD, "review_candidates"], title_ko="환산표에 기대는 건수 (보류)")
    if precision and precision.get("sample_n") is not None:
        v.precision("precision", "Precision of the hand-judged sample", precision, labels=["review_candidates"], title_ko="수작업 표본의 정밀도")
    for oid, p, t, rows in tables:
        head, sample = _read(p, view.PREVIEW_ROWS)
        if not head:
            continue
        cols = [column(k, t.cols, [r.get(k) for r in sample]) for k in head]
        labs = ["provisional", HELD, "review_candidates"] if t.held else (["review_candidates"] if "review candidate" in t.title else None)
        inline = None if t.held else [{k: _num(r.get(k, "")) if next(c for c in cols if c["key"] == k)["type"] in ("int", "number", "percent") else r.get(k, "")
                                       for k in head} for r in sample]
        v.table(oid + "_table", ("[held] " if t.held else "") + t.title, oid, cols, inline, total=rows,
                sort=t.sort if t.sort.lstrip("-") in head else None, labels=labs, title_ko=("[보류] " if t.held else "") + t.ko)
    if spec.method:
        v.text("method", "Method and status", spec.method[0] + "\n\n" + spec.method[1], labels=["provisional", HELD] if held_any else None,
               title_ko="방법과 상태")
    return v.write(d)
