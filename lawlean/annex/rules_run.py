# SPDX-License-Identifier: Apache-2.0
"""The annex_rules stage: the general rules and remarks of every annex read by `rules.parse_annex`."""
from __future__ import annotations

from collections import Counter
from pathlib import Path

from lawlean.official_net.article_dates import C, Scope, emit
from lawlean.official_net.common import Board, Cache, Result
from lawlean.platform import atomicio

from . import rules, rules_forms, rules_model, rules_reach
from .build import CALC, TABLES_FILE, TEXT_FILE, locate_input, read_records, unused

RULES_FILE = "annex_rules.jsonl"
CHECKS_FILE = "model_checks.jsonl"
CONTROLS_FILE = "model_controls.jsonl"
CLASSES = {"full": ("every sentence read", "모든 문장을 읽음"),
           "partial": ("some sentences read", "일부 문장을 읽음"),
           "none": ("no sentence read", "읽은 문장 없음"),
           "empty": ("headings only", "제목만 있음")}
TITLES = (("fine", "과태료"), ("surcharge", "과징금"), ("sanction", "처분"), ("fee", "수수료|사용료|점용료|요금"))


def title_class(title: str) -> str:
    import re
    for name, pattern in TITLES:
        if re.search(pattern, title):
            return name
    return "other_calculation" if CALC.search(title) else "other"


def annex_rules(a, cache: Cache, board: Board, dest: Path) -> None:
    unused(dest, RULES_FILE)
    dirs = [p if (p := Path(x)).is_dir() else Path(a.runs) / x for x in a.reading or []]
    readings = rules_model.Readings(dirs)
    log: list[dict] = []
    scope = Scope(a.laws)
    source = locate_input(a, TABLES_FILE, a.tables)
    texts = locate_input(a, TEXT_FILE, a.text)
    a.extra_inputs = [Path(p).as_posix() for p in (source, texts, *readings.files)]
    rows: list[dict] = []
    stats: Counter = Counter()
    board.step("annexes")
    wanted = {r["id"] for r in map(rules.prose_only, read_records(source)) if r.get("general_rules") or r.get("notes")}
    blocks = {r["id"]: r.get("blocks") for r in read_records(texts) if r["id"] in wanted}

    def records():
        for i, r in enumerate(map(rules.prose_only, read_records(source))):
            if r["id"] not in wanted or not scope.has(r["law_uid"], r["law_uid"][1:], r["law"]):
                continue
            cls = title_class(r["title"])
            got = rules.parse_annex(r, blocks.get(r["id"]))
            status = rules.status_of(got["segments"])
            stats[f"annexes_by_patterns.{cls}.{status}"] += 1
            if readings.entries:
                rules_model.merge(r["id"], got, readings, stats, log)
                status = rules.status_of(got["segments"])
            stats["sentences.floor_or_cap_word_not_read"] += rules.mark_limits(got["segments"], got["rules"])
            rules_model.check_patterns(r["id"], got, stats, log)
            for step in (rules_forms.hold, rules_forms.drop_case_windows, rules_forms.drop_set_aside_refs,
                         rules_forms.resolve_pointers, rules_forms.trim_conditions, rules_forms.hold_items,
                         rules_forms.drop_extra_ceilings, rules_forms.drop_read_leads,
                         rules_forms.take_lead_modality, rules_forms.mend_forms,
                         rules_forms.hold_arrears, rules_forms.link_ceilings,
                         rules_forms.say_how, rules_forms.hold_apart, rules_forms.one_reading,
                         rules_forms.ordered_reductions, rules_forms.two_measures, rules_forms.type_items):
                step(r["id"], got, stats, log)
            rules_forms.attach(r["id"], got, r, blocks.get(r["id"]), stats, log)
            rules_reach.reach(r["id"], got, r, stats, log)
            status = rules.status_of(got["segments"])
            for n, rule in enumerate(got["rules"]):
                if rule["origin"] == "model":        # a model record never states a table rule of the effect language
                    continue
                rule["slot"] = rules.slot_term(rule, n)
                stats["rules.with_slot_term"] += rule["slot"] is not None
            for rule in got["rules"]:
                stats[f"rules.{rule['kind']}"] += 1
            count = Counter(s["status"] for s in got["segments"])
            stats[f"annexes.{cls}.{status}"] += 1
            stats["annexes"] += 1
            stats["annexes.with_rules"] += bool(got["rules"])
            for s, n in count.items():
                stats[f"sentences.{cls}.{s}"] += n
                stats[f"sentences.{s}"] += n
            rows.append({"class": status, "id": r["id"], "law": r["law"], "title": r["title"], "title_class": cls,
                         "rules": len(got["rules"]), **{k: count[k] for k in ("full", "partial", "none", "ground")}})
            board.tick(i + 1)
            yield {**{k: r[k] for k in ("id", "law_uid", "law", "level", "mst", "title")}, "title_class": cls,
                   "status": status, **got}

    Path(dest).mkdir(parents=True, exist_ok=True)
    atomicio.write_jsonl(Path(dest) / RULES_FILE, records())
    controls = rules_model.compare_controls(readings)
    atomicio.write_jsonl(Path(dest) / CHECKS_FILE, log)
    atomicio.write_jsonl(Path(dest) / CONTROLS_FILE, controls)
    if readings.entries:
        stats["model.readings.sentences"] = len(readings.entries)
        stats["model.readings.used"] = len(readings.used)
        stats["model.controls.sentences"] = len(controls)
        stats["model.controls.pattern_records"] = sum(c["pattern"] for c in controls)
        stats["model.controls.model_records"] = sum(c["model"] for c in controls)
        stats["model.controls.equal_records"] = sum(c["equal"] for c in controls)
    res = Result("annex_rules", "General rules of the annexes", "별표의 일반기준·비고 규칙", CLASSES, a, scope)
    res.step("parse", "Cut list items and sentences; match whole clauses against fixed patterns",
             "목록 항목과 문장을 나누고 절 전체를 정해진 패턴과 맞춤", [], dict(Counter(r["class"] for r in rows)))
    emit(res, a, dest, cache, rows,
         [C("law", "Law", "text", "법령"), C("title", "Annex", "text", "별표"), C("class", "Class", "text", "분류"),
          C("rules", "Rules", "int", "규칙"), C("full", "Full", "int", "전부 읽음"), C("none", "Unread", "int", "못 읽음")],
         {k: v for k, v in sorted(stats.items()) if v},
         ["A sentence is `full` only when every clause of it matched a pattern; anything left over is in `unparsed`.",
          "A `ground` is a listed item under a full sentence that announces it: quoted text, not interpreted.",
          "No model is called and nothing is inferred from context beyond what the record names (applies_to, limit).",
          "With --reading, records with origin `model` come from a finished model reading of the sentences the patterns "
          "did not read in full: parameters are read again from the Korean words and checks refuse or mark them partial "
          "(model_checks.jsonl, model_controls.jsonl).",
          "`slot` holds a table rule of the effect language where the record maps directly, else null.",
          "Records are review candidates to check against the source, not legal conclusions."],
         {"inputs": a.extra_inputs}, scope=scope)
