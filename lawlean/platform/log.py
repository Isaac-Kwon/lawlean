# SPDX-License-Identifier: Apache-2.0
"""Verbosity levels (-q/-v/-vv/-vvv, LAWLEAN_VERBOSE) and progress bars with elapsed time and ETA (tqdm if installed, else a built-in bar).

[한국어]
출력 수준(verbose)과 진행 막대.

수준 (모든 스크립트 공통: -v 반복 / -q, 또는 환경변수 LAWLEAN_VERBOSE)
  0  조용히: 마지막 요약만
  1  기본: 진행 막대(경과·남은 시간·속도) + 요약
  2  문서 단위: 문서(법령·판례…)를 시작/끝낼 때마다 한 줄
  3  해석 단위: 참조 하나 해소될 때마다, LLM 결과 하나 나올 때마다 한 줄 요약
  4  전부: LLM 프롬프트와 JSON 원문까지

진행 막대는 tqdm 이 설치돼 있으면 tqdm, 없으면 내장 막대(표준 라이브러리)를 쓴다.
"""
from __future__ import annotations

import collections

import os
import sys
import time
from typing import Iterable, Iterator, TypeVar

T = TypeVar("T")
LEVEL = int(os.environ.get("LAWLEAN_VERBOSE", "1"))


def add_args(ap) -> None:
    ap.add_argument("-v", "--verbose", action="count", default=0, help="more output: -v per document, -vv per interpretation, -vvv everything (출력 늘리기)")
    ap.add_argument("--no-tui", action="store_true", help="no live dashboard, plain progress lines (실시간 화면 끄기)")
    ap.add_argument("-q", "--quiet", action="store_true", help="no progress bars or intermediate output (조용히)")


TUI = True


def setup(args) -> int:
    global LEVEL, TUI
    TUI = not getattr(args, "no_tui", False)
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


def _human(n: float, unit: str) -> str:
    if unit == "B":
        for u in ("B", "KB", "MB", "GB", "TB"):
            if n < 1024 or u == "TB":
                return f"{n:,.0f}{u}" if u == "B" else f"{n:,.1f}{u}"
            n /= 1024
    return f"{int(n):,}"


class Bar:
    """수동 진행 막대: Bar(total, desc, unit).update(k) … close(). unit='B' 면 바이트(MB/GB) 표시."""

    def __init__(self, total: int | None, desc: str = "", unit: str = "건") -> None:
        global _active
        self.total, self.desc, self.unit, self.n = total, desc, unit, 0
        self.on = LEVEL >= 1
        self._t = None
        if not self.on:
            return
        _active = True
        if _tqdm is not None:
            kw = {"unit_scale": True, "unit_divisor": 1024} if unit == "B" else {}
            self._t = _tqdm(total=total, desc=desc, unit=unit, file=sys.stderr, mininterval=0.5, dynamic_ncols=True, **kw)
        self.t0 = self.last = time.time()

    def update(self, k: float = 1) -> None:
        if not self.on:
            return
        self.n += k
        if self._t is not None:
            self._t.update(k)
            return
        now = time.time()
        if now - self.last < 0.5 and not (self.total and self.n >= self.total):
            return
        self.last = now
        el = now - self.t0
        rate = self.n / el if el else 0
        r = _human(rate, self.unit) + ("/s" if self.unit == "B" else f"{self.unit}/s")
        if self.total:
            pct = min(1.0, self.n / self.total)
            eta = (self.total - self.n) / rate if rate else 0
            line = (f"{self.desc} |{'#' * int(pct * 24):<24}| {_human(self.n, self.unit)}/{_human(self.total, self.unit)} "
                    f"{pct:5.1%} [{_fmt(el)}<{_fmt(eta)}, {r}]")
        else:
            line = f"{self.desc} {_human(self.n, self.unit)} [{_fmt(el)}, {r}]"
        sys.stderr.write("\r\033[K" + line)
        sys.stderr.flush()

    def close(self) -> None:
        global _active
        if not self.on:
            return
        _active = False
        if self._t is not None:
            self._t.close()
        elif self.n:
            sys.stderr.write("\n")


def track(it: Iterable[T], total: int | None = None, desc: str = "", unit: str = "건") -> Iterator[T]:
    """for x in track(items, total, '조문'): …  — 경과/남은 시간/속도 표시."""
    if total is None:
        try:
            total = len(it)  # type: ignore[arg-type]
        except TypeError:
            total = None
    prog = _structured(total, desc, unit)
    if LEVEL < 1:
        if prog is None:
            yield from it
            return
        bar = None
    else:
        bar = Bar(total, desc, unit)
    n = 0
    recent: collections.deque = collections.deque(maxlen=prog.PEEK_ROWS) if prog else None
    try:
        for x in it:
            yield x
            n += 1
            if bar:
                bar.update(1)
            if prog:
                prog.update(done=n, ok=n)
                recent.append((n, x))
                if prog.peek_due():                 # the progress state view: the items just done (the text is made only now)
                    prog.peek(["#", "item"], [[i, repr(v)[:prog.PEEK_CELL]] for i, v in recent],
                              {"done": n, **({"total": total} if total else {})}, title=desc or "work")
    finally:
        if bar:
            bar.close()
        if prog:
            prog.update(done=n, ok=n, force=True)


def _structured(total: int | None, desc: str, unit: str):
    """Structured progress (lawlean.progress/v1) for every loop that is tracked, when the job has a progress
    directory. A script that reports its own phases is left alone."""
    from . import progress
    if progress._dir() is None or (progress._main and not progress._main.get("track")):
        return None
    progress.phase(desc or "work", total=total, unit=unit)
    progress.update(track=True, force=True)
    return progress


def lines(path, desc: str | None = None) -> Iterator[str]:
    """큰 jsonl 을 줄 단위로 읽으며 '읽은 바이트 / 파일 크기' 로 남은 시간을 보여준다 (줄 수를 미리 셀 필요 없음)."""
    import os as _os
    from pathlib import Path as _P
    path = _P(path)
    size = _os.path.getsize(path)
    if LEVEL < 1 or size < 20_000_000:  # 20MB 미만은 막대 생략
        with path.open(encoding="utf-8") as fh:
            yield from fh
        return
    bar = Bar(size, desc or path.name, "B")
    acc = 0
    try:
        with path.open("rb") as fh:
            for b in fh:
                acc += len(b)
                if acc >= 4_000_000:
                    bar.update(acc); acc = 0
                yield b.decode("utf-8")
        bar.update(acc)
    finally:
        bar.close()


def count_files(root, pattern: str) -> int:
    """문서 파일 수를 미리 세어 진행 막대의 분모로 쓴다."""
    from pathlib import Path as _P
    return sum(1 for _ in _P(root).rglob(pattern))


_ANSI = __import__("re").compile(r"\x1b\[[0-9;?]*[A-Za-z]")


class _Tee:
    """Console stream that also writes a plain-text copy: carriage-return redraws (progress bars) keep only
    the final state of the line, ANSI codes are dropped. 콘솔 출력을 그대로 두고 로그 파일에 평문 사본을 남긴다."""

    def __init__(self, stream, fh) -> None:
        self._s, self._fh, self._line = stream, fh, ""

    def write(self, text: str) -> int:
        self._s.write(text)
        if self._fh.closed:
            return len(text)
        for ch in _ANSI.sub("", text):
            if ch == "\r":
                self._line = ""
            elif ch == "\n":
                self._fh.write(self._line.rstrip() + "\n")
                self._line = ""
            else:
                self._line += ch
        self._fh.flush()
        return len(text)

    def flush(self) -> None:
        self._s.flush()
        if not self._fh.closed:
            self._fh.flush()

    def finish(self) -> None:
        if self._line.strip():
            self._fh.write(self._line.rstrip() + "\n")
        self._line = ""
        if not self._fh.closed:
            self._fh.flush()

    def __getattr__(self, name):  # isatty, fileno, encoding … from the real console
        return getattr(self._s, name)


def tee_to(path) -> None:
    """Copy stdout and stderr (progress summaries, tables, warnings, tracebacks) into `path` from now on."""
    import atexit
    from pathlib import Path
    Path(path).parent.mkdir(parents=True, exist_ok=True)
    fh = open(path, "a", encoding="utf-8")
    out, err = _Tee(sys.stdout, fh), _Tee(sys.stderr, fh)
    sys.stdout, sys.stderr = out, err

    def _close() -> None:
        out.finish(); err.finish()
        sys.stdout, sys.stderr = out._s, err._s  # restore the console before closing the file
        fh.close()
    atexit.register(_close)
