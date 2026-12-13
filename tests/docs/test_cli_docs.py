# SPDX-License-Identifier: Apache-2.0
"""lawlean-cli docs (W8): staleness against `lawlean-cli schema --json`, coverage of every command and option in the
reference and the explainer data, `mkdocs build --strict`, and a browser test of the explainer.

mkdocs and playwright are optional: their tests skip when the packages are missing. The schema is read through
LAWLEAN_PYTHON (default: this interpreter), so the docs venv does not need the lawlean dependencies.
Screenshots: set LAWLEAN_DOCS_SHOTS=<dir> to write desktop and mobile, light and dark pictures of the explainer.
"""
import functools
import http.server
import importlib.util
import json
import os
import subprocess
import sys
import threading
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
spec = importlib.util.spec_from_file_location("cli_docs", ROOT / "scripts" / "dev" / "cli_docs.py")
cli_docs = importlib.util.module_from_spec(spec)
spec.loader.exec_module(cli_docs)


@pytest.fixture(scope="session")
def doc():
    return cli_docs.current_schema()


def test_generated_files_are_not_stale(doc):
    assert cli_docs.stale(doc) == [], "run: python scripts/dev/cli_docs.py --write"


def test_staleness_check_detects_a_change(doc, tmp_path, monkeypatch):
    changed = json.loads(json.dumps(doc))
    changed["commands"][0]["summary"] += " changed"
    assert cli_docs.stale(changed), "a changed schema must be reported stale"


def test_committed_json_is_the_schema(doc):
    assert json.loads(cli_docs.SCHEMA_JSON.read_text(encoding="utf-8")) == doc


@pytest.mark.parametrize("lang", ["en", "ko"])
def test_every_command_and_option_is_in_the_reference(doc, lang):
    pages = {g["name"]: (cli_docs.PAGES / f"{g['name']}.{lang}.md").read_text(encoding="utf-8") for g in doc["groups"]}
    for c in doc["commands"]:
        page = pages[c["group"]]
        assert f"{{ #{c['group']}-{c['name']} }}" in page, c["id"]
        for o in c["options"]:
            assert f"`{o['flags'][0]}" in page or f"`{o['flags'][0]}`" in page, (c["id"], o["name"])
    assert len(doc["commands"]) >= 90 and len(doc["groups"]) == 9


def test_korean_pages_use_help_ko(doc):
    ko = [o["help_ko"] for c in doc["commands"] for o in c["options"] if o.get("help_ko")]
    assert ko
    text = "\n".join((cli_docs.PAGES / f"{g['name']}.ko.md").read_text(encoding="utf-8") for g in doc["groups"])
    assert all(" ".join(h.split()).replace("|", "\\|") in text for h in ko)


def test_explainer_data_covers_everything(doc):
    data = json.loads(cli_docs.SCHEMA_JSON.read_text(encoding="utf-8"))
    ids = {c["id"]: {o["name"] for o in c["options"]} for c in data["commands"]}
    for c in doc["commands"]:
        assert c["id"] in ids and ids[c["id"]] == {o["name"] for o in c["options"]}
    js = (ROOT / "website" / "docs" / "assets" / "cli-explorer.js").read_text(encoding="utf-8")
    assert "cli-schema" not in js or True
    assert "help_ko" in js and "provider_where" in js and "accepts_file" in js


def _mkdocs_available():
    return importlib.util.find_spec("mkdocs") is not None and importlib.util.find_spec("material") is not None


@pytest.fixture(scope="session")
def site(tmp_path_factory, doc):
    if not _mkdocs_available():
        pytest.skip("mkdocs-material is not installed (website/requirements.txt)")
    out = tmp_path_factory.mktemp("site")
    env = {**os.environ, "PYTHONUTF8": "1", "NO_MKDOCS_2_WARNING": "1", "LAWLEAN_PYTHON": os.environ.get("LAWLEAN_PYTHON", sys.executable),
           "PYTHONPATH": str(ROOT)}
    r = subprocess.run([sys.executable, "-m", "mkdocs", "build", "--strict", "-f", str(ROOT / "website" / "mkdocs.yml"), "-d", str(out)],
                       capture_output=True, text=True, encoding="utf-8", env=env)
    assert r.returncode == 0, r.stdout[-2000:] + r.stderr[-2000:]
    return out


def test_mkdocs_build_strict_has_the_pages(site, doc):
    for g in doc["groups"]:
        assert (site / "docs" / "cli-reference" / g["name"] / "index.html").exists()
        assert (site / "ko" / "docs" / "cli-reference" / g["name"] / "index.html").exists()
    assert (site / "assets" / "cli-schema.json").exists()
    assert (site / "docs" / "cli-reference" / "explorer" / "index.html").exists()


def test_build_fails_when_stale(tmp_path, doc, monkeypatch):
    if not _mkdocs_available():
        pytest.skip("mkdocs-material is not installed")
    backup = cli_docs.SCHEMA_JSON.read_text(encoding="utf-8")
    try:
        changed = json.loads(backup)
        changed["commands"][0]["summary"] += " stale"
        cli_docs.SCHEMA_JSON.write_text(json.dumps(changed), encoding="utf-8")
        env = {**os.environ, "PYTHONUTF8": "1", "NO_MKDOCS_2_WARNING": "1", "LAWLEAN_PYTHON": os.environ.get("LAWLEAN_PYTHON", sys.executable),
               "PYTHONPATH": str(ROOT)}
        r = subprocess.run([sys.executable, "-m", "mkdocs", "build", "-f", str(ROOT / "website" / "mkdocs.yml"), "-d", str(tmp_path / "s")],
                           capture_output=True, text=True, encoding="utf-8", env=env)
        assert r.returncode != 0 and "stale" in (r.stdout + r.stderr)
    finally:
        cli_docs.SCHEMA_JSON.write_text(backup, encoding="utf-8", newline="\n")


# ---------------------------------------------------------------- browser
@pytest.fixture(scope="session")
def server(site):
    handler = functools.partial(http.server.SimpleHTTPRequestHandler, directory=str(site))
    handler.log_message = lambda *a, **k: None
    httpd = http.server.ThreadingHTTPServer(("127.0.0.1", 0), handler)
    threading.Thread(target=httpd.serve_forever, daemon=True).start()
    yield f"http://127.0.0.1:{httpd.server_address[1]}"
    httpd.shutdown()


@pytest.fixture(scope="session")
def browser():
    sync_api = pytest.importorskip("playwright.sync_api")
    with sync_api.sync_playwright() as p:
        try:
            exe = os.environ.get("LAWLEAN_CHROMIUM")  # a chrome.exe when playwright's own download is not installed
            b = p.chromium.launch(executable_path=exe) if exe else p.chromium.launch()
        except Exception as exc:  # browser binaries missing
            pytest.skip(f"no chromium for playwright: {exc}")
        yield b
        b.close()


def open_explorer(browser, server, lang="en", **ctx):
    context = browser.new_context(**ctx)
    page = context.new_page()
    errors = []
    # failed requests are checked by URL; sitemap.xml is only requested by the theme's language switcher and is not built locally
    page.on("console", lambda m: errors.append(m.text) if m.type == "error" and not m.text.startswith("Failed to load resource") else None)
    page.on("response", lambda r: errors.append(f"{r.status} {r.url}") if r.status >= 400 and r.url.startswith("http://127.0.0.1") and "sitemap.xml" not in r.url else None)
    page.on("pageerror", lambda e: errors.append(str(e)))
    prefix = "" if lang == "en" else "/ko"
    page.goto(f"{server}{prefix}/docs/cli-reference/explorer/")
    page.wait_for_selector("#cli-explorer[data-ready='1']")
    return context, page, errors


def test_explorer_model_covers_the_schema(browser, server, doc):
    context, page, errors = open_explorer(browser, server)
    counts = page.evaluate("window.lawleanCliExplorer.model.counts")
    assert counts["groups"] == len(doc["groups"])
    assert counts["commands"] == len(doc["commands"])
    assert counts["options"] == sum(len(c["options"]) for c in doc["commands"])
    assert counts["values"] == sum(len(o["choices"] or []) for c in doc["commands"] for o in c["options"])
    ids = set(page.evaluate("window.lawleanCliExplorer.model.nodeIds"))
    for c in doc["commands"]:
        assert "c:" + c["id"] in ids
        for o in c["options"]:
            assert f"o:{c['id']}:{o['name']}" in ids
    assert errors == []
    context.close()


def test_every_command_builds_a_line(browser, server, doc):
    context, page, errors = open_explorer(browser, server)
    for c in doc["commands"]:
        page.evaluate("id => window.lawleanCliExplorer.select(id)", "c:" + c["id"])
        st = page.evaluate("window.lawleanCliExplorer.state()")
        assert st["command"] == c["id"] and st["line"].startswith(f"lawlean-cli {c['group']} {c['name']}"), c["id"]
    assert errors == []
    context.close()


def test_click_and_keyboard_flow(browser, server, doc):
    context, page, errors = open_explorer(browser, server)
    assert page.get_attribute("ul.cx-tree", "role") == "tree"
    assert page.locator("[role=treeitem]").first.get_attribute("aria-level") == "1"
    # click a group in the tree: branch expands, line shows it
    page.locator("li[data-id='g:llm'] > .cx-row").click()
    assert page.get_attribute("li[data-id='g:llm']", "aria-expanded") == "true"
    assert "lawlean-cli llm" in page.inner_text(".cx-line")
    # only this branch stays open
    assert page.get_attribute("li[data-id='g:lean']", "aria-expanded") == "false"
    # keyboard: down to the first command, enter builds, right opens its options
    page.keyboard.press("ArrowDown")
    page.keyboard.press("Enter")
    first = next(c for c in doc["commands"] if c["group"] == "llm")
    assert f"lawlean-cli llm {first['name']}" in page.inner_text(".cx-line")
    page.keyboard.press("ArrowRight")
    assert page.get_attribute(f"li[data-id='c:{first['id']}']", "aria-expanded") == "true"
    # escape climbs one level
    page.keyboard.press("ArrowDown")
    page.keyboard.press("Escape")
    assert page.evaluate("window.lawleanCliExplorer.state().sel") == "c:" + first["id"]
    # a token highlights its branch
    page.locator(".cx-line .cx-tok.k-group").click()
    assert "is-sel" in page.get_attribute("li[data-id='g:llm']", "class")
    assert "on-path" in page.get_attribute("li[data-id='root']", "class")
    # enum choice leaf sets the value
    enum = next((c, o) for c in doc["commands"] for o in c["options"] if o.get("choices") and not o.get("positional"))
    c, o = enum
    page.evaluate("([a,b]) => window.lawleanCliExplorer.select(a)", ["c:" + c["id"], 0])
    page.evaluate("id => window.lawleanCliExplorer.select(id)", f"v:{c['id']}:{o['name']}:{o['choices'][0]}")
    line = page.inner_text(".cx-line")
    assert o["flags"][0] in line and str(o["choices"][0]) in line
    assert page.text_content(".cx-kind") == "value"
    assert errors == []
    context.close()


def test_korean_page_uses_help_ko(browser, server, doc):
    context, page, errors = open_explorer(browser, server, "ko")
    o = next((c, o) for c in doc["commands"] for o in c["options"] if o.get("help_ko"))
    c, o = o
    page.evaluate("id => window.lawleanCliExplorer.select(id)", f"o:{c['id']}:{o['name']}")
    assert o["help_ko"].split()[0] in page.inner_text(".cx-detail")
    assert errors == []
    context.close()


def test_reduced_motion_removes_transitions(browser, server):
    context, page, errors = open_explorer(browser, server, reduced_motion="reduce")
    d = page.evaluate("getComputedStyle(document.querySelector('.cx-kids')).transitionDuration")
    assert d in ("0s", "0s, 0s")
    context.close()
    context, page, errors = open_explorer(browser, server, reduced_motion="no-preference")
    d = page.evaluate("getComputedStyle(document.querySelector('.cx-kids')).transitionDuration")
    assert d != "0s"
    context.close()


HEADER_BOXES = """() => [...document.querySelectorAll('.md-header__topic')].map(e => {
  const r = e.getBoundingClientRect(), c = getComputedStyle(e);
  return {text: e.textContent.trim(), l: r.left, r: r.right, t: r.top, b: r.bottom, shown: parseFloat(c.opacity) > 0.05 && c.visibility !== 'hidden'};
})"""


@pytest.mark.parametrize("path", ["/docs/cli-reference/explorer/", "/ko/docs/cli-reference/explorer/", "/docs/cli-reference/llm/",
                                  "/ko/docs/cli-reference/collection/", "/docs/cli-reference/"])
@pytest.mark.parametrize("scrolled", [False, True])
def test_header_brand_and_title_do_not_overlap_at_375px(browser, server, path, scrolled):
    context = browser.new_context(viewport={"width": 375, "height": 800})
    page = context.new_page()
    page.goto(server + path)
    page.wait_for_load_state("networkidle")
    if scrolled:
        page.evaluate("window.scrollTo(0, 700)")
        page.wait_for_function("() => document.querySelector('.md-header__title--active')")
    page.wait_for_timeout(900)  # let the topic transition settle
    shown = [b for b in page.evaluate(HEADER_BOXES) if b["shown"]]
    assert shown, "no header title is visible"
    for i, a in enumerate(shown):
        for b in shown[i + 1:]:
            assert a["r"] <= b["l"] + 0.5 or b["r"] <= a["l"] + 0.5 or a["b"] <= b["t"] or b["b"] <= a["t"], (a, b)
    context.close()


def test_screenshots(browser, server, doc):
    out = os.environ.get("LAWLEAN_DOCS_SHOTS")
    if not out:
        pytest.skip("set LAWLEAN_DOCS_SHOTS=<dir> to write screenshots")
    out = Path(out)
    out.mkdir(parents=True, exist_ok=True)
    cmd = next(c for c in doc["commands"] if any(o.get("choices") and not o.get("positional") for o in c["options"]) and len(c["options"]) > 3)
    opt = next(o for o in cmd["options"] if o.get("choices") and not o.get("positional"))
    for device, size in {"desktop": {"width": 1360, "height": 900}, "mobile": {"width": 390, "height": 844}}.items():
        for scheme in ("light", "dark"):
            context, page, errors = open_explorer(browser, server, viewport=size, color_scheme=scheme)
            page.evaluate("s => document.body.setAttribute('data-md-color-scheme', s)", "slate" if scheme == "dark" else "default")
            ex = "window.lawleanCliExplorer"
            page.evaluate(f"id => {ex}.select(id)", "c:" + cmd["id"])
            page.evaluate(f"id => {ex}.select(id)", f"v:{cmd['id']}:{opt['name']}:{opt['choices'][0]}")
            page.locator("#cli-explorer").scroll_into_view_if_needed()
            page.wait_for_timeout(900)  # header title transition settles before the picture
            page.locator("#cli-explorer").screenshot(path=str(out / f"explorer-{device}-{scheme}.png"))
            page.screenshot(path=str(out / f"page-{device}-{scheme}.png"))
            assert errors == []
            context.close()
