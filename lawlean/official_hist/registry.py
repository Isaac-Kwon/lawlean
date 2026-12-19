# SPDX-License-Identifier: Apache-2.0
"""The stages of this package: registry entries, artifacts, commands and why a pipeline step cannot run.

lawlean/platform/stages.py calls `stages(Stage, In, Out)`; the stage ids start with `official_`, so `pipeline official` runs them
after the stages of lawlean.official_net.
"""
from __future__ import annotations

from pathlib import Path

FILES = ("rows.jsonl", "summary.json", "README.md", "snapshot.jsonl", "steps/")
L01 = "01_enumerate"

# stage id -> (title, script, command, needed cache targets, extra parameters)
ITEMS = {
    "official_constitutional": ("Constitutional decisions cited by amendments", "official_hist_constitutional.py",
                                "official-constitutional", ("eflawList", "eflaw"), ("laws", "sample", "workers")),
    "official_delegation_lag": ("Delegated legislation lag", "official_hist_delegation_lag.py", "official-delegation-lag",
                                ("eflawList", "eflaw", "lsDelegated"), ("date", "laws", "sample", "workers")),
    "official_history_stats": ("Amendment history statistics from every version", "official_hist_stats.py",
                               "official-history-stats", ("eflawList", "eflaw"), ("date", "laws", "sample", "workers")),
    "official_oldnew_agreement": ("Our history diff against the official old/new tables", "official_hist_oldnew.py",
                                  "official-oldnew-agreement", ("oldAndNew",), ("laws", "sample", "workers")),
}
EXTRA_ARGS = {"official_oldnew_agreement": ["--legalize", "{data_dir}/legalize-kr"]}
CORPORA = {"official_oldnew_agreement": ("legalize-kr",)}
SUMMARY_KO = {
    "official_constitutional": "개정이 인용한 헌법불합치·위헌 결정과 결정에서 공포까지의 기간",
    "official_delegation_lag": "위임 조문이 생기거나 바뀐 뒤 하위 규정이 마련되기까지의 기간",
    "official_history_stats": "모든 버전의 개정 이력 통계(조문 생존, 제정 직후 개정, 벌칙 변경, 복잡도)",
    "official_oldnew_agreement": "우리 이력 차이와 법제처 신구조문 대비표의 일치도",
}
DOC = {
    "official_constitutional": ("Constitutional Court decisions (헌법불합치, 위헌) that amendments cite, with case numbers, lag and deadlines.",
                                "개정이 인용한 헌법재판소 결정(헌법불합치, 위헌)과 사건번호, 기간, 시한."),
    "official_delegation_lag": ("Delegation clauses added or changed in a statute, and when the decree or rule article followed.",
                                "법률에 위임 문구가 생기거나 바뀐 때와 시행령·시행규칙 조문이 마련된 때의 간격."),
    "official_history_stats": ("Article survival, quick fixes after 제정 or 전부개정, penalty changes and complexity over all versions.",
                               "모든 버전의 조문 생존, 제정·전부개정 직후 개정, 벌칙 변경, 복잡도."),
    "official_oldnew_agreement": ("Articles our git diff changes against the articles the official old/new table shows, per law.",
                                  "우리 git 차이가 바꾼 조문과 신구조문 대비표의 조문을 법령별로 비교."),
}
PARAMS = {
    "date": {"type": "string", "pattern": "^[0-9]{8}$",
             "description": "Reference date, YYYYMMDD; default: the corpus pin date."},
    "snapshot": {"type": "string",
                 "description": "Read only the cache files an earlier run recorded (run id, directory or file)."},
    "laws": {"type": "array", "items": {"type": "string"},
             "description": "Restrict to these laws (uid, law id or title)."},
    "sample": {"type": "integer", "minimum": 0,
               "description": "Rows of every class written to sample.jsonl for hand judgement (default 30; 0 = none)."},
    "workers": {"type": "integer", "minimum": 0,
                "description": "Processes that read the cached bodies (0 = the smaller of 8 and the CPU count, 1 = one process). The result is identical for any value."},
}
ART = {sid: FILES for sid in ITEMS}
ARTIFACT_DOC = dict(DOC)
STAGE_COMMANDS = {sid: ("analysis", x[2]) for sid, x in ITEMS.items()}


def stages(Stage, In, Out) -> list:
    out = []
    for sid, (title, script, _, _, params) in ITEMS.items():
        inputs = [In("laws", L01)]
        args = ["--units", "{work_dir}", "--cache", "{data_dir}/collection/lawgo-api", "--dest", "{work_dir}",
                "--runs", "{runs_dir}", "--plain", *EXTRA_ARGS.get(sid, [])]
        for p in (*params, "snapshot"):
            args += ["--" + p.replace("_", "-"), "{param:%s}" % p]
        out.append(Stage(sid, title, script, args, inputs=inputs, outputs=[Out(sid), Out("view", optional=True)],
                         params={p: PARAMS[p] for p in (*params, "snapshot")}, corpora=CORPORA.get(sid, ())))
    return out


def skip_reason(cfg, sid: str, params: dict) -> str | None:
    """Why a step of `pipeline official` cannot run now (the collected data it reads is not there)."""
    if sid not in ITEMS:
        return None
    cache = Path(cfg.data, "collection", "lawgo-api")
    missing = [t for t in ITEMS[sid][3] if not any((cache / t).rglob("*.json"))]
    if missing:
        return "not collected: " + ", ".join(missing)
    if sid == "official_oldnew_agreement" and not Path(cfg.data, "legalize-kr").is_dir():
        return "no legalize-kr checkout in the data directory"
    return None
