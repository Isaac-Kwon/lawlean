#!/usr/bin/env bash
# SPDX-License-Identifier: Apache-2.0
# All checks: pytest, lake build, Lean validation suite. Works from the main checkout and from a worktree.
# Python: $LAWLEAN_PYTHON, else .venv of this checkout, else .venv of the main checkout.
set -euo pipefail
here="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
root="$(cd "$here/../.." && pwd)"
export PYTHONUTF8=1

py="${LAWLEAN_PYTHON:-}"
if [ -z "$py" ]; then
  common="$(git -C "$root" rev-parse --git-common-dir)"
  common="$(cd "$root" && cd "$common" && pwd)"
  for base in "$root" "$(dirname "$common")"; do
    for c in "$base/.venv/Scripts/python.exe" "$base/.venv/bin/python"; do
      if [ -x "$c" ]; then py="$c"; break 2; fi
    done
  done
fi
if [ -z "$py" ]; then
  echo "check: no .venv found; create one or set LAWLEAN_PYTHON" >&2
  exit 1
fi

cd "$root"
echo "== SPDX headers"; "$py" scripts/dev/spdx.py --check
echo "== pytest";     "$py" -m pytest tests -q
echo "== lake build"; (cd lean && lake build)
if [ -f scripts/dev/validate_lean.py ]; then
  echo "== Lean validation"; "$py" scripts/dev/validate_lean.py
fi
echo "check: OK"
