# SPDX-License-Identifier: Apache-2.0
"""Stage registry (lawlean.stage/v1): the existing scripts wrapped as subprocess adapters.

Every stage runs in ``runs/<run_id>/work``, which is laid out like the single ``--out`` directory the scripts
expect (``ART`` gives the place of each artifact in it). Inputs are linked there, the script runs, and the
declared outputs are moved to the run directory root (run.md §3.3). Sym stages use ``work/sym_run/run``.
"""
from __future__ import annotations

from dataclasses import dataclass, field

SYM = "sym_run/run"

# artifact id -> paths relative to the work directory (a trailing slash marks a directory)
ART: dict[str, tuple[str, ...]] = {
    "laws": ("laws.jsonl",),
    "units": ("units.jsonl",),
    "parsed_docs": ("parsed/",),
    "enumerate_report": ("enumerate_report.json",),
    **{f"{k}_{c}": (f"{k}_{c}.jsonl",) for k in ("docs", "units", "edges", "terms", "term_uses")
       for c in ("admrule", "ordinance", "precedent")},
    "aliases": ("aliases_global.json",),
    "edges": ("edges.jsonl",),
    "terms": ("terms.jsonl",),
    "term_uses": ("term_uses.jsonl",),
    "law_graph": ("law_nodes.csv", "law_edges.csv", "law_order.json"),
    "overlay_report": ("overlay.json", "overlay_replaced.jsonl"),
    "article_order": ("article_order/",),
    "delegation_fills": ("delegation_fills.jsonl",),
    "lawgo_links": ("lawgo_snapshot.jsonl", "edges_lawgo_admrule.jsonl", "edges_lawgo_ordinance.jsonl"),
    "graph_report": ("graph_report.json", "unresolved_names.json"),
    "ccourt": ("ccourt.jsonl",),
    "analysis": ("analysis/",),
    "predicates": ("predicates/",),
    "decomp": ("decomp/",),
    "term_clusters": ("terms/",),
    "term_types": ("terms/term_types.tsv", "terms/types.md", "terms/llm_residual.tsv"),
    "implicit_terms": ("implicit_terms.jsonl", "implicit_terms_report.md"),
    "base_links": ("base_links/",),
    "law_dates": ("law_dates.jsonl",),
    "clauses": ("clauses.jsonl",),
    "llm_answers": ("llm/",),
    "llm_usage": (f"{SYM}/runlog/",),
    "sym_plan": (f"{SYM}/plan.tsv",),
    "sym_answers": (f"{SYM}/answers.jsonl",),
    "sym_axes": (f"{SYM}/answers_axes.jsonl", f"{SYM}/answers_with_axes.jsonl"),
    "sym_merged": (f"{SYM}/answers_merged.jsonl",),
    "sym_lean": (f"{SYM}/lean/",),
    "sym_report": (f"{SYM}/report.json", f"{SYM}/report.md"),
    "batch_state": (f"{SYM}/batch_state.json",),
    "batch_results": (f"{SYM}/batches/",),
    "batch_stats": (f"{SYM}/batch_stats.md", f"{SYM}/batch_stats.json"),
    "batch_mapping": ("recover/",),
    "catalog_report": ("index.json",),
    "lawgo_collect": ("collect.json",),
    "lawgo_collect_all": ("collect_all.json",),
    "lawgo_network": ("network/",),
    "lawgo_reconcile": ("reconcile/",),
    "inforce_list": ("inforce.jsonl", "summary.md"),
    "inforce_fetch": ("inforce_fetch.json",),
    "inforce_convert": ("inforce_convert.json",),
    "check_report": ("check/",),
    "coverage_report": ("coverage/",),
    "rule_checks": ("rule_checks/",),
    "closure": ("closure/",),
    "lawmap": ("lawmap.json",),
    "view": ("view.json",),
    "tool_output": ("tool/",),
}

# artifact id -> (English, Korean) one-line description. Derived from the stage titles and file names above;
# `cli_docs.py --check` fails when an artifact in the command flow has no entry here.
_KIND = {"admrule": ("administrative-rule", "행정규칙"), "ordinance": ("ordinance", "자치법규"),
         "precedent": ("precedent", "판례")}
ARTIFACT_DOC: dict[str, tuple[str, str]] = {
    "laws": ("Table of enumerated statutes (one row per law).", "열거한 법령 목록(법령 하나가 한 줄)."),
    "units": ("Statute text split into units (articles, paragraphs, items).", "법령 본문을 조, 항, 호 단위로 나눈 표."),
    "parsed_docs": ("Parsed statute documents, one file per law.", "법령별로 파싱한 문서(법령마다 파일 하나)."),
    "enumerate_report": ("Summary of the enumeration step (counts and skipped items).", "열거 단계 요약(건수와 건너뛴 항목)."),
    "aliases": ("Corpus-wide table of short law names and the laws they point to.", "법령 약칭과 대상 법령을 모은 말뭉치 전체 표."),
    "edges": ("Reference edges between statute units (who cites what).", "법령 단위 사이의 인용 간선(누가 무엇을 인용하는지)."),
    "terms": ("Defined terms found in statutes.", "법령에서 찾은 정의어 목록."),
    "term_uses": ("Places where a defined term is used.", "정의어가 쓰인 위치 목록."),
    "law_graph": ("Law-level graph: node and edge tables (CSV) and the law order.", "법령 단위 그래프(노드와 간선 CSV)와 법령 순서."),
    "article_order": ("Article order within each law.", "법령별 조문 순서."),
    "overlay_report": ("Laws an overlay replaced or added (file hashes) and the pinned rows they replaced.",
                       "오버레이가 바꾸거나 더한 법령(파일 해시)과 바뀐 고정 법령 줄."),
    "delegation_fills": ("Delegation wording a subordinate statute repeats from its parent.", "하위 법령이 상위 법령에서 그대로 옮긴 위임 문구."),
    "lawgo_links": ("Delegation links taken from the law.go.kr answers.", "law.go.kr 응답에서 가져온 위임 연결."),
    "graph_report": ("Report of the graph build, with unresolved names.", "그래프 구축 보고서와 풀리지 않은 이름 목록."),
    "ccourt": ("Constitutional Court decisions.", "헌법재판소 결정 목록."),
    "analysis": ("Results of the rule-based analyses on the graph.", "그래프에 대한 규칙 기반 분석 결과."),
    "predicates": ("Clause-final predicates and action families.", "절 끝 서술어와 행위 계열 분류."),
    "decomp": ("Sentences split into clauses.", "문장을 절로 나눈 결과."),
    "term_clusters": ("Frequent terms and their clusters.", "빈출 용어와 그 묶음."),
    "term_types": ("Rule-based type of each term (table and summary).", "규칙으로 매긴 용어 유형(표와 요약)."),
    "implicit_terms": ("Implicit cross-law term links and their report.", "법령 사이의 암묵적 용어 연결과 보고서."),
    "base_links": ("Links from the corpus to the base vocabulary.", "말뭉치에서 기본 어휘로 가는 연결."),
    "law_dates": ("Effective dates of laws.", "법령별 시행일."),
    "clauses": ("Clauses table (one row per clause).", "절 표(절 하나가 한 줄)."),
    "llm_answers": ("Per-article LLM answers (classify, ir, refcheck, lean, holding, conflict).", "조문별 LLM 답변(분류, IR, 인용 확인, Lean, 판시, 충돌)."),
    "llm_usage": ("Per-call log of the symbolic IR run (tokens and cost).", "기호 IR 실행의 호출별 기록(토큰과 비용)."),
    "sym_plan": ("Plan of articles to send to the symbolic IR run.", "기호 IR 실행에 보낼 조문 계획."),
    "sym_answers": ("Raw symbolic IR answers from the LLM.", "LLM이 낸 기호 IR 원답변."),
    "sym_axes": ("IR answers with direct object and subject matter filled in.", "직접 대상과 사항을 채운 IR 답변."),
    "sym_merged": ("IR answers merged to one row per article.", "조문당 한 줄로 합친 IR 답변."),
    "sym_lean": ("Lean files generated from the IR answers.", "IR 답변에서 만든 Lean 파일."),
    "sym_report": ("Report of a symbolic IR run (or a comparison of runs).", "기호 IR 실행 보고서(또는 실행 비교)."),
    "batch_state": ("State of a batch run (submitted batches and their status).", "배치 실행 상태(제출한 배치와 진행 상황)."),
    "batch_results": ("Raw batch results downloaded from the provider.", "제공자에서 내려받은 배치 원결과."),
    "batch_stats": ("Token and cost statistics of a batch run.", "배치 실행의 토큰과 비용 통계."),
    "batch_mapping": ("Downloaded batch results mapped back to articles and rechecked.", "내려받은 배치 결과를 조문에 대응시켜 다시 확인한 결과."),
    "catalog_report": ("Query catalog (statistics and text search) built from adopted runs.", "채택한 실행으로 만든 조회 카탈로그(통계와 본문 검색)."),
    "lawgo_collect": ("Answers collected from the law.go.kr Open API.", "국가법령정보 Open API에서 모은 답변."),
    "lawgo_collect_all": ("Answers collected for every law.go.kr Open API target except case law.", "판례를 뺀 국가법령정보 Open API 전체 대상의 답변."),
    "lawgo_network": ("Inter-law network built from the collected law.go.kr answers.", "모은 국가법령정보 답변으로 만든 법령 간 네트워크."),
    "lawgo_reconcile": ("Comparison of the law.go.kr network with the reference graph.", "국가법령정보 네트워크와 인용 그래프의 비교."),
    "inforce_list": ("Versions in force on a date for the laws whose pinned text is not.", "고정 본문이 시행 중이 아닌 법령의 기준일 시행 버전 목록."),
    "inforce_fetch": ("Counts of the law.go.kr requests for the in-force texts.", "시행 본문의 국가법령정보 요청 건수."),
    "inforce_convert": ("Counts of the in-force texts converted into the overlay.", "오버레이로 변환한 시행 본문 건수."),
    "check_report": ("Defect check results from Python and Lean.", "Python과 Lean 결함 검사 결과."),
    "coverage_report": ("Source-to-IR coverage gate results (omissions and anchors).", "원문에서 IR로의 누락 검사 결과(누락과 앵커)."),
    "rule_checks": ("Rule-check findings that need no IR (citation wording, sanction to deleted article, deeming).", "IR 없이 하는 규칙 검사 결과(인용 문구, 삭제 조문 제재, 간주 규정)."),
    "closure": ("Concept closure of a term, article, actor or act.", "용어, 조문, 주체, 행위의 개념 폐포."),
    "lawmap": ("Law map data (domains, folding, aggregated cross-law edges, finding counts).", "법령 지도 데이터(영역, 접기, 합친 법령 간 간선, 발견 건수)."),
    "view": ("View data for the law map.", "법령 지도 보기용 데이터."),
    "tool_output": ("Generic output of a tool command (files under tool/).", "도구 명령의 일반 출력(tool/ 아래 파일)."),
}
for _k, (_en, _ko) in _KIND.items():
    ARTIFACT_DOC[f"docs_{_k}"] = (f"Enumerated {_en} documents.", f"열거한 {_ko} 문서.")
    ARTIFACT_DOC[f"units_{_k}"] = (f"{_en.capitalize()} text split into units.", f"{_ko} 본문을 단위로 나눈 표.")
    ARTIFACT_DOC[f"edges_{_k}"] = (f"Reference edges of {_en} documents.", f"{_ko} 문서의 인용 간선.")
    ARTIFACT_DOC[f"terms_{_k}"] = (f"Defined terms found in {_en} documents.", f"{_ko} 문서에서 찾은 정의어.")
    ARTIFACT_DOC[f"term_uses_{_k}"] = (f"Places where terms are used in {_en} documents.", f"{_ko} 문서에서 용어가 쓰인 위치.")


@dataclass(frozen=True)
class In:
    artifact: str
    from_stage: str
    required: bool = True


@dataclass(frozen=True)
class Out:
    artifact: str
    path: str | None = None          # default: every path of ART[artifact]
    optional: bool = False
    when: str | None = None          # written (and then required) only when this parameter is set

    def paths(self) -> tuple[str, ...]:
        return (self.path,) if self.path else ART[self.artifact]


@dataclass
class Stage:
    id: str
    title: str
    script: str
    args: list[str]                              # argv after the script, contract placeholders
    inputs: list[In] = field(default_factory=list)
    outputs: list[Out] = field(default_factory=list)
    params: dict = field(default_factory=dict)   # name -> JSON Schema
    required_params: tuple[str, ...] = ()
    corpora: tuple[str, ...] = ()
    parallel_unit: str = "none"
    resource_class: str = "cpu"
    status: str = "current"
    resumable: bool = False
    law_param: str | None = None                 # param that takes the --law values
    version: int = 1
    copy_inputs: bool = False                    # the script rewrites an input file: never hard link
    continues: bool = False                      # a rule stage that skips finished work when run again
    secrets: tuple[str, ...] = ()                # must be set where the job runs; checked before a run is made
    kind: str = "stage"                          # "tool": a script or module that has no outputs of its own (platform/tools.py)
    module: str | None = None                    # tool run as ``python -m <module>`` instead of scripts/<script>

    @property
    def keeps_work(self) -> bool:
        """The script skips finished work, so a second invocation must find its work directory."""
        return self.resource_class == "llm" or self.continues

    def schema(self) -> dict:
        s = {"type": "object", "properties": self.params, "additionalProperties": False}
        if self.required_params:
            s["required"] = list(self.required_params)
        return s

    def spec(self) -> dict:
        """The public lawlean.stage/v1 entry."""
        return {"schema": "lawlean.stage/v1", "id": self.id, "version": self.version, "title": self.title,
                "status": self.status,
                "command": ["{python}", *(["-m", self.module] if self.module else ["{root}/scripts/" + self.script]),
                            *self.args],
                "inputs": [{"artifact": i.artifact, "required": i.required, "from_stage": i.from_stage}
                           for i in self.inputs],
                "requires_corpora": list(self.corpora),
                "outputs": [{"artifact": o.artifact, "path": p, **({"optional": True} if o.optional else {})}
                            for o in self.outputs for p in o.paths()],
                "params": self.schema(), "parallel_unit": self.parallel_unit,
                "resource_class": self.resource_class, "resumable": self.resumable}


def input_variant(consumer: str, spec: In, params: dict) -> str | None:
    """Which corpus or task of the producing stage an input comes from (runs.VARIANT_PARAM), or None."""
    if spec.from_stage == "04_llm_batch":
        return "ir" if spec.artifact == "llm_answers" else None          # the Lean drafts read the IR answers
    if spec.from_stage not in ("01b_enumerate_ext", "02b_ext_graph"):
        return None
    suffix = spec.artifact.rsplit("_", 1)[-1]
    if suffix in ("admrule", "ordinance", "precedent"):
        return suffix
    if consumer == "02c_precedent_graph":                              # parsed_docs: one corpus per run
        return "precedent"
    return params.get("corpus") if consumer == "02b_ext_graph" else None


STR = {"type": "string"}
INT = {"type": "integer", "minimum": 0}
POS = {"type": "integer", "minimum": 1}
NUM = {"type": "number", "minimum": 0}
BOOL = {"type": "boolean"}
STRS = {"type": "array", "items": {"type": "string"}}
BACKEND = {"enum": ["ollama", "openai", "openrouter", "anthropic"]}


def enum(*values, default=None):
    return {"enum": list(values), **({"default": default} if default is not None else {})}


def flag(flag_name: str, p: str) -> list[str]:
    """`--flag {param:p}`: dropped together with the flag when the parameter is unset."""
    return [flag_name, "{param:%s}" % p]


ONE = enum("admrule", "ordinance", "precedent")
L01, L02 = "01_enumerate", "02_build_graph"
OUT_ARGS = ["--out", "{work_dir}"]
BASE_IN = [In("laws", L01), In("units", L01)]
GRAPH_IN = [In("edges", L02), In("terms", L02), In("term_uses", L02), In("law_graph", L02)]
SYM_ARGS = [*OUT_ARGS, "--name", "run"]
LLM = dict(backend=BACKEND, model=STR, workers=POS)
LLM_ARGS = [*flag("--backend", "backend"), *flag("--model", "model"), *flag("--workers", "workers")]


def _corpus_outputs(*kinds):
    return [Out(f"{k}_{c}", optional=True) for k in kinds for c in ("admrule", "ordinance", "precedent")]


STAGES: list[Stage] = [
    Stage("01_enumerate", "Enumerate statutes and units", "01_enumerate.py",
          ["--repo", "{corpus:legalize-kr}", *OUT_ARGS, *flag("--only", "only"), *flag("--workers", "workers"),
           *flag("--unit-dates", "unit_dates"), *flag("--date", "date")],
          outputs=[Out("laws"), Out("units"), Out("parsed_docs"), Out("enumerate_report")],
          params={"only": {**STRS, "description": "kr/ directory names"}, "workers": INT, "unit_dates": STR,
                  "date": {"type": "string", "pattern": "^[0-9]{8}$",
                           "description": "reference date, YYYYMMDD; default: the corpus pin date"}}, corpora=("legalize-kr",),
          parallel_unit="law", law_param="only"),
    Stage("01b_enumerate_ext", "Enumerate administrative rules, ordinances or precedents", "01b_enumerate_ext.py",
          [*flag("--corpus", "corpus"), "--repo", "{corpus:{param:corpus}-kr}", *OUT_ARGS, *flag("--limit", "limit")],
          outputs=[*_corpus_outputs("docs", "units"), Out("parsed_docs")],
          params={"corpus": ONE, "limit": INT}, required_params=("corpus",)),
    Stage("01c_ccourt", "Constitutional Court decisions", "01c_ccourt.py",
          ["{param:mode}", *OUT_ARGS, *flag("--file", "file"), *flag("--max-pages", "max_pages")],
          inputs=[In("laws", L01)], outputs=[Out("ccourt")],
          params={"mode": enum("import", "fetch", default="import"), "file": STR, "max_pages": POS},
          resource_class="io", secrets=("LAWGO_OC",)),     # needed for mode fetch only (parity.secrets_needed)
    Stage("02a_alias_table", "Corpus-wide table of short law names", "02a_alias_table.py",
          [*OUT_ARGS, *flag("--min-count", "min_count"), *flag("--min-share", "min_share")],
          inputs=[*BASE_IN, *[In(f"units_{c}", "01b_enumerate_ext", False) for c in ("admrule", "ordinance", "precedent")]],
          outputs=[Out("aliases")], params={"min_count": POS, "min_share": NUM}),
    Stage("02_build_graph", "Name and reference graph", "02_build_graph.py",
          [*OUT_ARGS, *flag("--max-term-uses", "max_term_uses"), *flag("--workers", "workers"), *flag("--treaties", "treaties")],
          inputs=[*BASE_IN, In("parsed_docs", L01), In("aliases", "02a_alias_table", False)],
          outputs=[Out("edges"), Out("terms"), Out("term_uses"), Out("law_graph"), Out("article_order"),
                   Out("graph_report"), Out("delegation_fills", optional=True), Out("lawgo_links", optional=True),
                   # an overlay graph keeps the enumeration it rewrote, so later stages read the overlaid text
                   *[Out(a, optional=True, when="overlay")
                     for a in ("laws", "units", "parsed_docs", "overlay_report")]],
          params={"max_term_uses": INT, "workers": INT, "treaties": STR}),
    Stage("02b_ext_graph", "References of administrative rules and ordinances", "02b_ext_graph.py",
          [*OUT_ARGS, *flag("--corpus", "corpus"), *flag("--limit", "limit")],
          inputs=[*BASE_IN, In("aliases", "02a_alias_table", False),
                  *[In(f"{k}_{c}", "01b_enumerate_ext", False) for k in ("docs", "units") for c in ("admrule", "ordinance")],
                  In("parsed_docs", "01b_enumerate_ext")],
          outputs=_corpus_outputs("edges", "terms", "term_uses"),
          params={"corpus": enum("admrule", "ordinance"), "limit": INT}, required_params=("corpus",)),
    Stage("02c_precedent_graph", "Precedent to statute graph (needs full history)", "02c_precedent_graph.py",
          [*OUT_ARGS, *flag("--history-git", "history_git"), *flag("--limit", "limit")],
          inputs=[*BASE_IN, In("docs_precedent", "01b_enumerate_ext"), In("parsed_docs", "01b_enumerate_ext")],
          outputs=[Out("edges_precedent")], params={"history_git": STR, "limit": INT},
          required_params=("history_git",), corpora=("precedent-kr",)),
    Stage("03_analyses", "Rule-based analyses on the graph", "03_analyses.py",
          [*OUT_ARGS, *flag("--today", "today")], inputs=[*BASE_IN, *GRAPH_IN], outputs=[Out("analysis")],
          params={"today": {**STR, "description": "YYYY-MM-DD; default: the corpus pin date"}}),
    Stage("03b_ext_analyses", "Analyses across rules, ordinances and precedents", "03b_ext_analyses.py", OUT_ARGS,
          inputs=[*BASE_IN, In("edges", L02),
                  *[In(f"{k}_{c}", s, False) for k, s in (("docs", "01b_enumerate_ext"), ("units", "01b_enumerate_ext"))
                    for c in ("admrule", "ordinance", "precedent")],
                  *[In(f"edges_{c}", "02b_ext_graph", False) for c in ("admrule", "ordinance")],
                  In("edges_precedent", "02c_precedent_graph", False)],
          outputs=[Out("analysis", "analysis_ext/")]),
    Stage("03c_open_texture", "Open-texture registry", "03c_open_texture.py",
          [*OUT_ARGS, *flag("--corpus", "corpus")],
          inputs=[In("units", L01), In("units_admrule", "01b_enumerate_ext", False),
                  In("units_ordinance", "01b_enumerate_ext", False), In("units_precedent", "01b_enumerate_ext", False),
                  In("edges_precedent", "02c_precedent_graph", False)],
          outputs=[Out("analysis", "open_texture/")],
          params={"corpus": {"type": "array", "items": enum("law", "admrule", "ordinance")}}),
    Stage("03d_legal_checks", "Statute-specific structures and checks", "03d_legal_checks.py",
          [*OUT_ARGS, *flag("--min-cite", "min_cite"), *flag("--cc-status", "cc_status"),
           "--repo", "{corpus:legalize-kr}"],
          inputs=[*BASE_IN, In("parsed_docs", L01), *GRAPH_IN, In("ccourt", "01c_ccourt", False)],
          outputs=[Out("analysis", "legal/")], params={"min_cite": INT, "cc_status": STR}, corpora=("legalize-kr",)),
    Stage("03e_temporal", "Time axis over the version chain (needs full history)", "03e_temporal.py",
          ["{param:cmd}", *OUT_ARGS, *flag("--history-git", "history_git"), *flag("--at", "at"),
           *flag("--at2", "at2"), *flag("--law", "law")],
          inputs=[*BASE_IN, In("edges", L02)], outputs=[Out("analysis", "temporal/")],
          params={"cmd": enum("drift", "snapshot", "diff", default="drift"), "history_git": STR, "at": STR,
                  "at2": STR, "law": STRS},
          required_params=("history_git",), law_param="law"),
    Stage("03f_unit_cycles", "Cycles at article and unit level", "03f_unit_cycles.py", OUT_ARGS,
          inputs=[In("laws", L01), *GRAPH_IN], outputs=[Out("analysis")]),
    Stage("03g_implicit_terms", "Implicit cross-law term links", "03g_implicit_terms.py",
          [*OUT_ARGS, *flag("--law", "law"), *flag("--max-cand", "max_cand")],
          inputs=[*BASE_IN, In("terms", L02), In("law_graph", L02)], outputs=[Out("implicit_terms")],
          params={"law": STRS, "max_cand": POS}, law_param="law"),
    Stage("04_llm_batch", "Per-article LLM analysis (classify, ir, refcheck, lean, holding, conflict)",
          "04_llm_batch.py",
          ["--task", "{param:task}", *OUT_ARGS, *LLM_ARGS, *flag("--corpus", "corpus"),
           "{param:skip_deleted}", *flag("--think", "think"), *flag("--limit", "limit")],
          inputs=[*BASE_IN, In("parsed_docs", L01), *GRAPH_IN, In("analysis", "06_conflicts", False),
                  In("llm_answers", "04_llm_batch", False)],
          outputs=[Out("llm_answers")],
          params={"task": enum("classify", "ir", "refcheck", "lean", "holding", "conflict"), **LLM,
                  "corpus": enum("law", "admrule", "ordinance", "precedent"), "skip_deleted": BOOL,
                  "think": enum("on", "off"), "limit": INT},
          required_params=("task",), parallel_unit="article", resource_class="llm", resumable=True,
          copy_inputs=True),
    Stage("06_conflicts", "Conflict candidates and report", "06_conflicts.py", ["{param:cmd}", *OUT_ARGS],
          inputs=[*BASE_IN, In("edges", L02), In("analysis", "03d_legal_checks", False),
                  In("analysis", "03e_temporal", False), In("analysis", "06_conflicts", False),
                  In("edges_precedent", "02c_precedent_graph", False)],
          outputs=[Out("analysis", "conflicts/")], params={"cmd": enum("collect", "report", default="collect")},
          copy_inputs=True),
    Stage("08_term_clusters", "Frequent terms and clusters", "08_term_clusters.py",
          [*OUT_ARGS, *flag("--law", "law"), *flag("--top", "top"), *flag("--min-freq", "min_freq"),
           *flag("--min-variety", "min_variety")],
          inputs=BASE_IN, outputs=[Out("term_clusters")],
          params={"law": STRS, "top": INT, "min_freq": INT, "min_variety": INT}, law_param="law"),
    Stage("09_predicates", "Clause-final predicates and action families", "09_predicates.py",
          [*OUT_ARGS, *flag("--law", "law"), *flag("--min-freq", "min_freq"), *flag("--examples", "examples")],
          inputs=BASE_IN, outputs=[Out("predicates")],
          params={"law": STRS, "min_freq": INT, "examples": INT}, law_param="law"),
    Stage("10_decompose", "Split sentences into clauses", "10_decompose.py",
          [*OUT_ARGS, *flag("--law", "law"), *flag("--samples", "samples")],
          inputs=BASE_IN, outputs=[Out("decomp")], params={"law": STRS, "samples": INT}, law_param="law"),
    Stage("11_term_types", "Rule-based term types", "11_term_types.py",
          [*OUT_ARGS, *flag("--min-margin", "min_margin")],
          inputs=[In("laws", L01), In("term_clusters", "08_term_clusters"), In("decomp", "10_decompose", False)],
          outputs=[Out("term_types")], params={"min_margin": NUM}, copy_inputs=True),
    Stage("12_base_vocab", "Links from the corpus to the base vocabulary", "12_base_vocab.py",
          ["link", *OUT_ARGS, *flag("--lean", "lean")],
          inputs=[*BASE_IN, In("terms", L02), In("term_clusters", "08_term_clusters", False)],
          outputs=[Out("base_links")], params={"lean": {**STR, "description": "law uid for a Lean scaffold"}}),
    Stage("13_sym_run", "Symbolic IR with an LLM", "13_sym_run.py",
          [*SYM_ARGS, *LLM_ARGS, *flag("--scope", "scope"), *flag("--kinds", "kinds"),
           *flag("--max-articles", "max_articles"), *flag("--retries", "retries"), *flag("--budget-usd", "budget_usd"),
           "{param:sync}", "{param:per_law}"],
          inputs=[In("laws", L01), In("units", L01, False), In("parsed_docs", L01), *GRAPH_IN],
          outputs=[Out("sym_answers"), Out("sym_plan"), Out("sym_lean", optional=True),
                   Out("sym_report"), Out("batch_state", optional=True), Out("batch_results", optional=True),
                   Out("llm_usage", optional=True)],
          params={**LLM, "scope": enum("cited", "all"), "kinds": STR, "max_articles": INT, "retries": INT,
                  "budget_usd": NUM, "sync": BOOL, "per_law": BOOL}, parallel_unit="article", resource_class="llm", resumable=True),
    Stage("14_sym_axes", "Backfill direct object and subject matter", "14_sym_axes.py", [*SYM_ARGS, *LLM_ARGS],
          inputs=[In("laws", L01), In("parsed_docs", L01), In("edges", L02), In("sym_answers", "13_sym_run")],
          outputs=[Out("sym_axes")], params=dict(LLM), parallel_unit="article", resource_class="llm",
          resumable=True),
    Stage("15_sym_merge", "Merge sym answers, one row per article", "15_sym_merge.py",
          [*SYM_ARGS, "{param:all_tries}"],
          inputs=[In("sym_answers", "13_sym_run"), In("sym_axes", "14_sym_axes", False)],
          outputs=[Out("sym_merged")], params={"all_tries": BOOL}, parallel_unit="article"),
    Stage("16_sym_compare", "Compare sym runs", "16_sym_compare.py", OUT_ARGS,
          inputs=[In("laws", L01), In("units", L01, False), In("parsed_docs", L01), *GRAPH_IN,   # --recheck of 13
                  In("sym_answers", "13_sym_run"), In("sym_plan", "13_sym_run", False)],
          outputs=[Out("sym_report", "sym_run/")]),
    Stage("17_batch_fetch", "Download raw batch results", "17_batch_fetch.py", SYM_ARGS,
          inputs=[In("batch_state", "13_sym_run")], outputs=[Out("batch_results")], resource_class="io"),
    Stage("q6_coverage", "Source-to-IR coverage gate (omission checks and anchors)", "q6_coverage.py",
          [*OUT_ARGS, "--run", "{work_dir}/" + SYM, "--rows", "all", "--dest", "{work_dir}/coverage",
           *flag("--laws", "laws"), *flag("--workers", "workers"), "--plain"],
          inputs=[In("laws", L01), In("parsed_docs", L01), In("sym_answers", "13_sym_run")],
          outputs=[Out("coverage_report")], params={"laws": STR, "workers": POS}, parallel_unit="article"),
    Stage("q7_rule_checks", "Rule checks without IR (citation wording, sanction to deleted article, R3 deeming)",
          "q7_rule_checks.py",
          [*OUT_ARGS, "--dest", "{work_dir}/rule_checks", *flag("--sanctions", "sanctions"),
           *flag("--judgements", "judgements"), "--plain"],
          inputs=[In("laws", L01), In("units", L01), In("parsed_docs", L01), In("edges", L02),
                  In("analysis", "03_analyses", False)],
          outputs=[Out("rule_checks")],
          params={"sanctions": {**STR, "description": "run id of an extract_rules run, or a sanctions.jsonl path"},
                  "judgements": {**STR, "description": "json file with the hand judgement of the 30-row samples"}},
          parallel_unit="none"),
    Stage("lawmap", "Law map data (domains, folding, aggregated cross-law edges, finding counts)", "lawmap.py",
          ["run", "--graph", "{work_dir}", "--dest", "{work_dir}/lawmap", *flag("--analyses-run", "analyses_run"),
           *flag("--checks-run", "checks_run"), *flag("--rules-run", "rules_run"), *flag("--verify-run", "verify_run"),
           *flag("--lawgo-cache", "lawgo_cache"), *flag("--today", "today"), *flag("--note", "note"), "--plain"],
          inputs=[In("laws", L01), In("edges", L02), In("law_graph", L02)], outputs=[Out("lawmap", "lawmap/lawmap.json"), Out("view", "lawmap/view.json", optional=True)],
          params={**{k: {"type": "string", "pattern": "^[A-Za-z0-9][A-Za-z0-9._-]*$", "description": d} for k, d in (
                      ("analyses_run", "analyses run (stage 03) for the broken-reference counts"),
                      ("checks_run", "17_check run for the defect counts"),
                      ("rules_run", "q7_rule_checks run for the rule-check counts"),
                      ("verify_run", "verify_refs run for the law.go.kr disagreement counts"))},
                  "lawgo_cache": {**STR, "description": "lsStmd cache directory (parent fallback)"},
                  "today": {**STR, "description": "YYYY-MM-DD for the pending flag"}, "note": STR}),
    Stage("17_check", "Defect checks in Python and Lean", "17_check.py",
          ["{param:cmd}", "--dest", "{work_dir}/check", *flag("--laws", "laws"), *flag("--today", "today"),
           *flag("--examples", "examples"), *flag("--jobs", "jobs"), *flag("--timeout", "timeout"),
           "{bool:transdefects:--transdefects}", *flag("--td-gate", "td_gate")],
          inputs=[In("laws", L01, False), In("units", L01, False), In("edges", L02, False),
                  In("terms", L02, False), In("term_uses", L02, False), In("analysis", "03d_legal_checks", False),
                  In("analysis", "03e_temporal", False), In("sym_answers", "13_sym_run", False),
                  In("sym_lean", "13_sym_run", False)],
          outputs=[Out("check_report")],
          params={"cmd": enum("check", "lean", "all", default="check"), "laws": STR, "today": STR,
                  "examples": INT, "jobs": POS, "timeout": POS, "transdefects": BOOL, "td_gate": STR},
          resource_class="lean"),
    Stage("batch_map", "Map downloaded batch results to articles and recheck them", "batch_recover.py",
          ["map", *OUT_ARGS, "--runs", "{runs_dir}", "--run-dir", "{work_dir}/recover", "--latest-source",
           *flag("--from-run", "from_run"), "--pins-checked", "--resume", "--recheck",
           *flag("--judge-workers", "judge_workers")],
          inputs=[In("laws", L01), In("units", L01, False), In("parsed_docs", L01), *GRAPH_IN],
          outputs=[Out("batch_mapping")],
          params={"from_run": {"type": "string", "pattern": "^[A-Za-z0-9][A-Za-z0-9._-]*$",
                               "description": "directory under out/runs with batches/; default: the newest "
                                              "batch-recover run that has results"},
                  "judge_workers": {**INT, "description": "recheck processes (0 = CPU count)"}},
          parallel_unit="law", continues=True),
    Stage("lawgo_collect", "Collect law.go.kr Open API answers into data/collection", "lawgo_api.py",
          ["collect", "--units", "{work_dir}", "--cache", "{data_dir}/collection/lawgo-api", "--runs", "{runs_dir}",
           "--summary", "{work_dir}/collect.json", *flag("--targets", "targets"), *flag("--law", "law"),
           *flag("--workers", "workers"), *flag("--gap", "gap"), *flag("--retries", "retries"),
           *flag("--daily-limit", "daily_limit"), *flag("--limit", "limit"), "{param:refresh}"],
          inputs=[In("laws", L01)], outputs=[Out("lawgo_collect")],
          params={"targets": {**STR, "description": "comma list; default: all but lnkLsOrdJo"}, "law": STRS,
                  "workers": {"type": "integer", "minimum": 1, "maximum": 16},
                  "gap": {"type": "number", "minimum": 0.2}, "retries": INT, "daily_limit": INT, "limit": INT,
                  "refresh": BOOL},
          parallel_unit="law", resource_class="io", resumable=True, law_param="law", secrets=("LAWGO_OC",)),
    Stage("lawgo_collect_all", "Collect every law.go.kr Open API target except case law", "collect_lawgo_all.py",
          ["--cache", "{data_dir}/collection/lawgo-api", "--summary", "{work_dir}/collect_all.json",
           *flag("--targets", "targets"), *flag("--workers", "workers"), *flag("--gap", "gap"),
           *flag("--retries", "retries"), *flag("--limit", "limit"), "{bool:probe:--probe}",
           "{bool:dry_run:--dry-run}"],
          outputs=[Out("lawgo_collect_all")],
          params={"targets": {**STR, "description": "comma list; default: all (--list shows them)"},
                  "workers": {"type": "integer", "minimum": 1, "maximum": 32},
                  "gap": {"type": "number", "minimum": 0}, "retries": INT, "limit": INT,
                  "probe": BOOL, "dry_run": BOOL},
          resource_class="io", resumable=True, secrets=("LAWGO_OC",)),
    Stage("lawgo_build", "Inter-law network from the collected law.go.kr answers", "lawgo_api.py",
          ["build", "--cache", "{data_dir}/collection/lawgo-api", "--to", "{work_dir}/network"],
          outputs=[Out("lawgo_network")]),
    Stage("lawgo_reconcile", "Compare the law.go.kr network with the reference graph", "lawgo_api.py",
          ["reconcile", "--network", "{work_dir}/network", "--graph", "{work_dir}", "--units", "{work_dir}",
           "--to", "{work_dir}/reconcile", "--view", "{work_dir}/view.json", *flag("--sample", "sample")],
          inputs=[In("laws", L01), *GRAPH_IN, In("lawgo_network", "lawgo_build")],
          outputs=[Out("lawgo_reconcile"), Out("view", optional=True)], params={"sample": INT}),
    Stage("inforce_list", "Versions in force on a date for the laws whose pinned text is not", "02e_inforce.py",
          ["list", "--laws", "{work_dir}/laws.jsonl", "--cache", "{data_dir}/collection/lawgo-api",
           "--repo", "{corpus:legalize-kr}", "--dest", "{work_dir}", *flag("--date", "date"),
           *flag("--unit-dates", "unit_dates")],
          inputs=[In("laws", L01)], outputs=[Out("inforce_list")],
          params={"unit_dates": STR, "date": {"type": "string", "pattern": "^[0-9]{8}$",
                           "description": "reference date, YYYYMMDD; default: the corpus pin date"}},
          corpora=("legalize-kr",)),
    Stage("inforce_fetch", "Fetch the in-force texts from law.go.kr into the overlay", "02e_inforce.py",
          ["fetch", "--cache", "{data_dir}/collection/lawgo-api", "--overlay", "{data_dir}/collection/inforce-20261209",
           "--runs", "{runs_dir}", "--summary", "{work_dir}/inforce_fetch.json", *flag("--list-run", "list_run"),
           *flag("--gap", "gap"), "{bool:dry_run:--dry-run}", "--plain"],
          outputs=[Out("inforce_fetch")], params={"list_run": STR, "gap": NUM, "dry_run": BOOL},
          resource_class="io", resumable=True, secrets=("LAWGO_OC",)),
    Stage("inforce_convert", "Convert the fetched in-force texts to the legalize-kr layout", "02e_inforce.py",
          ["convert", "--cache", "{data_dir}/collection/lawgo-api", "--overlay",
           "{data_dir}/collection/inforce-20261209", "--runs", "{runs_dir}",
           "--summary", "{work_dir}/inforce_convert.json", *flag("--list-run", "list_run"), *flag("--only", "only")],
          outputs=[Out("inforce_convert")], params={"list_run": STR, "only": STR}),
    Stage("index_build", "Build the query catalog (statistics, text search) from the adopted runs",
          "index_build.py", ["--workspace-out", "{out_dir}", "--report", "{work_dir}/index.json",
                             "{param:no_closure}"],
          outputs=[Out("catalog_report")], params={"no_closure": BOOL}),
    Stage("18_batch_stats", "Token and cost statistics of a batch run", "18_batch_stats.py",
          [*SYM_ARGS, *flag("--top", "top")],
          inputs=[In("batch_state", "13_sym_run"), In("batch_results", "17_batch_fetch"),
                  In("sym_answers", "13_sym_run"), In("sym_plan", "13_sym_run"), In("laws", L01, False)],
          outputs=[Out("batch_stats")], params={"top": POS}),
    Stage("18_closure", "Concept closure of a term, article, actor or act", "18_closure.py",
          ["{param:query}", "--out", "{work_dir}", *flag("--group", "group"), *flag("--depth", "depth"),
           *flag("--rels", "rels"), *flag("--limit", "limit"), *flag("--format", "format"),
           "{param:forward}", "{param:through_laws}"],
          inputs=[*BASE_IN, *GRAPH_IN, In("sym_answers", "13_sym_run", False), In("sym_lean", "13_sym_run", False)],
          outputs=[Out("closure")],
          params={"query": {**STRS, "minItems": 1}, "group": STR, "depth": INT, "rels": STR, "limit": POS,
                  "format": enum("md", "json", "dot", "lean", default="md"), "forward": BOOL, "through_laws": BOOL},
          required_params=("query",)),
]

from lawlean.officialcheck import registry as _officialcheck  # noqa: E402  (lane LG3: law.go.kr checks)
STAGES.extend(_officialcheck.stages(Stage, In, Out))

# A rule or lean stage starts over in a fresh work directory, so invoking it again is safe and the daemon may
# re-queue it after a restart (daemon-api.md §4).
for _s in STAGES:
    if _s.resource_class in ("cpu", "lean"):
        _s.resumable = True

from lawlean.official_net import registry as _official_net  # noqa: E402  (LG2 analyses of the law.go.kr answers)
STAGES.extend(_official_net.stages(Stage, In, Out))
ART.update(_official_net.ART)
ARTIFACT_DOC.update(_official_net.ARTIFACT_DOC)
from lawlean.official_terms import registry as _official_terms  # noqa: E402  (lane NT: N9 N10 C3)
STAGES.extend(_official_terms.stages(Stage, In, Out))
ART.update(_official_terms.ART)
ARTIFACT_DOC.update(_official_terms.ARTIFACT_DOC)

from lawlean.official_hist import registry as _official_hist  # noqa: E402  (wave 17, lane NH: history analyses N1 N2 N7 B7)
STAGES.extend(_official_hist.stages(Stage, In, Out))
ART.update(_official_hist.ART)
ARTIFACT_DOC.update(_official_hist.ARTIFACT_DOC)
from lawlean.official_local import registry as _official_local  # noqa: E402  (lane NL: rules and ordinances, wave 17)
STAGES.extend(_official_local.stages(Stage, In, Out))
ART.update(_official_local.ART)
ARTIFACT_DOC.update(_official_local.ARTIFACT_DOC)
from lawlean.annex import registry as _annex  # noqa: E402  (lane NX: N4 N5a, annex content)
STAGES.extend(_annex.stages(Stage, In, Out))
ART.update(_annex.ART)
ARTIFACT_DOC.update(_annex.ARTIFACT_DOC)

from lawlean.interp import registry as _interp  # noqa: E402  (LG7 analyses of the interpretations, E1-E8)
STAGES.extend(_interp.stages(Stage, In, Out))

from lawlean.signals import registry as _signals  # noqa: E402  (lane NV: N8 outside validation, E4 interpretation cases)
STAGES.extend(_signals.stages(Stage, In, Out))

from lawlean.platform import parity as _parity  # noqa: E402  (parameters added for P5.13, see parity.py)
for _s in STAGES:
    _parity.extend(_s)

from lawlean.official_parse import registry as _official_parse  # noqa: E402  (LG8: I1 I2)
STAGES.extend(_official_parse.stages(Stage, In, Out))
for _s in STAGES[-len(_official_parse.ITEMS):]:
    _parity.extend(_s)

BY_ID = {s.id: s for s in STAGES}


def _register_tools() -> None:
    from lawlean.platform import tools
    for t in tools.build():
        if t.id not in BY_ID:
            STAGES.append(t)
            BY_ID[t.id] = t


_register_tools()


def get(stage_id: str) -> Stage:
    if stage_id not in BY_ID:
        raise KeyError(f"unknown stage {stage_id!r} (see `lawlean-cli stages ls`)")
    return BY_ID[stage_id]
