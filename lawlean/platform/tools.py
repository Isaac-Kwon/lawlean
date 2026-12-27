# SPDX-License-Identifier: Apache-2.0
"""Tool stages: every script or module that is not a pipeline stage, made runnable like one.

Each entry of ``TOOLS`` becomes a ``Stage`` (kind ``tool``), so the command runs inline (``lawlean-cli run``), as a
daemon job, from the TUI and from the GUI, and leaves a run directory with a manifest. The options come from
``lawlean/cli/tool_specs.json``, a snapshot of each script's own argparse definition made by
``python -m lawlean.platform.tools --regen`` (a test regenerates it and compares).

``out_flag`` names the option that is the script's result directory. It is not offered to the user: the run
directory provides it, and the files end up in ``<run>/tool/``. Every other path option is passed as given.
"""
from __future__ import annotations

import json
import subprocess
import sys
from dataclasses import dataclass, field
from pathlib import Path


SPECS_FILE = Path(__file__).resolve().parents[1] / "cli" / "tool_specs.json"


@dataclass(frozen=True)
class Tool:
    group: str
    name: str
    target: str                       # scripts/<file>.py | module:<dotted> | call:<module>:<parser function>
    summary: str
    sub: str | None = None            # sub-command of the target
    out_flag: str | None = None       # option (dest) that receives the run directory
    resource_class: str = "cpu"
    secrets: tuple[str, ...] = ()
    description: str = ""
    examples: tuple[str, ...] = ()
    run_as: str | None = None         # module to start instead of the target (call: targets)
    corpora: tuple[str, ...] = ()     # corpora the tool reads by itself: their pins are checked before it runs

    @property
    def id(self) -> str:
        return f"tool_{self.group}_{self.name}".replace("-", "_")


def T(group, name, target, summary, **kw) -> Tool:
    return Tool(group, name, target, summary, **kw)


TOOLS: list[Tool] = [
    # --- collection
    T("collection", "lawgo-api", "module:lawlean.llmops.lawgo",
      "law.go.kr Open API: collect, build the network, reconcile, fetch one answer, compare (all modes)",
      resource_class="io", secrets=("LAWGO_OC",), run_as="lawlean.llmops.lawgo",
      description="The whole command line of the law.go.kr collector. The stages lawgo_collect, lawgo_build and "
                  "lawgo_reconcile cover the usual runs with a run manifest each; use this when you need "
                  "fetch or compare, or an option the stages do not offer."),
    # --- graph
    T("graph", "compare-graphs", "scripts/compare_graphs.py", "Compare two graph runs and list what changed",
      out_flag="to"),
    T("graph", "lawmap-domain-table", "scripts/lawmap.py", "Make or check the ministry-to-domain table of the law map", sub="domain-table"),
    T("graph", "visualize-ego", "scripts/07_visualize.py", "HTML view of the neighbourhood of one unit",
      sub="ego", out_flag="out"),
    T("graph", "visualize-laws", "scripts/07_visualize.py", "HTML view of the law-to-law graph", sub="laws",
      out_flag="out"),
    T("graph", "visualize-dashboard", "scripts/07_visualize.py", "HTML dashboard of the graph statistics",
      sub="dashboard", out_flag="out"),
    # --- analysis
    T("analysis", "base-vocab-build", "scripts/12_base_vocab.py", "Build the base vocabulary files", sub="build"),
    T("analysis", "clauses", "scripts/q1_clauses.py", "Clause split and particle role candidates (Q1.2)"),
    T("analysis", "law-dates", "scripts/q1_law_dates.py", "Date table of the pinned snapshot and date-based queries (Q1.1)"),
    T("analysis", "verbs", "scripts/q1_verbs.py", "Legal verb lexicon candidates (Q1.3)"),
    T("analysis", "sym-analyze", "scripts/q2_analyze.py", "Word, citation, closure and grounding analyses of a recovered sym run (Q2)"),
    T("analysis", "adr-measure", "scripts/q3_adr_measure.py", "Measurements quoted in the architecture decision records (Q3.2)"),
    T("analysis", "gosi-link", "scripts/q3_gosi_link.py", "Link administrative rules to the statute provisions that delegate to them (Q3.1)"),
    T("analysis", "q5-compare", "scripts/q5_compare.py", "Compare sym answers across the corpus (Q5)"),
    T("analysis", "q5-corpus", "scripts/q5_corpus.py", "Corpus measurements for Q5"),
    T("analysis", "quantities", "scripts/quantities.py", "Numbers in sym answers as typed values (N1.1)"),
    T("analysis", "quantity-anchor", "scripts/quantity_anchor.py", "Numbers of the statute text against the numbers of the IR/Lean, per unit and law (XK6 step 1)", sub="anchor", out_flag="out"),
    T("analysis", "translation-status", "scripts/quantity_anchor.py", "Translation status per unit (typed, structural-only, opaque, unsplit, skipped) with numeric anchor coverage (XK9)", sub="status", out_flag="out"),
    T("analysis", "structure-baseline", "scripts/structure_baseline.py", "Deterministic structure baseline (condition, exception, effect, ending class from the Kiwi clause split) against the IR norm fields per 본문/항, with a disagreement list for selective reruns (XK8)", out_flag="out"),
    T("analysis", "modality-snapshot", "scripts/modality_diff.py", "Record the class the modality detector gives every clause of the pinned legalize-kr text (NM3)", sub="snapshot", out_flag="out_dir", corpora=("legalize-kr",)),
    T("analysis", "modality-diff", "scripts/modality_diff.py", "Changed modality classes between two snapshots, with counts, examples and a seeded sample (NM3)", sub="diff", out_flag="out_dir", corpora=("legalize-kr",)),
    T("analysis", "modality-score", "scripts/modality_diff.py", "Precision and recall of the modality detector per class against a span-keyed label store, per tier (NM3)", sub="score", out_flag="out_dir", corpora=("legalize-kr",)),
    T("analysis", "numeric-ranges", "scripts/numeric_ranges.py", "Decree values against the statutory range on delegation edges, and per-concept distributions split by in-force status (XK11+XK13)", sub="ranges", out_flag="out"),
    T("analysis", "numeric-ranges-sample", "scripts/numeric_ranges.py", "Seeded sample of 30 items per class from a numeric-ranges run, for an independent judge (XK11+XK13)", sub="sample", out_flag="out"),
    T("analysis", "codes-units", "scripts/codes_units.py", "Exact unit list of the six basic codes at the corpus pin: ids, normalized text hashes, deleted flags, addenda future tags (F6.1)", out_flag="out", corpora=("legalize-kr",)),
    T("analysis", "codes-chunks", "scripts/codes_chunks.py", "Ordered chunks of about 20 live articles per code, cut at part/chapter/section boundaries, with a resumable state.json (F6.5)", sub="plan", out_flag="out", corpora=("legalize-kr",)),
    T("analysis", "codes-build-brief", "scripts/codes_build.py", "Run directory and brief (system and task prompts, vocabulary, lineage) for one chunk of a basic code (F6.4)", sub="brief", out_flag="out", corpora=("legalize-kr",)),
    T("analysis", "codes-build-check", "scripts/codes_build.py", "Check one chunk IR of a basic code: parse, coverage, cross-references, vocabulary (F6.3)", sub="check", corpora=("legalize-kr",)),
    T("analysis", "codes-build", "scripts/codes_build.py", "Build one chunk IR of a basic code into Lean and unit records; optionally accept it and run lake (F6.3)", sub="build", corpora=("legalize-kr",)),
    T("analysis", "codes-build-init", "scripts/codes_build.py", "Write the empty Lean module of a basic code (registry, review sheet) from the accepted IR (F6.3)", sub="init", corpora=("legalize-kr",)),
    T("analysis", "codes-build-coverage", "scripts/codes_build.py", "Code-level coverage of the accepted IR of a basic code (F6.3)", sub="coverage", corpora=("legalize-kr",)),
    T("analysis", "codes-record-check", "module:lawlean.codes.record", "Validate interpretation records (units.jsonl) of the basic codes against schemas/codes_unit.v1.json (F6.2)", run_as="lawlean.codes.record"),
    T("analysis", "codes-judge-packets", "scripts/codes_judge.py", "Seeded stratified sample of basic-code units and blind judge packets with rubric and seeded mutants (F6.6)", sub="packets", out_flag="out"),
    T("analysis", "codes-judge-read", "scripts/codes_judge.py", "Read the judge verdict files and print the summary (F6.6)", sub="read", out_flag="out"),
    T("analysis", "codes-free-coverage", "scripts/codes_free.py", "Which 조/항/호 units of a units listing a no-harness Lean file covers: covered, likely, missing, with the evidence (FN3)", sub="coverage", out_flag="out"),
    T("analysis", "codes-free-record", "scripts/codes_free.py", "Lineage block (model, prompt and file hashes, toolchain, axioms per theorem, counts) for a no-harness run manifest (FN4)", sub="record", out_flag="out"),
    T("analysis", "codes-free-check", "scripts/codes_free.py", "Compile a no-harness run (file or Lake project), extract relations between readings, flag files without a satisfiable theorem (FN5)", sub="check", out_flag="out"),
    T("analysis", "codes-free-notes-check", "scripts/codes_free.py", "Validate a no-harness run's NOTES files against the NOTES schema and the Lean sources (FR2)", sub="notes-check", out_flag="out"),
    T("analysis", "codes-free-review", "scripts/codes_free.py", "Review record of a no-harness run: review.jsonl per article and review_sheet.md (FR3)", sub="review", out_flag="out"),
    T("analysis", "codes-free-postpass", "scripts/codes_free.py", "Post-pass checklist of a no-harness run per module and article: unproved readings, sorry/axiom, count and name claims of the notes that the Lean file contradicts, stale cross-references, coverage gaps (FN2)", sub="postpass", out_flag="out"),
    T("analysis", "codes-free-join", "scripts/codes_free.py", "Join no-harness findings (relations, NOTES candidates) with harness findings (IR candidates, judge verdicts) per unit: agree, free-only, harness-only, conflict; findings.jsonl for the findings flow (FN6)", sub="join", out_flag="out"),
    T("analysis", "codes-free-vocab", "scripts/codes_free.py", "Shared vocabulary candidates across the modules of a no-harness run (types, constructors, Reading names, holders, quoted terms) linked to the terms layer (FN8)", sub="vocab", out_flag="out"),
    T("analysis", "codes-free-all", "scripts/codes_free.py", "Coverage, lineage and check of a no-harness run in one run directory (FN3 + FN4 + FN5)", sub="all", out_flag="out"),
    T("analysis", "extract-rules", "scripts/extract_rules.py", "Extract by rule what needs no model: sanctions, delegations, comparisons", out_flag="to"),
    T("analysis", "survey-network", "scripts/survey.py", "Law and article network: degree, PageRank, k-core, betweenness, communities, reading burden (PA1)", sub="network", out_flag="out"),
    T("analysis", "survey-complexity", "scripts/survey.py", "Article complexity metrics and composite score by law, ministry and year (PA2)", sub="complexity", out_flag="out"),
    T("analysis", "survey-abbrev", "scripts/survey.py", "Defined-term and abbreviation consistency review candidates (PA4)", sub="abbrev", out_flag="out"),
    T("analysis", "survey-delegation-scope", "scripts/survey.py", "Scope classes of the delegations: stated, partial, blanket, procedure (PA7)", sub="delegation-scope", out_flag="out"),
    T("analysis", "survey-legal-checks", "scripts/survey.py", "Stage 03d on the graph run: periods, deeming, 준용, transitional rules, court annotations (input of PA8)", sub="legal-checks", out_flag="out"),
    T("analysis", "survey-procedure-periods", "scripts/survey.py", "The same procedure with different periods, by procedure noun, with the outliers (PA8)", sub="procedure-periods", out_flag="out"),
    T("analysis", "survey-bodies", "scripts/survey.py", "Registry of bodies created by statute, who refers to them, near-duplicate names (PA9)", sub="bodies", out_flag="out"),
    T("analysis", "survey-style", "scripts/survey.py", "Plain-statute wording rule hits per law and ministry, from a sourced rule table (PA3)", sub="style", out_flag="out"),
    T("analysis", "survey-holders", "scripts/survey.py", "Holder changes between neighbouring paragraphs (국민 vs 누구든지, 형사피고인 vs 형사피의자) as review candidates (FN7)", sub="holders", out_flag="out"),
    T("analysis", "terms-build", "module:lawlean.terms.cli", "Term relations: check the data files (vocab/terms) against the pinned graph, derive the closure with provenance and write a terms run",
      sub="build", out_flag="out", run_as="lawlean.terms.cli"),
    T("analysis", "terms-check", "module:lawlean.terms.cli", "Term relations: consistency checks C0-C8 of a terms run (strict-subset cycles, disjoint vs subset, scope, sources, readings); exit code 1 on a conflict",
      sub="check", out_flag="out", run_as="lawlean.terms.cli"),
    T("analysis", "terms-apply", "module:lawlean.terms.cli", "Term relations: add outcome columns (explained, provisional, open, no relation) to the candidates of a holders survey run; no candidate is dropped",
      sub="apply", out_flag="out", run_as="lawlean.terms.cli"),
    T("analysis", "terms-lean", "module:lawlean.terms.cli", "Term relations: generate the Lean modules Lawlean.Terms (relations as hypothesis bundles by status, disputed readings as alternative Props) and optionally build them",
      sub="lean", out_flag="out", resource_class="lean", run_as="lawlean.terms.cli"),
    T("analysis", "terms-treaty-lean", "module:lawlean.terms.cli", "Treaty extension: generate the Lean modules Lawlean.Treaty from a treaty_ext run (treaty provisions as units, holdsByTreaty per record with its verdict, domestic effect as an open hypothesis) and optionally build them",
      sub="treaty-lean", out_flag="out", resource_class="lean", run_as="lawlean.terms.cli"),
    T("analysis", "terms-status", "module:lawlean.terms.cli", "Term relations: counts by type and status, open relations and the head of the worklist of a terms run",
      sub="status", run_as="lawlean.terms.cli"),
    T("analysis", "survey-boilerplate", "scripts/survey.py", "Boilerplate clusters (shingles + MinHash), deviants and 양벌규정 without the due-care proviso (PA6)", sub="boilerplate", out_flag="out"),
    T("analysis", "survey-penalty", "scripts/survey.py", "Penalty proportionality on sanction records; provisional, owner must confirm the ratio table (PA5)", sub="penalty", out_flag="out"),
    T("analysis", "cannot-study", "scripts/cannot_study.py", "Every '<verb> 수 없다' form of the pinned corpus by the verb it attaches to, with labelling packets (HS1; the cannot modality of modal-study)",
      out_flag="out_dir", corpora=("legalize-kr",)),
    T("analysis", "modal-study", "scripts/modal_study.py", "Clause-final predicates of every modality of the harness (prohibition, cannot, obligation, may, negation, deeming, presumption, declarative) by verb, a seeded stratified sample, labelling packets and an open-coding sample per modality (HS3)",
      out_flag="out_dir", corpora=("legalize-kr",)),
    T("analysis", "annot-import", "scripts/annot_import.py", "Import the modality label studies into the span-keyed annotation store: each label on its predicate span of the pinned text, unmatched lines with a reason (NM1)",
      out_flag="out_dir", corpora=("legalize-kr",)),
    T("analysis", "annot-readings", "scripts/annot_readings.py", "Check the reading table against the annotation store: every label of the store has exactly one row; --review lists clauses to decide"),
    T("analysis", "ir-prompt-trial", "scripts/ir_prompt_trial.py", "Trial of sym prompt versions on a labelled sample: targets, seeded DEV/TEST/EFFECT lists, self-contained request packets, scoring of the answer files with intervals and McNemar counts; calls no model",
      corpora=("legalize-kr",)),
    T("analysis", "annot-irscore", "scripts/annot_irscore.py", "Score the norms of an existing sym run against the annotation store: kind, polarity, bearer and numbers per labelled clause, with a rerun list (no model call)",
      out_flag="out_dir", corpora=("legalize-kr",)),
    T("analysis", "annot-evidence", "scripts/annot_evidence.py", "Evidence features for the annotation store: penalty provisions that cite a span, stated invalidity, official English wording when cached; coverage and association with the labels",
      out_flag="out_dir", corpora=("legalize-kr",)),
    T("analysis", "annot-report", "scripts/annot_report.py", "Label shares of the annotation store, sample and weighted, with intervals, by text state and supplementary provisions, tier counts and agreement",
      out_flag="out_dir", corpora=("legalize-kr",)),
    T("analysis", "annot-packets", "scripts/annot_packets.py", "Blind labelling packets from the annotation store: random agreement sample, known-answer controls, a variant without script hints, minimal pairs, adjudication; calls no model",
      out_flag="out_dir", corpora=("legalize-kr",)),
    T("analysis", "annot-merge", "scripts/annot_merge.py", "Merge labels written for annotation packets: same-model and cross-model kappa, tiers, control drift alarm, minimal pairs; calls no model",
      out_flag="out_dir", corpora=("legalize-kr",)),
    T("analysis", "annot-rules", "scripts/annot_rules.py", "Decision list learned from the annotation store: rules accepted on held-out lines, test precision with intervals, coverage and the residual that still needs a labeller",
      out_flag="out_dir", corpora=("legalize-kr",)),
    T("analysis", "foundation-measure", "scripts/foundation_measure.py", "Measure how sym answers name their predicates (ADR 0004)"),
    T("analysis", "reader-impact", "scripts/reader.py", "Amendment impact index: what depends on each article, to what depth (RE3)",
      sub="impact", out_flag="dest"),
    T("analysis", "reader-bundle", "scripts/reader.py", "Article reading bundles: 준용 targets, terms, delegation chain, 부칙, decisions (RE1)",
      sub="bundle", out_flag="dest"),
    T("analysis", "reader-obligations", "scripts/reader.py", "Per-actor obligation sheets: filings, deadlines, forms, sanctions (RE2)",
      sub="obligations", out_flag="dest"),
    T("analysis", "reader-similar", "scripts/reader.py", "Similar-provision finder: nearest boilerplate cluster members and the majority form (RE4)",
      sub="similar", out_flag="dest"),
    T("analysis", "reader-lint", "scripts/reader.py", "Draft lint: complexity, style, abbreviations, delegation scope and citations of pasted draft text (RE5)",
      sub="lint", out_flag="dest"),
    T("analysis", "tax-ops", "scripts/tax_chain.py", "Arithmetic phrase forms of the pilot tax law and its companions, with coverage counts and a sample for a judge (TX0)",
      sub="inventory", out_flag="dest", corpora=("legalize-kr",)),
    T("analysis", "tax-chain", "scripts/tax_chain.py", "Tax computation chain of the pilot law: quantity nodes, operation, delegation, reference and overlay edges, exact rate tables, review-candidate checks (TX1, TX2)",
      sub="chain", out_flag="dest", corpora=("legalize-kr",)),
    T("analysis", "tax-lean-spec", "scripts/tax_chain.py", "Generate (or check) the Lean constants of the 소득세법 제55조 rate table from the corpus text (TX3)",
      sub="lean-spec", corpora=("legalize-kr",)),
    T("analysis", "prefilter", "scripts/t0_prefilter.py", "Rule routes over the pinned corpora (T0 prefilter)",
      corpora=("legalize-kr", "admrule-kr", "ordinance-kr")),
    # --- llm
    T("llm", "bench-llm", "scripts/bench_llm.py", "Throughput and accuracy of a model server by concurrency and thinking mode",
      resource_class="llm"),
    T("llm", "bench-diag", "scripts/bench_diag.py", "Explain low per-slot axis scores of one bench raw file"),
    T("llm", "sym-trial", "scripts/sym_trial.py", "Trial: can a local model write the symbolic IR for a few articles",
      resource_class="llm"),
    T("llm", "ladder", "module:lawlean.llmops.ladder", "Ladder runner: small local sample, then Haiku sync, then batch",
      resource_class="llm", run_as="lawlean.llmops.ladder"),
    T("llm", "decider", "module:lawlean.llmops.decider", "Quick choice questions to a decision model",
      resource_class="llm", run_as="lawlean.llmops.decider"),
    T("llm", "batch-list", "scripts/batch_recover.py", "List Anthropic batches known from the local record", sub="list"),
    T("llm", "batch-fetch-all", "scripts/batch_recover.py", "Download the results of every recorded batch", sub="fetch-all",
      resource_class="io"),
    T("llm", "batch-plan", "scripts/batch_recover.py", "Plan how batch results map back to articles", sub="plan"),
    T("llm", "ir-batch-init", "scripts/ir_batch.py", "Set up a sym rerun by Message Batches: freeze model, prompts, prices and the two tranches", sub="init"),
    T("llm", "ir-batch-measure", "scripts/ir_batch.py", "Build and size every request of a sym batch rerun without sending anything", sub="measure"),
    T("llm", "ir-batch-run", "scripts/ir_batch.py", "Send and collect a tranche of the sym batch rerun under a hard cost cap; sends nothing without the approval flag", sub="run", resource_class="llm"),
    T("llm", "ir-batch-resolve", "scripts/ir_batch.py", "Say whether an interrupted batch submission reached the server", sub="resolve"),
    T("llm", "ir-batch-report", "scripts/ir_batch.py", "Measured tokens, cost and extrapolated total of a sym batch rerun", sub="report"),
    T("llm", "ir-batch-compare", "scripts/ir_batch.py", "Stored answers against the rerun: kinds changed per class, skips, effects and a seeded sample", sub="compare"),
    T("llm", "ir-batch-sheet", "scripts/ir_batch_sheet.py", "Two blind reading sheets from the answers of a sym batch rerun, with some articles on both (no model call)", sub="sheet"),
    T("llm", "ir-batch-score", "scripts/ir_batch_sheet.py", "Count the filled verdicts of the reading sheets and the run's own figures against the bars fixed before the answers (review candidates)", sub="score"),
    # --- quality
    T("quality", "verify-refs", "scripts/verify_refs.py", "Check the graph's article references (review candidates)", out_flag="to"),
    T("quality", "grounding", "module:lawlean.quality.grounding", "Check that every predicate of a sym answer is grounded in the source text",
      run_as="lawlean.quality.grounding"),
    T("quality", "unit-headings", "module:lawlean.corpus.headings",
      "List the units whose text holds a heading of the next article or paragraph (XK19; plain-text output)",
      run_as="lawlean.corpus.headings", out_flag="dest"),
    T("quality", "transdefects-check", "module:lawlean.lean.transdefects",
      "Translation-defect layer over a sym run: findings TD1-TD6, report only (XK17)", sub="check",
      run_as="lawlean.lean.transdefects", out_flag="dest"),
    T("quality", "transdefects-sample", "module:lawlean.lean.transdefects",
      "Draw a seeded sample of translation-defect findings for review (XK17)", sub="sample",
      run_as="lawlean.lean.transdefects", out_flag="dest"),
    T("quality", "ir-gate", "module:lawlean.lean.symgate",
      "Compare the norms of a sym run with the annotation labels and list the units to rerun, with a reason (draft reading table, no model call)",
      sub="check", run_as="lawlean.lean.symgate", out_flag="dest", corpora=("legalize-kr",)),
    T("quality", "ir-accounting", "module:lawlean.lean.symgate",
      "Check that every deontic ending of a sym run's articles is consumed by exactly one norm or skip slot (review candidates, no model call)",
      sub="account", run_as="lawlean.lean.symgate", out_flag="dest", corpora=("legalize-kr",)),
    T("quality", "check-pins", "scripts/dev/check_pins.py", "Check that every corpus is at its pinned commit"),
    T("quality", "linkcheck", "scripts/dev/linkcheck.py", "Check relative links and heading anchors in Markdown files"),
    T("quality", "spdx", "scripts/dev/spdx.py", "Check or add the SPDX licence header of every tracked source file"),
    # --- lean
    T("lean", "check", "scripts/05_lean_check.py", "Collect Lean drafts and compile them", resource_class="lean"),
    T("lean", "validate", "scripts/dev/validate_lean.py", "Run the Lean validation suite", resource_class="lean"),
    T("lean", "gold-to-lean", "scripts/gold_to_lean.py", "Deterministic IR to Lean mapping (no model)"),
    T("lean", "pipa-build", "scripts/pipa_build.py", "Build the PIPA formalisation from its hand-written IR"),
    T("lean", "sym-lean-batch", "scripts/dev/sym_lean_batch.py", "Accepted sym answers to Lean per law group, compiled", resource_class="lean"),
    T("lean", "emit", "module:lawlean.leangen.emit", "Two Lean versions of one symbol group from a sym document", run_as="lawlean.leangen.emit"),
    T("lean", "mutants", "module:lawlean.leangen.mutants", "Mutate a sym document and check that Lean rejects the mutants",
      resource_class="lean", run_as="lawlean.leangen.mutants"),
    T("lean", "civil-minor-table", "scripts/civil_minor_table.py", "Decision table of the Lean model of minors' acts and rescission (민법)",
      resource_class="lean", out_flag="to", corpora=("legalize-kr",)),
    T("lean", "backtranslate", "module:lawlean.leangen.backtranslate", "Lean back to plain Korean by templates",
      run_as="lawlean.leangen.backtranslate"),
    T("lean", "to-korean", "module:lawlean.leangen.korean.cli", "Korean reading of Lean files, per norm or per declaration",
      run_as="lawlean.leangen.korean.cli"),
    # --- export
    T("export", "data", "call:lawlean.export.cli:parser", "Export runs to a lawlean-data tree", run_as="lawlean.export"),
    T("export", "release", "module:lawlean.export.release", "Build the analysis dataset release (Parquet and CSV tables)",
      run_as="lawlean.export.release"),
    T("export", "analyses", "scripts/export_analyses.py",
      "Export the law map, the parsing-only analyses and the reader analyses to the data tree (analyses/)"),
    T("export", "interp-measure", "scripts/interp_export.py", "Size the per-law interpretation outputs per producer track (harness, batch, haiku, free) and stage, raw and deduplicated by sha256; list the largest files and the files to split by law", sub="measure", out_flag="out"),
    T("export", "interp-index", "scripts/interp_export.py", "Stage index per law and producer track (run, model, date, file hashes and sizes, diff against the previous stage), references to out-of-scope runs, unplaced runs", sub="index", out_flag="out"),
    T("export", "interp-write", "scripts/interp_export.py", "Write the interpretation export (content-addressed blobs per producer track and for studies, files over 50 MB split by law and verified, stage indexes) into a target directory or a new run; --dry-run plans only", sub="write"),
    T("export", "interp-scan", "scripts/interp_export.py", "Post-scan an existing interpretation export tree for absolute local paths, host names, e-mail and IP addresses; exit 3 with the findings (file, line, kind) when there are any", sub="scan"),
    T("export", "split", "scripts/split_export.py", "Split one export tree into a data tree and a Lean tree"),
    T("export", "precedent", "manual:precedent_export", "Write the viewer's precedent data", run_as="lawlean.precedent.export"),
    # --- ml (lawlean-ml, optional)
    *[T("ml", n, "module:lawlean_ml", s, sub=n, run_as="lawlean_ml") for n, s in (
        ("triage", "Gate and split a recovered run into training examples (summary only)"),
        ("build", "Write the training dataset from a recovered run"),
        ("gate", "Coverage gate v2 and defect checks over a recovery run"),
        ("groups", "Triage groups A, B and C from a gate run"),
        ("goldv2", "Gold v2 selection, drafting requests and review sheet"),
        ("score", "Evaluation harness: score one predictions file"),
        ("baselines", "Score the stored gold baselines of lawlean"),
        ("leaderboard", "Rebuild the leaderboard from scored runs"),
        ("eval", "Compare predictions with a reference file"))],
]

MANUAL_SPECS = {
    "manual:precedent_export": {"description": "Write the viewer's precedent data", "subcommands": {}, "options": [
        {"name": "to", "flags": [], "dest": "to", "type": "path", "multiple": False, "positional": True,
         "required": True, "default": None, "choices": None, "metavar": "to",
         "help": "JSON file to write (the viewer's src/precedents/data.json)"}]},
}


def load_specs() -> dict:
    return json.loads(SPECS_FILE.read_text(encoding="utf-8"))


def spec_for(tool: Tool, specs: dict | None = None) -> dict:
    node = (specs or load_specs())[tool.target]
    if tool.sub:
        node = node["subcommands"][tool.sub]
    return node


def tool_options(tool: Tool, specs: dict | None = None) -> list[dict]:
    """Options of the tool as the user sees them (the result directory option is left out)."""
    return [o for o in spec_for(tool, specs)["options"] if o["dest"] != tool.out_flag]


def _json_type(o: dict) -> dict:
    base = {"int": {"type": "integer"}, "float": {"type": "number"}, "bool": {"type": "boolean"}}.get(o["type"], {"type": "string"})
    if o.get("choices"):
        base = {"enum": list(o["choices"])}
    return {"type": "array", "items": base} if o["multiple"] else base


def build() -> list:
    from .stages import Stage, Out
    specs = load_specs()
    out = []
    for t in TOOLS:
        opts = tool_options(t, specs)
        args: list[str] = [t.sub] if t.sub else []
        params, required = {}, []
        for o in sorted(opts, key=lambda o: not o["positional"]):
            d = o["dest"]
            params[d] = _json_type(o)
            if o["required"]:
                required.append(d)
            if o["positional"]:
                args.append("{param:%s}" % d)
            elif o["type"] == "bool":
                args.append("{bool:%s:%s}" % (d, o["flags"][-1]))
            elif o.get("many"):                        # --flag a b c: one flag, all values
                args.append("{many:%s:%s}" % (d, o["flags"][-1]))
            elif o.get("count"):                       # -v -vv -vvv: the flag repeated N times
                args.append("{count:%s:%s}" % (d, o["flags"][-1]))
            else:
                args += [o["flags"][-1], "{param:%s}" % d]
        if t.out_flag:
            flag = next(o["flags"][-1] for o in spec_for(t, specs)["options"] if o["dest"] == t.out_flag)
            args += [flag, "{work_dir}/tool"]
        script = t.target[len("scripts/"):] if t.target.startswith("scripts/") else ""
        out.append(Stage(t.id, t.summary, script, args, outputs=[Out("tool_output", optional=True)], params=params,
                         required_params=tuple(required), resource_class=t.resource_class, secrets=t.secrets,
                         kind="tool", module=t.run_as, corpora=t.corpora))
    return out


def introspection_env() -> tuple[Path, dict]:
    """(repo root, environment) of the introspection process: the checkout and, when there is one, lawlean-ml."""
    import os
    from lawlean.platform import mlpath
    root = Path(__file__).resolve().parents[2]
    found = mlpath.ml_dir()
    env_path = str(found) if found else ""
    return root, {**os.environ, "PYTHONUTF8": "1", "PYTHONPATH": os.pathsep.join(filter(None, [str(root), env_path]))}


def ml_importable() -> bool:
    """Whether lawlean_ml is a real package for the introspection process (a bare directory does not count)."""
    root, env = introspection_env()
    r = subprocess.run([sys.executable, "-c", "import importlib.util as u; s = u.find_spec('lawlean_ml'); "
                        "print(bool(s and s.origin))"], capture_output=True, text=True, env=env, cwd=root)
    return r.stdout.strip() == "True"


def regenerate() -> dict:
    """Run the introspection in a fresh interpreter and return the specs (what the snapshot must equal)."""
    root, env = introspection_env()
    targets = sorted({t.target for t in TOOLS if not t.target.startswith("manual:")})
    r = subprocess.run([sys.executable, "-m", "lawlean.cli.introspect", *[
        str(root / t) if t.startswith("scripts/") else t for t in targets]], capture_output=True, text=True,
        encoding="utf-8", env=env, cwd=root)
    got = json.loads(r.stdout)
    specs = {}
    for t in targets:
        specs[t] = got[str(root / t) if t.startswith("scripts/") else t]
    specs.update(MANUAL_SPECS)
    return specs


if __name__ == "__main__":
    if sys.argv[1:] == ["--regen"]:
        SPECS_FILE.write_text(json.dumps(regenerate(), ensure_ascii=False, indent=1, sort_keys=True) + "\n",
                              encoding="utf-8", newline="\n")
        print(f"wrote {SPECS_FILE}")
