# SPDX-License-Identifier: Apache-2.0
"""The command schema of lawlean-cli: one description that the CLI, the TUI, the GUI and the docs all read.

Every behaviour of every script is a command ``lawlean-cli <group> <command>``. A ``Command`` lists its ``Option``s;
each option has a type, a default, user-facing help and exactly one way to choose a value:

* a **choice provider** (``provider`` + ``provider_args``): the valid values are read from the real state of the
  workspace (run catalog, corpus lock, compute profiles, model lists, batch records, ...), see ``providers.py``;
  ``lawlean-cli choices <group> <command> <option>`` prints them;
* ``enum`` (a fixed list in ``choices``) or ``boolean`` (a switch), which need no state;
* ``free_text``: a value that cannot be listed (a number, a name, a date, a path to write to). ``free_text_kind``
  says which, so a form can show the right field.

Kinds of command: ``stage`` (a registry stage, platform/stages.py), ``tool`` (a script or module wrapped as a tool
stage, platform/tools.py), ``native`` (``pipeline``, implemented in cli/pipeline.py). Stages and tools run inline
or as daemon jobs and leave a run with a manifest.

``build(cfg=None)`` returns the commands. ``document()`` returns the JSON of ``lawlean-cli schema --json``: no
live values, no machine names, no local paths, deterministic. Option dicts:

    name        dest of the option (what a job takes in params)        flags / aliases   command-line spellings
    type        string | integer | number | boolean | path            multiple          the option may repeat
    required    bool                                                    default           value when not given, or null
    help        English, for users                                      help_ko           Korean (commands and groups: summary_ko, description_ko)
    provider    provider name | "enum" | "boolean" | null               provider_args    arguments of the provider
    provider_where   where the values come from                         free_text        true when nothing can be listed
    free_text_kind   number | text | date | path | file | none          choices          fixed values of an enum
    accepts_file     a repeatable option also takes @file: one value per line (blank lines and # comments are
                     skipped). Use it for long lists such as thousands of law names; the executor hands the
                     list to the script through a file in the run directory, never on a command line.
"""
from __future__ import annotations

import re
from dataclasses import dataclass, field

from lawlean.cli import envvars, helptext, providers
from lawlean.officialcheck import registry as officialcheck
from lawlean.official_net import registry as _official_net
from lawlean.official_hist import registry as _official_hist
from lawlean.official_local import registry as _official_local
from lawlean.official_terms import registry as _official_terms
from lawlean.interp import registry as _interp
from lawlean.platform import partial, stages, tools

SCHEMA = "lawlean.cli-schema/v1"
HANGUL = re.compile("[ㄱ-ㆎ가-힣]")
ENGLISH_RUN = re.compile(r"(?:(?<![A-Za-z])[A-Za-z]{2,}(?![A-Za-z])[^A-Za-z]*){4}")     # four or more English words in one text
# a list of three or more bare identifiers, "classify, ir, refcheck": written as code, `classify`, `ir`, `refcheck`
TOKEN = r"[A-Za-z_][A-Za-z0-9_]*/?"
IDENT_LIST = re.compile(rf"(?<![`\w:./<>-])({TOKEN}(?:, {TOKEN}){{2,}})(?![`\w:./<>-])")


def code(text: str) -> str:
    """Put every identifier of a bare list in backticks, so that the explainer styles it as code."""
    return IDENT_LIST.sub(lambda m: ", ".join(f"`{t}`" for t in m.group(1).split(", ")), text) if text else text

GROUPS = {
    "collection": "Collect and enumerate inputs: corpora, law.go.kr Open API answers, court decisions.",
    "graph": "Reference graph of laws, articles and terms; graph comparison and views.",
    "analysis": "Rule-based analyses over the corpus and the graph.",
    "llm": "Model work: per-article analysis, symbolic IR, batches, benchmarks.",
    "quality": "Checks of answers and references.",
    "lean": "Lean generation, compilation and validation.",
    "export": "Publish data: export trees, release bundles, the query catalog.",
    "ml": "Dedicated models in lawlean-ml (optional package).",
    "pipeline": "Whole sequences of stages run in order.",
}

STAGE_COMMANDS = {
    "01_enumerate": ("collection", "enumerate"), "01b_enumerate_ext": ("collection", "enumerate-ext"),
    "01c_ccourt": ("collection", "ccourt"), "lawgo_collect": ("collection", "lawgo-collect"),
    "lawgo_collect_all": ("collection", "lawgo-collect-all"), "lawgo_build": ("collection", "lawgo-build"),
    "lawgo_reconcile": ("collection", "lawgo-reconcile"),
    "inforce_list": ("collection", "inforce-list"), "inforce_fetch": ("collection", "inforce-fetch"),
    "inforce_convert": ("collection", "inforce-convert"),
    "02a_alias_table": ("graph", "alias-table"), "02_build_graph": ("graph", "build"),
    "02b_ext_graph": ("graph", "ext-graph"), "02c_precedent_graph": ("graph", "precedent-graph"),
    "18_closure": ("graph", "closure"), "lawmap": ("graph", "lawmap"),
    "03_analyses": ("analysis", "analyses"), "03b_ext_analyses": ("analysis", "ext-analyses"),
    "03c_open_texture": ("analysis", "open-texture"), "03d_legal_checks": ("analysis", "legal-checks"),
    "03e_temporal": ("analysis", "temporal"), "03f_unit_cycles": ("analysis", "unit-cycles"),
    "03g_implicit_terms": ("analysis", "implicit-terms"), "06_conflicts": ("analysis", "conflicts"),
    "08_term_clusters": ("analysis", "term-clusters"), "09_predicates": ("analysis", "predicates"),
    "10_decompose": ("analysis", "decompose"), "11_term_types": ("analysis", "term-types"),
    "12_base_vocab": ("analysis", "base-vocab"),
    "04_llm_batch": ("llm", "batch"), "13_sym_run": ("llm", "sym-run"), "14_sym_axes": ("llm", "sym-axes"),
    "15_sym_merge": ("llm", "sym-merge"), "16_sym_compare": ("llm", "sym-compare"),
    "17_batch_fetch": ("llm", "batch-fetch"), "18_batch_stats": ("llm", "batch-stats"),
    "batch_map": ("llm", "batch-map"),
    "q6_coverage": ("quality", "coverage"), "17_check": ("quality", "check"),
    "q7_rule_checks": ("quality", "rule-checks"),
    "index_build": ("export", "index"),
    **_official_net.STAGE_COMMANDS,
    **_official_local.STAGE_COMMANDS,
    **_official_terms.STAGE_COMMANDS,
}
STAGE_COMMANDS.update(officialcheck.COMMANDS)
STAGE_COMMANDS.update(_official_hist.STAGE_COMMANDS)
from lawlean.official_parse import registry as _official_parse  # noqa: E402
STAGE_COMMANDS.update(_official_parse.COMMANDS)
STAGE_COMMANDS.update(_interp.COMMANDS)
from lawlean.annex import registry as _annex  # noqa: E402
STAGE_COMMANDS.update(_annex.STAGE_COMMANDS)
from lawlean.signals import registry as _signals  # noqa: E402
STAGE_COMMANDS.update(_signals.COMMANDS)

# option dest -> (provider, provider_args)
BY_NAME = {
    "list_run": ("runs", {"stage": "inforce_list,inforce-list"}),
    "law": ("laws", {}), "laws": ("laws", {}), "only": ("laws", {}),
    "model": ("models", {}), "haiku_model": ("models", {}), "nemotron_model": ("models", {}),
    "backends": ("backend_profiles", {}), "profile": ("profiles", {}),
    "host": ("hosts", {}), "run": ("runs", {}), "gate_run": ("runs", {"stage": "q6_coverage"}), "from_run": ("runs", {}),
    "base_run": ("runs", {}), "input_run": ("runs", {}), "lean_run": ("runs", {}), "sym_run": ("sym_runs", {}),
    "sym": ("sym_runs", {}), "graph": ("runs", {"artifact": "edges"}), "gate": ("runs", {}),
    "lawlean_out": ("runs", {"artifact": "laws"}), "old": ("runs", {"artifact": "edges"}),
    "new": ("runs", {"artifact": "edges"}), "units": ("runs", {"artifact": "units"}),
    "network": ("runs", {"artifact": "lawgo_network"}), "answers": ("runs", {"artifact": "sym_answers"}),
    "runs": ("out_dirs", {}), "data": ("data_dirs", {}), "lean_dir": ("lean_dirs", {}), "lean_root": ("lean_dirs", {}),
    "targets": ("lawgo_targets", {}), "preset": ("presets", {}), "data_repo": ("workspace_repos", {}),
    "to_repo": ("workspace_repos", {}), "lean_to": ("workspace_repos", {}),
    "predictions": ("runs", {"artifact": "sym_answers"}),
    "analyses_run": ("runs", {"stage": "03_analyses"}), "checks_run": ("runs", {"stage": "17_check"}),
    "analyses": ("runs", {"stage": "03_analyses"}), "ccourt": ("runs", {"stage": "01c_ccourt"}),
    "extract_rules": ("runs", {"stage": "extract_rules,tool_analysis_extract_rules"}),
    "rules": ("runs", {"stage": "extract_rules,tool_analysis_extract_rules"}),
    "findings": ("runs", {}),
    "rules_run": ("runs", {"stage": "q7_rule_checks"}), "verify_run": ("runs", {"stage": "tool_quality_verify_refs"}),
}
# options of a given command that the name alone does not decide: (command id, option) -> (provider, args)
BY_COMMAND = {
    ("quality.rule-checks", "sanctions"): ("runs", {"stage": "extract_rules,tool_analysis_extract_rules"}),
}
BY_COMMAND.update({(f"analysis.{i.command}", "snapshot"): ("runs", {"stage": i.stage}) for i in officialcheck.ITEMS})
BY_COMMAND.update({(f"{i.group}.{i.command}", "snapshot"): ("runs", {"stage": i.stage}) for i in _official_parse.ITEMS})
BY_COMMAND.update({(f"analysis.{i.command}", "snapshot"): ("runs", {"stage": i.stage}) for i in _interp.ITEMS})
BY_COMMAND.update({(f"analysis.{i.command}", "index"): ("runs", {"stage": "official_interp_index"}) for i in _interp.ITEMS})
BY_COMMAND.update({(f"analysis.{i.command}", "snapshot"): ("runs", {"stage": i.stage}) for i in _signals.ITEMS})
BY_COMMAND.update({(f"analysis.{i.command}", p): ("runs", {"stage": s}) for i in _signals.ITEMS for p, s in (
    ("complexity", "tool_analysis_survey_complexity"), ("delegation_scope", "tool_analysis_survey_delegation_scope"),
    ("boilerplate", "tool_analysis_survey_boilerplate"), ("verify", "tool_quality_verify_refs"),
    ("term_conflicts", "official_term_conflicts"), ("interp_index", "official_interp_index"),
    ("amendment_content", "official_amendment_content"))})
BY_COMMAND["analysis.interp-vs-findings", "findings"] = ("runs", {"stage": "17_check,official_aliases,official_renames,official_term_conflicts,official_annex_refs"})
DIR_NAMES = {"out", "to", "dest", "out_root", "run_dir", "report", "summary", "tsv", "html", "broken_csv", "cache",
             "src", "plan_file", "reference", "questions", "lexicon", "glossary", "labels", "terms", "sanctions",
             "statutes", "snapshot", "vis_js", "config", "raw", "file", "lock", "holdout", "pin_laws", "db",
             "conversion", "units", "tree", "paths", "gold", "admrule", "ordinance", "ml"}


@dataclass
class Option:
    name: str
    flags: list[str]
    type: str = "string"
    required: bool = False
    default: object = None
    multiple: bool = False
    positional: bool = False
    help: str = ""
    help_ko: str = ""
    provider: str | None = None
    provider_args: dict = field(default_factory=dict)
    provider_where: str = ""
    free_text: bool = False
    free_text_kind: str = "none"
    choices: list | None = None
    accepts_file: bool = False

    def doc(self) -> dict:
        d = {"name": self.name, "flags": self.flags[:1], "aliases": self.flags[1:], "type": self.type,
             "required": self.required, "default": self.default, "multiple": self.multiple,
             "positional": self.positional, "help": self.help, "provider": self.provider,
             "provider_args": self.provider_args, "provider_where": self.provider_where,
             "free_text": self.free_text, "free_text_kind": self.free_text_kind, "choices": self.choices,
             "accepts_file": self.accepts_file}
        if self.help_ko:
            d["help_ko"] = self.help_ko
        return d


@dataclass
class Command:
    group: str
    name: str
    kind: str                       # stage | tool | native
    target: str                     # stage / tool id, or the pipeline name
    summary: str
    description: str = ""
    summary_ko: str = ""
    description_ko: str = ""
    examples: list[str] = field(default_factory=list)
    options: list[Option] = field(default_factory=list)
    resource_class: str = "cpu"
    secrets: list[str] = field(default_factory=list)

    @property
    def id(self) -> str:
        return f"{self.group}.{self.name}"

    def option(self, name: str) -> Option:
        for o in self.options:
            if o.name == name or o.flags[:1] == [name]:
                return o
        raise KeyError(f"{self.id} has no option {name!r}")

    def doc(self) -> dict:
        return {"id": self.id, "group": self.group, "name": self.name, "kind": self.kind, "target": self.target,
                "summary": self.summary, "summary_ko": self.summary_ko,
                "description": self.description, "description_ko": self.description_ko, "examples": self.examples,
                "resource_class": self.resource_class, "secrets": self.secrets,
                "options": [o.doc() for o in self.options]}


def flag_of(name: str) -> str:
    return "--" + name.replace("_", "-")


def english(text: str) -> tuple[str, str]:
    """(English, Korean) of a help text found in a script: Korean text is kept apart."""
    if text and HANGUL.search(text):
        if ENGLISH_RUN.search(text):
            return "", ""           # English with a Korean gloss: neither; helptext supplies both
        return "", text
    return text, ""


def decorate(cmd_id: str, o: Option, script_help: str = "", stage_id: str | None = None) -> Option:
    """Fill help and the way values are chosen."""
    en, ko = english(script_help)
    text = ((stage_id and helptext.STAGE_PARAM.get((stage_id, o.name))) or helptext.BY_COMMAND.get(cmd_id, {}).get(o.name)
            or en or helptext.BY_NAME.get(o.name) or "")
    o.help, o.help_ko = text or o.help, ko
    o.accepts_file = o.multiple and not o.positional and o.type in ("string", "path") and not o.choices
    if o.type == "boolean":
        o.provider, o.provider_where = "boolean", providers.PROVIDERS["boolean"].where
        return o
    if o.choices:
        o.provider, o.provider_where = "enum", "A fixed list of values of this command."
        return o
    spec = o.provider and (o.provider, o.provider_args) or BY_COMMAND.get((cmd_id, o.name)) or BY_NAME.get(o.name)
    if spec:
        o.provider, o.provider_args = spec[0], dict(spec[1])
        o.provider_where = providers.PROVIDERS[spec[0]].where
        return o
    o.free_text = True
    o.free_text_kind = ("number" if o.type in ("integer", "number") else "date" if o.name in ("at", "at2", "today", "since")
                        else "path" if o.type == "path" or o.name in DIR_NAMES else "text")
    o.provider_where = "Typed by the user: " + {"number": "a number.", "date": "a date, YYYY-MM-DD.",
                                                "path": "a file or directory path.", "text": "free text."}[o.free_text_kind]
    return o


_TYPES = {"int": "integer", "float": "number", "bool": "boolean", "path": "path", "str": "string"}


PARAMS_FILE_HELP = ("Read options from this JSON file: an object keyed by option name, the same keys as the params of a daemon job. "
                    "Flags given on the command line win over the file.")
PRINT_PARAMS_HELP = "Print the effective options as JSON, in the format of --params-file, and exit without running."
HOST_HELP = ("Run on the remote host with this alias (hosts.local.toml): with --job the job goes to its daemon over SSH, "
             "otherwise the command runs there and its output streams back. `local` is this computer. LAWLEAN_HOST is the default "
             "only for --job runs, never for a command that runs inline.")
COMMIT_HELP = "With --host: submit although this checkout and the host's differ in commit (both commits are shown otherwise)."
PRINT_RUN_ID_HELP = ("Write only the new run id to standard output and all progress and log text to standard error "
                     "(`RUN=$(lawlean-cli ... --print-run-id)` in a shell script); a failing command exits non-zero.")


def meta_options(cid: str, own: set[str], runs: bool = True) -> list[Option]:
    """Options of every command that read or write its options (--params-file, --print-params) and, for a command that makes
    a run, --print-run-id. They are no parameters of the stage: a params file may not name them."""
    flag = lambda n, f, h, t="boolean": Option(n, [f], t, help=h, provider="boolean", provider_where=providers.PROVIDERS["boolean"].where)  # noqa: E731
    out = [decorate(cid, Option("params_file", ["--params-file"], "path", help=PARAMS_FILE_HELP)),
           flag("print_params", "--print-params", PRINT_PARAMS_HELP)]
    if runs:
        out.append(flag("print_run_id", "--print-run-id", PRINT_RUN_ID_HELP))
        out.append(decorate(cid, Option("host", ["--host"], "string", help=HOST_HELP, provider="hosts")))
        out.append(flag("allow_commit_mismatch", "--allow-commit-mismatch", COMMIT_HELP))
    return [o for o in out if o.name not in own]


def tool_command(t: tools.Tool, specs: dict) -> Command:
    cid = f"{t.group}.{t.name}"
    cmd = Command(t.group, t.name, "tool", t.id, t.summary, t.description or t.summary, resource_class=t.resource_class,
                  secrets=list(t.secrets))
    for o in tools.tool_options(t, specs):
        flags = o["flags"][::-1] if o["flags"] else [o["dest"]]
        opt = Option(o["dest"], flags, _TYPES.get(o["type"], "string"), bool(o["required"]), o["default"],
                     bool(o["multiple"]), bool(o["positional"]), choices=o["choices"])
        cmd.options.append(decorate(cid, opt, o.get("help") or ""))
    own = {o.name for o in cmd.options}
    cmd.options.append(Option("job", ["--job"], "boolean", help="Queue the command on the daemon instead of running it here.",
                              provider="boolean", provider_where=providers.PROVIDERS["boolean"].where))
    if t.resource_class == "llm" and "yes" not in own:
        cmd.options.append(Option("yes", ["--yes"], "boolean", help="Confirm that the command calls a model and can cost money.",
                                  provider="boolean", provider_where=providers.PROVIDERS["boolean"].where))
    cmd.options += meta_options(cid, own)
    cmd.examples = [example(cmd)]
    return cmd


def stage_command(s: stages.Stage, group: str, name: str) -> Command:
    cid = f"{group}.{name}"
    ins = sorted({i.artifact for i in s.inputs if i.required})
    outs = sorted({o.artifact for o in s.outputs if not o.optional})
    desc = s.title + "."
    desc_ko = "{S}."
    if ins:
        desc_ko += " " + helptext.READS_KO.format(names=", ".join(f"`{x}`" for x in ins))
        desc += " Reads the outputs of earlier runs: " + ", ".join(f"`{x}`" for x in ins) + " (the current run of the producing stage unless --input-run names another)."
    if outs:
        desc += " Writes: " + ", ".join(f"`{x}`" for x in outs) + "."
        desc_ko += " " + helptext.WRITES_KO.format(names=", ".join(f"`{x}`" for x in outs))
    if s.resource_class == "llm":
        desc += " Calls a model and can cost money: it asks for confirmation (--yes)."
        desc_ko += " " + helptext.LLM_KO
    cmd = Command(group, name, "stage", s.id, s.title, desc, resource_class=s.resource_class, secrets=list(s.secrets))
    cmd.description_ko = desc_ko
    for pname, js in s.params.items():
        t = js.get("type")
        multiple = t == "array"
        item = js.get("items", {}) if multiple else js
        ty = {"integer": "integer", "number": "number", "boolean": "boolean"}.get(item.get("type"), "string")
        ch = item.get("enum") or js.get("enum")
        opt = Option(pname, [flag_of(pname)], ty, pname in s.required_params, js.get("default"), multiple, choices=ch)
        if pname == "from_run":
            opt.provider_args = {}
        cmd.options.append(decorate(cid, opt, js.get("description", ""), s.id))
    own = {o.name for o in cmd.options}
    common: list[Option] = []
    if s.inputs:
        arts = sorted({i.artifact for i in s.inputs})
        common.append(Option("input_run", ["--input-run"], "string", multiple=True, help=(
            "Use the outputs of this run as input instead of the current run of the producing stage. Repeat for several."),
            provider="runs", provider_args={"artifact": ",".join(arts)},
            provider_where=providers.PROVIDERS["runs"].where))
    if s.law_param is None and s.id in partial.SCOPED:
        common.append(decorate(cid, Option("law", ["--law"], "string", multiple=True,
                                           help="Restrict the run to this law (uid or title); repeat for several.")))
    if s.id in partial.SCOPED:
        common.append(Option("article", ["--article"], "string", multiple=True,
                             help="Restrict the run to these articles, as L<uid>.A<n>, or A<n> with one --law.",
                             free_text=True, free_text_kind="text",
                             provider_where="Typed by the user: article uids; the laws provider lists the laws."))
        common.append(decorate(cid, Option("base_run", ["--base-run"], "string", provider="runs",
                                           provider_args={"stage": s.id},
                                           help="Keep this run's records outside the scope (a partial run is merged into it).")))
    common.append(decorate(cid, Option("preset", ["--preset"], "string", provider="presets",
                                       provider_args={"stage": s.id}, help="Start from this saved parameter set.")))
    common.append(Option("job", ["--job"], "boolean", help="Queue the command on the daemon instead of running it here.",
                         provider="boolean", provider_where=providers.PROVIDERS["boolean"].where))
    if s.resource_class == "llm":
        common.append(Option("yes", ["--yes"], "boolean", help="Confirm that the command calls a model and can cost money.",
                             provider="boolean", provider_where=providers.PROVIDERS["boolean"].where))
    cmd.options += [o for o in common if o.name not in own]
    cmd.options += meta_options(cid, own)
    for o in cmd.options:
        if o.name == "law" and s.law_param is None:
            o.provider = "laws"
    cmd.examples = [example(cmd), example(cmd) + " --job"]
    return cmd


def example(cmd: Command) -> str:
    parts = ["lawlean-cli", cmd.group, cmd.name]
    for o in cmd.options:
        if o.required:
            val = f"<{o.name.upper()}>"
            parts += [val] if o.positional else [o.flags[0], val] if o.type != "boolean" else [o.flags[0]]
    return " ".join(parts)


def official_steps() -> list[str]:
    """Steps of `pipeline official`: the law.go.kr network and its reconcile with the reference graph, then every stage of
    the registry named `official_*` (the LG2 analyses of LAWGO_ANALYSES, in the order they are registered)."""
    return ["lawgo_build", "lawgo_reconcile", *[s.id for s in stages.STAGES if s.id.startswith("official_")]]


SKIP_MISSING = ("official",)          # pipelines whose step is skipped, with a message, when its input data is missing

PIPELINES = {
    "rules": ("Run every rule-based stage in order (no model calls)",
              ["01_enumerate", "01b_enumerate_ext:admrule", "01b_enumerate_ext:ordinance", "01b_enumerate_ext:precedent",
               "02a_alias_table", "02_build_graph", "02b_ext_graph:admrule", "02b_ext_graph:ordinance", "03_analyses",
               "03b_ext_analyses", "03c_open_texture", "03d_legal_checks", "03f_unit_cycles", "03g_implicit_terms",
               "06_conflicts"]),
    "llm": ("Run the per-article model stages in order (costs money)",
            ["04_llm_batch:classify", "04_llm_batch:refcheck", "04_llm_batch:ir", "04_llm_batch:lean",
             "04_llm_batch:holding"]),
    "official": ("Run every analysis of the official law.go.kr data whose inputs exist, in plan order (no model calls)",
                 official_steps()),
}


def pipeline_command(name: str) -> Command:
    summary, steps = PIPELINES[name]
    cmd = Command("pipeline", name, "native", f"pipeline.{name}", summary,
                  summary + ". Steps: " + ", ".join(f"`{x}`" for x in steps) + ". Each step is a stage run; its inputs are the runs made by the earlier steps (else the current runs), and each successful step becomes current.")
    cmd.description_ko = "{S}. " + helptext.STEPS_KO.format(names=", ".join(f"`{x}`" for x in steps))
    if name in SKIP_MISSING:
        cmd.description += " A step whose input data is missing is skipped with a plain message; the others still run."
        cmd.description_ko += " " + helptext.SKIP_KO
    cid = cmd.id
    cmd.options = [
        decorate(cid, Option("from_stage", ["--from-stage"], "string", help="Start at this step; earlier steps are skipped.", choices=[x for x in steps])),
    ]
    if name == "llm":
        cmd.options.append(Option("yes", ["--yes"], "boolean", help="Confirm that the steps call a model and can cost money.",
                                  provider="boolean", provider_where=providers.PROVIDERS["boolean"].where))
        cmd.resource_class = "llm"
    cmd.options += meta_options(cid, {o.name for o in cmd.options}, runs=False)
    cmd.examples = [example(cmd)]
    return cmd


def add_korean(cmd: Command) -> None:
    """Korean summary, description and option help from helptext (the text of a script's own Korean help is kept)."""
    cmd.summary_ko = helptext.SUMMARY_KO.get(cmd.id, "")
    cmd.summary, cmd.description = code(cmd.summary), code(cmd.description)
    cmd.description_ko = (helptext.DESC_KO.get(cmd.id) or cmd.description_ko.replace("{S}", cmd.summary_ko)
                          or (cmd.summary_ko if cmd.description else ""))
    cmd.summary_ko, cmd.description_ko = code(cmd.summary_ko), code(cmd.description_ko)
    for o in cmd.options:
        o.help_ko = o.help_ko or helptext.KO.get(o.help, "")
        o.help, o.help_ko = code(o.help), code(o.help_ko)


def build() -> list[Command]:
    specs = tools.load_specs()
    out: list[Command] = []
    for sid, (g, n) in STAGE_COMMANDS.items():
        out.append(stage_command(stages.get(sid), g, n))
    out += [tool_command(t, specs) for t in tools.TOOLS]
    out += [pipeline_command(n) for n in PIPELINES]
    ids = [c.id for c in out]
    assert len(ids) == len(set(ids)), "duplicate command ids"
    for c in out:
        add_korean(c)
    return sorted(out, key=lambda c: (list(GROUPS).index(c.group), c.name))


_built: list[Command] | None = None


def commands() -> list[Command]:
    global _built
    if _built is None:
        _built = build()
    return _built


def find(group: str, name: str) -> Command:
    for c in commands():
        if c.group == group and c.name == name:
            return c
    raise KeyError(f"unknown command {group} {name} (see `lawlean-cli schema`)")


def document() -> dict:
    """The JSON of `lawlean-cli schema --json`. Contains no live values."""
    return {"schema": SCHEMA,
            "groups": [{"name": g, "summary": s, "summary_ko": helptext.GROUP_KO.get(g, "")} for g, s in GROUPS.items()],
            "providers": [{"name": p.name, "where": p.where} for p in sorted(providers.PROVIDERS.values(), key=lambda p: p.name)],
            "commands": [{**c.doc(), "env": envvars.for_command(c)} for c in commands()],
            "env": envvars.document(commands())}
