# SPDX-License-Identifier: Apache-2.0
"""Write redirect stubs for URLs whose page is no longer here.

Explanatory pages (methodology, pipeline, Lean design, viewer, roadmap) and the analysis page live on
https://lawlean.isaack.dev/. Two older layouts must keep working: pages under /docs/, and, before 2026-12-10,
the same pages directly under the site root.
"""
import os

WEBSITE = "https://lawlean.isaack.dev/"
MOVED = [
    "methodology", "viewer", "roadmap",
    "pipeline", "pipeline/enumerate", "pipeline/graph", "pipeline/analyses",
    "pipeline/llm", "pipeline/lean-check", "pipeline/corpora", "pipeline/bench",
    "lean", "lean/example", "lean/open-texture", "lean/legal", "lean/checks",
]
KEPT = ["getting-started", "ids"]  # still here under docs/

STUB = """<!doctype html><html><head><meta charset="utf-8"><title>Moved</title>
<link rel="canonical" href="{to}"><meta name="robots" content="noindex">
<script>location.replace("{to}" + location.hash)</script>
<meta http-equiv="refresh" content="0; url={to}"></head>
<body>Moved to <a href="{to}">{to}</a></body></html>
"""


def write_stub(site, path, to):
    target = os.path.join(site, path, "index.html")
    if os.path.exists(target):
        return
    os.makedirs(os.path.dirname(target), exist_ok=True)
    with open(target, "w", encoding="utf-8") as f:
        f.write(STUB.format(to=to))


def on_post_build(config, **kwargs):
    site = config["site_dir"]
    for prefix in ("", "ko/"):
        for page in MOVED:
            to = WEBSITE + prefix + "docs/" + page + "/"
            write_stub(site, prefix + page, to)
            write_stub(site, prefix + "docs/" + page, to)
        for page in KEPT:
            up = "../" * ((prefix + page).count("/") + 1)
            write_stub(site, prefix + page, up + prefix + "docs/" + page + "/")
        write_stub(site, prefix + "analysis", WEBSITE + prefix + "analysis/")
