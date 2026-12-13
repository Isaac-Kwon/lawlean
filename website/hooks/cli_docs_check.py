# SPDX-License-Identifier: Apache-2.0
"""lawlean-cli docs: fail the build when the committed reference is stale, and place the explainer.

on_pre_build runs scripts/dev/cli_docs.py --check (schema JSON and reference pages against `lawlean-cli schema --json`).
Set LAWLEAN_DOCS_SKIP_SCHEMA_CHECK=1 only for a build on a machine without the lawlean package.
A line `{{ cli-flow }}` becomes the command-flow mount point; a line `{{ cli-explorer }}` becomes the explainer mount point with the path of the schema JSON relative to the page.
"""
import importlib.util
import os
import posixpath
from pathlib import Path

from mkdocs.exceptions import PluginError

ROOT = Path(__file__).resolve().parents[2]


def _generator():
    spec = importlib.util.spec_from_file_location("lawlean_cli_docs", ROOT / "scripts" / "dev" / "cli_docs.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def on_pre_build(config, **kwargs):
    if os.environ.get("LAWLEAN_DOCS_SKIP_SCHEMA_CHECK") == "1":
        return
    try:
        bad = _generator().stale()
    except Exception as exc:  # the schema could not be produced
        raise PluginError(f"cannot read `lawlean-cli schema --json` ({exc}); install lawlean first") from exc
    if bad:
        raise PluginError("the lawlean-cli docs are stale against `lawlean-cli schema --json`: " + ", ".join(bad)
                          + ". Run: python scripts/dev/cli_docs.py --write")


def _flow_mount(markdown, page):
    here = posixpath.dirname(page.file.dest_uri)
    rel = lambda target: posixpath.relpath(target, here or ".")
    lang = "ko" if page.file.src_uri.endswith(".ko.md") or here.startswith("ko/") else "en"
    mount = (f'<div id="cli-flow" class="cli-flow" data-flow="{rel("assets/command-flow.json")}" data-lang="{lang}" '
             f'data-reference="{rel(("ko/" if lang == "ko" else "") + "docs/cli-reference")}" '
             f'data-explorer="{rel(("ko/" if lang == "ko" else "") + "docs/cli-reference/explorer")}"></div>\n'
             f'<script src="{rel("assets/dagre.min.js")}" defer></script>\n'
             f'<script src="{rel("assets/cli-flow.js")}" defer></script>')
    return markdown.replace("{{ cli-flow }}", mount)


def on_page_markdown(markdown, page, **kwargs):
    if "{{ cli-flow }}" in markdown:
        return _flow_mount(markdown, page)
    if "{{ cli-explorer }}" not in markdown:
        return markdown
    here = posixpath.dirname(page.file.dest_uri)  # e.g. "cli/explorer" or "ko/cli/explorer"
    schema = posixpath.relpath("assets/cli-schema.json", here or ".")
    lang = "ko" if page.file.src_uri.endswith(".ko.md") or here.startswith("ko/") else "en"
    mount = (f'<div id="cli-explorer" class="cli-explorer" data-schema="{schema}" data-lang="{lang}" '
             f'data-common="{posixpath.relpath("assets/common-options.json", here or ".")}"></div>\n'
             f'<script src="{posixpath.relpath("assets/cli-explorer.js", here or ".")}" defer></script>')
    return markdown.replace("{{ cli-explorer }}", mount)
