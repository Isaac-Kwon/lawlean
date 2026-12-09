"""출력 수준(verbose)과 진행 막대.

수준 (모든 스크립트 공통: -v 반복 / -q, 또는 환경변수 LAWLEAN_VERBOSE)
  0  조용히: 마지막 요약만
  1  기본: 진행 막대(경과·남은 시간·속도) + 요약
  2  문서 단위: 문서(법령·판례…)를 시작/끝낼 때마다 한 줄
  3  해석 단위: 참조 하나 해소될 때마다, LLM 결과 하나 나올 때마다 한 줄 요약
  4  전부: LLM 프롬프트와 JSON 원문까지

진행 막대는 tqdm 이 설치돼 있으면 tqdm, 없으면 내장 막대(표준 라이브러리)를 쓴다.
"""
from __future__ import annotations

import os
import sys
import time
from typing import Iterable, Iterator, TypeVar

T = TypeVar("T")
LEVEL = int(os.environ.get("LAWLEAN_VERBOSE", "1"))


def add_args(ap) -> None:
    ap.add_argument("-v", "--verbose", action="count", default=0, help="출력 늘리기 (-v 문서, -vv 해석, -vvv 전부)")
    ap.add_argument("-q", "--quiet", action="store_true", help="진행 막대·중간 출력 끄기")


def setup(args) -> int:
    global LEVEL
    if getattr(args, "quiet", False):
        LEVEL = 0
    elif getattr(args, "verbose", 0):
        LEVEL = 1 + args.verbose
    return LEVEL


def say(level: int, msg: str) -> None:
    """수준이 level 이상일 때 stderr 로 출력 (진행 막대와 겹치지 않게)."""
    if LEVEL >= level:
        if _tqdm is not None and _active:
            _tqdm.write(msg, file=sys.stderr)
        else:
            if _active:
                sys.stderr.write("\r\033[K")
            print(msg, file=sys.stderr, flush=True)


try:  # 선택 의존성
    from tqdm import tqdm as _tqdm  # type: ignore
except Exception:  # noqa: BLE001
    _tqdm = None
_active = False


def _fmt(sec: float) -> str:
    sec = int(sec)
    h, m, s = sec // 3600, sec % 3600 // 60, sec % 60
    return f"{h}:{m:02d}:{s:02d}" if h else f"{m:02d}:{s:02d}"


def track(it: Iterable[T], total: int | None = None, desc: str = "", unit: str = "건") -> Iterator[T]:
    """for x in track(items, total, '조문'): …  — 경과/남은 시간/속도 표시."""
    global _active
    if total is None:
        try:
            total = len(it)  # type: ignore[arg-type]
        except TypeError:
            total = None
    if LEVEL < 1:
        yield from it
        return
    if _tqdm is not None:
        _active = True
        try:
            yield from _tqdm(it, total=total, desc=desc, unit=unit, file=sys.stderr, mininterval=0.5, dynamic_ncols=True)
        finally:
            _active = False
        return
    _active = True
    t0 = last = time.time()
    n = 0
    try:
        for x in it:
            yield x
            n += 1
            now = time.time()
            if now - last >= 0.5 or (total and n == total):
                last = now
                el = now - t0
                rate = n / el if el else 0
                if total:
                    pct = n / total
                    bar = "#" * int(pct * 24)
                    eta = (total - n) / rate if rate else 0
                    line = f"{desc} |{bar:<24}| {n}/{total} {pct:5.1%} [{_fmt(el)}<{_fmt(eta)}, {rate:,.1f}{unit}/s]"
                else:
                    line = f"{desc} {n}{unit} [{_fmt(el)}, {rate:,.1f}{unit}/s]"
                sys.stderr.write("\r\033[K" + line)
                sys.stderr.flush()
    finally:
        _active = False
        if n:
            sys.stderr.write("\n")
