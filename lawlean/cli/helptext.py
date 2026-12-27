# SPDX-License-Identifier: Apache-2.0
"""User-facing help for options, by option name. ``BY_COMMAND`` overrides a name for one command ("group.command")."""
from __future__ import annotations

# Korean terms, one choice each, so that every Korean help text reads the same way:
#   law / statute 법령 | article 조문 | paragraph 항 | unit 단위 | corpus 말뭉치 | pinned commit 고정 커밋 (고정일)
#   run 실행 | stage 단계 | step 단계 | input / output 입력 / 산출물 | run directory 실행 디렉터리 | manifest 매니페스트
#   reference graph 참조 그래프 | edge 간선 | term 용어 | closure 폐포 | administrative rule 행정규칙 | ordinance 조례
#   precedent 판례 | Constitutional Court 헌법재판소 | model 모델 | batch 배치 | gold 정답 | sample 표본 | seed 시드
#   sym (symbolic IR) sym(심볼릭 IR) | predicate 술어 | coverage gate 범위 점검(gate) | in force 시행 중 | pending 시행 예정
#   repealed 폐지 | review candidate 검토 후보 | catalog 카탈로그 | checkout 체크아웃 | daemon 데몬
# Style: short plain sentences; the endings of Korean help texts avoid "~남습니다" and "~붙습니다".

BY_NAME: dict[str, str] = {
    "admrule": "Directory of the administrative-rule corpus (admrule-kr checkout at the pinned commit).",
    "ordinance": "Directory of the ordinance corpus (ordinance-kr checkout at the pinned commit).",
    "all_tries": "Keep every try of an article, not only the accepted one.",
    "at": "Date to look at, as YYYY-MM-DD.",
    "at2": "Second date of a comparison, as YYYY-MM-DD.",
    "autofix": "Repair small Lean errors automatically and report each repair.",
    "backend": "Model backend that answers: `ollama`, `openai` (any OpenAI-compatible server), `openrouter` or `anthropic`.",
    "backends": "Name of a backend section of the configuration file ([backends.<name>]); sets backend and endpoint together.",
    "budget_usd": "Stop before the estimated cost of the model calls exceeds this many US dollars.",
    "cache": "Directory with the cached law.go.kr answers.",
    "candidates": "Include candidate articles in the sample.",
    "cmd": "Which action to run; the choices list every action of this command.",
    "command": "Which action to run: `collect`, `build`, `reconcile`, `fetch` or `compare`.",
    "config": "Path of a configuration file for the batch planner.",
    "corpus": "Corpus to work on. The choices list the corpora of this command.",
    "daily_limit": "Stop after this many requests in one day (the Open API has a daily quota).",
    "data": "Data directory that holds the corpora (the workspace data folder by default).",
    "depth": "How many steps to follow from the start item.",
    "dry_run": "Show what would be done and stop; nothing is requested or written.",
    "examples": "Number of example rows to keep per finding in the report.",
    "file": "Local file to read instead of fetching.",
    "format": "Output format: `md`, `json`, `dot` (graph) or `lean`.",
    "forward": "Follow links forward (what the item refers to) instead of backward (what refers to it).",
    "gap": "Seconds to wait between requests to the same server.",
    "gate_run": "Run of the coverage gate whose result is grouped.",
    "glossary": "File with the glossary of accepted terms.",
    "gold": "Gold answers file to compare with.",
    "group": "Restrict the result to one group of relations or units.",
    "haiku_model": "Model that answers the synchronous Haiku step.",
    "history_git": "Bare git history of the statute corpus (needs the full history, not the pinned shallow clone).",
    "host": "Address of the model server. Leave empty to use the configured one.",
    "llm_host": "Address of the model server (the script's --host). Leave empty to use the configured one.",
    "jobs": "Number of parallel processes.",
    "json": "Print machine-readable JSON.",
    "kinds": "Comma-separated kinds of provisions to include.",
    "labels": "File with labels used for the check.",
    "law": "Law to work on, by uid or title; repeat for several.",
    "laws": "Comma-separated law uids to work on.",
    "lawlean_out": "Pipeline result (a run with laws and parsed text) that the articles are read from.",
    "lean": "Lean file or directory to read.",
    "lean_dir": "Directory with the built Lean files.",
    "lean_root": "Root directory of the Lean project.",
    "limit": "Stop after this many items (0 or empty: no limit).",
    "list": "Which list to print.",
    "lock": "Path of the corpus lock file (corpus.lock.json by default).",
    "max_articles": "Stop after this many articles.",
    "max_cand": "Largest number of candidate links kept per term.",
    "max_edges": "Largest number of edges drawn.",
    "max_pages": "Stop after this many result pages.",
    "max_term_uses": "Largest number of uses kept per term.",
    "max_tokens": "Largest number of tokens in one model answer.",
    "min_cite": "Smallest number of citations for a statute to be listed.",
    "min_count": "Smallest number of laws that must use a short name.",
    "min_freq": "Smallest frequency for an item to be listed.",
    "min_grounding": "Smallest share of grounded predicates for an answer to pass.",
    "min_margin": "Smallest score margin between the best and the second type.",
    "min_share": "Smallest share of the corpus that must use a short name.",
    "min_variety": "Smallest number of different contexts for a term to be listed.",
    "ml": "Directory of lawlean-ml output to use.",
    "mode": "Whether to import a file or fetch from the server.",
    "model": "Model name. The choices list priced models, models seen in earlier runs and local model files.",
    "n": "Number of articles to try.",
    "name": "Name of the result (used in file names and on the leaderboard).",
    "nemotron_backend": "Backend of the small-model step.",
    "nemotron_host": "Address of the server of the small-model step.",
    "nemotron_model": "Model of the small-model step.",
    "new": "The newer graph run.",
    "no_closure": "Skip building the closure index (faster, but closure queries are unavailable).",
    "no_tui": "Print plain lines instead of the full-screen dashboard.",
    "ns": "Lean namespace for the generated declarations.",
    "old": "The older graph run.",
    "ordinance_": "",
    "out": "Directory the results are written to. For a pipeline script it is also where the inputs are read from.",
    "paths": "Markdown files or directories to check.",
    "per_law": "Run one law at a time, so a failure stays inside its law.",
    "predictions": "File with the predicted answers, one JSON object per line.",
    "query": "Term, article, actor or act to start from; repeat for several.",
    "questions": "File with the questions to ask.",
    "raw": "Raw benchmark file to look at.",
    "redo": "Steps to run again even if their result exists.",
    "reference": "File with the reference answers.",
    "refresh": "Fetch again even when the answer is cached.",
    "rels": "Comma-separated relation names to follow.",
    "retries": "How many times a failed request is tried again.",
    "rpm": "Largest number of requests per minute.",
    "run": "Run (or run directory) to read the input from.",
    "runs": "Directory that holds the runs (out/runs by default).",
    "sample": "Use a random sample of this size instead of everything.",
    "sample_laws": "Use a random sample of this many laws.",
    "sample_per_tier": "Sample size per tier.",
    "samples": "Number of example sentences to keep per case.",
    "scope": "Which articles are included: cited (only those that other provisions cite) or all.",
    "seed": "Seed of the random sample, so a run can be repeated.",
    "since": "Only items from this date on, as YYYY-MM-DD.",
    "skip": "Steps to leave out.",
    "skip_deleted": "Leave out deleted articles.",
    "stats": "Print statistics and write nothing.",
    "statutes": "Directory or run with the statute texts.",
    "sym": "Run or directory with the sym (symbolic IR) answers.",
    "sync": "Ask synchronously, one request at a time, instead of using the batch interface.",
    "task": "What the model is asked to do. The choices list the tasks of this command.",
    "tasks": "Comma-separated analyses to run (all when empty).",
    "think": "Switch the model's thinking mode on or off.",
    "through_laws": "Follow links across law boundaries.",
    "timeout": "Seconds before a single step is given up.",
    "to": "Directory the result is written to.",
    "today": "Date taken as today, as YYYY-MM-DD (default: the corpus pin date).",
    "top": "How many of the highest-ranked items to keep.",
    "tsv": "Path of the TSV file to write.",
    "unit": "Unit (article or paragraph) to start from, for example L011357.A15.",
    "url": "Address of the model service. Leave empty to use the default.",
    "warmup": "Requests to send before measuring.",
    "workers": "Number of parallel workers.",
    "only": "Law directories (names under kr/) to enumerate; empty means all.",
    "ping": "Check that the model server answers and stop.",
    "shard": "Take only slice i of n of the work, written i/n.",
    "all": "Process everything, not only a sample.",
    "articles": "Articles to process, as uids.",
    "num_ctx": "Context window of the model in tokens.",
    "verbose": "Print more detail.",
    "quiet": "Print only warnings and errors.",
    "plain": "Print plain lines instead of the dashboard.",
    "no_repeat": "Do not repeat a measurement.",
    "gold_only": "Use only the gold articles.",
    "make_gold": "Write a gold file from the answers.",
    "corpus_jobs": "Parallel processes for reading the corpus.",
    "no_log": "Do not write a log file.",
    "lexicon": "Vocabulary file for the prompt.",
    "graph": "Graph run (edges and terms) to read.",
    "network": "Network run (law.go.kr links) to read.",
    "broken_csv": "Path of a CSV file for the broken references.",
    "snapshot": "Snapshot file of an earlier result to compare with.",
    "answers": "File with sym answers to read.",
    "report": "Path of the report to write.",
    "terms": "File with terms to measure.",
    "sanctions": "File with sanction records.",
    "compile": "Compile the generated Lean files.",
    "max_lean_kb": "Skip Lean files larger than this many kilobytes.",
    "tree": "Print the result as a tree.",
    "check": "Check only; write nothing.",
    "dry": "Show what would be written; write nothing.",
    "src": "Path of the source file.",
    "range": "Range of items to build, for example 1-10.",
    "gate": "Coverage gate run to read.",
    "units": "units.jsonl of the pinned corpus.",
    "lean_run": "Run with the Lean results.",
    "sym_run": "Run with the sym answers.",
    "run_dir": "Directory of the run being written.",
    "plan_file": "File with the plan of the steps.",
    "nemotron_n": "Articles for the small-model step.",
    "haiku_n": "Articles for the synchronous Haiku step.",
    "batch_n": "Articles for the batch step.",
    "no_per_law": "Do not run one law at a time.",
    "no_candidates": "Do not include candidates.",
    "min_validation": "Smallest validation rate for an answer to pass.",
    "submit_batch": "Submit the batch (this can cost money).",
    "targets": "Comma-separated API targets to collect (the choices list every target).",
    "latency": "Seconds of delay added to each request.",
    "summary": "Path of the summary JSON to write.",
    "db": "The query catalog file (out/index/lawlean.duckdb).",
    "data_repo": "Checkout of lawlean-data that supplies LICENSE and CITATION.cff.",
    "tree_": "",
    "lean_to": "Directory of the Lean tree to write.",
    "sym_units": "units.jsonl the sym run was made from; articles whose text changed are left out.",
    "out_root": "Directory in which run ids are looked up (out by default).",
    "files": "Read only the first N files (0 = all).",
    "pin_laws": "laws.jsonl of the pinned corpus.",
    "holdout": "JSONL file whose rows name laws kept out of training.",
    "pool": "Number of documents sampled from administrative rules and ordinances.",
    "set_name": "Name of the article set on the leaderboard.",
    "conversion": "File with the conversion table.",
    "sym_": "",
    "kind": "Kind of item.",
    "profile": "Compute profile name (a memory budget and capabilities, never a machine).",
    "lawlean_ml": "",
    "split": "Which split to use.",
    "oc": "",
    "lean_to_": "",
    "html": "Path of the HTML file to write.",
    "vis_js": "Path of a local vis-network script to embed instead of the default.",
    "rank_top": "Number of top-ranked laws to label.",
    "with_subordinate": "Include subordinate regulations (decrees and rules).",
    "peel": "How many times to remove the strongest hub from the giant strongly connected component, to see what holds the cycle together.",
    "max_cycle_len": "Longest cycle to search for.",
    "cycle_cap": "Largest number of cycles to list.",
    "top_": "",
    "keys": "Keys of the items to convert.",
    "axis": "Compare the axis fields.",
    "filter": "Filter expression.",
    "upload_workers": "Parallel uploads.",
}

BY_COMMAND: dict[str, dict[str, str]] = {
    "graph.lawmap-domain-table": {"write": "Rewrite vocab/ministry_domain.tsv from the ministries at the corpus pin.",
                                  "check": "Compare the table with what the rules make; exit 1 if it differs."},
    "export.interp-measure": {"producer_override": "JSON file with stage, run and model-rule placements applied over the stage map (fixes a mismatch without code changes).", "complete_only": "Skip runs whose manifest status is not complete (running, failed, interrupted).", "runs_root": "Directory of run directories to scan (default: out/runs of the workspace).", "map": "Stage map file that places runs into producer tracks (default: the one in the package).", "top": "How many of the largest files to list.", "json": "Print the report as JSON instead of text.", "redact_hosts": "Comma-separated host or account names replaced by the host placeholder before hashing (more names come from the privacy denylist sources).", "redact_hosts_file": "File with one host or account name per line (# comments); repeatable.", "redact_root": "Extra workspace root whose absolute paths become workspace-relative placeholders; repeatable.", "sym_run_root": "A directory of older sym_run tag trees (no manifests), exported as a second source with a synthesised record per tag; repeatable."},
    "export.interp-index": {"producer_override": "JSON file with stage, run and model-rule placements applied over the stage map (fixes a mismatch without code changes).", "complete_only": "Skip runs whose manifest status is not complete (running, failed, interrupted).", "runs_root": "Directory of run directories to scan (default: out/runs of the workspace).", "map": "Stage map file that places runs into producer tracks (default: the one in the package).", "redact_hosts": "Comma-separated host or account names replaced by the host placeholder before hashing (more names come from the privacy denylist sources).", "redact_hosts_file": "File with one host or account name per line (# comments); repeatable.", "redact_root": "Extra workspace root whose absolute paths become workspace-relative placeholders; repeatable.", "sym_run_root": "A directory of older sym_run tag trees (no manifests), exported as a second source with a synthesised record per tag; repeatable."},
    "export.interp-scan": {"tree": "Export directory to scan.", "redact_hosts": "Comma-separated host or account names replaced by the host placeholder before hashing (more names come from the privacy denylist sources).", "redact_hosts_file": "File with one host or account name per line (# comments); repeatable.", "json": "Print the report as JSON instead of text."},
    "export.interp-write": {"producer_override": "JSON file with stage, run and model-rule placements applied over the stage map (fixes a mismatch without code changes).", "complete_only": "Skip runs whose manifest status is not complete (running, failed, interrupted).", "runs_root": "Directory of run directories to scan (default: out/runs of the workspace).", "map": "Stage map file that places runs into producer tracks (default: the one in the package).", "dest": "Directory to write the export into (default: a new data_export run directory; never lawlean-data unless allowed).", "dry_run": "Plan the export and print the counts; write nothing.", "split_bytes": "Split files above this many bytes by law (default: 50 MB from the stage map).", "allow_data_repo": "Allow a destination whose path names lawlean-data.", "redact_hosts": "Comma-separated host or account names replaced by the host placeholder before hashing (more names come from the privacy denylist sources).", "redact_hosts_file": "File with one host or account name per line (# comments); repeatable.", "redact_root": "Extra workspace root whose absolute paths become workspace-relative placeholders; repeatable.", "sym_run_root": "A directory of older sym_run tag trees (no manifests), exported as a second source with a synthesised record per tag; repeatable."},
    "graph.compare-graphs": {"out": "Directory with the pinned graph, for lookups.", "to": "Directory the comparison is written to."},
    "llm.batch-list": {"json": "Print the batches as JSON."},
    "lean.to-korean": {"lean": "Lean files to read (a norm or a declaration each gets a Korean reading); or use --law.",
        "law": "Law uid whose Lean files under lean/Lawlean are read, for example L011357.",
        "conversion": "conversion.json of a pure.lean input; turns the ASCII identifiers back into the statute's terms.",
        "lexicon": "JSON object {predicate name: Korean word}; the readings use these words instead of the Lean names.",
        "mode": "`declarations` (default): every declaration with its source text, Lean name and reading; `norms`: norms with recall figures (needs LAWLEAN_UNITS).",
        "format": "Output format: `md` (default), `jsonl` or `tsv`.",
        "out": "Run directory for the reading and manifest.json (default: out/runs/<run_id>)."},
    "export.data": {"reading_ko": "Add the optional string reading_ko, a Korean reading of the Lean, to every norm record."},
    "collection.lawgo-api": {"graph": "02_build_graph output (`compare`, `reconcile`)"},
    "llm.bench-llm": {"no_log": "Do not write the log file out/bench/bench_<stamp>.log.",
                      "n": "Requests per setting; raised to 4 times the largest worker count so the tail does not dominate.",
                      "no_repeat": "Skip re-running the first setting; that repeat measures the noise between runs.",
                      "gold_only": "Send exactly the gold-labelled articles (every law of the gold file; --law and --n are ignored) so gold scores compare across runs.",
                      "gold": "Gold answers corrected by hand (jsonl; only lines with labeled=true are scored). Default gold/<task>.jsonl."},
    "analysis.reader-lint": {"file": "Draft text files to check: article headings, circled-number paragraphs, numbered items, lettered sub-items.",
                             "graph": "Graph run whose laws and parsed/ files the citations of the draft are resolved against.",
                             "kind": "Kind of the drafted rule: `statute`, `presidential`, `ministerial` or `ordinance`; a blanket delegation in a statute next to penalties or duties is a candidate.",
                             "parent": "Title of the parent statute when the draft is an enforcement decree or rule, so that its short citations resolve.",
                             "complexity_run": "Complexity run whose article metrics give the 95th-percentile limits; default: the newest one that is not superseded.",
                             "show": "Print the findings after the run."},
    "quality.unit-headings": {"units": "Units file of the enumerate stage (read only)."},
    "quality.transdefects-check": {"run": "Translation-defect check: the sym run to read.",
                                   "gate": "Comma list of classes that fail the gate (none by default; never TD6)."},
    "quality.transdefects-sample": {"n": "Findings to draw for the sample."},
    "quality.ir-gate": {"sym": "Sym run directory with answers.jsonl whose norms are compared with the labels."},
    "quality.ir-accounting": {"sym": "Sym run directory with answers.jsonl whose articles are accounted."},
    "analysis.terms-build": {"graph": "Graph run with laws.jsonl and units.jsonl; every quote of the term data is checked against its unit.",
                             "data": "Directory with terms.tsv, relations.jsonl, anchors.tsv, families.tsv and policy.json (default: vocab/terms)."},
    "analysis.terms-check": {"run": "Terms run to check (an id under out/runs or a directory).",
                             "graph": "Graph run for the source checks of C6 (default: the graph run the terms run was built from)."},
    "analysis.terms-apply": {"run": "Terms run that holds the data and the closure to apply.",
                             "holders": "Holders survey run whose candidates.tsv and low_priority.tsv get the outcome columns.",
                             "allow_conflicts": "Apply even if the terms run has consistency conflicts."},
    "analysis.terms-lean": {"run": "Terms run whose data the Lean modules are generated from.",
                            "install": "Also write the generated files into the Lean project (lean/Lawlean/Terms).",
                            "lean_dir": "Lean project directory (default: lean/ of this repository).",
                            "build": "Run `lake build Lawlean.Terms` in the Lean project and record the result."},
    "analysis.terms-treaty-lean": {"run": "Treaty_ext run (extension.jsonl, treaties.tsv, rights.tsv) the Lean modules are generated from.",
                                   "install": "Also write the generated files into the Lean project (lean/Lawlean/Treaty/Gen).",
                                   "lean_dir": "Lean project directory (default: lean/ of this repository).",
                                   "build": "Run `lake build Lawlean.Treaty` in the Lean project and record the result."},
    "analysis.terms-status": {"run": "Terms run to summarise (default: the data files of vocab/terms).",
                              "data": "Data directory to summarise when no run is given."},
    "analysis.law-dates": {"cmd": "`build`: make the date table; `at`: laws in force on a date; `verify`: check the table.",
                           "run": "Run of the date table to read.", "list": "Which kind of law to list: in force, pending, unavailable, repealed or unknown."},
}

# Only for options of a registry stage: stage parameters whose name is too general to share one text.
STAGE_PARAM: dict[tuple[str, str], str] = {
    ("01_enumerate", "unit_dates"): "Path of a unit_dates.jsonl (official article dates): units then carry optional in_force and effective keys (optional; without it units.jsonl is unchanged).",
    ("01_enumerate", "date"): "Reference date, YYYYMMDD, for the unit dates (default: the corpus pin date).",
    ("01_enumerate", "workers"): "Processes that parse the law directories (0 = the smaller of 8 and the CPU count, 1 = one process). The result is identical for any value.",
    ("02_build_graph", "workers"): "Processes for the per-law relation loop and the law.go.kr reads (0 = the smaller of 8 and the CPU count, 1 = one process). The result is identical for any value.",
    ("lawmap", "note"): "Free text recorded in the run manifest.",
    ("03e_temporal", "cmd"): "`drift`: laws whose amendments missed a dependent; `snapshot`: the state at one date; `diff`: the changes between two dates.",
    ("06_conflicts", "cmd"): "`collect`: gather conflict candidates; `report`: write the report after the model review.",
    ("17_check", "cmd"): "`check`: Python checks; `lean`: compile the Lean files; `all`: both.",
    ("17_check", "transdefects"): "Also run the translation-defect layer (TD1-TD6, TV1-TV3) over the sym docs; off by default and the other outputs stay the same.",
    ("17_check", "td_gate"): "Comma list of translation-defect classes that make the run fail (none by default; TD6 is report-only and refused).",
    ("17_check", "examples"): "Number of example rows kept per finding.",
    ("09_predicates", "examples"): "Number of example sentences kept per predicate.",
    ("01b_enumerate_ext", "corpus"): "Which corpus to enumerate: `admrule`, `ordinance` or `precedent`.",
    ("02b_ext_graph", "corpus"): "Which corpus to build the reference graph for.",
    ("03c_open_texture", "corpus"): "Corpora to scan; empty means all.",
    ("04_llm_batch", "corpus"): "Corpus the articles are read from.",
    ("04_llm_batch", "task"): "What the model is asked to do: `classify`, `ir`, `refcheck`, `lean`, `holding` or `conflict`.",
    ("13_sym_run", "kinds"): "Kinds of provisions to include.",
    ("13_sym_run", "retries"): "How many times an answer that fails validation is asked again with its errors.",
    ("01c_ccourt", "limit"): "",
    ("lawgo_collect", "limit"): "Stop after this many requests.",
    ("lawgo_collect_all", "limit"): "Stop after this many requests per target.",
    ("lawgo_collect", "retries"): "How many times a failed request is tried again.",
    ("lawgo_collect_all", "retries"): "How many times a failed request is tried again.",
    ("lawgo_collect_all", "probe"): "Send one request per target to check the key and each service, then stop; answers go to _probe/, not into the data.",
    ("lawgo_collect_all", "dry_run"): "Count the requests left per target and the expected time, then stop; no network, no key needed.",
    ("inforce_list", "date"): "Reference date, YYYYMMDD: the version in force on this date is listed (default: the corpus pin date).",
    ("inforce_list", "unit_dates"): "Path of a unit_dates.jsonl (official article dates): also list the same-version laws that have staged articles (optional).",
    ("inforce_fetch", "list_run"): "In-force list to fetch for: an inforce-list run (default: the latest).",
    ("inforce_convert", "only"): "Convert only these laws (comma-separated law ids) and keep the other items of the manifest.",
    ("02_build_graph", "treaties"): "Treaty records for resolving quoted treaty names in references: a records file (.json, .jsonl) or a law.go.kr cache directory with trty/ and trtyList/. Off by default; off leaves the output unchanged (LG8d).",
    ("inforce_convert", "list_run"): "In-force list to convert: an inforce-list run (default: the latest).",
    ("inforce_fetch", "gap"): "Seconds to wait between two requests.",
    ("inforce_fetch", "dry_run"): "Count and write down the requests, then stop; no network, no key needed.",
    ("lawgo_reconcile", "sample"): "Number of disagreeing links kept as examples in the report.",
    ("18_closure", "depth"): "How many steps of relations to follow from the query.",
    ("18_closure", "group"): "Restrict the closure to one group of units.",
    ("18_closure", "limit"): "Largest number of nodes returned.",
    ("18_batch_stats", "top"): "Number of most expensive articles to list.",
    ("08_term_clusters", "top"): "Number of most frequent terms to keep.",
    ("10_decompose", "samples"): "Number of example sentences kept per pattern.",
    ("q7_rule_checks", "sanctions"): "Run of extract_rules whose sanction records are checked (or a sanctions.jsonl path); empty skips the sanction check.",
    ("q7_rule_checks", "judgements"): "JSON file with the hand judgement of the 30-row samples; its hash is kept in the run.",
    ("12_base_vocab", "lean"): "Law uid for which a Lean scaffold of the base vocabulary is written.",
    # P5.13: parameters added so that every option of a script is reachable
    ("lawgo_collect", "latency"): "Assumed seconds per answer; dry_run uses it to estimate the time.",
    ("lawgo_collect_all", "list"): "Show the targets in priority order, then stop; no network, no key needed.",
    ("lawgo_collect_all", "retry_failed"): "Ask again for items that failed for a permanent cause: name the causes (`refused`, `not-a-file`, `empty`, `not-json`, `no_match`), or `all` for every cause. Network failures are always retried.",
    ("lawgo_collect_all", "retry_older_than"): "Also ask again for permanent failures last tried more than this many days ago.",
    ("lawgo_collect_all", "plain"): "Write status lines instead of the dashboard.",
    ("lawgo_collect_all", "glyphs"): "Characters of the dashboard: `auto` (ASCII in a classic console with a CJK code page), `unicode`, `basic` or `ascii`.",
    ("lawgo_collect_all", "no_color"): "Draw the dashboard without colours (the NO_COLOR variable does the same).",
    ("02_build_graph", "overlay"): "In-force texts to build on: an inforce_convert run, or a directory laid out like the pinned corpus (kr/<dir>/<kind>.md). A law in it replaces the pinned law with the same id. The run is a variant and is not made current by itself.",
    ("02_build_graph", "note"): "Free text recorded in the run manifest.",
    ("02_build_graph", "lawgo_cache"): "Directory with cached law.go.kr answers: also writes edges_lawgo_admrule.jsonl.",
    ("02_build_graph", "snapshot"): "Read the cached files this snapshot lists instead of taking a new snapshot of the cache.",
    ("02_build_graph", "settle"): "Skip cache files written less than this many seconds ago (a collector may still be running).",
    ("02_build_graph", "rule_records"): "Run of extract_rules whose delegation and application-by-analogy records are joined to the edges.",
    ("03_analyses", "note"): "Free text recorded in the run manifest.",
    ("03_analyses", "supersedes"): "Id of the run this run replaces, recorded in the manifest.",
    ("03e_temporal", "max_versions"): "`drift`: how many versions to walk back.",
    ("03e_temporal", "workers"): "`drift`: number of processes (0 = the smaller of 8 and the CPU count).",
    ("04_llm_batch", "shard"): "Work on slice i of n of the document list, written i/n (to spread work over several servers).",
    ("04_llm_batch", "num_ctx"): "Fixed context size for every request. Default: per document, the longest prompt plus the output reserve, rounded up to 16k, 32k or 64k.",
    ("04_llm_batch", "max_tokens"): "Largest number of tokens in an answer (stops runaway thinking).",
    ("04_llm_batch", "dry_run"): "Write the prompts to llm/_dry/ without calling a model, then stop; no model, no key.",
    ("04_llm_batch", "ping"): "Check the server connection and the model list, then stop.",
    ("04_llm_batch", "review_list"): "`refcheck`: write the review list of the stored answers (llm/refcheck/review_list.csv), then stop; no model, no key.",
    ("04_llm_batch", "sort"): "Order of the review list: `p` = highest probability of the first choice first, `margin` = smallest p1 - p2 first. The probabilities are an ordering, not calibrated figures.",
    ("06_conflicts", "sort"): "`report`: order by the model's probability of the verdict: `p` = highest first, `margin` = smallest p1 - p2 first. The probabilities are an ordering, not calibrated figures.",
    ("13_sym_run", "upload_workers"): "Parallel batch uploads (Anthropic always uses 1).",
    ("13_sym_run", "retry_failed"): "When continuing, ask again for articles that ended as failed (in plan order, with the new ones).",
    ("13_sym_run", "only_failed"): "Run only the articles that ended as failed, then stop.",
    ("13_sym_run", "recheck"): "No model call: check the last answer of each failed article again with the current parser (with its automatic fixes) and accept those that pass.",
    ("13_sym_run", "num_ctx"): "Ollama context size, fixed for the whole run (default 32768). Articles that do not fit are recorded as too_long.",
    ("13_sym_run", "batch_poll"): "Seconds between checks of a batch's status.",
    ("13_sym_run", "est_out"): "Output tokens per article assumed for the cost estimate.",
    ("13_sym_run", "hours"): "Do not start a new article after this many hours (0 = no limit).",
    ("13_sym_run", "rate"): "Throughput assumed for planning, in articles per minute, retries included.",
    ("13_sym_run", "per_base"): "Most-cited articles taken from each of the six base laws.",
    ("13_sym_run", "per_hub"): "Most-cited articles taken from each hub law.",
    ("13_sym_run", "exclude_kinds"): "Kinds of law to leave out, comma-separated, as the script names them; all other kinds are kept.",
    ("13_sym_run", "seed_from"): "Names of other runs, comma-separated: articles finished there are skipped and their accepted vocabulary is put into the law groups first.",
    ("13_sym_run", "batch_chunk"): "Requests per batch; each chunk is uploaded as soon as it is ready (default 2000).",
    ("13_sym_run", "judge_workers"): "Processes that prepare batch requests, check answers and run recheck (0 = CPU count).",
    ("13_sym_run", "think"): "Switch the model's thinking on or off; the default is the script's own.",
    ("13_sym_run", "plan_only"): "Write the plan of articles and stop; no model call.",
    ("13_sym_run", "batch_min"): "With per_law: hold uploads until this many requests have gathered, so small laws are bundled.",
    ("13_sym_run", "candidates"): "Candidate-limited assembly: put clause and particle candidates in the packet; subject, target and object may only be candidate ids.",
    ("13_sym_run", "plan_file"): "Use this plan.tsv (article, law, group) instead of making a plan.",
    ("13_sym_run", "dump_requests"): "Write the first round of requests to this JSONL file and stop; no network, no key.",
    ("13_sym_run", "label_hints"): "Annotation store (annot_import run or records.jsonl): add the clause labels of each article to the prompt, as a new prompt version the model may disagree with. Off by default.",
    ("13_sym_run", "label_table"): "With label hints: reading table (default vocab/readings.tsv).",
    ("13_sym_run", "label_drafts"): "With label hints: also use draft rows of the reading table.",
    ("q6_coverage", "mismatches"): "mismatches.tsv of the recovery run (default: next to the sym run).",
    ("q6_coverage", "compare"): "answers.jsonl of a lawlean-ml gate run: also writes m52_comparison.md.",
    ("lawmap", "audited_cross_law_refs"): "Audited number of cross-law references, shown beside the reconciliation.",
    ("03d_legal_checks", "cc_status"): "cc_status.jsonl of `analysis cc-status` (court notes of the law.go.kr cache): its notes join cc_decisions.jsonl.",
    ("17_check", "aux"): "Directory with legal/cc_decisions.jsonl and temporal/drift.csv, for when the inputs have none.",
    ("batch_map", "data"): "Data directory the batch records refer to.",
    ("batch_map", "config"): "Configuration file of the batch planner.",
}


# Korean help text for every English help text above (and the texts written in schema.py), keyed by the English text.
KO: dict[str, str] = {
    "JSON file with stage, run and model-rule placements applied over the stage map (fixes a mismatch without code changes).": "단계 지도 위에 덮어 쓸 단계, 실행, 모델 규칙 배치를 담은 JSON 파일 (코드를 고치지 않고 어긋남을 바로잡음).",
    "Comma-separated host or account names replaced by the host placeholder before hashing (more names come from the privacy denylist sources).": "해시를 계산하기 전에 호스트 자리표시자로 바꿀 호스트나 계정 이름을 쉼표로 구분해 지정합니다(더 많은 이름은 개인정보 금지어 목록 출처에서 읽습니다).",
    "File with one host or account name per line (# comments); repeatable.": "한 줄에 호스트나 계정 이름 하나를 적은 파일(`#`은 주석)을 지정합니다. 여러 번 쓸 수 있습니다.",
    "Extra workspace root whose absolute paths become workspace-relative placeholders; repeatable.": "절대 경로를 작업 공간 상대 경로로 바꿀 추가 작업 공간 루트를 지정합니다. 여러 번 쓸 수 있습니다.",
    "A directory of older sym_run tag trees (no manifests), exported as a second source with a synthesised record per tag; repeatable.": "매니페스트가 없는 옛 `sym_run` 태그 디렉터리들이 있는 곳을 지정합니다. 태그마다 합성한 기록을 붙여 두 번째 원천으로 내보내며 여러 번 쓸 수 있습니다.",
    "Export directory to scan.": "검사할 내보내기 디렉터리를 지정합니다.",
    "Skip runs whose manifest status is not complete (running, failed, interrupted).": "매니페스트 상태가 완료가 아닌 실행(진행 중, 실패, 중단)을 건너뜀.",
    "Directory to write the export into (default: a new data_export run directory; never lawlean-data unless allowed).": "내보내기를 쓸 디렉터리 (기본값: 새 내보내기 실행 디렉터리, 허용하지 않으면 lawlean-data에는 쓰지 않음).",
    "Plan the export and print the counts; write nothing.": "내보내기를 계획해 개수만 출력하고 아무것도 쓰지 않음.",
    "Split files above this many bytes by law (default: 50 MB from the stage map).": "이 바이트 수를 넘는 파일을 법령별로 나눔 (기본값: 단계 지도의 50 MB).",
    "Allow a destination whose path names lawlean-data.": "경로에 lawlean-data가 든 대상 디렉터리를 허용함.",
    "Print the report as JSON instead of text.": "보고서를 글 대신 JSON으로 출력.",
    "Directory of run directories to scan (default: out/runs of the workspace).": "훑어볼 실행 디렉터리들의 디렉터리 (기본값: 작업 공간의 out/runs).",
    "Stage map file that places runs into producer tracks (default: the one in the package).": "실행을 생산자 갈래로 나누는 단계 지도 파일 (기본값: 패키지에 든 파일).",
    "How many of the largest files to list.": "나열할 가장 큰 파일의 수.",
    "Lean files to read (a norm or a declaration each gets a Korean reading); or use --law.": "한국어로 읽을 Lean 파일. 규범이나 선언마다 한국어 읽기를 만듭니다. --law로 대신할 수 있습니다.",
    "Law uid whose Lean files under lean/Lawlean are read, for example L011357.": "lean/Lawlean 아래에서 읽을 Lean 파일의 법령 uid (예: L011357).",
    "conversion.json of a pure.lean input; turns the ASCII identifiers back into the statute's terms.": "pure.lean 입력의 conversion.json. ASCII 식별자를 법령의 용어로 되돌립니다.",
    "`declarations` (default): every declaration with its source text, Lean name and reading; `norms`: norms with recall figures (needs LAWLEAN_UNITS).": "`declarations`(기본)는 선언마다 원문, Lean 이름, 읽기를 보여 줍니다. `norms`는 규범별로 재현율을 함께 보여 줍니다(LAWLEAN_UNITS 필요).",
    "JSON object {predicate name: Korean word}; the readings use these words instead of the Lean names.": "{술어 이름: 한국어 낱말} 형태의 JSON 객체. 읽기에 Lean 이름 대신 이 낱말을 씁니다.",
    "Output format: `md` (default), `jsonl` or `tsv`.": "출력 형식: `md`(기본), `jsonl`, `tsv`.",
    "Run directory for the reading and manifest.json (default: out/runs/<run_id>).": "읽기 결과와 manifest.json을 쓸 실행 디렉터리 (기본값 out/runs/<run_id>).",
    "Add the optional string reading_ko, a Korean reading of the Lean, to every norm record.": "모든 규범 레코드에 선택 문자열 reading_ko(Lean의 한국어 읽기)를 더합니다.",
    "Graph run with laws.jsonl and units.jsonl; every quote of the term data is checked against its unit.": "laws.jsonl과 units.jsonl이 있는 그래프 실행. 용어 데이터의 모든 인용을 해당 단위의 글과 대조합니다.",
    "Directory with terms.tsv, relations.jsonl, anchors.tsv, families.tsv and policy.json (default: vocab/terms).": "terms.tsv, relations.jsonl, anchors.tsv, families.tsv, policy.json이 있는 디렉터리(기본값 vocab/terms).",
    "Terms run to check (an id under out/runs or a directory).": "점검할 용어 실행(out/runs 아래의 id 또는 디렉터리).",
    "Graph run for the source checks of C6 (default: the graph run the terms run was built from).": "C6 출처 점검에 쓸 그래프 실행(기본값: 용어 실행을 만들 때 읽은 그래프 실행).",
    "Terms run that holds the data and the closure to apply.": "적용할 데이터와 폐포가 든 용어 실행.",
    "Holders survey run whose candidates.tsv and low_priority.tsv get the outcome columns.": "candidates.tsv와 low_priority.tsv에 결과 열을 더할 주체 조사 실행.",
    "Apply even if the terms run has consistency conflicts.": "용어 실행에 일관성 충돌이 있어도 적용합니다.",
    "Terms run whose data the Lean modules are generated from.": "Lean 모듈을 만들 때 데이터를 읽을 용어 실행.",
    "Also write the generated files into the Lean project (lean/Lawlean/Terms).": "만든 파일을 Lean 프로젝트(lean/Lawlean/Terms)에도 씁니다.",
    "Lean project directory (default: lean/ of this repository).": "Lean 프로젝트 디렉터리(기본값: 이 저장소의 lean/).",
    "Run `lake build Lawlean.Terms` in the Lean project and record the result.": "Lean 프로젝트에서 `lake build Lawlean.Terms`를 실행하고 결과를 기록합니다.",
    "Terms run to summarise (default: the data files of vocab/terms).": "요약할 용어 실행(기본값: vocab/terms의 데이터 파일).",
    "Data directory to summarise when no run is given.": "실행을 주지 않을 때 요약할 데이터 디렉터리.",
    "pinned corpora directory (contains legalize-kr/); read-only":
        "고정 말뭉치 디렉터리(legalize-kr/ 포함). 읽기 전용입니다.",
    "compare the committed Lean file with the regenerated text; exit 1 if it differs":
        "저장된 Lean 파일을 다시 만든 글과 대조하며, 다르면 1로 끝납니다.",
    "Lean file to write (default lean/Lawlean/Tax/Generated/Article55.lean)":
        "쓸 Lean 파일(기본 lean/Lawlean/Tax/Generated/Article55.lean).",
    "read only the pilot law (소득세법)":
        "시범 법령(소득세법)만 읽습니다.",
    "sentences in the sample for the independent judge":
        "독립 판정자에게 줄 표본의 문장 수입니다.",
    "text read: in_force (default; later versions are listed apart, never read), all (pinned files as they are), or only not_yet_effective":
        "읽을 본문: `in_force`(기본, 이후 시행 판은 따로 나열하고 읽지 않음), `all`(고정본 그대로), `not_yet_effective`(시행 전 본문만).",
    "reference date YYYY-MM-DD for in-force status (default: the corpus pin date 2026-12-09)":
        "시행 여부를 가르는 기준일 YYYY-MM-DD(기본은 말뭉치 고정일 2026-12-09).",
    "in-force overlay directory (default: <data>/collection/inforce-20261209); used where a pinned file takes effect later":
        "현행 본문 덧씌움 디렉터리(기본 <data>/collection/inforce-20261209). 고정본의 시행일이 기준일보다 늦을 때 씁니다.",
    "Directory of the administrative-rule corpus (admrule-kr checkout at the pinned commit).":
        "행정규칙 말뭉치(고정 커밋의 admrule-kr 체크아웃) 디렉터리.",
    "every statute (no comparison)":
        "모든 법령 (비교하지 않음)",
    "include website/":
        "website/ 포함",
    "Keep every try of an article, not only the accepted one.":
        "채택된 시도만이 아니라 조문의 모든 시도를 남깁니다.",
    "analyses run (stage 03): hub_laws.csv and the reference date":
        "분석 실행(03단계): hub_laws.csv와 기준일",
    "analyses run (stage 03) for the broken-reference counts":
        "깨진 참조 수를 낼 분석 실행(03단계)",
    "batch recovery run":
        "배치 복구 실행",
    "Restrict the run to these articles, as L<uid>.A<n>, or A<n> with one --law.":
        "실행을 이 조문으로 제한합니다. L<uid>.A<n> 형식이며, --law가 하나면 A<n>도 됩니다.",
    "article uid to write with its source text for judging; repeat for several":
        "판정용으로 원문과 함께 쓸 조문 uid. 여러 개면 반복",
    "file with one article uid per line (default: gold articles)":
        "한 줄에 조문 uid 하나씩 적은 파일 (기본: 정답 조문)",
    "Date to look at, as YYYY-MM-DD.":
        "살펴볼 날짜. YYYY-MM-DD 형식.",
    "Second date of a comparison, as YYYY-MM-DD.":
        "비교할 두 번째 날짜. YYYY-MM-DD 형식.",
    "Repair small Lean errors automatically and report each repair.":
        "작은 Lean 오류를 자동으로 고치고 고친 내용을 각각 알립니다.",
    "batch documents: emit with the mechanical repairs":
        "배치 문서: 기계적 수정을 적용해 내보냅니다",
    "examples only where this axis is wrong":
        "이 축이 틀린 경우의 예시만",
    "Model backend that answers: `ollama`, `openai` (any OpenAI-compatible server), `openrouter` or `anthropic`.":
        "답하는 모델 백엔드: `ollama`, `openai`(OpenAI 호환 서버), `openrouter`, `anthropic`.",
    "Keep this run's records outside the scope (a partial run is merged into it).":
        "범위 밖의 기록은 이 실행의 것을 유지합니다 (부분 실행을 여기에 합칩니다).",
    "articles of the batch step (0 = whole plan)":
        "배치 단계의 조문 수 (0 = 계획 전체)",
    "analysis/broken_refs.csv of the matching 03 run: adds precision per grade":
        "짝이 되는 03 실행의 analysis/broken_refs.csv: 등급별 정밀도를 더합니다",
    "largest size of one bundle in bytes":
        "묶음 하나의 최대 크기 (바이트)",
    "Stop before the estimated cost of the model calls exceeds this many US dollars.":
        "모델 호출의 예상 비용이 이 미국 달러 금액을 넘기 전에 멈춥니다.",
    "Directory with the cached law.go.kr answers.":
        "law.go.kr 응답을 캐시해 둔 디렉터리.",
    "Include candidate articles in the sample.":
        "후보 조문을 표본에 포함합니다.",
    "largest number of entries listed per article":
        "조문마다 나열하는 항목의 최대 수",
    "ccourt.jsonl of 01c_ccourt (Constitutional Court decisions), if collected":
        "01c_ccourt의 ccourt.jsonl (헌법재판소 결정). 수집했다면",
    "Compare the table with what the rules make; exit 1 if it differs.":
        "표를 규칙이 만든 결과와 견주고, 다르면 종료 코드 1로 끝냅니다.",
    "article uid to check against an independent scan; repeat for several":
        "별도 스캔과 대조할 조문 uid. 여러 개면 반복",
    "do not write; fail if outputs are stale or coverage is incomplete":
        "쓰지 않습니다. 산출물이 오래되었거나 범위가 덜 채워졌으면 실패로 처리합니다",
    "17_check run for the defect counts":
        "결함 수를 낼 17_check 실행",
    "Which action to run; the choices list every action of this command.":
        "실행할 동작. 선택지에 이 명령의 동작이 모두 나옵니다.",
    "`build`: make the date table; `at`: laws in force on a date; `verify`: check the table.":
        "`build`: 날짜 표 만들기, `at`: 특정 날짜에 시행 중인 법령, `verify`: 표 검증.",
    "`check`: Python checks; `lean`: compile the Lean files; `all`: both.":
        "`check`: 파이썬 검사, `lean`: Lean 파일 컴파일, `all`: 둘 다.",
    "`collect`: gather conflict candidates; `report`: write the report after the model review.":
        "`collect`: 충돌 후보 모으기, `report`: 모델 검토 뒤 보고서 쓰기.",
    "`drift`: laws whose amendments missed a dependent; `snapshot`: the state at one date; `diff`: the changes between two dates.":
        "`drift`: 개정이 종속 법령에 반영되지 않은 법령, `snapshot`: 한 날짜의 상태, `diff`: 두 날짜 사이의 변경.",
    "Which action to run: `collect`, `build`, `reconcile`, `fetch` or `compare`.":
        "실행할 동작: `collect`, `build`, `reconcile`, `fetch`, `compare`.",
    "Path of a configuration file for the batch planner.":
        "배치 계획기의 설정 파일 경로.",
    "conversion.json of a pure.lean input":
        "pure.lean 입력의 conversion.json",
    "Corpora to scan; empty means all.":
        "훑을 말뭉치. 비우면 전체.",
    "Corpus the articles are read from.":
        "조문을 읽어 올 말뭉치.",
    "Corpus to work on. The choices list the corpora of this command.":
        "작업할 말뭉치. 선택지에 이 명령의 말뭉치가 나옵니다.",
    "Which corpus to build the reference graph for.":
        "참조 그래프를 만들 말뭉치.",
    "Which corpus to enumerate: `admrule`, `ordinance` or `precedent`.":
        "열거할 말뭉치: admrule(행정규칙), ordinance(조례), precedent(판례).",
    "default: all three":
        "기본: 셋 모두",
    "law corpus directory at the pin":
        "고정 커밋의 법령 말뭉치 디렉터리",
    "pinned legalize-kr checkout (read only)":
        "고정 커밋의 legalize-kr 체크아웃 (읽기 전용)",
    "Stop after this many requests in one day (the Open API has a daily quota).":
        "하루에 이 횟수만큼 요청하면 멈춥니다 (공개 API에는 일일 할당량이 있습니다).",
    "requests per day, 0 = none (collect)":
        "하루 요청 수, 0 = 제한 없음 (collect)",
    "Data directory that holds the corpora (the workspace data folder by default).":
        "말뭉치가 있는 데이터 디렉터리 (기본: 작업 공간의 data 폴더).",
    "lawlean-data checkout (LICENSE, CITATION.cff)":
        "lawlean-data 체크아웃 (LICENSE, CITATION.cff)",
    "catalog (out/index/lawlean.duckdb)":
        "카탈로그 (out/index/lawlean.duckdb)",
    "How many steps of relations to follow from the query.":
        "질의에서 관계를 몇 단계까지 따라갈지.",
    "How many steps to follow from the start item.":
        "시작 항목에서 몇 단계까지 따라갈지.",
    "validate only: write nothing, report errors and coverage":
        "검증만: 쓰지 않고 오류와 범위를 보고합니다",
    "Show what would be done and stop; nothing is requested or written.":
        "할 일만 보여 주고 멈춥니다. 요청도 쓰기도 하지 않습니다.",
    "write every step's first requests; no network":
        "각 단계의 첫 요청만 씁니다. 네트워크를 쓰지 않습니다",
    "Number of example rows kept per finding.":
        "발견 사항마다 남기는 예시 행 수.",
    "Number of example rows to keep per finding in the report.":
        "보고서에서 발견 사항마다 남길 예시 행 수.",
    "Number of example sentences kept per predicate.":
        "술어마다 남기는 예문 수.",
    "extract_rules run (mutatis.jsonl with substitutions)":
        "extract_rules 실행 (준용 치환이 든 mutatis.jsonl)",
    "Local file to read instead of fetching.":
        "내려받는 대신 읽을 로컬 파일.",
    "first N batch files (0 = all)":
        "앞의 N개 배치 파일 (0 = 전체)",
    "Output format: `md`, `json`, `dot` (graph) or `lean`.":
        "출력 형식: md, json, dot(그래프), lean.",
    "Follow links forward (what the item refers to) instead of backward (what refers to it).":
        "링크를 거꾸로(이 항목을 인용하는 쪽) 따르지 않고 앞으로(이 항목이 인용하는 쪽) 따릅니다.",
    "the run directory, the same for both tranches":
        "실행 디렉터리 (두 차례분 공통)",
    "graph run (laws.jsonl, parsed/, edges.jsonl)":
        "그래프 실행 (laws.jsonl, parsed/, edges.jsonl)",
    "plan.tsv of the stored sym run":
        "저장된 sym 실행의 plan.tsv",
    "TSV with a column article":
        "article 열이 있는 TSV (1차분)",
    "add the other-readings part to the prompt":
        "프롬프트에 다른 해석 부분을 더함",
    "optional cap in dollars over the whole run directory (no default)":
        "실행 디렉터리 전체의 비용 상한(달러). 선택, 기본값 없음",
    "set up a review tranche of a version that has not passed its check (only on the owner's word)":
        "검사를 통과하지 못한 판의 검토용 묶음을 만듭니다(소유자의 지시가 있을 때만).",
    "run a review tranche; its answers are marked unread review candidates (only on the owner's word)":
        "검토용 묶음을 실행합니다. 답은 아직 읽지 않은 검토 후보로 표시합니다(소유자의 지시가 있을 때만).",
    "directory of the sheets, the verdicts and the count":
        "판독표, 판정, 집계를 두는 디렉터리",
    "the run directory of the batch":
        "배치 실행 디렉터리",
    "TSV with a column article: the articles to read":
        "article 열이 있는 TSV: 읽을 조문",
    "make only the sanction sheet (sym/p9, term D): sanction rows of the listed articles up to this many":
        "제재 읽기표만 만든다(sym/p9, 기준 D): 목록에 있는 조문의 제재 행을 이 수까지 담는다",
    "the recheck run of the same list: three sheets over both versions":
        "같은 목록의 재점검 실행: 두 판을 읽는 읽기표 세 장을 만든다",
    "seed of the order, the split and the shared articles":
        "순서, 나누기, 공통 조문을 정하는 시드",
    "articles put on both sheets":
        "두 판독표에 모두 넣는 조문 수",
    "the first run of the other prompt version over the same list":
        "같은 목록에 대한 다른 프롬프트 판의 첫 실행",
    "its targeted second request (sym/p11)":
        "그 판에서 빠진 자리만 다시 묻는 실행 (`sym/p11`)",
    "its recheck run":
        "그 판의 재점검 실행",
    "after the verdicts: the sheet of the phrases said carried":
        "판정을 채운 뒤: 옮겼다고 답한 말 조각의 읽기표",
    "articles of the whole plan, for the cost of the rest":
        "전체 계획의 조문 수 (남은 분의 비용 추정)",
    "send batches (only on the owner's word)":
        "배치를 보냄 (소유자가 말한 때에만)",
    "seconds between status checks":
        "상태 확인 간격(초)",
    "accepted answers of the stored run (JSONL, .gz)":
        "저장된 실행의 채택된 답 (JSONL, .gz)",
    "1: the listed articles; 2: the rest":
        "1: 지정한 조문, 2: 나머지",
    "the interrupted part, e.g. part-0003":
        "중단된 묶음 (예: part-0003)",
    "the batch exists: its ID":
        "배치가 있음: 그 ID",
    "no batch was made: send the part again":
        "배치가 만들어지지 않음: 묶음을 다시 보냄",
    "directory under out/runs with batches/; default: the newest batch-recover run that has results":
        "batches/가 있는 out/runs 아래 디렉터리. 기본: 결과가 있는 가장 최근 batch-recover 실행",
    "Start at this step; earlier steps are skipped.":
        "이 단계부터 시작합니다. 앞 단계는 건너뜁니다.",
    "Seconds to wait between requests to the same server.":
        "같은 서버에 보내는 요청 사이의 대기 시간(초).",
    "seconds between a worker's requests (collect)":
        "작업자 하나의 요청 사이 간격(초) (collect)",
    "02_build_graph output (`compare`, `reconcile`)":
        "02_build_graph 산출물 (`compare`, `reconcile`)",
    "graph run (units, laws, edges, parsed/)":
        "그래프 실행 (units, laws, edges, parsed/)",
    "stage 02 run directory":
        "02단계 실행 디렉터리",
    "ml_gate run (best.jsonl, articles.jsonl)":
        "ml_gate 실행 (best.jsonl, articles.jsonl)",
    "Run of the coverage gate whose result is grouped.":
        "결과를 묶어 볼 범위 점검(coverage gate) 실행.",
    "File with the glossary of accepted terms.":
        "인정된 용어집 파일.",
    "Gold answers file to compare with.":
        "견줄 정답 파일.",
    "Restrict the closure to one group of units.":
        "폐포를 단위 한 그룹으로 제한합니다.",
    "Model that answers the synchronous Haiku step.":
        "동기 Haiku 단계에서 답하는 모델.",
    "articles of the haiku-sync step (0 = whole plan)":
        "haiku-sync 단계의 조문 수 (0 = 계획 전체)",
    "Bare git history of the statute corpus (needs the full history, not the pinned shallow clone).":
        "법령 말뭉치의 bare git 이력 (고정 커밋의 얕은 복제가 아니라 전체 이력이 필요합니다).",
    "jsonl with a \"law\" field per row":
        "행마다 \"law\" 필드가 있는 jsonl",
    "Address of the model server. Leave empty to use the configured one.":
        "모델 서버 주소. 비우면 설정된 주소를 씁니다.",
    "Address of the model server (the script's --host). Leave empty to use the configured one.":
        "모델 서버 주소. 비우면 설정된 주소를 씁니다.",
    "Use the outputs of this run as input instead of the current run of the producing stage. Repeat for several.":
        "해당 산출 단계의 현재 실행 대신 이 실행의 산출물을 입력으로 씁니다. 여러 개면 반복.",
    "Read options from this JSON file: an object keyed by option name, the same keys as the params of a daemon job. "
    "Flags given on the command line win over the file.":
        "옵션을 이 JSON 파일에서 읽습니다. 옵션 이름을 키로 하는 객체이며, 데몬 작업의 params와 같은 키를 씁니다. 명령줄에 준 플래그가 파일보다 우선합니다.",
    "Print the effective options as JSON, in the format of --params-file, and exit without running.":
        "실제로 적용될 옵션을 --params-file 형식의 JSON으로 출력하고, 실행하지 않고 끝냅니다.",
    "Write only the new run id to standard output and all progress and log text to standard error "
    "(`RUN=$(lawlean-cli ... --print-run-id)` in a shell script); a failing command exits non-zero.":
        "표준 출력에는 새 실행 id만 쓰고, 진행 상황과 로그는 모두 표준 오류로 보냅니다 "
        "(셸 스크립트에서 `RUN=$(lawlean-cli ... --print-run-id)`). 명령이 실패하면 0이 아닌 값으로 끝납니다.",
    "Run on the remote host with this alias (hosts.local.toml): with --job the job goes to its daemon over SSH, "
    "otherwise the command runs there and its output streams back. `local` is this computer. LAWLEAN_HOST is the default "
    "only for --job runs, never for a command that runs inline.":
        "이 별칭의 원격 호스트(hosts.local.toml)에서 실행합니다. --job과 함께면 SSH로 그 호스트의 데몬에 작업을 올리고, "
        "아니면 그 호스트에서 명령을 실행해 출력을 돌려받습니다. `local`은 이 컴퓨터입니다. LAWLEAN_HOST는 --job으로 올리는 경우에만 기본값이고, 바로 실행하는 명령에는 쓰이지 않습니다.",
    "With --host: submit although this checkout and the host's differ in commit (both commits are shown otherwise).":
        "--host와 함께 쓰며, 이 체크아웃과 호스트의 커밋이 달라도 올립니다. 쓰지 않으면 두 커밋을 보여 주고 멈춥니다.",
    "Queue the command on the daemon instead of running it here.":
        "여기서 실행하지 않고 데몬의 대기열에 올립니다.",
    "Number of parallel processes.":
        "병렬 프로세스 수.",
    "Print the batches as JSON.":
        "배치를 JSON으로 출력합니다.",
    "recheck processes (0 = CPU count)":
        "재검증 프로세스 수 (0 = CPU 수)",
    "JSON file with the hand judgement of the 30-row samples; its hash is kept in the run.":
        "30행 표본에 대한 수작업 판정이 든 JSON 파일. 해시는 실행에 기록됩니다.",
    "json with the hand judgement of the sample (kept in the run)":
        "표본에 대한 수작업 판정이 든 json (실행에 기록)",
    "Comma-separated kinds of provisions to include.":
        "포함할 조항 종류. 쉼표로 구분.",
    "Kinds of provisions to include.":
        "포함할 조항 종류.",
    "File with labels used for the check.":
        "점검에 쓸 라벨 파일.",
    "assumed seconds per answer (collect --dry-run)":
        "답 하나당 가정하는 시간(초) (collect --dry-run)",
    "L-ID (repeat)":
        "법령 uid (L-ID). 여러 개면 반복",
    "Law to work on, by uid or title; repeat for several.":
        "작업할 법령. uid나 제목으로 지정하며 여러 개면 반복.",
    "law uid (repeatable, or comma separated)":
        "법령 uid (반복하거나 쉼표로 구분)",
    "law uid to build; repeat for several (default: every law)":
        "만들 법령 uid. 여러 개면 반복 (기본: 모든 법령)",
    "law uid, e.g. L011357 (repeatable; fetch, compare, collect)":
        "법령 uid, 예: L011357 (반복 가능. fetch, compare, collect)",
    "lsStmd cache directory (parent fallback)":
        "lsStmd 캐시 디렉터리 (없으면 상위 디렉터리)",
    "Pipeline result (a run with laws and parsed text) that the articles are read from.":
        "조문을 읽어 올 파이프라인 결과 (법령과 파싱된 본문이 든 실행).",
    "corpus the batches were built from":
        "배치를 만든 말뭉치",
    "directory with laws.jsonl and parsed/":
        "laws.jsonl과 parsed/가 있는 디렉터리",
    "Comma-separated law uids to work on.":
        "작업할 법령 uid. 쉼표로 구분.",
    "only these law uids (comma separated)":
        "이 법령 uid만 (쉼표로 구분)",
    "Law uid for which a Lean scaffold of the base vocabulary is written.":
        "기본 어휘의 Lean 뼈대를 쓸 법령 uid.",
    "Lean file or directory to read.":
        "읽을 Lean 파일 또는 디렉터리.",
    "Directory with the built Lean files.":
        "빌드된 Lean 파일이 있는 디렉터리.",
    "built Lake project (lake build Lawlean.Sym)":
        "빌드된 Lake 프로젝트 (lake build Lawlean.Sym)",
    "built lawlean lean/ directory (compile rate)":
        "빌드된 lawlean lean/ 디렉터리 (컴파일 성공률)",
    "Root directory of the Lean project.":
        "Lean 프로젝트의 루트 디렉터리.",
    "lean_emit run (laws/*/lean/pure.lean, index.json)":
        "lean_emit 실행 (laws/*/lean/pure.lean, index.json)",
    "Lean tree to write":
        "쓸 Lean 트리",
    "write the Lean files to their own tree (lawlean-lean checkout)":
        "Lean 파일을 별도 트리(lawlean-lean 체크아웃)에 씁니다",
    "Largest number of nodes returned.":
        "돌려주는 노드의 최대 수.",
    "Stop after this many items (0 or empty: no limit).":
        "이 개수만큼 처리하면 멈춥니다 (0 또는 비움: 제한 없음).",
    "Send one request per target to check the key and each service, then stop; answers go to _probe/, not into the data.":
        "대상마다 요청을 한 번 보내 키와 각 서비스를 확인하고 멈춥니다. 답은 자료가 아니라 _probe/에 저장됩니다.",
    "Count the requests left per target and the expected time, then stop; no network, no key needed.":
        "대상별로 남은 요청 수와 예상 시간을 세고 멈춥니다. 네트워크를 쓰지 않고 키도 필요 없습니다.",
    "Stop after this many requests per target.":
        "대상마다 이 횟수만큼 요청하면 멈춥니다.",
    "Stop after this many requests.":
        "이 횟수만큼 요청하면 멈춥니다.",
    "ask at most N new requests":
        "새 요청을 최대 N개까지만 보냅니다",
    "at most N answers (0 = all)":
        "답을 최대 N개까지 (0 = 전체)",
    "mutants per law":
        "법령당 변이 수",
    "stop after N requests in this run (collect)":
        "이 실행에서 N번 요청하면 멈춥니다 (collect)",
    "Which kind of law to list: in force, pending, unavailable, repealed or unknown.":
        "나열할 법령의 종류: 시행 중, 시행 예정, 이용 불가, 폐지, 알 수 없음.",
    "Path of the corpus lock file (corpus.lock.json by default).":
        "말뭉치 잠금 파일 경로 (기본: corpus.lock.json).",
    "Stop after this many articles.":
        "이 개수만큼 조문을 처리하면 멈춥니다.",
    "Largest number of candidate links kept per term.":
        "용어마다 남기는 후보 링크의 최대 수.",
    "Largest number of edges drawn.":
        "그리는 간선의 최대 수.",
    "how many steps of dependents to follow":
        "종속 대상을 몇 단계까지 따라갈지",
    "skip larger groups in the compile sample":
        "컴파일 표본에서 더 큰 그룹은 건너뜁니다",
    "Stop after this many result pages.":
        "결과 페이지를 이 개수만큼 받으면 멈춥니다.",
    "Largest number of uses kept per term.":
        "용어마다 남기는 용례의 최대 수.",
    "Largest number of tokens in one model answer.":
        "모델 답변 하나의 최대 토큰 수.",
    "Smallest number of citations for a statute to be listed.":
        "법령이 목록에 오르기 위한 최소 인용 수.",
    "Smallest number of laws that must use a short name.":
        "약칭을 쓰는 법령의 최소 수.",
    "Smallest frequency for an item to be listed.":
        "항목이 목록에 오르기 위한 최소 빈도.",
    "Smallest share of grounded predicates for an answer to pass.":
        "답이 통과하려면 근거가 확인된 술어가 차지해야 하는 최소 비율.",
    "Smallest score margin between the best and the second type.":
        "1위 유형과 2위 유형 사이 점수 차이의 최솟값.",
    "Smallest share of the corpus that must use a short name.":
        "약칭을 쓰는 말뭉치 비율의 최솟값.",
    "override every step's gate":
        "모든 단계의 기준(gate)을 이 값으로 바꿉니다",
    "Smallest number of different contexts for a term to be listed.":
        "용어가 목록에 오르기 위한 서로 다른 문맥의 최소 수.",
    "Directory of lawlean-ml output to use.":
        "쓸 lawlean-ml 출력 디렉터리.",
    "Whether to import a file or fetch from the server.":
        "파일을 가져올지 서버에서 내려받을지.",
    "Model name. The choices list priced models, models seen in earlier runs and local model files.":
        "모델 이름. 선택지에 단가가 있는 모델, 이전 실행에서 쓴 모델, 로컬 모델 파일이 나옵니다.",
    "Number of articles to try.":
        "시도할 조문 수.",
    "Name of the result (used in file names and on the leaderboard).":
        "결과의 이름 (파일 이름과 리더보드에 쓰입니다).",
    "release name (default: the directory name)":
        "릴리스 이름 (기본: 디렉터리 이름)",
    "sym run inside <answers>/sym_run":
        "<answers>/sym_run 안의 sym 실행",
    "sym run inside <run>/sym_run":
        "<run>/sym_run 안의 sym 실행",
    "Backend of the small-model step.":
        "소형 모델 단계의 백엔드.",
    "Address of the server of the small-model step.":
        "소형 모델 단계의 서버 주소.",
    "Model of the small-model step.":
        "소형 모델 단계의 모델.",
    "articles of the nemotron step (0 = whole plan)":
        "nemotron 단계의 조문 수 (0 = 계획 전체)",
    "build output (reconcile; default: the newest one)":
        "빌드 산출물 (reconcile. 기본: 가장 최근 것)",
    "use this lawgo-network run instead of rebuilding from the cache":
        "캐시에서 다시 만드는 대신 이 lawgo-network 실행을 씁니다",
    "The newer graph run.":
        "더 새로운 그래프 실행.",
    "start a new run directory":
        "새 실행 디렉터리에서 시작합니다",
    "Skip building the closure index (faster, but closure queries are unavailable).":
        "폐포 색인 만들기를 건너뜁니다 (빠르지만 폐포 질의를 쓸 수 없습니다).",
    "Print machine-readable JSON.": "기계가 읽을 수 있는 JSON으로 출력합니다.",
    "Print plain lines instead of the dashboard.": "대시보드 대신 일반 줄로 출력합니다.",
    "Print plain lines instead of the full-screen dashboard.":
        "전체 화면 대시보드 대신 일반 줄로 출력합니다.",
    "Free text recorded in the run manifest.":
        "실행 매니페스트에 기록할 자유 형식 메모.",
    "Lean namespace for the generated declarations.":
        "생성되는 선언에 쓸 Lean 네임스페이스.",
    "fixed num_ctx (default: longest sampled prompt + reserve, bucketed)":
        "고정 num_ctx (기본: 표본에서 가장 긴 프롬프트에 여유를 더해 구간으로 맞춤)",
    "The older graph run.":
        "더 오래된 그래프 실행.",
    "kr/ directory names":
        "kr/ 아래 디렉터리 이름",
    "Directory of the ordinance corpus (ordinance-kr checkout at the pinned commit).":
        "조례 말뭉치(고정 커밋의 ordinance-kr 체크아웃) 디렉터리.",
    "01/02 output dir that contains the six codes":
        "여섯 법전이 든 01/02 산출 디렉터리",
    "Directory the results are written to. For a pipeline script it is also where the inputs are read from.":
        "결과를 쓸 디렉터리. 파이프라인 스크립트에서는 입력을 읽는 곳이기도 합니다.",
    "Directory with the pinned graph, for lookups.":
        "조회에 쓸 고정 그래프가 있는 디렉터리.",
    "directory of run directories":
        "실행 디렉터리들이 있는 디렉터리",
    "outputs of stages 01–02":
        "01–02단계 산출물",
    "outputs of stages 01–02 (laws.jsonl, edges.jsonl …)":
        "01–02단계 산출물 (laws.jsonl, edges.jsonl …)",
    "pipeline out the answers were made from":
        "답을 만든 파이프라인 산출 디렉터리",
    "run directory (default: out/runs/<run_id>)":
        "실행 디렉터리 (기본: out/runs/<run_id>)",
    "stage 01–02 outputs (default: two levels above --run if it has units.jsonl, else <workspace>/lawlean/out)":
        "01–02단계 산출물 (기본: --run의 두 단계 위에 units.jsonl이 있으면 그곳, 없으면 <workspace>/lawlean/out)",
    "where run_ids are looked up":
        "실행 ID를 찾아볼 위치",
    "Markdown files or directories to check.":
        "점검할 마크다운 파일 또는 디렉터리.",
    "Run one law at a time, so a failure stays inside its law.":
        "법령을 하나씩 실행해 실패가 그 법령 안에 머물게 합니다.",
    "laws.jsonl of the pinned corpus":
        "고정 말뭉치의 laws.jsonl",
    "status lines instead of the progress screen":
        "진행 화면 대신 상태 줄로 출력합니다",
    "lawlean-data checkout":
        "lawlean-data 체크아웃",
    "use this run of a stage":
        "단계의 실행을 직접 지정합니다. 형식은 `STAGE=RUN_ID`입니다",
    "where runs are looked up":
        "실행 id를 찾는 디렉터리",
    "processes for the reader files (default: all cores)":
        "독자용 파일을 처리하는 프로세스 수 (기본값은 모든 코어)",
    "export from uncommitted code (the manifest says so)":
        "커밋하지 않은 코드로도 내보냅니다 (매니페스트에 기록됩니다)",
    "status lines instead of the screen":
        "화면 대신 상태 줄로 출력합니다",
    "sample from this plan.tsv instead of building one":
        "계획을 새로 만들지 않고 이 plan.tsv에서 표본을 뽑습니다",
    "documents sampled from admrule / ordinance":
        "행정규칙/조례에서 뽑는 문서 수",
    "File with the predicted answers, one JSON object per line.":
        "예측 답이 든 파일. 한 줄에 JSON 객체 하나.",
    "Start from this saved parameter set.":
        "저장해 둔 이 매개변수 묶음에서 시작합니다.",
    "compute profile name recorded in the manifest":
        "매니페스트에 기록할 컴퓨팅 프로필 이름",
    "Term, article, actor or act to start from; repeat for several.":
        "시작할 용어, 조문, 주체, 행위. 여러 개면 반복.",
    "File with the questions to ask.":
        "물어볼 질문이 든 파일.",
    "report unaccounted units of these articles only, e.g. A7-A14_2":
        "이 조문들의 설명되지 않은 단위만 보고합니다. 예: A7-A14_2",
    "Raw benchmark file to look at.":
        "살펴볼 벤치마크 원본 파일.",
    "bench/04 output jsonl ({key, result}) instead of the gold":
        "정답 대신 쓰는 bench/04 출력 jsonl ({key, result})",
    "Steps to run again even if their result exists.":
        "결과가 이미 있어도 다시 실행할 단계.",
    "File with the reference answers.":
        "기준 답이 든 파일.",
    "Fetch again even when the answer is cached.":
        "응답이 캐시에 있어도 다시 내려받습니다.",
    "Comma-separated relation names to follow.":
        "따라갈 관계 이름. 쉼표로 구분.",
    "How many times a failed request is tried again.":
        "실패한 요청을 몇 번 다시 시도할지.",
    "How many times an answer that fails validation is asked again with its errors.":
        "검증에 실패한 답을 오류와 함께 몇 번 다시 물을지.",
    "retries of a transient failure (collect)":
        "일시적 실패의 재시도 횟수 (collect)",
    "Largest number of requests per minute.":
        "분당 최대 요청 수.",
    "q7_rule_checks run for the rule-check counts":
        "규칙 점검 수를 낼 q7_rule_checks 실행",
    "Run (or run directory) to read the input from.":
        "입력을 읽을 실행 (또는 실행 디렉터리).",
    "Run of the date table to read.":
        "읽을 날짜 표 실행.",
    "input run (repeatable; later ones win)":
        "입력 실행 (반복 가능. 나중 것이 우선)",
    "recovery run directory":
        "복구 실행 디렉터리",
    "recovery run directory (only batches/ is read)":
        "복구 실행 디렉터리 (batches/만 읽음)",
    "continue this ladder run":
        "이 사다리(ladder) 실행을 이어서 합니다",
    "resume this run":
        "이 실행을 이어서 합니다",
    "use this run directory":
        "이 실행 디렉터리를 씁니다",
    "Directory that holds the runs (out/runs by default).":
        "실행들이 있는 디렉터리 (기본: out/runs).",
    "Number of disagreeing links kept as examples in the report.":
        "보고서에 예시로 남기는 불일치 링크 수.",
    "Use a random sample of this size instead of everything.":
        "전체 대신 이 크기의 무작위 표본을 씁니다.",
    "also write this many seeded articles with their source text for judging":
        "판정용으로 시드를 정해 뽑은 조문을 원문과 함께 이만큼 더 씁니다",
    "rows per type, level and side (reconcile)":
        "유형, 수준, 쪽마다의 행 수 (reconcile)",
    "Use a random sample of this many laws.":
        "무작위로 뽑은 이 개수의 법령을 씁니다.",
    "Sample size per tier.":
        "등급마다의 표본 크기.",
    "Number of example sentences kept per pattern.":
        "패턴마다 남기는 예문 수.",
    "Run of extract_rules whose sanction records are checked (or a sanctions.jsonl path); empty skips the sanction check.":
        "벌칙 기록을 점검할 extract_rules 실행 (또는 sanctions.jsonl 경로). 비우면 벌칙 점검을 건너뜁니다.",
    "sanctions.jsonl of an extract_rules run (rule ceilings)":
        "extract_rules 실행의 sanctions.jsonl (규칙상 상한)",
    "Seed of the random sample, so a run can be repeated.":
        "무작위 표본의 시드. 같은 실행을 되풀이할 수 있게 합니다.",
    "seed of the sample":
        "표본의 시드",
    "name of the article set on the leaderboard":
        "리더보드에 표시할 조문 집합 이름",
    "Only items from this date on, as YYYY-MM-DD.":
        "이 날짜 이후의 항목만. YYYY-MM-DD 형식.",
    "created at or after (ISO date or time)":
        "이 시점 이후에 만든 것 (ISO 날짜 또는 시각)",
    "Steps to leave out.":
        "제외할 단계.",
    "Leave out deleted articles.":
        "삭제된 조문을 제외합니다.",
    "read only the cache files this list names (default: the graph's lawgo_snapshot.jsonl if it has one)":
        "이 목록에 적힌 캐시 파일만 읽습니다 (기본: 그래프에 lawgo_snapshot.jsonl이 있으면 그것)",
    "directory of .pipa files (default pipa/src)":
        ".pipa 파일 디렉터리 (기본: pipa/src)",
    "Print statistics and write nothing.":
        "통계를 출력하고 아무것도 쓰지 않습니다.",
    "Directory or run with the statute texts.":
        "법령 본문이 든 디렉터리 또는 실행.",
    "really submit the batch step":
        "배치 단계를 실제로 제출합니다",
    "also write the result of collect to this file":
        "collect의 결과도 이 파일에 씁니다",
    "Run or directory with the sym (symbolic IR) answers.":
        "sym(심볼릭 IR) 답이 든 실행 또는 디렉터리.",
    "sym document(s), one per symbol group":
        "sym 문서. 기호 그룹마다 하나",
    "sym run directory with answers.jsonl":
        "answers.jsonl이 든 sym 실행 디렉터리",
    "symbolic IR file (sym/SPEC.md) instead of gold IR: shared, typed predicates":
        "정답 IR 대신 쓰는 심볼릭 IR 파일 (sym/SPEC.md): 공유되는 유형 있는 술어",
    "13_sym_run directory (answers.jsonl)":
        "13_sym_run 디렉터리 (answers.jsonl)",
    "units.jsonl the sym run was made from; articles whose text hash differs are left out":
        "sym 실행을 만든 units.jsonl. 본문 해시가 다른 조문은 제외됩니다",
    "Ask synchronously, one request at a time, instead of using the batch interface.":
        "배치 인터페이스 대신 동기 방식으로, 한 번에 요청 하나씩 묻습니다.",
    "comma list from lawList, lsDelegated, licbyl, lsRlt, lsStmd, thdCmpCite, thdCmpDeleg, lnkLsOrdJo":
        "쉼표로 구분한 목록: lawList, lsDelegated, licbyl, lsRlt, lsStmd, thdCmpCite, thdCmpDeleg, lnkLsOrdJo",
    "comma list; default: all (--list shows them)":
        "쉼표로 구분한 목록. 기본: 전체 (--list로 확인)",
    "comma list; default: all but lnkLsOrdJo":
        "쉼표로 구분한 목록. 기본: lnkLsOrdJo를 뺀 전체",
    "What the model is asked to do. The choices list the tasks of this command.":
        "모델에게 시킬 작업. 선택지에 이 명령의 작업이 나옵니다.",
    "`refcheck`: write the review list of the stored answers (llm/refcheck/review_list.csv), then stop; no model, no key.":
        "`refcheck`: 저장된 답의 검토 후보 목록(llm/refcheck/review_list.csv)을 쓰고 끝냅니다. 모델과 키가 필요 없습니다.",
    "Order of the review list: `p` = highest probability of the first choice first, `margin` = smallest p1 - p2 first. The probabilities are an ordering, not calibrated figures.":
        "검토 후보 목록의 순서. `p`: 첫째 선택의 확률이 높은 것부터, `margin`: p1 - p2 가 작은 것부터. 확률은 순서일 뿐 보정된 값이 아닙니다.",
    "`report`: order by the model's probability of the verdict: `p` = highest first, `margin` = smallest p1 - p2 first. The probabilities are an ordering, not calibrated figures.":
        "`report`: 판정에 대해 모델이 적은 확률로 정렬합니다. `p`: 높은 것부터, `margin`: p1 - p2 가 작은 것부터. 확률은 순서일 뿐 보정된 값이 아닙니다.",
    "What the model is asked to do: `classify`, `ir`, `refcheck`, `lean`, `holding` or `conflict`.":
        "모델에게 시킬 작업: `classify`, `ir`, `refcheck`, `lean`, `holding`, `conflict`.",
    "Comma-separated analyses to run (all when empty).":
        "실행할 분석. 쉼표로 구분하며 비우면 전체.",
    "stage 02 terms.jsonl of the full corpus (law-defined terms)":
        "전체 말뭉치의 02단계 terms.jsonl (법령이 정의한 용어)",
    "Switch the model's thinking mode on or off.":
        "모델의 사고(thinking) 모드를 켜거나 끕니다.",
    "Follow links across law boundaries.":
        "법령 경계를 넘어서도 링크를 따릅니다.",
    "Seconds before a single step is given up.":
        "한 단계를 포기하기까지의 시간(초).",
    "seconds per Lean call":
        "Lean 호출 하나당 제한 시간(초)",
    "Directory the result is written to.":
        "결과를 쓸 디렉터리.",
    "JSON file to write (the viewer's src/precedents/data.json)":
        "쓸 JSON 파일 (뷰어의 src/precedents/data.json)",
    "data tree to write":
        "쓸 데이터 트리",
    "directory for the new run (out/runs)":
        "새 실행을 만들 디렉터리 (out/runs)",
    "export tree (lawlean-data checkout)":
        "내보내기 트리 (lawlean-data 체크아웃)",
    "new bundle directory":
        "새 묶음 디렉터리",
    "output directory, outside this repo":
        "이 저장소 밖에 둘 출력 디렉터리",
    "write build or reconcile here instead of a new run directory":
        "새 실행 디렉터리 대신 build나 reconcile 결과를 여기에 씁니다",
    "write into this directory instead of a new run directory":
        "새 실행 디렉터리 대신 이 디렉터리에 씁니다",
    "Date taken as today, as YYYY-MM-DD (default: the corpus pin date).":
        "오늘로 삼을 날짜. YYYY-MM-DD 형식 (기본: 말뭉치 고정일).",
    "YYYY-MM-DD for the pending flag":
        "시행 예정 표시에 쓸 날짜. YYYY-MM-DD",
    "YYYY-MM-DD; default: the corpus pin date":
        "YYYY-MM-DD. 기본: 말뭉치 고정일",
    "reference date YYYY-MM-DD for in-force status (default: the analyses run's date)":
        "시행 여부의 기준일. YYYY-MM-DD (기본: 분석 실행의 날짜)",
    "How many of the highest-ranked items to keep.":
        "순위가 높은 항목을 몇 개 남길지.",
    "Number of most expensive articles to list.":
        "비용이 큰 순서로 나열할 조문 수.",
    "Number of most frequent terms to keep.":
        "빈도가 높은 순서로 남길 용어 수.",
    "also require `git status` to be clean":
        "`git status`가 깨끗해야 한다는 조건도 확인합니다",
    "single export tree":
        "내보내기 트리 하나",
    "Path of the TSV file to write.":
        "쓸 TSV 파일 경로.",
    "Unit (article or paragraph) to start from, for example L011357.A15.":
        "시작할 단위(조 또는 항). 예: L011357.A15.",
    "01_enumerate output (laws.jsonl); reconcile defaults to --graph":
        "01_enumerate 산출물 (laws.jsonl). reconcile의 기본값은 --graph",
    "01_enumerate output (units.jsonl)":
        "01_enumerate 산출물 (units.jsonl)",
    "Address of the model service. Leave empty to use the default.":
        "모델 서비스 주소. 비우면 기본 주소를 씁니다.",
    "verify_refs run for the law.go.kr disagreement counts":
        "law.go.kr 불일치 수를 낼 verify_refs 실행",
    "Requests to send before measuring.":
        "측정 전에 미리 보낼 요청 수.",
    "Number of parallel workers.":
        "병렬 작업자 수.",
    "parallel downloads (default 4)":
        "병렬 내려받기 수 (기본 4)",
    "requests in flight, at most 16 (collect)":
        "동시에 진행하는 요청 수, 최대 16 (collect)",
    "Rewrite vocab/ministry_domain.tsv from the ministries at the corpus pin.":
        "고정 말뭉치의 부처 정보로 vocab/ministry_domain.tsv를 다시 씁니다.",
    "Confirm that the command calls a model and can cost money.":
        "이 명령이 모델을 호출하며 비용이 들 수 있음을 확인합니다.",
    "Confirm that the steps call a model and can cost money.":
        "이 단계들이 모델을 호출하며 비용이 들 수 있음을 확인합니다.",
    "Which articles are included: cited (only those that other provisions cite) or all.":
        "포함할 조문: cited(다른 조항이 인용하는 조문만) 또는 all.",
    "elaborate PIPA and --sample-laws other groups":
        "개인정보 보호법(PIPA)과 --sample-laws로 뽑은 다른 그룹을 컴파일합니다",
    "Requests per setting; raised to 4 times the largest worker count so the tail does not dominate.":
        "설정마다 보내는 요청 수. 마지막 구간이 결과를 좌우하지 않도록 가장 큰 작업자 수의 4배까지 늘어납니다.",
    "Skip re-running the first setting; that repeat measures the noise between runs.":
        "첫 설정을 다시 실행하지 않습니다. 이 반복은 실행마다 생기는 잡음을 재는 용도입니다.",
    "Send exactly the gold-labelled articles (every law of the gold file; --law and --n are ignored) so gold scores compare across runs.":
        "정답이 붙은 조문만 보냅니다 (정답 파일의 모든 법령. --law와 --n은 무시). 실행 사이의 정답 점수를 견줄 수 있게 합니다.",
    "Gold answers corrected by hand (jsonl; only lines with labeled=true are scored). Default gold/<task>.jsonl.":
        "사람이 고친 정답 jsonl (labeled=true인 줄만 채점). 기본은 gold/<task>.jsonl.",
    "How many times to remove the strongest hub from the giant strongly connected component, to see what holds the cycle together.":
        "가장 큰 강연결 성분에서 허브를 하나씩 빼 보는 횟수. 무엇이 순환을 묶고 있는지 알아보는 용도입니다.",
    "Print only warnings and errors.":
        "경고와 오류만 출력합니다.",
    "Print more detail.":
        "더 자세히 출력합니다.",
    "Path of a local vis-network script to embed instead of the default.":
        "기본 스크립트 대신 내장할 로컬 vis-network 스크립트 경로.",
    "extract_rules run (sanctions.jsonl)":
        "extract_rules 실행 (sanctions.jsonl)",
    "sheet files to write next to the JSON":
        "JSON 옆에 쓸 시트 파일",
    "actor table (default vocab/actors.tsv)":
        "주체 표 (기본: vocab/actors.tsv)",
    "filing-noun table (default vocab/filings.tsv)":
        "신고 등 제출 명사 표 (기본: vocab/filings.tsv)",
    "graph run (id under out/runs or directory)":
        "그래프 실행 (out/runs 아래의 ID 또는 디렉터리)",
    "seed of every sampling step":
        "모든 표본 추출 단계의 시드",
    "json file with the hand judgement of the 30-row samples":
        "30행 표본에 대한 수작업 판정이 든 json 파일",
    "status lines (the default; kept for the stage wrapper)":
        "상태 줄로 출력합니다 (기본값. 단계 래퍼를 위해 남겨 둠)",
    "extract_rules run with delegations.jsonl":
        "delegations.jsonl이 든 extract_rules 실행",
    "analyses run, for the hub_laws cross-check":
        "hub_laws 교차 확인에 쓸 분석 실행",
    "Name of a backend section of the configuration file ([backends.<name>]); sets backend and endpoint together.":
        "설정 파일의 백엔드 구역 이름 ([backends.<name>]). 백엔드와 접속 주소를 함께 정합니다.",
    "Write a gold file from the answers.":
        "답에서 정답 파일을 만들어 씁니다.",
    "Processes that parse the law directories (0 = the smaller of 8 and the CPU count, 1 = one process). The result is identical for any value.":
        "법령 디렉터리를 파싱하는 프로세스 수 (0 = 8과 CPU 수 중 작은 값, 1 = 프로세스 하나). 값에 관계없이 결과는 같습니다.",
    "Processes for the per-law relation loop and the law.go.kr reads (0 = the smaller of 8 and the CPU count, 1 = one process). The result is identical for any value.":
        "법령별 관계 계산과 law.go.kr 읽기에 쓰는 프로세스 수 (0 = 8과 CPU 수 중 작은 값, 1 = 프로세스 하나). 값에 관계없이 결과는 같습니다.",
    "Processes for scanning, redaction, hashing, splitting, blob writes, index building and the post-scan (0 = the smaller of 8 and the CPU count, 1 = one process). The files written are identical for any value.":
        "스캔, 가림 처리, 해시, 분할, 블롭 쓰기, 색인 만들기, 사후 검사에 쓰는 프로세스 수 (0 = 8과 CPU 수 중 작은 값, 1 = 프로세스 하나). 값에 관계없이 쓰이는 파일은 같습니다.",
    "Do not write the log file out/bench/bench_<stamp>.log.":
        "로그 파일 out/bench/bench_<stamp>.log를 쓰지 않습니다.",
    "report files without the header; exit 1 if any":
        "머리말이 없는 파일을 보고합니다. 하나라도 있으면 종료 코드 1로 끝냅니다.",
    "add the header to files that lack it":
        "머리말이 없는 파일에 머리말을 추가합니다.",
    "also print skipped files with the reason":
        "건너뛴 파일도 이유와 함께 출력합니다.",
    "extract_rules run with the rule records (id under out/runs or directory)":
        "규칙 기록이 든 extract_rules 실행 (out/runs 아래의 ID 또는 디렉터리)",
    "analyses run, for the hub_laws cross-check (id under out/runs or directory)":
        "hub_laws 교차 확인에 쓸 분석 실행 (out/runs 아래의 ID 또는 디렉터리)",
    "legal-checks run with legal/periods.jsonl (id under out/runs or directory)":
        "legal/periods.jsonl이 든 legal-checks 실행 (out/runs 아래의 ID 또는 디렉터리)",
    "Draft text files to check: article headings, circled-number paragraphs, numbered items, lettered sub-items.":
        "점검할 초안 텍스트 파일(여러 개 가능): 조 제목, 원숫자 항, 숫자 호, 가나다 목.",
    "Graph run whose laws and parsed/ files the citations of the draft are resolved against.":
        "초안의 인용을 해소하는 데 쓰는 그래프 실행 (laws와 parsed/ 파일).",
    "Kind of the drafted rule: `statute`, `presidential`, `ministerial` or `ordinance`; a blanket delegation in a statute next to penalties or duties is a candidate.":
        "초안의 종류: `statute`, `presidential`, `ministerial`, `ordinance`. 법률에서 벌칙이나 의무 곁의 포괄 위임은 검토 후보로 봅니다.",
    "Title of the parent statute when the draft is an enforcement decree or rule, so that its short citations resolve.":
        "초안이 시행령이나 시행규칙일 때 모법의 제목. 약식 인용을 해소하는 데 씁니다.",
    "Complexity run whose article metrics give the 95th-percentile limits; default: the newest one that is not superseded.":
        "복잡도 한계(95번째 백분위수)를 주는 조문 지표가 든 복잡도 실행. 기본값은 대체되지 않은 가장 최근 실행입니다.",
    "Print the findings after the run.":
        "실행이 끝나면 점검 결과를 화면에 출력합니다.",
    "article or unit uid to look up; repeat for several":
        "찾아볼 조문 또는 단위 uid. 여러 번 지정할 수 있습니다",
    "pasted provision text to look up; repeat for several":
        "찾아볼 조항 텍스트. 여러 번 지정할 수 있습니다",
    "file with one uid or one text per line":
        "한 줄에 uid 하나 또는 텍스트 하나가 든 파일",
    "adopted survey_boilerplate run; checked that the clusters are reproduced":
        "채택된 survey_boilerplate 실행. 군집이 그대로 재현되는지 확인합니다",
    "seed of the MinHash (the adopted PA6 run used 20261213)":
        "MinHash 시드 (채택된 PA6 실행은 20261213을 썼습니다)",
    "directory that keeps the built index between runs":
        "만든 색인을 실행 사이에 보관하는 디렉터리",
    "json with the hand judgement of the queries (kept in the run, precision in counts)":
        "질의를 손으로 판정한 json (실행에 보관하며 정밀도는 counts에 기록합니다)",
    # P5.13
    "Assumed seconds per answer; dry_run uses it to estimate the time.":
        "dry_run이 걸리는 시간을 추정할 때 쓰는, 답 하나당 가정 시간(초)입니다.",
    "Show the targets in priority order, then stop; no network, no key needed.":
        "대상을 우선순위대로 보여 주고 멈춥니다. 네트워크와 키가 필요 없습니다.",
    "Ask again for items that failed for a permanent cause: name the causes (`refused`, `not-a-file`, `empty`, `not-json`, `no_match`), or `all` for every cause. Network failures are always retried.":
        "영구적인 원인으로 실패한 항목을 다시 요청합니다. 원인(`refused`, `not-a-file`, `empty`, `not-json`, `no_match`)을 적거나 모든 원인은 `all`로 적습니다. 네트워크 실패는 항상 다시 시도합니다.",
    "Also ask again for permanent failures last tried more than this many days ago.":
        "마지막 시도가 이 일수보다 오래된 영구 실패도 다시 요청합니다.",
    "Write status lines instead of the dashboard.":
        "대시보드 대신 상태 줄을 씁니다.",
    "Characters of the dashboard: `auto` (ASCII in a classic console with a CJK code page), `unicode`, `basic` or `ascii`.":
        "대시보드 글자 모양입니다. `auto`는 CJK 코드 페이지의 구형 콘솔에서 ASCII를 고르고, 나머지는 `unicode`, `basic`, `ascii`입니다.",
    "Draw the dashboard without colours (the NO_COLOR variable does the same).":
        "대시보드를 색 없이 그립니다(NO_COLOR 환경변수도 같은 효과입니다).",
    "In-force texts to build on: an inforce_convert run, or a directory laid out like the pinned corpus (kr/<dir>/<kind>.md). A law in it replaces the pinned law with the same id. The run is a variant and is not made current by itself.":
        "그래프를 만들 때 쓸 시행 본문: inforce_convert 실행 또는 고정 코퍼스와 같은 구조(kr/<dir>/<kind>.md)의 디렉터리. 안의 법령은 id가 같은 고정 법령을 대신합니다. 이 실행은 변형본이며 저절로 현재 실행이 되지 않습니다.",
    "Convert only these laws (comma-separated law ids) and keep the other items of the manifest.":
        "이 법령들(쉼표로 구분한 법령ID)만 변환하고 manifest의 나머지 항목은 그대로 둡니다.",
    "Treaty records for resolving quoted treaty names in references: a records file (.json, .jsonl) or a law.go.kr cache directory with trty/ and trtyList/. Off by default; off leaves the output unchanged (LG8d).":
        "인용된 조약명을 해소할 조약 기록입니다. 기록 파일(.json, .jsonl) 또는 trty/, trtyList/가 있는 국가법령정보 캐시 디렉터리를 지정합니다. 기본값은 끔이며, 끄면 출력이 달라지지 않습니다(LG8d).",
    "Directory with cached law.go.kr answers: also writes edges_lawgo_admrule.jsonl.":
        "캐시한 국가법령정보 답변 디렉터리입니다. edges_lawgo_admrule.jsonl도 함께 씁니다.",
    "Read the cached files this snapshot lists instead of taking a new snapshot of the cache.":
        "캐시의 새 스냅샷을 뜨는 대신 이 스냅샷이 가리키는 캐시 파일을 읽습니다.",
    "Skip cache files written less than this many seconds ago (a collector may still be running).":
        "쓴 지 이 초 수가 지나지 않은 캐시 파일은 건너뜁니다(수집기가 아직 돌고 있을 수 있습니다).",
    "Run of extract_rules whose delegation and application-by-analogy records are joined to the edges.":
        "위임과 준용 기록을 간선에 합칠 extract_rules 실행입니다.",
    "Id of the run this run replaces, recorded in the manifest.":
        "이 실행이 대체하는 실행의 id입니다. 매니페스트에 기록합니다.",
    "`drift`: how many versions to walk back.":
        "`drift`에서 거슬러 올라가 볼 판본 수입니다.",
    "`drift`: number of processes (0 = the smaller of 8 and the CPU count).":
        "`drift`의 프로세스 수입니다(0이면 8과 CPU 수 중 작은 값).",
    "Work on slice i of n of the document list, written i/n (to spread work over several servers).":
        "문서 목록을 n등분한 i번째 조각만 처리합니다. i/n으로 적습니다(서버 여럿에 나눌 때).",
    "Fixed context size for every request. Default: per document, the longest prompt plus the output reserve, rounded up to 16k, 32k or 64k.":
        "모든 요청에 쓰는 고정 문맥 크기입니다. 기본값은 문서마다 가장 긴 프롬프트에 출력 몫을 더해 16k, 32k, 64k로 올린 값입니다.",
    "Largest number of tokens in an answer (stops runaway thinking).":
        "답변의 최대 토큰 수입니다(생각이 끝없이 이어지는 것을 막습니다).",
    "Write the prompts to llm/_dry/ without calling a model, then stop; no model, no key.":
        "모델을 부르지 않고 프롬프트를 llm/_dry/에 쓴 뒤 멈춥니다. 모델과 키가 필요 없습니다.",
    "Check the server connection and the model list, then stop.":
        "서버 연결과 모델 목록만 확인하고 멈춥니다.",
    "Parallel batch uploads (Anthropic always uses 1).":
        "배치를 올리는 동시 작업 수입니다(Anthropic은 항상 1).",
    "When continuing, ask again for articles that ended as failed (in plan order, with the new ones).":
        "이어서 돌릴 때 실패로 끝난 조문도 다시 요청합니다(계획 순서대로, 새 조문과 함께).",
    "Run only the articles that ended as failed, then stop.":
        "실패로 끝난 조문만 다시 돌리고 멈춥니다.",
    "No model call: check the last answer of each failed article again with the current parser (with its automatic fixes) and accept those that pass.":
        "모델을 부르지 않고 실패한 조문의 마지막 답을 지금 파서(자동 보정 포함)로 다시 검사해 통과하면 수락합니다.",
    "Ollama context size, fixed for the whole run (default 32768). Articles that do not fit are recorded as too_long.":
        "Ollama 문맥 크기이며 실행 내내 고정합니다(기본 32768). 들어가지 않는 조문은 too_long으로 기록합니다.",
    "Seconds between checks of a batch's status.":
        "배치 상태를 확인하는 간격(초)입니다.",
    "Output tokens per article assumed for the cost estimate.":
        "비용 추정에 쓰는 조문당 출력 토큰 수입니다.",
    "Do not start a new article after this many hours (0 = no limit).":
        "이 시간이 지나면 새 조문을 시작하지 않습니다(0이면 제한 없음).",
    "Throughput assumed for planning, in articles per minute, retries included.":
        "계획에 쓰는 처리량 가정입니다(분당 조문 수, 재시도 포함).",
    "Most-cited articles taken from each of the six base laws.":
        "기본 6법 각각에서 가져올, 인용을 많이 받은 상위 조문 수입니다.",
    "Most-cited articles taken from each hub law.":
        "허브 법령 각각에서 가져올, 인용을 많이 받은 상위 조문 수입니다.",
    "Kinds of law to leave out, comma-separated, as the script names them; all other kinds are kept.":
        "제외할 법령 종류입니다. 쉼표로 구분합니다(예: 법률,헌법을 빼면 시행령, 시행규칙 등 나머지를 대상으로 합니다).",
    "Names of other runs, comma-separated: articles finished there are skipped and their accepted vocabulary is put into the law groups first.":
        "다른 실행의 이름을 쉼표로 구분해 적습니다. 거기서 끝난 조문은 건너뛰고 수락된 어휘를 법령 그룹에 미리 넣습니다.",
    "Requests per batch; each chunk is uploaded as soon as it is ready (default 2000).":
        "배치 하나에 넣을 요청 수입니다. 준비되는 대로 이만큼씩 올립니다(기본 2000).",
    "Processes that prepare batch requests, check answers and run recheck (0 = CPU count).":
        "배치 요청 준비, 답 검사, recheck를 하는 프로세스 수입니다(0이면 CPU 수).",
    "Switch the model's thinking on or off; the default is the script's own.":
        "모델의 생각 단계를 켜거나 끕니다. 기본값은 스크립트가 정합니다.",
    "Write the plan of articles and stop; no model call.":
        "조문 계획만 쓰고 멈춥니다. 모델을 부르지 않습니다.",
    "With per_law: hold uploads until this many requests have gathered, so small laws are bundled.":
        "per_law에서 작은 법령을 묶습니다. 요청이 이만큼 모이기 전에는 법령이 바뀌어도 올리지 않습니다.",
    "Candidate-limited assembly: put clause and particle candidates in the packet; subject, target and object may only be candidate ids.":
        "후보 제한 조립입니다. 절과 조사 후보를 packet에 넣고, 주체, 대상, 객체는 후보 id만 쓸 수 있습니다.",
    "Use this plan.tsv (article, law, group) instead of making a plan.":
        "계획을 만들지 않고 이 plan.tsv(조문, 법령, 그룹)를 씁니다.",
    "Write the first round of requests to this JSONL file and stop; no network, no key.":
        "첫 회차 요청을 이 JSONL 파일에 쓰고 멈춥니다. 네트워크와 키가 필요 없습니다.",
    "mismatches.tsv of the recovery run (default: next to the sym run).":
        "복구 실행의 mismatches.tsv입니다(기본값은 sym 실행 옆).",
    "answers.jsonl of a lawlean-ml gate run: also writes m52_comparison.md.":
        "lawlean-ml gate 실행의 answers.jsonl입니다. m52_comparison.md도 함께 씁니다.",
    "Audited number of cross-law references, shown beside the reconciliation.":
        "대조 결과 옆에 보여 줄, 검증을 마친 법령 간 참조 수입니다.",
    "Directory with legal/cc_decisions.jsonl and temporal/drift.csv, for when the inputs have none.":
        "입력에 없을 때 쓸 legal/cc_decisions.jsonl과 temporal/drift.csv가 든 디렉터리입니다.",
    "cc_status.jsonl of `analysis cc-status` (court notes of the law.go.kr cache): its notes join cc_decisions.jsonl.":
        "`analysis cc-status`가 만든 cc_status.jsonl(law.go.kr 캐시의 헌재 결정 표시)입니다. 이 표시가 cc_decisions.jsonl에 합쳐집니다.",
    "Data directory the batch records refer to.":
        "배치 기록이 가리키는 데이터 디렉터리입니다.",
    "Configuration file of the batch planner.":
        "배치 계획기의 설정 파일입니다.",
}


# Korean summaries of the groups and of every command ("group.command"). The English text is checked against the schema.
GROUP_KO: dict[str, str] = {
    "collection": "입력을 모으고 열거합니다: 말뭉치, law.go.kr 공개 API 응답, 법원 결정.",
    "graph": "법령, 조문, 용어의 참조 그래프. 그래프 비교와 보기.",
    "analysis": "말뭉치와 그래프에 대한 규칙 기반 분석.",
    "llm": "모델 작업: 조문별 분석, 심볼릭 IR, 배치, 벤치마크.",
    "quality": "답과 참조의 점검.",
    "lean": "Lean 생성, 컴파일, 검증.",
    "export": "데이터 공개: 내보내기 트리, 릴리스 묶음, 질의 카탈로그.",
    "ml": "lawlean-ml의 전용 모델 (선택 설치 패키지).",
    "pipeline": "여러 단계를 순서대로 이어 실행하는 묶음.",
}

SUMMARY_KO: dict[str, str] = {
    "analysis.survey-bodies": "법령이 만든 기구의 목록, 이를 인용하는 곳, 비슷한 이름 (PA9)",
    "analysis.survey-boilerplate": "상투 문구 군집(shingle과 MinHash), 벗어난 문구, 주의 의무 단서가 없는 양벌규정 (PA6)",
    "analysis.survey-legal-checks": "그래프 실행에 대한 03d 단계: 기간, 간주, 준용, 경과 규정, 법원 주석 (PA8의 입력)",
    "analysis.survey-penalty": "벌칙 기록의 비례성. 잠정이며 비율표는 소유자가 확인해야 합니다 (PA5)",
    "analysis.survey-procedure-periods": "같은 절차인데 기간이 다른 경우를 절차 명사별로, 벗어난 값과 함께 (PA8)",
    "analysis.cannot-study": "말뭉치의 모든 '~할 수 없다' 꼴을 붙는 동사별로 묶고 라벨링용 묶음을 만듦 (HS1)",
    "analysis.modal-study": "하네스의 모든 양태(금지, 불가, 의무, 허용, 부정, 간주, 추정, 서술)의 절 끝 술어를 동사별로 묶고, 층화 표본과 라벨링용 묶음, 양태별 열린 코딩 표본을 만듦 (HS3)",
    "analysis.terms-build": "용어 관계: 데이터 파일(vocab/terms)을 고정된 그래프에 맞춰 점검하고, 근거 경로가 있는 폐포를 만들어 용어 실행으로 씀",
    "analysis.terms-check": "용어 관계: 용어 실행의 일관성 점검 C0-C8(엄격한 부분집합 순환, 서로소와 부분집합 충돌, 범위, 출처, 해석). 충돌이 있으면 종료 코드 1",
    "analysis.terms-apply": "용어 관계: 조사 실행의 후보에 결과 열(설명됨, 잠정, 열린 관계, 관계 없음)을 더함. 어떤 후보도 버리지 않음",
    "analysis.terms-lean": "용어 관계: Lean 모듈 Lawlean.Terms 생성(관계는 상태별 가정 묶음, 이견이 있는 해석은 별도 명제). 원하면 빌드까지 실행",
    "analysis.terms-treaty-lean": "조약 확장: 조약 확장 실행에서 Lean 모듈 Lawlean.Treaty 생성(조약 조항은 해석할 단위, 기록마다 holdsByTreaty와 판정, 국내법적 효력은 열린 가설). 원하면 빌드까지 실행",
    "analysis.terms-status": "용어 관계: 유형과 상태별 개수, 열린 관계, 작업 목록의 앞부분",
    "analysis.survey-holders": "인접 항·조문 사이에서 권리·의무 주체가 달라지는 곳(국민/누구든지, 형사피고인/형사피의자) 검토 후보 (FN7)",
    "analysis.survey-style": "근거 있는 규칙표로 본 법령과 부처별 쉬운 법령 문체 규칙 적중 수 (PA3)",
    "quality.spdx": "추적 중인 모든 소스 파일의 SPDX 라이선스 머리말 점검 또는 추가",
    "analysis.reader-similar": "비슷한 조항 찾기: 가장 가까운 상투 문구 군집 구성원과 군집의 다수 문언 (RE4)",
    "analysis.reader-lint": "초안 점검: 붙여 넣은 초안의 복잡도, 문체, 약칭, 위임 범위, 인용 (RE5)",
    "analysis.reader-obligations": "주체별 의무 시트: 신고, 기한, 서식, 벌칙 (RE2)",
    "analysis.survey-abbrev": "정의된 용어와 약칭의 일관성 검토 후보 (PA4)",
    "analysis.survey-complexity": "법령, 부처, 연도별 조문 복잡도 지표와 종합 점수 (PA2)",
    "analysis.survey-delegation-scope": "위임의 범위 유형: 명시, 일부, 포괄, 절차 (PA7)",
    "analysis.survey-network": "법령과 조문 네트워크: 연결 정도, PageRank, k-core, 매개 중심성, 공동체, 읽기 부담 (PA1)",
    "collection.ccourt": "헌법재판소 결정",
    "collection.enumerate": "법령과 단위(조, 항 등) 열거",
    "collection.enumerate-ext": "행정규칙, 조례, 판례 열거",
    "collection.inforce-convert": "받은 시행 본문을 legalize-kr 형식 오버레이로 변환",
    "collection.inforce-fetch": "기준일에 시행 중인 본문을 law.go.kr에서 받기",
    "collection.inforce-list": "고정 본문이 시행 중이 아닌 법령의 기준일 시행 버전 목록",
    "collection.lawgo-api": "law.go.kr 공개 API: 수집, 네트워크 구축, 대조, 응답 하나 가져오기, 비교 (모든 모드)",
    "collection.lawgo-build": "수집한 law.go.kr 응답으로 만드는 법령 간 네트워크",
    "collection.lawgo-collect": "law.go.kr 공개 API 응답을 data/collection에 수집",
    "collection.lawgo-collect-all": "판례를 뺀 law.go.kr 공개 API의 모든 대상 수집",
    "collection.lawgo-reconcile": "law.go.kr 네트워크와 참조 그래프를 대조",
    "graph.alias-table": "말뭉치 전체의 법령 약칭 표",
    "graph.build": "명칭과 참조 그래프",
    "graph.closure": "용어, 조문, 주체, 행위의 개념 폐포",
    "graph.compare-graphs": "두 그래프 실행을 비교해 바뀐 점을 나열",
    "graph.ext-graph": "행정규칙과 조례의 참조",
    "graph.lawmap": "법령 지도 데이터 (분야, 접기, 법령 간 간선 집계, 발견 수)",
    "graph.lawmap-domain-table": "법령 지도의 부처-분야 대응표 만들기 또는 점검",
    "graph.precedent-graph": "판례에서 법령으로 가는 그래프 (전체 이력 필요)",
    "graph.visualize-dashboard": "그래프 통계의 HTML 대시보드",
    "graph.visualize-ego": "단위 하나의 주변 관계를 보여 주는 HTML 보기",
    "graph.visualize-laws": "법령 간 그래프의 HTML 보기",
    "analysis.adr-measure": "설계 결정 기록(ADR)에 인용한 측정값 (Q3.2)",
    "analysis.analyses": "그래프에 대한 규칙 기반 분석",
    "analysis.base-vocab": "말뭉치에서 기본 어휘로 가는 링크",
    "analysis.base-vocab-build": "기본 어휘 파일 만들기",
    "analysis.clauses": "절 나누기와 조사 역할 후보 (Q1.2)",
    "analysis.conflicts": "충돌 후보와 보고서",
    "analysis.decompose": "문장을 절로 나누기",
    "analysis.ext-analyses": "행정규칙, 조례, 판례에 걸친 분석",
    "analysis.extract-rules": "모델 없이 규칙으로 뽑을 수 있는 것을 추출: 벌칙, 위임, 대조",
    "analysis.foundation-measure": "sym 답이 술어를 어떻게 이름 붙이는지 측정 (ADR 0004)",
    "analysis.gosi-link": "행정규칙을 이를 위임한 법령 조항에 연결 (Q3.1)",
    "analysis.implicit-terms": "법령 간 암묵적 용어 링크",
    "analysis.law-dates": "고정 스냅샷의 날짜 표와 날짜 기반 질의 (Q1.1)",
    "analysis.legal-checks": "법령 특유의 구조와 점검",
    "analysis.open-texture": "개방적 구조(open texture) 목록",
    "analysis.predicates": "절 끝 술어와 행위 계열",
    "analysis.prefilter": "고정 말뭉치에 대한 규칙 경로 (T0 사전 필터)",
    "analysis.q5-compare": "말뭉치 전체에서 sym 답 비교 (Q5)",
    "analysis.q5-corpus": "Q5를 위한 말뭉치 측정",
    "analysis.quantities": "sym 답의 숫자를 유형 있는 값으로 (N1.1)",
    "analysis.quantity-anchor": "조문의 숫자와 IR·Lean의 숫자를 단위별·법령별로 맞대어 봄 (XK6 1단계)",
    "analysis.structure-baseline": "본문·항을 규칙(Kiwi 절 분리)으로 조건·예외·효과·종결 유형으로 나누어 IR 규범 필드와 단위별로 맞대고, 선택 재실행 후보를 냄 (XK8)",
    "analysis.modality-snapshot": "고정한 legalize-kr 본문의 모든 절에 양태 판정기가 붙이는 분류를 기록함 (NM3)",
    "analysis.modality-diff": "두 기록 사이에서 달라진 양태 분류를 건수, 예시, 시드 표본과 함께 냄 (NM3)",
    "analysis.modality-score": "글자 범위로 식별한 라벨 저장소에 대해 분류별 양태 판정기의 정밀도와 재현율을 라벨 등급별로 냄 (NM3)",
    "analysis.numeric-ranges": "대통령령·규칙의 수치가 위임 조문의 범위 안에 있는지 보고, 개념별 수치 분포를 시행 여부로 나누어 냄 (XK11+XK13)",
    "analysis.codes-units": "여섯 기본법(헌법·민법·상법·형법·민사소송법·형사소송법)의 조·항·호·목을 핀 시점 그대로 나열하고 본문 해시, 삭제 표시, 부칙 시행 예정 표지를 붙임 (F6.1)",
    "analysis.codes-build-brief": "기본법 한 묶음의 실행 디렉터리와 모델에 줄 지시문(시스템·과제 프롬프트, 어휘, 계보)을 만듦 (F6.4)",
    "analysis.codes-build-check": "기본법 한 묶음의 IR 파일을 구문, 범위, 상호 참조, 어휘로 검사함 (F6.3)",
    "analysis.codes-build": "기본법 한 묶음의 IR을 Lean과 단위 기록으로 만들고, 선택하면 채택하고 lake로 빌드함 (F6.3)",
    "analysis.codes-build-init": "채택된 IR로 기본법의 빈 Lean 모듈(등록부, 검토표)을 씀 (F6.3)",
    "analysis.codes-build-coverage": "채택된 IR이 기본법을 얼마나 덮는지 법 단위로 셈 (F6.3)",
    "analysis.codes-record-check": "기본법 해석 기록(units.jsonl)을 schemas/codes_unit.v1.json에 맞춰 검증함 (F6.2)",
    "analysis.codes-judge-packets": "기본법 단위에서 층화 표본을 시드로 뽑아 눈가림 판정 묶음, 평가표, 심은 변형본을 만듦 (F6.6)",
    "analysis.codes-free-coverage": "하네스 없이 쓴 Lean 파일이 단위 목록의 어느 조·항·호를 덮는지(덮음, 그럴듯함, 빠짐)를 근거와 함께 냄 (FN3)",
    "analysis.codes-free-record": "하네스 없는 실행의 매니페스트에 넣을 출처 블록(모델, 프롬프트와 파일 해시, 도구 체인, 정리별 공리, 개수)을 만듦 (FN4)",
    "analysis.codes-free-check": "하네스 없는 실행(파일 또는 Lake 프로젝트)을 컴파일하고 해석 사이의 관계를 뽑으며 충족 가능한 정리가 없는 파일에 표시함 (FN5)",
    "analysis.codes-free-notes-check": "하네스 없는 실행의 `NOTES` 파일을 `NOTES` 스키마와 `Lean` 소스에 맞춰 검사함 (FR2)",
    "analysis.codes-free-review": "하네스 없는 실행의 검토 기록(조마다 review.jsonl과 review_sheet.md)을 만듦 (FR3)",
    "analysis.codes-free-postpass": "하네스 없는 실행의 결과를 모듈과 조마다 점검함: 증명되지 않은 해석, sorry와 공리, 노트가 말하는 개수·이름이 Lean 파일과 어긋나는 곳, 오래된 상호 참조, 덮지 못한 단위 (FN2)",
    "analysis.codes-free-join": "하네스 없는 쪽의 후보(관계, 노트의 검토 후보)와 하네스 쪽의 후보(IR 후보, 심사 판정)를 단위마다 합쳐 일치, 한쪽만, 충돌로 나눔. 후보 흐름용 findings.jsonl도 냄 (FN6)",
    "analysis.codes-free-vocab": "하네스 없는 실행의 모듈들이 함께 쓰는 어휘 후보(타입, 생성자, Reading 이름, 주체, 따옴표 용어)를 용어층에 연결해 냄 (FN8)",
    "analysis.codes-free-all": "하네스 없는 실행의 덮음, 출처, 검사를 한 실행 디렉터리에 함께 만듦 (FN3, FN4, FN5)",
    "analysis.codes-judge-read": "판정자가 쓴 판정 파일을 읽어 요약을 냄 (F6.6)",
    "analysis.cannot-study": "법률의 '할 수 없다'를 추출해 어간 유형과 라벨 묶음을 만들고 시행 여부로 나누어 냄 (HS1)",
    "analysis.codes-chunks": "여섯 기본법을 편·장·절 경계에서 끊어 조문 20개 안팎의 순서 있는 묶음으로 나누고 재개 가능한 state.json을 씀 (F6.5)",
    "analysis.numeric-ranges-sample": "수치 범위 실행에서 분류별 30건을 시드로 뽑아 독립 판정자에게 넘길 표본을 만듦 (XK11+XK13)",
    "analysis.translation-status": "단위별 번역 상태(유형 있음, 구조만, 불투명, 미분할, 건너뜀)와 숫자 정합 범위 (XK9)",
    "analysis.reader-bundle": "조문 읽기 묶음: 준용 대상, 용어, 위임 사슬, 부칙, 결정 (RE1)",
    "analysis.tax-ops": "시범 세법과 관련 법령의 산술 표현 형태, 범위 집계, 독립 판정용 표본 (TX0)",
    "analysis.tax-lean-spec": "소득세법 제55조 세율표의 Lean 상수를 말뭉치 본문에서 생성하거나 대조 (TX3)",
    "analysis.tax-chain": "시범 세법의 세액 계산 사슬: 수량 노드, 연산·위임·인용·덧씌움 간선, 정확한 세율표, 검토 후보 점검 (TX1, TX2)",
    "analysis.reader-impact": "개정 영향 색인: 조문마다 무엇이 어느 깊이까지 의존하는지 (RE3)",
    "analysis.sym-analyze": "복구한 sym 실행의 낱말, 인용, 폐포, 근거 분석 (Q2)",
    "analysis.temporal": "개정 이력을 따르는 시간축 (전체 이력 필요)",
    "analysis.term-clusters": "빈출 용어와 군집",
    "analysis.term-types": "규칙 기반 용어 유형",
    "analysis.unit-cycles": "조문 및 단위 수준의 순환",
    "analysis.verbs": "법률 동사 어휘 후보 (Q1.3)",
    "llm.batch": "조문별 LLM 분석 (`classify`, `ir`, `refcheck`, `lean`, `holding`, `conflict`)",
    "llm.batch-fetch": "배치 결과 원본 내려받기",
    "llm.batch-fetch-all": "기록된 모든 배치의 결과 내려받기",
    "llm.ir-batch-init": "sym 일괄 재실행 준비: 모델, 프롬프트, 가격, 두 차례분을 고정",
    "llm.ir-batch-measure": "아무것도 보내지 않고 sym 재실행의 모든 요청을 만들어 크기를 잼",
    "llm.ir-batch-run": "sym 재실행의 한 차례분을 보내고 받음. 승인 플래그 없이는 보내지 않음",
    "llm.ir-batch-resolve": "중단된 배치 제출이 서버에 닿았는지 지정",
    "llm.ir-batch-report": "sym 재실행의 실제 토큰·비용·품질과 전체 추정",
    "llm.ir-batch-sheet": "sym 배치의 답으로 눈가림 판독표 두 벌을 만듦. 일부 조문은 양쪽에 넣음 (모델 호출 없음)",
    "llm.ir-batch-score": "채운 판정과 실행 수치를 답을 보기 전에 정한 기준과 비교해 셈 (검토 후보)",
    "llm.ir-batch-compare": "기존 답과 재실행 답 비교: 종류별 변화, 건너뜀, 효과, 시드 표본",
    "llm.batch-list": "로컬 기록에 있는 Anthropic 배치 목록",
    "llm.batch-map": "내려받은 배치 결과를 조문에 대응시키고 재검증",
    "llm.batch-plan": "배치 결과를 조문에 되돌려 대응시키는 계획 세우기",
    "llm.batch-stats": "배치 실행의 토큰과 비용 통계",
    "llm.bench-diag": "벤치마크 원본 파일 하나의 슬롯별 축 점수가 낮은 이유 설명",
    "llm.bench-llm": "동시 요청 수와 사고 모드별 모델 서버의 처리량과 정확도",
    "llm.decider": "판단용 모델에게 묻는 간단한 선택 질문",
    "llm.ladder": "사다리 실행기: 작은 로컬 표본, 이어서 Haiku 동기, 이어서 배치",
    "llm.sym-axes": "직접 목적어와 규율 대상 채워 넣기",
    "llm.sym-compare": "sym 실행 비교",
    "llm.sym-merge": "조문마다 한 행으로 sym 답 합치기",
    "llm.sym-run": "LLM으로 만드는 심볼릭 IR",
    "llm.sym-trial": "시험: 로컬 모델이 몇몇 조문의 심볼릭 IR을 쓸 수 있는지",
    "quality.check": "파이썬과 Lean의 결함 점검",
    "quality.check-pins": "모든 말뭉치가 고정 커밋에 있는지 점검",
    "quality.coverage": "원문에서 IR로의 범위 점검 (누락 확인과 앵커)",
    "quality.grounding": "sym 답의 모든 술어가 원문에 근거하는지 점검",
    "quality.transdefects-check": "번역 결함 점검: 발견 사항만 보고함 (XK17)",
    "quality.transdefects-sample": "검토용으로 번역 결함 발견 사항의 표본을 시드로 뽑음 (XK17)",
    "quality.ir-gate": "sym 실행의 규범을 주석 라벨과 대조해 다시 돌릴 단위를 이유와 함께 냅니다(초안 읽기 표, 모델 호출 없음).",
    "quality.ir-accounting": "sym 실행의 조문에서 모든 당위 어미가 규범이나 skip 슬롯 하나에만 쓰였는지 점검합니다(검토 후보, 모델 호출 없음).",
    "quality.unit-headings": "다음 조문·항의 표제가 본문 안에 들어 있는 단위 목록 (XK19, 평문 출력)",
    "quality.linkcheck": "마크다운 파일의 상대 링크와 제목 앵커 점검",
    "quality.rule-checks": "IR 없이 하는 규칙 점검 (인용 문구, 삭제된 조문을 가리키는 벌칙, R3 간주)",
    "quality.verify-refs": "그래프의 조문 참조 점검 (검토 후보)",
    "lean.backtranslate": "Lean을 템플릿으로 다시 평이한 한국어로",
    "lean.check": "Lean 초안을 모아 컴파일",
    "lean.civil-minor-table": "미성년자의 법률행위와 취소를 다룬 Lean 모형의 결정표 (민법)",
    "lean.emit": "sym 문서에서 기호 그룹 하나의 Lean 버전 둘 만들기",
    "lean.gold-to-lean": "IR에서 Lean으로의 결정적 변환 (모델 없음)",
    "lean.to-korean": "Lean 파일을 규범별 또는 선언별로 한국어로 읽기 (모델 없음)",
    "lean.mutants": "sym 문서를 변이시켜 Lean이 변이본을 거부하는지 확인",
    "lean.pipa-build": "손으로 쓴 IR로 개인정보 보호법(PIPA) 형식화 만들기",
    "lean.sym-lean-batch": "채택된 sym 답을 법령 그룹별 Lean으로 바꿔 컴파일",
    "lean.validate": "Lean 검증 모음 실행",
    "export.data": "실행 결과를 lawlean-data 트리로 내보내기",
    "export.index": "채택된 실행으로 질의 카탈로그(통계, 본문 검색) 만들기",
    "export.precedent": "뷰어용 판례 데이터 쓰기",
    "export.release": "분석 데이터셋 릴리스(Parquet, CSV 표) 만들기",
    "export.analyses": "지도, 구문 분석 분석 결과, 독자용 분석 결과를 데이터 트리(analyses/)로 내보내기",
    "export.interp-measure": "법령별 해석 산출물을 생산자 갈래(하네스, 배치, 하이쿠, 자유 변환)와 단계마다 크기로 재고, `sha256` 중복 제거 전후와 가장 큰 파일, 법령별로 나눌 파일을 보임",
    "export.interp-index": "법령과 생산자 갈래마다 단계 색인(실행, 모델, 날짜, 파일 해시와 크기, 이전 단계와의 차이)을 쓰고, 범위 밖 실행의 참조와 갈래를 정하지 못한 실행을 함께 냄",
    "export.interp-scan": "이미 만든 해석 내보내기 디렉터리에 로컬 절대 경로, 호스트 이름, 전자우편, IP 주소가 있는지 검사하고, 있으면 파일, 줄, 종류를 보이며 종료 코드 3으로 끝남",
    "export.interp-write": "내보내기 본체를 씀(생산자 갈래별 내용 주소 파일, 연구 구역, 50 MB가 넘는 파일의 법령별 분할과 재조립 검증, 단계 색인). 대상 디렉터리나 새 실행에 쓰며 `--dry-run`은 계획만 세움",
    "export.split": "내보내기 트리 하나를 데이터 트리와 Lean 트리로 나누기",
    "ml.baselines": "lawlean에 저장된 정답 기준선 채점",
    "ml.build": "복구한 실행으로 학습 데이터셋 쓰기",
    "ml.eval": "예측을 기준 파일과 비교",
    "ml.gate": "복구 실행에 대한 범위 점검 v2와 결함 점검",
    "ml.goldv2": "정답 v2 선정, 초안 요청, 검토 시트",
    "ml.groups": "gate 실행에서 분류 그룹 A, B, C 나누기",
    "ml.leaderboard": "채점된 실행으로 리더보드 다시 만들기",
    "ml.score": "평가 도구: 예측 파일 하나 채점",
    "ml.triage": "복구한 실행을 gate로 거르고 학습 예시로 나누기 (요약만)",
    "pipeline.llm": "조문별 모델 단계를 순서대로 실행 (비용 발생)",
    "pipeline.official": "공식 law.go.kr 자료로 하는 분석을 입력이 있는 것부터 계획 순서대로 실행 (모델 호출 없음)",
    "pipeline.rules": "규칙 기반 단계를 모두 순서대로 실행 (모델 호출 없음)",
}

# Korean descriptions of commands whose description is not made from the stage registry.
DESC_KO: dict[str, str] = {
    "collection.lawgo-api": "law.go.kr 수집기의 전체 명령줄입니다. lawgo_collect, lawgo_build, lawgo_reconcile 단계가 실행마다 매니페스트를 남기며 흔한 실행을 맡습니다. fetch나 compare가 필요하거나 단계에 없는 옵션이 필요할 때 이 명령을 씁니다.",
}

# Pieces of the Korean description of a stage command (the English one is built in schema.stage_command).
READS_KO = "앞선 실행의 산출물을 읽습니다: {names} (--input-run으로 다른 실행을 지정하지 않으면 해당 산출 단계의 현재 실행)."
WRITES_KO = "쓰는 산출물: {names}."
LLM_KO = "모델을 호출하며 비용이 들 수 있어 확인(--yes)을 요구합니다."
SKIP_KO = "입력 자료가 없는 단계는 안내 문구와 함께 건너뛰고 나머지는 계속 실행합니다."
STEPS_KO = "단계: {names}. 각 단계는 단계 실행이며, 입력은 앞선 단계가 방금 만든 실행(없으면 현재 실행)이고, 성공한 단계의 실행은 현재 실행이 됩니다."

KO.update({
    "Units file of the enumerate stage (read only).":
        "enumerate 단계의 units.jsonl(읽기 전용).",
    "Translation-defect check: the sym run to read.":
        "번역 결함 점검: 읽을 sym 실행.",
    "Sym run directory with answers.jsonl whose articles are accounted.":
        "조문의 당위 어미를 점검할 sym 실행 디렉터리(answers.jsonl).",
    "Sym run directory with answers.jsonl whose norms are compared with the labels.":
        "라벨과 규범을 대조할 sym 실행 디렉터리(answers.jsonl).",
    "corpus parsing processes":
        "말뭉치를 파싱하는 프로세스 수.",
    "annotation store: an annot_import run directory or records.jsonl (newest run by default)":
        "주석 저장소: annot_import 실행 디렉터리 또는 records.jsonl(기본: 가장 최근 실행).",
    "conflict codes that put a unit on the rerun list (default: all)":
        "단위를 재실행 목록에 올리는 충돌 코드(기본: 전부).",
    "annotation store (annot_import run or records.jsonl): TD6 takes polarity from the reading of the labelled clause":
        "주석 저장소(annot_import 실행 또는 records.jsonl): TD6 이 라벨 절의 읽기로 극성을 판단합니다.",
    "with --labels: use readings of draft rows of the reading table":
        "`--labels` 와 함께: 읽기 표의 초안 행에 있는 읽기도 사용합니다.",
    "with --labels: reading table (default vocab/readings.tsv)":
        "`--labels` 와 함께: 읽기 표(기본 vocab/readings.tsv).",
    "Comma list of classes that fail the gate (none by default; never TD6).":
        "점검을 실패로 만드는 결함 종류의 쉼표 목록(기본값은 없음, TD6은 포함하지 않음).",
    "Findings to draw for the sample.":
        "표본으로 뽑을 발견 사항의 수.",
    "Path of a unit_dates.jsonl (official article dates): units then carry optional in_force and effective keys (optional; without it units.jsonl is unchanged).":
        "unit_dates.jsonl(조문별 공식 시행일)의 경로: 주면 각 단위에 선택 키 `in_force`와 `effective`를 넣습니다(선택, 없으면 units.jsonl은 그대로).",
    "Also run the translation-defect layer (TD1-TD6, TV1-TV3) over the sym docs; off by default and the other outputs stay the same.":
        "번역 결함 층(`TD1`-`TD6`, `TV1`-`TV3`)도 sym 문서에 대해 돌립니다(기본 꺼짐, 다른 출력은 그대로).",
    "Comma list of translation-defect classes that make the run fail (none by default; TD6 is report-only and refused).":
        "실행을 실패로 만드는 번역 결함 종류의 쉼표 목록(기본값은 없음, `TD6`은 보고만 하므로 거부).",
    "Reference date, YYYYMMDD, for the unit dates (default: the corpus pin date).":
        "조문 시행일을 견줄 기준일(YYYYMMDD, 기본값: 코퍼스 고정일).",
    "Reference date, YYYYMMDD: the version in force on this date is listed (default: the corpus pin date).":
        "기준일(YYYYMMDD): 이 날에 시행 중인 버전을 목록에 올립니다(기본값: 코퍼스 고정일).",
    "Path of a unit_dates.jsonl (official article dates): also list the same-version laws that have staged articles (optional).":
        "unit_dates.jsonl(조문별 공식 시행일)의 경로: 같은 버전이지만 단계 시행 조문이 있는 법령도 목록에 넣습니다(선택).",
    "In-force list to fetch for: an inforce-list run (default: the latest).":
        "본문을 받을 시행 버전 목록: inforce-list 실행(기본값: 최신).",
    "In-force list to convert: an inforce-list run (default: the latest).":
        "변환할 시행 버전 목록: inforce-list 실행(기본값: 최신).",
    "Seconds to wait between two requests.": "두 요청 사이에 기다리는 시간(초).",
    "Count and write down the requests, then stop; no network, no key needed.":
        "요청 수를 세어 적고 멈춥니다. 네트워크와 키가 필요 없습니다.",
})

# lane LG3 (law.go.kr checks): the texts live with the items
from lawlean.officialcheck import registry as _officialcheck  # noqa: E402

for _i in _officialcheck.ITEMS:
    SUMMARY_KO["analysis." + _i.command] = _i.summary_ko
    for _p, (_, _en, _ko) in _officialcheck.PARAMS.items():
        STAGE_PARAM[_i.stage, _p] = _en
        KO[_en] = _ko
    for _p in _i.extra:
        STAGE_PARAM[_i.stage, _p] = _officialcheck.EXTRA[_p][1]
        KO[_officialcheck.EXTRA[_p][1]] = _officialcheck.EXTRA[_p][2]

# LG2: analyses of the law.go.kr answers (lawlean/official_net)
SUMMARY_KO.update({
    "analysis.official-batch-corpus": "제출한 배치가 쓴 말뭉치 버전과 고정 버전 비교",
    "analysis.official-repealed": "현행 법령 목록에 없는 고정 법령의 사유와 날짜",
    "analysis.official-deleted-refs": "폐지·삭제된 대상에 대한 인용과 날짜",
    "analysis.official-cross-ministry": "한 부처에서 다른 부처로 가는 위임",
    "analysis.official-relation-types": "법령 간 관계 유형과 인용 그래프 비교",
    "analysis.official-lex-specialis": "특별법과 일반법의 쌍과 그 근거",
    "analysis.official-delegation-agreement": "위임 유형별로 법제처 목록과 그래프의 일치도 비교",
    "analysis.official-notice-delegation": "행정규칙(고시) 위임이 admrule-kr에 연결되는 정도",
    "analysis.official-ordinance-delegation": "법령 조문과 법제처가 연결한 조례 조문을 조례 본문과 대조",
    "analysis.official-redelegation": "법률은 시행령까지만 정하고 시행령이 다시 위임하는 조문",
    "analysis.official-delegation-depth": "위임 사슬의 깊이와 팬아웃",
    "analysis.official-citation-marks": "위임 답변이 인용으로 표시한 법령과 그래프 인용의 비교",
})
KO.update({
    "Reference date, YYYYMMDD; default: the corpus pin date.": "기준일(YYYYMMDD). 기본값은 코퍼스 고정일입니다.",
    "`laws.jsonl` of the corpus the batches were made from; default: the legacy `out/` folder.":
        "배치를 만든 말뭉치의 `laws.jsonl` 파일. 기본값은 예전 `out/` 폴더입니다.",
    "`plan.tsv` of the batch run: adds the articles sent per law.": "배치 실행의 `plan.tsv` 파일. 법령별로 보낸 조문 수를 더합니다.",
    "write view.json here (reconcile; default: inside the run)": "`view.json` 파일을 쓸 위치(`reconcile`, 기본값: 실행 디렉터리 안).",
    "Read only the cache files an earlier run recorded (run id, directory or file).":
        "이전 실행이 기록한 캐시 파일만 읽습니다(실행 ID, 디렉터리 또는 파일).",
})

# LG8: parse quality (lawlean/official_parse)
from lawlean.official_parse import registry as _official_parse  # noqa: E402

for _i in _official_parse.ITEMS:
    SUMMARY_KO[_i.group + "." + _i.command] = _i.summary_ko
    for _p, (_, _en, _ko) in _officialcheck.PARAMS.items():
        STAGE_PARAM[_i.stage, _p] = _en
        KO[_en] = _ko

# LG5: B3 B4 B8 B9 C4 F3 H3 (lawlean/official_net)
SUMMARY_KO.update({
    "analysis.official-article-dates": "조문별 시행일과 시행 예정 버전이 바꾸는 조문",
    "analysis.official-renumbering": "이동된 조문의 옛 번호를 그대로 인용하는 곳",
    "analysis.official-amend-stats": "법령·부처·연도별 개정 통계",
    "analysis.official-rule-pins": "목록보다 오래된 행정규칙·자치법규 고정본",
    "analysis.official-english-lag": "영문본이 한글 본문보다 뒤처진 정도",
    "analysis.official-annex-stats": "규정별 별표와 서식 수",
    "analysis.official-rule-owners": "행정규칙의 소관부처와 담당부서",
})
KO.update({
    "Restrict to these laws (uid, law id or title).": "이 법령만 봅니다(uid, 법령ID 또는 제명).",
    "Also write this many seeded rows to sample.jsonl for hand judgement.":
        "직접 판정할 표본 행 수를 sample.jsonl에 씁니다(고정 시드).",
    "Bodies to read per law: the version in force, or every cached version.":
        "법령마다 읽을 본문. 시행 중인 버전 또는 저장된 모든 버전입니다.",
})
# LG7: analyses of the interpretations (lawlean/interp): the texts live with the items
from lawlean.interp import registry as _interp  # noqa: E402

for _i in _interp.ITEMS:
    SUMMARY_KO["analysis." + _i.command] = _i.summary_ko
    for _p in (*_interp.COMMON, *_i.params):
        _, _en, _ko = _interp.PARAMS[_p]
        STAGE_PARAM[_i.stage, _p] = _en
        KO[_en] = _ko

# LG9: A5 H1 (lawlean/official_net)
SUMMARY_KO.update({
    "analysis.official-local-coverage": "조례에 위임하는 법령 조문별 자치법규가 연결된 지자체 수",
    "analysis.official-ordinance-reasons": "자치법규 제개정 이유의 규칙 기반 분류",
})

# NL (wave 17): rules and ordinances (lawlean/official_local)
SUMMARY_KO.update({
    "analysis.official-review-deadline": "행정규칙 재검토기한 조항(주기형·고정형)과 기한이 지난 규칙",
    "analysis.official-ordinance-basis": "법령 근거가 보이지 않는 의무·벌칙 조례 조문",
    "analysis.official-ordinance-deviation": "같은 이름 조례의 숫자를 지자체 간 비교한 편차",
})
KO.update({
    "Restrict to these rules or ordinances (uid or title).": "이 행정규칙·조례만 봅니다(uid 또는 제명).",
    "Seeded rows per class written to sample.jsonl for hand judgement (default 30; 0: none).":
        "직접 판정할 표본 행 수를 분류마다 sample.jsonl에 씁니다(고정 시드, 기본값 30, 0이면 쓰지 않음).",
})

# LG10: A8 B6 B10 E7 F2 (lawlean/official_net)
SUMMARY_KO.update({
    "analysis.official-list-topics": "본문 없이 목록만 수집한 해석례의 제목 주제 통계",
    "analysis.official-annex-sanctions": "별표(과태료·처분 기준)로 제재되는 것으로 보이는 의무 조문",
    "analysis.official-hierarchy": "우리 상위법 연결과 법제처 체계도의 비교, 상위법 없는 법령",
    "analysis.official-rule-amendments": "행정규칙의 최근 개정 신구조문 대비 분류(일부 데이터)",
    "analysis.official-amendment-content": "법령별 최근 개정 신구조문 대비 분류(문구·번호·실질)",
})

# Wave 17, lane NH: history analyses (lawlean/official_hist)
from lawlean.official_hist import registry as _official_hist  # noqa: E402

for _sid, (_g, _n) in _official_hist.STAGE_COMMANDS.items():
    SUMMARY_KO[_g + "." + _n] = _official_hist.SUMMARY_KO[_sid]
KO.update({
    "Rows of every class written to sample.jsonl for hand judgement (default 30; 0 = none).":
        "직접 판정할 표본을 분류마다 이 개수만큼 sample.jsonl에 씁니다(기본값 30, 0이면 쓰지 않음).",
    "Processes that read the cached bodies (0 = the smaller of 8 and the CPU count, 1 = one process). The result is identical for any value.":
        "저장된 본문을 읽는 프로세스 수입니다(0이면 8과 CPU 수 중 작은 값, 1이면 프로세스 하나). 결과는 값과 관계없이 같습니다.",
})

# NX: N4 N5a annex content (lawlean/annex)
from lawlean.annex import registry as _annex  # noqa: E402

SUMMARY_KO.update({
    "analysis.annex-sanction-tables": "과태료·과징금 부과기준과 행정처분기준 별표의 위반 행: 금액을 법률상 상한과, 인용 조문을 고정 말뭉치와 대조",
    "analysis.annex-ordinance-fines": "조례 본문과 별표에서 지방자치법 제34조의 상한(1,000만원)을 넘는 과태료(한글 숫자 포함)",
    "analysis.annex-fetch": "고정 말뭉치 별표 가운데 수집본에 없는 파일만 고정 링크에서 받기",
    "analysis.annex-text": "고정 말뭉치의 모든 별표를 원본 파일과 대응시켜 문단과 표를 읽기",
    "analysis.annex-tables": "별표의 표에 타입 붙이기: 머리행, 행 키, 금액·비율·기간·범위·처분, 일반기준과 비고",
    "analysis.annex-rules": "별표의 일반기준·비고를 정해진 패턴으로 규칙 기록으로 읽고, 읽지 못한 문장도 표시",
    "analysis.annex-ceilings": "별표의 일반기준이 조문으로만 가리키는 법정 상한을 근거 문장과 함께 조문에서 읽기",
    "analysis.annex-calc": "별표의 표와 일반기준으로 질의에 값, 범위 또는 거절 이유를 답하기",
    "analysis.annex-check": "타입 붙인 별표 칸의 시드 표본을 뽑아 원본 텍스트와 대조",
})
KO.update({
    "Reader processes (default: up to 8).": "파일을 읽는 프로세스 수입니다(기본값: 최대 8).",
    "Annexes to sample (default 60).": "표본으로 뽑을 별표 수입니다(기본값 60).",
    "Typed value cells per sampled annex (default 5).": "표본 별표마다 뽑을 타입 붙은 값 칸 수입니다(기본값 5).",
    "Run ids of model readings of unread annex sentences whose records are added.":
        "읽지 못한 별표 문장을 모델이 읽은 실행의 ID이며, 그 기록을 함께 넣습니다.",
    "Count the missing files only; no request.": "없는 파일 수만 세고 요청하지 않습니다.",
    "Queries file (JSON lines) to answer from the annex tables; without it the cells are counted.":
        "별표의 표로 답할 질의 파일(JSON lines)입니다. 없으면 칸을 세기만 합니다.",
    "Also fetch annexes the pinned title says are deleted.": "고정 제목이 삭제라고 하는 별표의 파일도 받습니다.",
    "Download workers, 1 or 2.": "내려받기 작업자 수(1 또는 2)입니다.",
    "Pause of each worker between downloads, 0.5 s or more.": "작업자마다 내려받기 사이에 쉬는 시간(0.5초 이상)입니다.",
    "Stop after this many requests (0: all).": "요청이 이 수에 이르면 멈춥니다(0: 전부).",
    "Ask again for items that failed for a permanent cause.": "영구 원인으로 실패한 항목을 다시 요청합니다.",
    "Directory of the collected annex files; default: <law.go.kr cache>/files.":
        "수집한 별표 파일의 디렉터리입니다. 기본값은 <법제처 캐시>/files입니다.",
    "Run id of an extract_rules run, or a sanctions.jsonl path: adds the ceiling check.":
        "extract_rules 실행 ID 또는 sanctions.jsonl 경로입니다. 법률상 상한 대조를 더합니다.",
    "Also try this many seeded annex files of every list (laws, rules, ordinances) and count the readable ones per format.":
        "법령·행정규칙·자치법규 별표 목록마다 고정 시드로 이만큼의 파일을 더 읽어 형식별로 읽힌 수를 셉니다.",
    "Ceiling in won; default 10,000,000 (Local Autonomy Act, article 34).": "상한(원). 기본값은 10,000,000원(지방자치법 제34조)입니다.",
    "Rows per class written to sample.jsonl for hand judgement (default 30).":
        "직접 판정할 표본으로 분류마다 sample.jsonl에 쓰는 행 수입니다(기본값 30).",
})
# Lane NT: N9 N10 C3 (lawlean/official_terms)
from lawlean.official_terms import registry as _official_terms  # noqa: E402

SUMMARY_KO.update(_official_terms.SUMMARY_KO)
# NV: outside validation and interpretation cases (lawlean/signals): the texts live with the items
from lawlean.signals import registry as _signals  # noqa: E402

for _i in _signals.ITEMS:
    SUMMARY_KO["analysis." + _i.command] = _i.summary_ko
    for _p in (*_signals.COMMON, *_i.params):
        _, _en, _ko = _signals.PARAMS[_p]
        STAGE_PARAM[_i.stage, _p] = _en
        KO[_en] = _ko

KO.update({
    "official_article_dates run with unit_dates.jsonl (per-unit in-force flag, XK1); optional": "조문별 시행 여부 표시(XK1)가 든 `official_article_dates` 실행의 `unit_dates.jsonl`을 지정합니다(선택).",
    "only the delegation ranges (skips the per-concept tables)": "위임 범위만 계산하고 개념별 분포표는 건너뜁니다.",
    "codes to list (default: all six)": "나열할 법을 지정합니다(기본값은 여섯 법 전부).",
    "plain status lines instead of the live table": "갱신되는 표 대신 한 줄씩 상태를 출력합니다.",
    "units run of the codes (id under out/runs or directory)": "units 실행(out/runs 아래 id 또는 디렉터리)을 지정합니다.",
    "target number of live articles per chunk": "묶음 하나당 살아 있는 조문 수의 목표를 지정합니다.",
    "continue the state.json in --out: keep finished chunks, recompute the rest": "--out 안의 state.json을 이어 갑니다. 끝난 묶음은 두고 나머지를 다시 계산합니다.",
    "numeric-ranges run (id under out/runs or directory)": "numeric-ranges 실행(out/runs 아래 id 또는 디렉터리)을 지정합니다.",
    "read only the pilot income tax law, not its companion laws": "관련 법령 없이 시범 대상인 소득세법만 읽습니다.",
})
KO.update({
    "data-and-usage record of the runs (corpora, collections, lineage, models, gaps) as Markdown or JSON": "실행들의 자료·사용 기록(코퍼스, 컬렉션, 입력 계보, 모델, 빈틈)을 Markdown이나 JSON으로 만듭니다.",
    "directory that holds the runs (out/runs by default)": "실행들이 있는 디렉터리(기본: out/runs).",
    "write record.md and record.json here instead of printing": "출력 대신 이 디렉터리에 record.md와 record.json을 씁니다.",
    "only runs of this stage": "이 단계의 실행만 다룹니다.",
    "only runs that out/current points to": "out/current가 가리키는 실행만 다룹니다.",
    "print the record as JSON": "기록을 JSON으로 출력합니다.",
})
KO.update({
    "read only the first N law files (trial)": "앞의 N개 법령 파일만 읽습니다(시험용).",
    "write the files here instead of a new run (trial, no manifest)": "새 실행 대신 이 디렉터리에 파일을 씁니다(시험용, manifest 없음).",
    "status lines (the default)": "한 줄씩 상태를 출력합니다(기본값).",
    "which of the six basic codes (one of the choices)": "여섯 기본법 가운데 하나를 지정합니다.",
    "directory with units_<code>.jsonl (F6.1 output); default: newest codes_units run": "units_<법>.jsonl이 있는 디렉터리(F6.1 출력)를 지정합니다. 기본값은 가장 최근의 codes_units 실행입니다.",
    "accepted for the daemon; there is no live screen": "데몬이 넘기는 옵션이며 갱신 화면은 없습니다.",
    "default lean/Lawlean/Codes of this checkout": "기본값은 이 저장소의 lean/Lawlean/Codes입니다.",
    "skip the corpus pin and file-hash check (fixtures only)": "코퍼스 핀과 파일 해시 검사를 건너뜁니다(시험 자료 전용).",
    "the IR file the model wrote": "모델이 쓴 IR 파일을 지정합니다.",
    "chunk id (default: the IR's `chunk` header or its file name)": "묶음 id를 지정합니다. 기본값은 IR의 `chunk` 머리말이나 파일 이름입니다.",
    "the chunk's articles; every one must be in the IR and nothing else": "묶음의 조문 범위입니다. IR에 모두 있어야 하고 그 밖의 조문은 없어야 합니다.",
    "lineage.json of the brief (prompt hash, run id, model)": "지시문 단계의 lineage.json(프롬프트 해시, 실행 id, 모델)을 지정합니다.",
    "version string the run reported (default: not recorded)": "실행이 알려 준 모델 버전 문자열을 지정합니다. 기본값은 기록하지 않음입니다.",
    "copy the IR to lean/Lawlean/Codes/<Code>/ir/ when it is clean": "오류가 없으면 IR을 lean/Lawlean/Codes/<법>/ir/에 복사합니다.",
    "run `lake build Lawlean.Codes.<Code>` and record it (use run_in_background)": "`lake build Lawlean.Codes.<법>`을 실행해 기록합니다(백그라운드 실행 권장).",
    "run directory of the brief (default: a new run)": "지시문 단계의 실행 디렉터리를 지정합니다. 기본값은 새 실행입니다.",
    "chunk id, CODE-NNN (e.g. constitution-001)": "묶음 id(법-번호 형식, 예: constitution-001)를 지정합니다.",
    "e.g. A1..A9 or A1,A3 (the chunk, from state.json of F6.5)": "묶음의 조문 범위입니다(예: A1..A9 또는 A1,A3). F6.5의 state.json을 따릅니다.",
    "directory with system.md and task.md (default prompts/f6)": "system.md와 task.md가 있는 디렉터리를 지정합니다(기본: prompts/f6).",
    "units records jsonl (PLAN_F6 section 5)": "단위 기록 jsonl 파일을 지정합니다(PLAN_F6 5절).",
    "jsonl of {unit_id, text}; else each record's `text` field": "단위 id와 본문을 담은 jsonl 파일입니다. 없으면 각 기록의 본문 필드를 씁니다.",
    "share of the units to sample, per stratum (default 0.10)": "층마다 뽑을 단위의 비율을 지정합니다(기본 0.10).",
    "add up to N seeded altered copies per mutation operator (30 or more for calibration)": "변형 연산마다 시드로 만든 변형본을 최대 N개 더합니다(보정에는 30개 이상).",
    "verdict files written by the judge": "판정자가 쓴 판정 파일을 지정합니다.",
    "print only the result line of each file, not each problem": "문제마다 출력하지 않고 파일별 결과 한 줄만 출력합니다.",
    "interpretation record files (units.jsonl) to validate": "검증할 해석 기록 파일(units.jsonl)을 지정합니다.",
})
KO.update({
    "about this many sample lines over all sampled modalities": "표본으로 뽑는 줄의 수(표본을 뽑는 모든 양태의 합계, 대략).",
    "sampling seed": "표본 추출의 시드.",
    "scan processes (1 = in this process)": "읽기 프로세스 수(1이면 이 프로세스에서 처리).",
    "also sample and pack the cannot modality (done by HS1)": "불가(cannot) 양태도 표본으로 뽑아 묶습니다(HS1에서 이미 함).",
    "verb groups with fewer distinct sentences are pooled as (rare)": "서로 다른 문장이 이보다 적은 동사 묶음은 양태별 (rare) 묶음으로 합칩니다.",
    "sample cap of each modality's (rare) pool": "양태별 (rare) 묶음에서 뽑는 표본 줄 수의 상한.",
    "run id of an earlier modal study this run replaces (recorded in the manifest params as `replaces`)": "이 실행이 대체하는 이전 양태 연구의 실행 id. 매니페스트 params의 `replaces`에 기록됩니다.",
})
KO.update({
    "no-harness run to examine (id under out/runs or directory)": "점검할 하네스 없는 실행(out/runs 아래 id 또는 디렉터리)을 지정합니다.",
    "write the outputs here instead of a new run": "새 실행 대신 이 디렉터리에 결과를 씁니다.",
    "units listing (units_<code>.jsonl) or the codes_units run holding it": "단위 목록(units_<법>.jsonl) 또는 그것을 가진 units 실행을 지정합니다.",
    "code name of the listing when --units is a run directory": "--units가 실행 디렉터리일 때 목록의 기본법 이름을 지정합니다.",
    "article range to check, e.g. 1-39 (default: all)": "점검할 조문 범위입니다(예: 1-39). 기본값은 전체입니다.",
    "Lake project to run single files from (default: lean/ of the workspace)": "파일을 하나씩 실행할 Lake 프로젝트를 지정합니다. 기본값은 작업 공간의 lean/입니다.",
    "write the manifest with the lineage block to this file": "출처 블록을 넣은 매니페스트를 이 파일에 씁니다.",
    "update manifest.json of the run itself": "실행 자체의 manifest.json을 고쳐 씁니다.",
    "print the lineage JSON only (the default without the other two)": "출처 JSON만 출력합니다(나머지 둘이 없으면 기본값).",
    "check.json of an earlier check, for the compile result": "컴파일 결과를 가져올 이전 검사의 check.json을 지정합니다.",
    "skip the `#print axioms` compile": "`#print axioms` 컴파일을 건너뜁니다.",
})
KO.update({
    "exit 1 when there are errors": "오류가 있으면 종료 코드 1로 끝냅니다.",
    "relations.jsonl of an earlier check (default: recomputed from the Lean files)": "이전 검사의 relations.jsonl을 지정합니다. 기본값은 Lean 파일에서 다시 계산합니다.",
    "exit 1 when there are review rows": "검토할 행이 있으면 종료 코드 1로 끝냅니다.",
    "f6-interpret run (ir/*.codes, issues.json); repeatable": "f6-interpret 실행(ir/*.codes, issues.json)을 지정합니다. 여러 번 쓸 수 있습니다.",
    "codes_judge run (key/key.json, verdicts/*.jsonl); repeatable": "codes_judge 실행(key/key.json, verdicts/*.jsonl)을 지정합니다. 여러 번 쓸 수 있습니다.",
    "f6_compare run (pass2 issues of the harness side); repeatable": "f6_compare 실행(하네스 쪽 pass2 문제 목록)을 지정합니다. 여러 번 쓸 수 있습니다.",
    "review.jsonl of an earlier review (default: recomputed when NOTES exist)": "이전 검토의 review.jsonl을 지정합니다. 기본값은 노트가 있으면 다시 계산합니다.",
    "uid prefix of the law (default: from the units listing, else L001444)": "법령 uid 접두어입니다. 기본값은 단위 목록에서 읽고, 없으면 L001444입니다.",
    "terms layer terms.tsv (default: vocab/terms/terms.tsv)": "용어층 terms.tsv를 지정합니다. 기본값은 vocab/terms/terms.tsv입니다.",
    "earlier vocab_candidates.jsonl: report the names that are new": "이전 vocab_candidates.jsonl을 지정하면 새로 생긴 이름을 따로 냅니다.",
    "coverage.jsonl of an earlier coverage run (default: recomputed)": "이전 포함 검사의 coverage.jsonl을 지정합니다. 기본값은 다시 계산합니다.",
})

KO.update({
    "legalize-kr checkout that gives the law uid of each code slug: `aliases` of index.json and the one key of each law (default: data/legalize-kr of the workspace). Without it the keys are mixed (uid and slug): every command warns and `write` fails": "법전 슬러그마다 법령 식별자를 읽어 올 코퍼스 체크아웃입니다. 색인의 별칭 표와 법령마다 하나인 키를 만드는 데 씁니다. 기본값은 작업공간의 `data/legalize-kr`이고, 없으면 키가 섞이므로 모든 명령이 경고하고 `write`는 실패합니다.",
    "accept running without a corpus checkout (no aliases; a law may then be filed under its uid and under its slug); `write` refuses without a corpus unless this is given": "코퍼스 체크아웃 없이 실행하는 것을 받아들입니다. 별칭 표가 비고, 한 법령이 식별자와 슬러그 두 키로 나뉘어 담길 수 있습니다. 코퍼스가 없을 때 `write`는 이 옵션이 있어야 실행됩니다.",
})

KO.update({
    "Treaty_ext run (extension.jsonl, treaties.tsv, rights.tsv) the Lean modules are generated from.": "Lean 모듈을 만들 원본인 treaty_ext 실행입니다. extension.jsonl, treaties.tsv, rights.tsv를 읽습니다.",
    "Also write the generated files into the Lean project (lean/Lawlean/Treaty/Gen).": "생성한 파일을 Lean 프로젝트(lean/Lawlean/Treaty/Gen)에도 씁니다.",
    "Run `lake build Lawlean.Treaty` in the Lean project and record the result.": "Lean 프로젝트에서 `lake build Lawlean.Treaty`를 실행하고 결과를 기록합니다.",
})
KO.update({
    "scan processes": "읽기 프로세스 수를 지정합니다.",
    "run id of an earlier diff this run supersedes (recorded in the manifest params)": "이 실행이 대체하는 이전 비교 실행의 id입니다. manifest의 params에 기록합니다.",
    "run id of an earlier score this run supersedes (recorded in the manifest params)": "이 실행이 대체하는 이전 채점 실행의 id입니다. manifest의 params에 기록합니다.",
    "snapshot run directory before the change": "변경 전 기록의 실행 디렉터리를 지정합니다.",
    "snapshot run directory after the change": "변경 후 기록의 실행 디렉터리를 지정합니다.",
    "distinct clauses sampled per changed class pair": "바뀐 분류 쌍마다 뽑을 서로 다른 절의 수를 지정합니다.",
    "annotation store: an annot_import run directory or a records.jsonl file, inside the workspace": "주석 저장소(annot_import 실행 디렉터리 또는 records.jsonl 파일, 작업 공간 안)를 지정합니다.",
})

KO.update({
    "the cannot-form study run (hits, packets, labels)": "'수 없다' 연구 실행(발견 목록, 묶음, 라벨)을 지정합니다.",
    "the second labelling run of that study": "그 연구의 두 번째 라벨링 실행을 지정합니다.",
    "the run that sub-classified the label 'other'": "'other' 라벨을 세분류한 실행을 지정합니다.",
    "the sense labelling run of the modal study": "양태 연구의 의미 라벨링 실행을 지정합니다.",
    "corpus parsing processes (1 = in this process)": "말뭉치를 읽는 프로세스 수(1이면 이 프로세스에서 처리).",
    "write the files here instead of a new run (no manifest)": "새 실행 대신 이 디렉터리에 파일을 씁니다(매니페스트 없음).",
    "status lines instead of the screen": "화면 대신 상태 줄을 출력합니다.",
})
KO.update({
    "rule extraction run that holds sanctions.jsonl": "sanctions.jsonl이 있는 규칙 추출 실행을 지정합니다.",
    "cached law.go.kr answers with the English law texts": "영문 법령 본문이 담긴 law.go.kr 캐시 폴더를 지정합니다.",
    "also mark punished cannot-form predicates as drafting review candidates": "처벌 규정이 있는 '할 수 없다' 술어를 입법 문장 검토 후보로도 표시합니다.",
    "number of sanction links written to read by hand": "직접 읽어 볼 제재 연결 표본의 수를 지정합니다.",
    "seed of that sample": "그 표본의 난수 시드를 지정합니다.",
})
SUMMARY_KO.update({
    "analysis.annot-evidence": "주석 저장소의 술어 구간에 독립 증거(그 조문을 인용하는 벌칙ㆍ과태료 규정, 명시된 무효, 캐시가 있으면 영문 표현)를 달고 라벨과의 관계를 냅니다",
    "analysis.annot-import": "양태 라벨 연구를 구간 키 주석 저장소로 가져옵니다. 라벨마다 고정 원문의 술어 구간에 붙이고, 못 찾은 줄은 사유와 함께 남깁니다 (NM1)",
})

KO.update({
    "annotation store: an annot_import run directory or a records.jsonl file": "주석 저장소(annot_import 실행 디렉터리 또는 records.jsonl 파일)를 지정합니다.",
    "reading table (default vocab/readings.tsv)": "읽기 표를 지정합니다(기본값 vocab/readings.tsv).",
    "print the whole result as JSON": "전체 결과를 JSON으로 출력합니다.",
    "write docs/labels.md and docs/labels.ko.md from the label guide": "라벨 해설 데이터에서 docs/labels.md와 docs/labels.ko.md를 만듭니다.",
    "with --guide: write nothing, fail when a document is stale": "--guide와 함께 씁니다. 아무것도 쓰지 않고, 문서가 최신이 아니면 실패합니다.",
    "print one entry of the label guide (a reading, a label or codebook/label)": "라벨 해설에서 항목 하나를 출력합니다(읽기, 라벨 또는 코드북/라벨).",
    "language of --label": "--label의 출력 언어를 고릅니다.",
})
SUMMARY_KO.update({
    "analysis.annot-readings": "읽기 표를 주석 저장소와 대조합니다. 저장소의 모든 라벨에 행이 정확히 하나 있는지 확인하고, 검토 목록도 만듭니다.",
})

KO.update({
    "sym run directory with answers.jsonl": "answers.jsonl이 있는 sym 실행 디렉터리를 지정합니다.",
    "also use the draft rows of the reading table (decided rows need no flag)": "읽기 표의 초안 행도 사용합니다(확정된 행은 이 옵션이 필요 없습니다).",
    "write the review list of clauses kept out of the constitutive default": "구성 규범 기본값에서 제외해 둔 절의 검토 목록을 씁니다.",
    "with --review: write the list here instead of a new run (no manifest)": "--review와 함께 씁니다. 새 실행 대신 이 위치에 목록을 씁니다(매니페스트 없음).",
    "actor table for the bearer comparison": "수범자 비교에 쓰는 행위자 표를 지정합니다.",
})
SUMMARY_KO.update({
    "analysis.annot-irscore": "기존 sym 실행의 규범을 주석 저장소와 대조합니다. 라벨이 붙은 절마다 종류, 극성, 수범자, 수치를 비교하고 재실행 목록을 냅니다(초안 읽기 표, 모델 호출 없음).",
})
SUMMARY_KO.update({
    "analysis.annot-report": "주석 저장소의 라벨 비율을 표본 비율과 가중 비율로, 구간 추정과 함께 냅니다. 시행 여부와 부칙별로 나누고, 등급별 개수와 일치도를 함께 적습니다.",
})
KO.update({
    "build adjudication packets from a disagreements file or merge run (no value: the store's own two labellings)": '불일치 파일이나 병합 실행으로 판정용 묶음을 만듭니다. 값이 없으면 저장소의 두 라벨링을 씁니다.',
    'random sample lines per codebook': '코드북마다 무작위로 뽑는 줄 수.',
    'lines per packet': '묶음 하나의 줄 수.',
    'share of each packet that is a known-answer control': '묶음마다 정답을 아는 대조 줄의 비율.',
    'sample lines repeated without the script hints, over all codebooks': '스크립트 힌트 없이 다시 내는 표본 줄 수(모든 코드북 합계).',
    'minimal pairs per codebook (ending or bearer swapped)': '코드북마다 만드는 최소 대립쌍 수(어미나 주체를 바꿈).',
    'seed of the sample': '표본의 시드.',
    'run id of an earlier packet run this one replaces (recorded in the manifest)': '이 실행이 대체하는 이전 묶음 실행의 id. 매니페스트에 기록됩니다.',
    'an annot_packets run (repeatable)': 'annot_packets 실행을 지정합니다(여러 번 가능).',
    'a directory of label files (repeatable)': '라벨 파일 디렉터리를 지정합니다(여러 번 가능).',
    'model of label files that have no meta file': '메타 파일이 없는 라벨 파일의 모델 이름.',
    'control accuracy below which the drift alarm is raised': '대조 줄 정확도가 이 값보다 낮으면 경보를 냅니다.',
})
SUMMARY_KO.update({
    "analysis.annot-packets": "주석 저장소에서 눈가림 라벨링 묶음을 만듭니다. 무작위 일치도 표본, 정답을 아는 대조 줄, 힌트를 뺀 변형, 최소 대립쌍, 판정용 묶음이며 모델은 부르지 않습니다.",
    "analysis.annot-merge": "주석 묶음에 대해 쓴 라벨을 합칩니다. 같은 모델과 다른 모델의 카파를 따로 내고, 등급, 대조 줄 이탈 경보, 최소 대립쌍 결과를 냅니다. 모델은 부르지 않습니다.",
})
KO.update({
    'evidence.jsonl of annot_evidence, or JSONL of cited uids (adds the sanction-link feature)': '제재 증거 실행의 결과 파일 또는 인용된 uid 목록(JSONL). 제재 연결 특징을 더합니다.',
    'purity a rule needs on the accept lines': '규칙이 채택 줄에서 갖춰야 하는 순도.',
    'accept lines a rule needs': '규칙에 필요한 채택 줄 수.',
    'features combined in one rule': '규칙 하나에서 결합하는 특징 수.',
    'seed of the split': '분할의 시드.',
})
SUMMARY_KO.update({
    "analysis.annot-rules": "주석 저장소에서 결정 목록을 배웁니다. 남겨 둔 줄에서 채택한 규칙, 구간을 붙인 시험 정밀도, 적용 범위, 라벨러가 더 필요한 나머지를 냅니다.",
})

KO.update({
    "Annotation store (annot_import run or records.jsonl): add the clause labels of each article to the prompt, as a new prompt version the model may disagree with. Off by default.": "주석 저장소(annot_import 실행 또는 records.jsonl)를 지정합니다. 조문의 절 라벨을 프롬프트에 더하며, 모델이 달리 답할 수 있는 새 프롬프트 판입니다. 기본은 꺼짐.",
    "With label hints: reading table (default vocab/readings.tsv).": "라벨 힌트에 쓰는 읽기 표를 지정합니다(기본값 vocab/readings.tsv).",
    "With label hints: also use draft rows of the reading table.": "라벨 힌트에서 읽기 표의 초안 행도 사용합니다.",
})
KO.update({
    "step of the trial, run in this order": "시험의 단계입니다. 이 순서대로 실행합니다.",
    "run directory of the trial": "시험의 실행 디렉터리를 지정합니다.",
    "targets: annot_merge run directory": "targets 단계에서 쓰는 `annot_merge` 실행 디렉터리입니다.",
    "sample/confirm/repair: graph run directory (laws.jsonl, parsed/, edges)": "sample, confirm, repair 단계에서 쓰는 그래프 실행 디렉터리입니다.",
    "confirm: the trial run whose DEV and TEST laws are left out": "confirm 단계에서 그 DEV·TEST 법령을 제외할 시험 실행입니다.",
    "sanctionsample: the targeted-check run whose laws are left out as well": "sanctionsample 단계에서 그 표적 점검 실행의 법령도 함께 제외합니다.",
    "checksample: the run whose CONFIRM laws are left out as well": "checksample 단계에서 그 CONFIRM 법령도 함께 제외할 실행입니다.",
    "checksample: plan.tsv of the batch run (the articles to draw from)": "checksample 단계에서 조문을 뽑을 배치 실행의 `plan.tsv` 파일입니다.",
    "score: comma list of packet numbers dropped in every arm (side result)": "score 단계에서 모든 실험군에서 빼는 패킷 번호를 쉼표로 지정합니다(보조 결과).",
    "sample: seed (default irt-1)": "sample 단계의 시드입니다(기본값 irt-1).",
    "sample: share of laws kept for DEV": "sample 단계에서 DEV용으로 남겨 두는 법령의 비율입니다.",
    "sample: longest article packet taken": "sample 단계에서 뽑는 조문 입력의 최대 길이입니다.",
    "sample: most norm slots of an article taken": "sample 단계에서 뽑는 조문의 최대 규범 슬롯 수입니다.",
    "packets: where the request and answer files go (default DIR/arms); the runner sees this path, so it should say nothing about the trial": "packets 단계에서 요청 파일과 답 파일을 두는 위치입니다. 실행자에게 이 경로가 보이므로 시험임이 드러나지 않는 이름을 씁니다.",
    "packets/score: comma list of A1,A2,A3,D2,D3 (default all)": "packets와 score 단계의 실험군을 쉼표로 지정합니다(기본값은 전부).",
    "targets: corpus parsing processes": "targets 단계의 말뭉치 구문 분석 프로세스 수입니다.",
})
SUMMARY_KO.update({
    "analysis.ir-prompt-trial": "라벨이 붙은 표본으로 sym 프롬프트 판을 시험합니다. 대상 절, 시드를 고정한 조문 목록, 요청 묶음을 만들고 답 파일을 채점합니다(모델 호출 없음).",
})
