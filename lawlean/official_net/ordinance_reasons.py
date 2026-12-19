# SPDX-License-Identifier: Apache-2.0
"""Amendment reasons of ordinances (LAWGO_ANALYSES H1): a corpus of `제개정이유내용` and a rule-based classification.

The cached ordinance bodies (ordin/<shard>/<serial>.json) hold `제개정이유.제개정이유내용`, a text or a list of paragraph
lists. The rules are in vocab/ordinance_reason_rules.tsv (id, class, pattern, source, example, note): the first rule that
matches gives the class, every matching rule id is kept. Only a part of the ordinance bodies is collected, so the run
reports how many bodies it read and how many of the listed ordinances that is. The classes are a reading of the wording,
not a legal finding; judgement stays with a person or a later LLM job.
"""
from __future__ import annotations

import csv
import hashlib
import html
import re
from collections import Counter, defaultdict
from pathlib import Path

from lawlean.platform import view

from .article_dates import C, Scope, bar, emit
from .common import Board, Cache, MissingData, Result

RULES = Path(__file__).resolve().parents[2] / "vocab" / "ordinance_reason_rules.tsv"
RE_CITED = re.compile(r"[「『]([^」』]{2,60})[」』]")
RE_ORDINANCE_NAME = re.compile(r"조례(?:\s*시행규칙)?$|자치법규$|^[가-힣]{2,}(?:특별시|광역시|특별자치시|특별자치도|도|시|군|구)\s[^「」]*(?:조례|규칙)$")
RE_STATUTE_NAME = re.compile(r"(?:법|법률|법령|령|규칙)$")
NO_REASON, UNCLASSIFIED = "no_reason", "unclassified"
LABELS = {
    "follows_statute": ("the reason names a higher law or a statute change", "상위법이나 법령의 개정을 밝힌 이유"),
    "central_guidance": ("a central body's recommendation, a model ordinance or a deregulation drive",
                         "중앙기관의 권고·표준안이나 규제 개선"),
    "follows_other_ordinance": ("another ordinance changed", "다른 자치법규의 개정에 따른 변경"),
    "statute_basis": ("a statute is named as the basis, no sign of its change", "근거 법령만 밝히고 개정 표시는 없음"),
    "ordinance_basis": ("an ordinance is named as the basis, no sign of its change", "근거 조례만 밝히고 개정 표시는 없음"),
    "organization_change": ("the government's own organisation or names changed", "기구·부서 명칭 변경"),
    "wording_cleanup": ("wording, numbering or format only", "자구·용어 정비"),
    "own_policy": ("purpose words of a local policy, no higher law named", "상위법 언급 없는 자체 정책"),
    UNCLASSIFIED: ("a reason that no rule matches", "어느 규칙에도 해당하지 않는 이유"),
    NO_REASON: ("the body has no reason text", "이유 내용이 없음"),
}
CLASSES = dict(LABELS)


def load_rules(path: Path = RULES) -> list[dict]:
    with path.open(encoding="utf-8", newline="") as fh:
        rules = list(csv.DictReader(fh, delimiter="\t"))
    for r in rules:
        r["re"] = re.compile(r["pattern"])
    return rules


def flat(node) -> str:
    """The reason text: a string, or a list (of lists) of paragraphs."""
    if isinstance(node, str):
        return node
    if isinstance(node, (list, tuple)):
        return " ".join(x for x in (flat(v) for v in node) if x)
    if isinstance(node, dict):
        return " ".join(x for x in (flat(v) for v in node.values()) if x)
    return ""


def basis_of(cited: list[str]) -> str:
    """What the cited names are: `statute`, `ordinance`, `both` or `none` (a guide or an unknown name is not counted)."""
    ordin = any(RE_ORDINANCE_NAME.search(c.strip()) for c in cited)
    statute = any(RE_STATUTE_NAME.search(c.strip()) and not RE_ORDINANCE_NAME.search(c.strip()) for c in cited)
    return "both" if ordin and statute else "ordinance" if ordin else "statute" if statute else "none"


def classify(text: str, rules: list[dict]) -> tuple[str, list[str]]:
    text = re.sub(r"\s+", " ", html.unescape(text)).strip()
    if not text:
        return NO_REASON, []
    hits = [r for r in rules if r["re"].search(text)]
    cls = hits[0]["class"] if hits else UNCLASSIFIED
    basis = basis_of(sorted(set(RE_CITED.findall(text))))
    if basis == "ordinance":              # the cited basis is an ordinance, not a statute: the class says so
        cls = {"follows_statute": "follows_other_ordinance", "statute_basis": "ordinance_basis"}.get(cls, cls)
    return cls, [r["id"] for r in hits]


def share(n: int, total: int) -> float:
    return round(n / total, 4) if total else 0.0


def ordinance_reasons(a, cache: Cache, board: Board, dest: Path) -> None:
    scope = Scope(a.laws)
    rules = load_rules()
    board.step("ordinList")
    listed = {}
    try:
        for d in cache.list_docs("ordinList", board=board):
            if d.get("자치법규일련번호"):
                listed[str(d["자치법규일련번호"])] = d
    except MissingData:
        listed = {}
    bodies = cache.files("ordin", "**/*.json")
    if not bodies:
        raise MissingData(f"no cached ordin bodies in {cache.root}")
    board.step("ordin", len(bodies))
    rows, corpus = [], []
    stats: Counter = Counter()
    gov: dict[str, Counter] = defaultdict(Counter)
    by_year: dict[str, Counter] = defaultdict(Counter)
    for i, path in enumerate(bodies):
        board.tick(i + 1, len(bodies))
        doc = cache.load(path)
        service = (doc or {}).get("LawService") if isinstance(doc, dict) else None
        info = (service or {}).get("자치법규기본정보") if isinstance(service, dict) else None
        if not isinstance(info, dict):
            continue
        serial = str(info.get("자치법규일련번호") or path.stem)
        title, oid = str(info.get("자치법규명", "")), str(info.get("자치법규ID", ""))
        text = html.unescape(flat((service.get("제개정이유") or {}).get("제개정이유내용") if isinstance(service.get("제개정이유"), dict)
                    else service.get("제개정이유")))
        cited = sorted(set(RE_CITED.findall(text)))
        if not scope.has(serial, oid, title, *cited):
            continue
        stats["bodies"] += 1
        cls, matched = classify(text, rules)
        government = str(info.get("지자체기관명") or (listed.get(serial) or {}).get("지자체기관명") or "")
        kind, date = str(info.get("제개정정보", "")), str(info.get("공포일자", ""))
        row = {"serial": serial, "ordinance": "O" + oid if oid else "", "title": title, "government": government,
               "kind": kind, "promulgated": date, "class": cls, "rules": matched, "basis": basis_of(cited), "cited_laws": cited[:8],
               "reason": re.sub(r"\s+", " ", text).strip()[:600]}
        corpus.append({**row, "reason": re.sub(r"\s+", " ", text).strip()})
        stats["with_reason"] += cls != NO_REASON
        stats[cls] += 1
        gov[government or "(none)"][cls] += 1
        by_year[date[:4] or "(none)"][cls] += 1
        if cls != NO_REASON:
            rows.append(row)
        board.peek(rows, {k: v for k, v in stats.items() if k in CLASSES})
    order = {c: n for n, c in enumerate(CLASSES)}
    rows.sort(key=lambda r: (order[r["class"]], r["government"], r["serial"]))
    follow = ("follows_statute", "statute_basis")
    gov_rows = sorted(({"government": g, "with_reason": sum(c[k] for k in c if k != NO_REASON),
                        **{k: c[k] for k in CLASSES if k != NO_REASON},
                        "share_follows_statute": share(c["follows_statute"], sum(c[k] for k in c if k != NO_REASON))}
                       for g, c in gov.items()), key=lambda r: (-r["with_reason"], r["government"]))
    year_rows = [{"year": y, "with_reason": sum(c[k] for k in c if k != NO_REASON),
                  **{k: c[k] for k in CLASSES if k != NO_REASON}} for y, c in sorted(by_year.items())]
    rule_rows = [{k: r[k] for k in ("id", "class", "pattern", "source", "example", "note")}
                 | {"matched": sum(1 for x in corpus if r["id"] in x["rules"]),
                    "first": sum(1 for x in corpus if x["rules"] and x["rules"][0] == r["id"])} for r in rules]
    rules_sha = hashlib.sha256(RULES.read_bytes()).hexdigest()
    listed_n = len(listed)
    coverage = {"ordinances_listed": listed_n, "bodies_read": stats["bodies"],
                "share_of_listed": share(stats["bodies"], listed_n) if listed_n else None,
                "bodies_with_reason": stats["with_reason"], "rules_sha256": rules_sha, "complete": False}
    res = Result("official_ordinance_reasons", "Amendment reasons of ordinances", "자치법규 제개정 이유", CLASSES, a)
    res.step("rules", "Pinned classification rules (vocab/ordinance_reason_rules.tsv)", "고정된 분류 규칙", rule_rows,
             {"rules": len(rules), "rules_sha256": rules_sha[:12]})
    res.step("corpus", "Reasons read from the cached ordinance bodies", "저장된 자치법규 본문에서 읽은 이유", corpus,
             {"bodies": stats["bodies"], "with_reason": stats["with_reason"]})
    res.step("classify", "Class per reason", "이유별 분류", rows, {k: stats[k] for k in CLASSES if stats[k]})
    res.step("per_government", "Classes per government", "지자체별 분류", gov_rows, {"governments": len(gov_rows)})
    emit(res, a, dest, cache, rows,
         [C("serial", "Ordinance", "text", "자치법규"), C("title", "Title", "text", "자치법규명"),
          C("government", "Government", "text", "지자체"), C("kind", "Kind", "text", "제개정"),
          C("promulgated", "Promulgated", "text", "공포일자"), C("class", "Class", "text", "분류"),
          C("basis", "Cited basis", "text", "인용 근거"), C("rules", "Rules", "text", "규칙"), C("reason", "Reason", "text", "이유")],
         {"coverage.ordinances_listed": listed_n, "coverage.bodies_read": stats["bodies"],
          "coverage.bodies_with_reason": stats["with_reason"], "rules": len(rules), "governments": len(gov_rows),
          "share_follows_statute": share(stats["follows_statute"], stats["with_reason"]),
          "share_statute_related": share(sum(stats[k] for k in follow), stats["with_reason"])},
         ["Reasons: `제개정이유.제개정이유내용` of the cached ordin bodies (a text, or paragraph lists joined by a space).",
          "Rules: vocab/ordinance_reason_rules.tsv (sha256 in summary.json), regular expressions tried in file order;",
          "  the first match gives the class, all matching ids are kept in `rules`. Each rule has a source and an example.",
          "  The patterns are a reading of the wording, not a legal standard: `follows_statute` means the reason says so,",
          "  not that the ordinance is required to follow it. A reason can match several rules; look at `rules`.",
          "  `basis` tells what the 「」/『』 names are: a statute (ends in 법, 령, 규칙), an ordinance (ends in 조례) or both; when only",
          "  ordinances are cited, `follows_statute` becomes `follows_other_ordinance` and `statute_basis` becomes `ordinance_basis`.",
          "`--laws` here selects ordinances by serial, ID, title or by a 「statute」 named in the reason.",
          "corpus.jsonl (step `corpus`): the full reason text of every body read; governments.jsonl, years.jsonl: classes per",
          "  government and per year of promulgation; rules.jsonl: the rule table with how often each rule matched.",
          "**The input is partial.** Only the ordinance bodies collected so far are read"
          + (f" ({stats['bodies']:,} of {listed_n:,} listed ordinances)" if listed_n else "")
          + "; ordinance histories are not collected, so a reason belongs to the version in hand. Completeness is not claimed."],
         {"coverage": coverage, "rules_file": RULES.name, "rules_sha256": rules_sha},
         chart={"title": "Reasons by class", "title_ko": "분류별 이유 수",
                "points": [[k, stats[k]] for k in CLASSES if stats[k]]},
         extra={"governments": gov_rows, "years": year_rows, "rules": rule_rows},
         charts=[bar("by_year", "Reasons per year by class", "연도별 분류", [[r["year"], r["with_reason"]] for r in year_rows],
                     "line", "with reason")], scope=scope)
