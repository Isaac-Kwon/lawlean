"""lawlean-cli entry point."""
from __future__ import annotations

import argparse
import sys
from importlib import metadata


def version() -> str:
    try:
        return metadata.version("lawlean")
    except metadata.PackageNotFoundError:
        return "0.0.0+checkout"


def build_parser() -> argparse.ArgumentParser:
    ap = argparse.ArgumentParser(prog="lawlean-cli", description="Run and inspect lawlean pipeline stages.")
    ap.add_argument("--version", action="version", version=f"lawlean-cli {version()}")
    ap.add_subparsers(dest="command", metavar="command")
    return ap


def main(argv: list[str] | None = None) -> int:
    ap = build_parser()
    a = ap.parse_args(argv)
    if not a.command:
        ap.print_help()
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
