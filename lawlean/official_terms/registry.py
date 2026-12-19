# SPDX-License-Identifier: Apache-2.0
"""The stages of this package: registry entries, artifacts, commands and why a pipeline step cannot run.

lawlean/platform/stages.py calls `stages(Stage, In, Out)`; the registry order is the order of `pipeline official`.
Parameters are those of lawlean.official_net.registry.
"""
from __future__ import annotations

from pathlib import Path

from lawlean.official_net.registry import PARAMS

FILES = ("rows.jsonl", "summary.json", "README.md", "snapshot.jsonl", "sample.jsonl", "steps/")
L01, L02 = "01_enumerate", "02_build_graph"
COMMON = ("laws", "sample")

# stage id -> (title, script, command, needed cache targets, graph artifacts, needs units)
ITEMS = {
    "official_term_scope": ("Defined terms used outside the scope of their definition", "official_terms_scope.py",
                            "official-term-scope", ("lstrmRltJo",), ("terms",), True),
    "official_term_translations": ("English renderings of the same legal term", "official_terms_translations.py",
                                   "official-term-translations", ("elaw", "elawList"), ("terms",), False),
    "official_parallel_articles": ("Korean-English parallel articles and glossary candidates",
                                   "official_terms_parallel.py", "official-parallel-articles", ("elaw", "elawList"), (), True),
}
DOC = {
    "official_term_scope": ("Official term-to-article links that fall outside the reach of the law's own definition (이 법·이 장·이 조), by scope kind.",
                            "공식 용어-조문 연결 중 법령 자체의 정의 범위(이 법·이 장·이 조) 밖에 있는 것, 범위 유형별."),
    "official_term_translations": ("Korean legal terms that English versions render in more than one way.",
                                   "영문본마다 영어 표기가 다른 한글 법령용어."),
    "official_parallel_articles": ("Korean and English articles paired by article uid, the alignment rate, and glossary candidates for naming.",
                                   "조문 uid로 짝지은 한영 조문, 대응률, 명명을 위한 용어집 후보."),
}
SUMMARY_KO = {
    "analysis.official-term-scope": "정의 범위 밖에서 쓰인 정의어(공식 용어-조문 연결 대비)",
    "analysis.official-term-translations": "같은 법령용어의 영문본 간 번역 차이",
    "analysis.official-parallel-articles": "한영 대응 조문, 대응률, 명명용 용어집 후보",
}
ART = {sid: FILES for sid in ITEMS}
ARTIFACT_DOC = dict(DOC)
STAGE_COMMANDS = {sid: ("analysis", x[2]) for sid, x in ITEMS.items()}


def stages(Stage, In, Out) -> list:
    out = []
    for sid, (title, script, _, _, graph, units) in ITEMS.items():
        inputs = [In("laws", L01), *([In("units", L01)] if units else []), *[In(g, L02) for g in graph]]
        args = ["--units", "{work_dir}", "--cache", "{data_dir}/collection/lawgo-api", "--dest", "{work_dir}",
                "--runs", "{runs_dir}", "--plain", *(["--graph", "{work_dir}"] if graph else [])]
        for p in ("snapshot", *COMMON):
            args += ["--" + p.replace("_", "-"), "{param:%s}" % p]
        out.append(Stage(sid, title, script, args, inputs=inputs, outputs=[Out(sid), Out("view", optional=True)],
                         params={p: PARAMS[p] for p in ("snapshot", *COMMON)}))
    return out


def skip_reason(cfg, sid: str, params: dict) -> str | None:
    """Why a step of `pipeline official` cannot run now (the collected data it reads is not there)."""
    if sid not in ITEMS:
        return None
    cache = Path(cfg.data, "collection", "lawgo-api")
    missing = [t for t in ITEMS[sid][3] if not any((cache / t).glob("*.json"))]
    return "not collected: " + ", ".join(missing) if missing else None
