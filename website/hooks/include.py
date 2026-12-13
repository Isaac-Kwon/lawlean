# SPDX-License-Identifier: Apache-2.0
"""Include repository files (contracts, pipeline manual) in a page, so the docs never hold a copy.

A line `{{ include: docs/contracts/run.md }}` is replaced by that file. Markdown loses its first heading (the
page has its own) and its relative links are rewritten: to the page that includes the target, else to the file
on GitHub. Other files become a code block.
"""
import posixpath
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
GITHUB = "https://github.com/Isaac-Kwon/lawlean/blob/main/"
PAGES = {
    "docs/contracts/run.md": "docs/protocols/run.md",
    "docs/contracts/dataset.md": "docs/protocols/dataset.md",
    "docs/contracts/export.md": "docs/protocols/export.md",
    "docs/contracts/daemon-api.md": "docs/protocols/daemon-api.md",
    "docs/contracts/daemon-openapi.yaml": "docs/protocols/daemon-api.md",
    "docs/contracts/datasource.ts": "docs/protocols/datasource.md",
    "docs/pipeline-manual.md": "docs/stages.md",
}
MARK = re.compile(r"^\{\{ include: (\S+) \}\}$", re.M)
LINK = re.compile(r"\]\(([^)\s]+)\)")


def on_page_markdown(markdown, page, **kwargs):
    here = posixpath.dirname(page.file.src_uri) or "."

    def include(match):
        source = match.group(1)
        text = (ROOT / source).read_text(encoding="utf-8")
        if not source.endswith(".md"):
            language = {".ts": "typescript", ".yaml": "yaml"}.get(posixpath.splitext(source)[1], "text")
            return f"```{language}\n{text.rstrip()}\n```"

        def link(m):
            url = m.group(1)
            if url.startswith(("http:", "https:", "#", "mailto:")):
                return m.group(0)
            path, sep, anchor = url.partition("#")
            target = posixpath.normpath(posixpath.join(posixpath.dirname(source), path))
            new = posixpath.relpath(PAGES[target], here) if target in PAGES else GITHUB + target
            return f"]({new}{sep}{anchor})"

        return LINK.sub(link, re.sub(r"\A# .*\n", "", text))

    return MARK.sub(include, markdown)


def on_serve(server, config, **kwargs):
    server.watch(str(ROOT / "docs"))
    return server
