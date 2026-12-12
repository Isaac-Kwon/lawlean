"""Write redirect stubs for docs pages that moved from / to /docs/ (2026-12-10).

Old links such as /lawlean/pipeline/graph/ and /lawlean/ko/lean/ keep working.
The analysis page moved to the lawlean-website repository; /analysis/ points there.
"""
import os

OLD = [
    "getting-started", "methodology", "ids", "viewer", "roadmap",
    "pipeline", "pipeline/enumerate", "pipeline/graph", "pipeline/analyses",
    "pipeline/llm", "pipeline/lean-check", "pipeline/corpora", "pipeline/bench",
    "lean", "lean/example", "lean/open-texture", "lean/legal",
]

WEBSITE = "https://isaack.dev/lawlean-website/"

STUB = """<!doctype html><html><head><meta charset="utf-8"><title>Moved</title>
<link rel="canonical" href="{to}"><meta name="robots" content="noindex">
<script>location.replace("{to}" + location.hash)</script>
<meta http-equiv="refresh" content="0; url={to}"></head>
<body>Moved to <a href="{to}">{to}</a></body></html>
"""


def write_stub(path, to):
    if os.path.exists(path):
        return
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8") as f:
        f.write(STUB.format(to=to))


def on_post_build(config, **kwargs):
    site = config["site_dir"]
    for prefix in ("", "ko/"):
        for old in OLD:
            depth = (prefix + old).count("/") + 1
            to = "../" * depth + prefix + "docs/" + old + "/"
            write_stub(os.path.join(site, prefix, old, "index.html"), to)
        write_stub(os.path.join(site, prefix, "analysis", "index.html"), WEBSITE + prefix + "analysis/")
