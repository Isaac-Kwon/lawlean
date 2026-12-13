# SPDX-License-Identifier: Apache-2.0
"""Privacy guard: find machine and personal data in text and in the tracked files of this repo.

Built-in patterns: absolute user paths, email addresses, IP addresses, ssh/git remotes with a host. Names that
cannot be written here (hosts, machines, accounts) come from a denylist that is never committed:
$LAWLEAN_ML_DENYLIST (comma or newline separated), the file $LAWLEAN_ML_DENYLIST_FILE, or
<workspace>/privacy-denylist.txt. The hostname and user name of the running machine are always added.

    python -m lawlean_ml.privacy        # scan tracked files; exit 1 on a hit
"""
from __future__ import annotations

import getpass
import os
import re
import socket
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DENYLIST_NAME = "privacy-denylist.txt"

PATTERNS = {
    "windows user path": re.compile(r"[A-Za-z]:[\\/]+Users[\\/]+(?![<{$%])[^\\/\s\"'`]+"),
    "home path": re.compile(r"(?<![\w.])/(?:home|Users)/(?![<{$%])[A-Za-z0-9._-]+"),
    "email": re.compile(r"[A-Za-z0-9._%+-]+@[A-Za-z0-9-]+(?:\.[A-Za-z0-9-]+)*\.[A-Za-z]{2,}"),
    "ip address": re.compile(r"(?<![\d.])(?:(?:25[0-5]|2[0-4]\d|1?\d?\d)\.){3}(?:25[0-5]|2[0-4]\d|1?\d?\d)(?![\d.])"),
    "remote url": re.compile(r"\bssh:/{2}[^\s\"'`]+"),
}
ALLOWED = {"127.0.0.1", "0.0.0.0", "noreply@anthropic.com"}
GENERIC_NAMES = {"", "user", "users", "root", "admin", "runner", "localhost", "home", "test", "build"}


def denylist() -> list[str]:
    words: list[str] = []
    env = os.environ.get("LAWLEAN_ML_DENYLIST", "")
    words += re.split(r"[,\n]", env)
    files = [os.environ.get("LAWLEAN_ML_DENYLIST_FILE")] + [d / DENYLIST_NAME for d in list(ROOT.parents)[:3]]
    for f in files:
        if f and Path(f).is_file():
            words += [ln for ln in Path(f).read_text(encoding="utf-8").splitlines() if not ln.startswith("#")]
    words.append(socket.gethostname())
    try:
        words.append(getpass.getuser())
    except (OSError, KeyError):
        pass
    return sorted({w.strip() for w in words if len(w.strip()) >= 3 and w.strip().lower() not in GENERIC_NAMES})


def scan_text(text: str, deny: list[str] = ()) -> list[tuple[str, str]]:
    """→ [(kind, matched text)]."""
    hits = []
    for kind, rx in PATTERNS.items():
        hits += [(kind, m.group(0)) for m in rx.finditer(text) if m.group(0) not in ALLOWED]
    for word in deny:
        if re.search(r"(?<![A-Za-z0-9])" + re.escape(word) + r"(?![A-Za-z0-9])", text, re.I):
            hits.append(("denylisted name", word))
    return hits


def tracked_files(root: Path = ROOT) -> list[Path]:
    out = subprocess.run(["git", "ls-files", "-z"], cwd=root, capture_output=True, check=True).stdout
    return [root / p for p in out.decode("utf-8").split("\0") if p]


def scan_files(files, deny: list[str] | None = None, root: Path = ROOT) -> list[str]:
    """→ ["path:line: kind"]; the matched text is left out so that a log of the scan leaks nothing."""
    deny = denylist() if deny is None else deny
    found = []
    for f in files:
        try:
            lines = f.read_text(encoding="utf-8").splitlines()
        except (UnicodeDecodeError, OSError):
            continue
        rel = f.relative_to(root).as_posix() if f.is_relative_to(root) else f.name
        found += [f"{rel}:{i}: {kind}" for i, ln in enumerate(lines, 1) for kind, _ in scan_text(ln, deny)]
    return found


def main() -> None:
    found = scan_files(tracked_files())
    print("\n".join(found) if found else "privacy guard: no hits")
    sys.exit(1 if found else 0)


if __name__ == "__main__":
    main()
