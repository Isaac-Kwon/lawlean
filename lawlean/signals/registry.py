# SPDX-License-Identifier: Apache-2.0
"""Stages, command names, parameters and help texts of the outside-validation analyses (N8, E4). The registry, the CLI and the
parity table read this module; adding an item is one entry here."""
from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path


@dataclass(frozen=True)
class Item:
    stage: str                      # stage id; `official_*` joins `pipeline official`
    command: str                    # lawlean-cli analysis <command>
    name: str                       # value of --item of scripts/signals_check.py
    module: str
    func: str
    title: str
    summary_ko: str
    params: tuple[str, ...]         # parameters besides the common ones
    graph: tuple[tuple[str, str, bool], ...]    # (artifact, producing stage, required)


L01 = "01_enumerate"
LAWS = (("laws", L01, True), ("units", L01, True))
COMMON = ("cache", "snapshot", "date", "laws", "sample", "settle")
RUNS = ("complexity", "delegation_scope", "boilerplate", "verify", "term_conflicts", "interp_index", "amendment_content",
        "hist_n1", "hist_n7")

ITEMS: tuple[Item, ...] = (
    Item("official_signal_validation", "signal-validation", "validation", "validate", "run",
         "Do our review signals line up with outside evidence? (N8)",
         "검토 신호(복잡도·포괄위임·관용구 이탈·깨진 인용·용어 충돌)가 외부 증거(해석례·개정·결정)와 맞는지 순위상관과 리프트로 측정 (N8)",
         ("complexity", "delegation_scope", "boilerplate", "verify", "term_conflicts", "interp_index", "amendment_content",
          "hist_n1", "hist_n7", "years", "scope", "reps", "seed"), LAWS),
    Item("official_interp_cases", "interp-cases", "cases", "cases", "run",
         "Official interpretations as candidate test cases for the pilot laws (E4)",
         "개인정보 보호법 묶음과 시범 법령에 대해 공식 해석례를 시험 사례 후보로 정리 (E4)",
         ("interp_index", "targets", "seed"), LAWS),
)

BY_STAGE = {i.stage: i for i in ITEMS}
BY_NAME = {i.name: i for i in ITEMS}
COMMANDS = {i.stage: ("analysis", i.command) for i in ITEMS}

def _run(what: str, what_ko: str) -> tuple:
    return ({"type": "string"}, f"{what} (run id or directory); default: the current run of that stage.",
            f"{what_ko} (실행 ID 또는 디렉터리). 기본값은 그 단계의 현재 실행입니다.")


# parameter -> (schema, English help, Korean help)
PARAMS = {
    "cache": ({"type": "string"}, "law.go.kr cache directory; default: data/collection/lawgo-api.",
              "law.go.kr 캐시 디렉터리입니다. 기본값은 data/collection/lawgo-api입니다."),
    "snapshot": ({"type": "string"}, "Read the same cache files as an earlier run of this analysis (run id or directory).",
                 "이 분석의 이전 실행과 같은 캐시 파일을 읽습니다 (실행 ID 또는 디렉터리)."),
    "date": ({"type": "string", "pattern": "^[0-9]{4}-[0-9]{2}-[0-9]{2}$"}, "Reference date, YYYY-MM-DD; default: 2026-12-09.",
             "기준일 YYYY-MM-DD. 기본값은 2026-12-09입니다."),
    "laws": ({"type": "array", "items": {"type": "string"}}, "Restrict to these laws (uid or title).",
             "이 법령만 봅니다 (uid 또는 제명)."),
    "sample": ({"type": "integer", "minimum": 0}, "Rows per class written to sample.jsonl for hand judgement (seeded); default: 30, 0 for none.",
               "분류마다 직접 판정할 표본 행 수를 sample.jsonl에 씁니다 (고정 시드). 기본값은 30이고 0이면 쓰지 않습니다."),
    "settle": ({"type": "number", "minimum": 0}, "Skip cache files written within this many seconds (the collector may still be writing).",
               "이 초 수 안에 쓰인 캐시 파일은 건너뜁니다 (수집기가 쓰는 중일 수 있습니다)."),
    "complexity": _run("Drafting-complexity run (PA2, survey-complexity)", "조문 복잡도 실행(PA2)"),
    "delegation_scope": _run("Delegation-scope run (PA7, survey-delegation-scope)", "위임 범위 실행(PA7)"),
    "boilerplate": _run("Boilerplate run (PA6, survey-boilerplate)", "관용구 실행(PA6)"),
    "verify": _run("Reference-check run (verify_refs)", "인용 점검 실행(verify_refs)"),
    "term_conflicts": _run("Term-conflict run (official-term-conflicts)", "용어 충돌 실행(`official-term-conflicts`)"),
    "interp_index": _run("Interpretation-index run (E1, official-interp-index)", "해석례 색인 실행(E1)"),
    "amendment_content": _run("Old/new article run of the latest amendments (B6, official-amendment-content)", "최근 개정 신구조문 실행(B6)"),
    "hist_n1": ({"type": "string"}, "Table of constitutional decisions cited by amendments (N1) of lane NH: run id, directory or rows file; optional, skipped when absent.",
                "개정이 인용한 헌법불합치·위헌 결정 표(N1): 실행 ID, 디렉터리 또는 rows 파일. 없으면 건너뜁니다."),
    "hist_n7": ({"type": "string"}, "Table of amendment history (N7) of lane NH: run id, directory or rows file; optional, skipped when absent.",
                "개정 이력 통계 표(N7): 실행 ID, 디렉터리 또는 rows 파일. 없으면 건너뜁니다."),
    "years": ({"type": "integer", "minimum": 1}, "Window of the amendment outcome in years before the reference date; default: 5.",
              "개정 결과를 보는 기준일 이전 기간(년). 기본값은 5입니다."),
    "scope": ({"enum": ["in_force", "all"]}, "Laws in scope: those in force at the reference date, or all pinned laws; default: in_force.",
              "대상 법령. 기준일에 시행 중인 법령 또는 고정된 모든 법령입니다. 기본값은 in_force입니다."),
    "reps": ({"type": "integer", "minimum": 1}, "Bootstrap resamples for the 95 percent intervals; default: 200.",
             "95% 구간을 위한 부트스트랩 반복 수. 기본값은 200입니다."),
    "seed": ({"type": "integer", "minimum": 0}, "Seed of the bootstrap and of the samples; default: 20261219.",
             "부트스트랩과 표본 추출의 시드. 기본값은 20261219입니다."),
    "targets": ({"type": "string"}, "Target laws of the cases: group names (pipa, pilot) or law uids, comma separated; default: pipa,pilot.",
                "사례를 뽑을 대상 법령. 묶음 이름(`pipa`, `pilot`) 또는 법령 uid를 쉼표로 구분합니다. 기본값은 `pipa,pilot`입니다."),
}

SCRIPT = "signals_check.py"


def stages(Stage, In, Out) -> list:
    out = []
    for i in ITEMS:
        names = (*COMMON, *i.params)
        args = ["--item", i.name, "--graph", "{work_dir}", "--data", "{data_dir}", "--dest", "{work_dir}/tool", "--plain"]
        for p in names:
            args += ["--" + p.replace("_", "-"), "{param:%s}" % p]
        out.append(Stage(i.stage, i.title, SCRIPT, args, inputs=[In(a, st, req) for a, st, req in i.graph],
                         outputs=[Out("tool_output")], params={p: PARAMS[p][0] for p in names}))
    return out


def run_dir_params() -> dict[str, tuple[str, ...]]:
    """Parameters that name a run and reach the script as its directory."""
    return {i.stage: tuple(p for p in ("snapshot", *RUNS) if p in (*COMMON, *i.params)) for i in ITEMS}


def skip_reason(data: Path, sid: str, params: dict) -> str | None:
    """Why `pipeline official` leaves an item out: the runs or collected answers it reads are not there."""
    item = BY_STAGE.get(sid)
    if item is None:
        return None
    from lawlean.signals import inputs
    runs = Path(data).parent / "out" / "runs"

    def have(name: str) -> bool:
        try:
            return inputs.resolve(params.get(name), name, runs) is not None
        except SystemExit:
            return False

    if sid == "official_interp_cases":
        if not have("interp_index"):
            return "no interpretation-index run (E1): run official-interp-index first"
        return None
    if not any(have(n) for n in inputs.SIGNAL_INPUTS):
        return "no signal runs to validate (survey complexity, delegation scope, boilerplate, verify_refs or term conflicts)"
    cache = Path(params.get("cache") or Path(data) / "collection" / "lawgo-api")
    if not (have("interp_index") or have("amendment_content") or params.get("hist_n1") or params.get("hist_n7")
            or any((cache / "eflawList").rglob("*.json"))):
        return "no outside evidence to compare with (interpretation index, amendment answers, old/new tables)"
    return None
