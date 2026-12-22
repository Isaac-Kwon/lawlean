# SPDX-License-Identifier: Apache-2.0
"""Stages, command names, inputs and help texts of the parse-quality (I1, I2) and treaty (G1, G2) analyses, one row per
item. Registry, CLI and parity table read this module; adding an item is one entry here. The common options are those of
lawlean/officialcheck/registry.py."""
from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

from lawlean.officialcheck.registry import PARAMS


@dataclass(frozen=True)
class Item:
    stage: str                      # stage id; `official_*` joins `pipeline official`
    group: str                      # lawlean-cli <group> <command>
    command: str
    name: str                       # value of --item of the script
    script: str
    module: str
    func: str
    title: str
    summary_ko: str
    needs: tuple[str, ...]          # cache targets without which the item is skipped
    optional: tuple[str, ...]       # cache targets that add evidence when present
    graph: tuple[tuple[str, str, bool], ...]    # (artifact, producing stage, required)


L01 = "01_enumerate"
LAWS_UNITS = (("laws", L01, True), ("units", L01, True))

ITEMS: tuple[Item, ...] = (
    Item("official_parse_vs_official", "quality", "parse-vs-official", "parse-vs-official", "official_parse_check.py", "compare",
         "parse_vs_official", "Our 조/항/호/목 segmentation against law.go.kr bodies (I1)",
         "고정 말뭉치의 조·항·호·목 분할을 같은 MST의 law.go.kr 본문과 단위별로 비교 (I1)", ("eflaw",), (), LAWS_UNITS),
    Item("official_unit_hashes", "quality", "unit-hashes", "unit-hashes", "official_parse_check.py", "compare", "unit_hashes",
         "Unit text hashes against law.go.kr bodies (I2)", "단위 본문 해시가 law.go.kr 본문과 일치하는지 확인 (I2)",
         ("eflaw",), (), LAWS_UNITS),
    Item("official_treaty_refs", "analysis", "treaty-refs", "treaty-refs", "treaty_check.py", "treaty", "treaty_refs",
         "Treaty names in statutes against the law.go.kr treaty records (G1)",
         "법령에 인용된 조약명과 조문을 law.go.kr 조약 기록에 대조 (G1)", ("trty",), ("trtyList", "lsDelegated"), LAWS_UNITS),
    Item("official_treaty_implementation", "analysis", "treaty-implementation", "treaty-implementation", "treaty_check.py", "treaty",
         "treaty_implementation", "Statutes that implement treaties (G2)", "조약을 이행하는 법령의 연결표 (G2)",
         ("trty",), ("trtyList", "lsDelegated"), LAWS_UNITS),
    Item("official_cc_status", "analysis", "cc-status", "cc-status", "official_parse_check.py", "ccstatus", "cc_status",
         "Constitutional Court notes on articles (XK3)", "조문참고자료의 헌법재판소 결정 표시를 조문별 표로 (XK3)",
         ("law",), (), (("laws", L01, True),)),
)

BY_STAGE = {i.stage: i for i in ITEMS}
BY_NAME = {i.name: i for i in ITEMS}
COMMANDS = {i.stage: (i.group, i.command) for i in ITEMS}
SCRIPTS = sorted({i.script for i in ITEMS})


def stages(Stage, In, Out) -> list:
    out = []
    for i in ITEMS:
        args = ["--item", i.name, "--graph", "{work_dir}", "--data", "{data_dir}", "--dest", "{work_dir}/tool", "--plain"]
        for p in PARAMS:
            args += ["--" + p, "{param:%s}" % p]
        out.append(Stage(i.stage, i.title, i.script, args, inputs=[In(a, st, req) for a, st, req in i.graph],
                         outputs=[Out("tool_output")], params={p: v[0] for p, v in PARAMS.items()}))
    return out


def skip_reason(data: Path, sid: str, params: dict) -> str | None:
    """Why `pipeline official` leaves an item out: its law.go.kr answers are not collected."""
    item = BY_STAGE.get(sid)
    if item is None:
        return None
    cache = Path(params.get("cache") or Path(data) / "collection" / "lawgo-api")
    missing = [t for t in item.needs if not (cache / t).is_dir() or not next((cache / t).glob("*.json"), None)]
    return f"no collected {', '.join(missing)} answers (run `collection lawgo-collect-all`)" if missing else None
