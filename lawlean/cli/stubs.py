"""Placeholder entry points for the TUI and GUI clients."""
import sys


def _todo(name: str) -> int:
    print(f"{name} is not implemented yet; use lawlean-cli.", file=sys.stderr)
    return 2


def tui() -> int:
    return _todo("lawlean (TUI)")


def gui() -> int:
    return _todo("lawlean-gui")
