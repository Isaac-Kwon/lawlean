@AGENTS.md

## Claude Code specifics
- If `../lawlean-common/dev/` exists, the maintainer's plan and protocol there override generic habits (task IDs, lane path ownership, stop/resume via `LANE_STATE.md`).
- Use `PYTHONUTF8=1` and the Windows venv python; `python3` is a Store stub on this machine.
- Use Explore subagents for wide searches across `scripts/` and `lawlean/`; the code base is large (13_sym_run.py alone is 1100+ lines).
