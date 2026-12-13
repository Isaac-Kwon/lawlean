# SPDX-License-Identifier: Apache-2.0
"""Find and materialize old statute versions from the legalize-kr git history (one amendment = one commit, commit date = promulgation date; dates before 1970 are fixed at 1970-01-01).

[한국어]
legalize-kr git 이력으로 법령의 옛 판본을 찾고 꺼낸다 (판례의 '구 ○○법' 인용용).

legalize-kr 는 개정 1건 = 커밋 1개, 커밋 날짜 = 공포일자 (1970 이전은 1970-01-01 로 고정 — 이 구간은 판본 구분 불가).
커밋 제목 '법률: 민법 (일부개정)' 에서 그 시점의 법령명을 얻는다 → 개명된 옛 이름도 색인된다.

사용:
  h = History(git_dir)            # bare clone 경로 (git clone --bare …/legalize-kr)
  path = h.find_path("구 예금자보호법")  # 이름 → 파일 경로 후보
  c = h.version_at(path, "1998-09-16", "before")
  doc = h.materialize(c, path)    # parse_text 결과 (frontmatter 의 법령ID·법령MST 포함)
"""
from __future__ import annotations

import bisect
import re
import subprocess
from collections import defaultdict
from pathlib import Path

from .ids import normalize_title
from .parse import parse_text

RE_SUBJ = re.compile(r"^(?P<kind>[^:]+):\s*(?P<title>.+?)\s*\((?P<what>[^()]*)\)\s*$")


def _unquote(f: str) -> str:
    """core.quotepath=true 로 만든 "kr/\\354\\227…" 형태(옛 캐시 포함)를 원래 UTF-8 경로로."""
    if len(f) >= 2 and f[0] == '"' and f[-1] == '"':
        try:
            return f[1:-1].encode("latin-1").decode("unicode_escape").encode("latin-1").decode("utf-8")
        except (UnicodeError, ValueError):
            return f[1:-1]
    return f


class History:
    def __init__(self, git_dir: Path, log_cache: Path | None = None) -> None:
        self.git_dir = str(git_dir)
        if log_cache and log_cache.exists():
            raw = log_cache.read_text(encoding="utf-8")
        else:
            raw = subprocess.run(
                ["git", "-c", "core.quotepath=off", "--git-dir", self.git_dir, "log", "--format=%x01%H%x00%ad%x00%s",
                 "--date=short", "--name-only", "--no-renames"],
                capture_output=True, text=True, check=True).stdout
            if log_cache:
                log_cache.write_text(raw, encoding="utf-8")
        self.by_path: dict[str, list[tuple[str, str, str]]] = defaultdict(list)  # path → [(date, commit, title)]
        self.by_title: dict[str, set[str]] = defaultdict(set)
        for block in raw.split("\x01"):
            if not block.strip():
                continue
            head, _, files = block.partition("\n")
            commit, date, subj = (head.split("\x00") + ["", ""])[:3]
            m = RE_SUBJ.match(subj)
            title = m.group("title") if m else ""
            for f in files.split("\n"):
                f = _unquote(f.strip())
                if f.startswith("kr/") and f.endswith(".md"):
                    self.by_path[f].append((date, commit, title))
                    if title:
                        self.by_title[normalize_title(title)].add(f)
        for v in self.by_path.values():
            v.sort()
        self._dates = {p: [d for d, _, _ in v] for p, v in self.by_path.items()}
        self._cat: subprocess.Popen | None = None

    # ------------------------------------------------------------------
    def find_paths(self, name: str) -> set[str]:
        return set(self.by_title.get(normalize_title(name), ()))

    def version_at(self, path: str, cutoff: str, mode: str = "at") -> str | None:
        """mode=before: cutoff 날짜 '이전' 마지막 커밋 (…로 개정되기 전의 것). at/decided: cutoff 당일 포함."""
        dates = self._dates.get(path)
        if not dates:
            return None
        i = bisect.bisect_left(dates, cutoff) if mode == "before" else bisect.bisect_right(dates, cutoff)
        if i == 0:
            return None
        return self.by_path[path][i - 1][1]

    def is_head(self, path: str, commit: str) -> bool:
        return bool(self.by_path.get(path)) and self.by_path[path][-1][1] == commit

    def materialize(self, commit: str, path: str) -> dict | None:
        """commit:path 파일을 읽어 parse_text. 파일이 없으면 None (삭제 커밋 등)."""
        if self._cat is None:
            self._cat = subprocess.Popen(["git", "--git-dir", self.git_dir, "cat-file", "--batch"],
                                         stdin=subprocess.PIPE, stdout=subprocess.PIPE)
        assert self._cat.stdin and self._cat.stdout
        self._cat.stdin.write(f"{commit}:{path}\n".encode("utf-8"))
        self._cat.stdin.flush()
        header = self._cat.stdout.readline().decode("utf-8").split()
        if len(header) < 3 or header[1] != "blob":
            return None
        size = int(header[2])
        data = self._cat.stdout.read(size + 1)[:-1]
        return parse_text(data.decode("utf-8"))

    def close(self) -> None:
        if self._cat:
            self._cat.stdin.close()  # type: ignore[union-attr]
            self._cat.wait()
