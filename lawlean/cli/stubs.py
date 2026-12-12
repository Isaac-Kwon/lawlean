"""Entry points kept for installed console scripts."""
import sys


def tui() -> int:
    from lawlean.tui.app import main

    return main()


def gui() -> int:
    print("lawlean-gui is not implemented yet; use lawlean or lawlean-cli.", file=sys.stderr)
    return 2
