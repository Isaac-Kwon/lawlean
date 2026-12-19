# SPDX-License-Identifier: Apache-2.0
"""The stages of this package: registry entries, artifacts, commands and why a pipeline step cannot run.

lawlean/platform/stages.py calls `stages(Stage, In, Out)`; the stages are named official_* and so also run in `pipeline official`.
"""
from __future__ import annotations

from pathlib import Path

from lawlean.official_net.registry import FILES, PARAMS as _NET_PARAMS

L01, L01B = "01_enumerate", "01b_enumerate_ext"

# stage id -> (title, script, command, cache targets it reads, corpora whose 01b tables it reads, extra parameters)
ITEMS = {
    "official_local_review_deadline": ("Review deadlines of administrative rules", "official_local_review_deadline.py",
                                       "official-review-deadline", (), ("admrule",), ("date",)),
    "official_local_ordinance_basis": ("Ordinance articles without a statutory basis", "official_local_ordinance_basis.py",
                                       "official-ordinance-basis", ("lnkLsOrdJo",), ("ordinance",), ()),
    "official_local_standard_deviation": ("Deviation from the standard ordinance", "official_local_standard_deviation.py",
                                          "official-ordinance-deviation", (), ("ordinance",), ()),
}
CORPORA = {"official_local_review_deadline": ("admrule-kr",), "official_local_ordinance_basis": ("ordinance-kr",),
           "official_local_standard_deviation": ("ordinance-kr",)}
COMMON = ("laws", "sample")
DOC = {
    "official_local_review_deadline": ("Review clause (rolling or fixed) of each administrative rule, deadlines passed without a later issue, rules with no clause.",
                                       "행정규칙별 재검토기한 조항(주기형·고정형), 기한이 지나도 새 발령이 없는 규칙, 조항이 없는 규칙."),
    "official_local_ordinance_basis": ("Ordinance articles with duty or penalty wording and no statute linked or named (지방자치법 제28조 단서).",
                                       "의무·벌칙 문구가 있으나 연결되거나 인용된 법령이 없는 조례 조문(지방자치법 제28조 단서)."),
    "official_local_standard_deviation": ("Numbers of same-name ordinances compared across governments; values far from the majority.",
                                          "같은 이름 조례의 숫자를 지자체 간 비교해 다수 값에서 먼 값을 냄."),
}
PARAMS = {
    "date": _NET_PARAMS["date"],
    "laws": {"type": "array", "items": {"type": "string"}, "description": "Restrict to these rules or ordinances (uid or title)."},
    "sample": {"type": "integer", "minimum": 0,
               "description": "Seeded rows per class written to sample.jsonl for hand judgement (default 30; 0: none)."},
    "snapshot": _NET_PARAMS["snapshot"],
}
ART = {sid: FILES for sid in ITEMS}
ARTIFACT_DOC = dict(DOC)
STAGE_COMMANDS = {sid: ("analysis", x[2]) for sid, x in ITEMS.items()}


def stages(Stage, In, Out) -> list:
    out = []
    for sid, (title, script, _, _, corpora, params) in ITEMS.items():
        inputs = [In("laws", L01), *[In(f"{k}_{c}", L01B) for c in corpora for k in ("docs", "units")]]
        args = ["--units", "{work_dir}", "--cache", "{data_dir}/collection/lawgo-api", "--dest", "{work_dir}",
                "--runs", "{runs_dir}", "--plain"]
        for p in (*params, "snapshot", *COMMON):
            args += ["--" + p.replace("_", "-"), "{param:%s}" % p]
        out.append(Stage(sid, title, script, args, inputs=inputs, outputs=[Out(sid), Out("view", optional=True)],
                         params={p: PARAMS[p] for p in (*params, "snapshot", *COMMON)}, corpora=CORPORA.get(sid, ())))
    return out


def skip_reason(cfg, sid: str, params: dict) -> str | None:
    """Why a step of `pipeline official` cannot run now (the collected data or the pinned corpus it reads is not there)."""
    if sid not in ITEMS:
        return None
    cache = Path(cfg.data, "collection", "lawgo-api")
    missing = [t for t in ITEMS[sid][3] if not any((cache / t).rglob("*.json"))]
    if missing:
        return "not collected: " + ", ".join(missing)
    for corpus in CORPORA.get(sid, ()):
        if not Path(cfg.data, corpus).is_dir():
            return f"no {corpus} checkout in the data directory"
    return None
