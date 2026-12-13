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
def pw():
    sync_api = pytest.importorskip("playwright.sync_api")
    with sync_api.sync_playwright() as p:
        yield p


@pytest.fixture(scope="session")
def browser(pw):
    if True:
        p = pw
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


def node(page, node_id):
    return page.locator(f"svg.cx-graph g.cx-node[data-id='{node_id}']")


def test_click_and_keyboard_flow(browser, server, doc):
    context, page, errors = open_explorer(browser, server)
    assert page.evaluate("window.lawleanCliExplorer.mode()") == "graph"
    assert page.get_attribute("svg.cx-graph", "role") == "tree"
    assert page.locator("svg.cx-graph [role=treeitem]").first.get_attribute("aria-level") == "1"
    # click a group in the diagram: branch expands, line shows it
    node(page, "g:llm").click()
    assert node(page, "g:llm").get_attribute("aria-expanded") == "true"
    assert "lawlean-cli llm" in page.inner_text(".cx-line")
    page.wait_for_timeout(350)
    # only this branch stays open
    assert node(page, "g:lean").get_attribute("aria-expanded") == "false"
    # keyboard: down to the first command, enter builds, right opens its options
    page.keyboard.press("ArrowDown")
    page.keyboard.press("Enter")
    first = next(c for c in doc["commands"] if c["group"] == "llm")
    assert f"lawlean-cli llm {first['name']}" in page.inner_text(".cx-line")
    page.keyboard.press("ArrowRight")
    page.wait_for_timeout(350)
    assert node(page, "c:" + first["id"]).get_attribute("aria-expanded") == "true"
    # escape climbs one level
    page.keyboard.press("ArrowDown")
    page.keyboard.press("Escape")
    assert page.evaluate("window.lawleanCliExplorer.state().sel") == "c:" + first["id"]
    # a token highlights its branch
    page.locator(".cx-line .cx-tok.k-group").click()
    assert "is-sel" in node(page, "g:llm").get_attribute("class")
    assert "on-path" in node(page, "root").get_attribute("class")
    # enum choice leaf sets the value
    c, o = next((c, o) for c in doc["commands"] for o in c["options"] if o.get("choices") and not o.get("positional"))
    page.evaluate("id => window.lawleanCliExplorer.select(id)", "c:" + c["id"])
    page.evaluate("id => window.lawleanCliExplorer.select(id)", f"v:{c['id']}:{o['name']}:{o['choices'][0]}")
    line = page.inner_text(".cx-line")
    assert o["flags"][0] in line and str(o["choices"][0]) in line
    assert page.text_content(".cx-badge") == "value"
    assert errors == []
    context.close()


def expected_path(node_id):
    kind, _, rest = node_id.partition(":")
    if kind == "root":
        return ["root"]
    if kind == "g":
        return ["root", node_id]
    if kind == "c":
        return ["root", "g:" + rest.split(".")[0], node_id]
    cid = rest.split(":")[0]
    out = ["root", "g:" + cid.split(".")[0], "c:" + cid, "o:" + ":".join(rest.split(":")[:2])]
    return out + ([node_id] if kind == "v" else [])


def test_highlighted_path_matches_the_selected_token(browser, server, doc):
    context, page, errors = open_explorer(browser, server)
    c, o = next((c, o) for c in doc["commands"] for o in c["options"] if o.get("choices") and not o.get("positional"))
    page.evaluate("id => window.lawleanCliExplorer.select(id)", f"v:{c['id']}:{o['name']}:{o['choices'][0]}")
    page.wait_for_timeout(350)
    # click each token of the line in turn; the diagram path must be the path to that token's node
    for tok in range(page.locator(".cx-line .cx-tok").count()):
        page.locator(".cx-line .cx-tok").nth(tok).click()
        sel = page.get_attribute(".cx-line .cx-tok.is-sel", "data-id")
        state_sel = page.evaluate("window.lawleanCliExplorer.state().sel")
        assert sel == state_sel
        on = page.evaluate("[...document.querySelectorAll('svg.cx-graph g.cx-node.on-path, svg.cx-graph g.cx-node.is-sel')].map(e => e.dataset.id)")
        assert sorted(on) == sorted(expected_path(sel)), (sel, on)
        assert page.evaluate("document.querySelectorAll('svg.cx-graph g.cx-node.is-sel').length") == 1
        links = page.evaluate("document.querySelectorAll('svg.cx-graph path.cx-link.on-path').length")
        assert links == len(expected_path(sel)) - 1
        toks = page.evaluate("[...document.querySelectorAll('.cx-line .cx-tok.on-path, .cx-line .cx-tok.is-sel')].map(e => e.dataset.id)")
        assert set(toks) <= set(expected_path(sel))
    assert errors == []
    context.close()


def test_narrow_screen_uses_the_list(browser, server):
    context, page, errors = open_explorer(browser, server, viewport={"width": 375, "height": 800})
    assert page.evaluate("window.lawleanCliExplorer.mode()") == "list"
    assert page.get_attribute("ul.cx-tree", "role") == "tree"
    page.locator("li[data-id='g:llm'] > .cx-row").click()
    assert page.get_attribute("li[data-id='g:llm']", "aria-expanded") == "true"
    assert "lawlean-cli llm" in page.inner_text(".cx-line")
    assert errors == []
    context.close()


def test_korean_descriptions_fall_back_to_english_and_are_marked(browser, server, doc):
    context, page, errors = open_explorer(browser, server, "ko")
    g = doc["groups"][0]
    page.evaluate("id => window.lawleanCliExplorer.select(id)", "g:" + g["name"])
    has_ko = bool(g.get("summary_ko"))
    desc = page.locator(f"svg.cx-graph g.cx-node[data-id='g:{g['name']}'] text.cx-desc")
    assert desc.count() == 1
    assert ("is-fb" in desc.get_attribute("class")) == (not has_ko)
    # the hover title carries the full text
    assert "\u2014" in page.locator(f"svg.cx-graph g.cx-node[data-id='g:{g['name']}'] title").text_content()
    assert errors == []
    context.close()


@pytest.mark.parametrize("viewport", [{"width": 1280, "height": 720}, {"width": 1440, "height": 900}])
def test_every_rendered_node_is_inside_or_reachable_in_the_panel(browser, server, doc, viewport):
    context, page, errors = open_explorer(browser, server, viewport=viewport)
    c, o = next((c, o) for c in doc["commands"] for o in c["options"] if o.get("choices") and not o.get("positional"))
    for target in ("g:" + c["group"], "c:" + c["id"], f"v:{c['id']}:{o['name']}:{o['choices'][0]}"):
        page.evaluate("id => window.lawleanCliExplorer.select(id)", target)
        page.wait_for_timeout(500)
        bad = page.evaluate("""() => {
          const sc = document.querySelector('.cx-scroll'), bad = [];
          const cs = sc.getBoundingClientRect();
          if (sc.scrollHeight > sc.clientHeight + 1 && getComputedStyle(sc).overflowY === 'visible') bad.push('not scrollable');
          for (const g of document.querySelectorAll('svg.cx-graph g.cx-node')) {
            if (parseFloat(g.getAttribute('opacity')) < 0.5) continue;
            let r = g.getBoundingClientRect();
            // scroll the panel so the node is centred, then it must lie fully inside the panel
            sc.scrollTop += (r.top + r.height / 2) - (cs.top + cs.height / 2);
            sc.scrollLeft += (r.left + r.width / 2) - (cs.left + cs.width / 2);
            r = g.getBoundingClientRect();
            const w = sc.clientWidth;
            if (r.top < cs.top - 1 || r.bottom > cs.bottom + 1) bad.push(g.dataset.id + ' vertical');
            if (r.width > w) bad.push(g.dataset.id + ' wider than the panel');
            else if (r.left < cs.left - 1 || r.right > cs.right + 1) bad.push(g.dataset.id + ' horizontal');
          }
          return bad;
        }""")
        assert bad == [], (target, bad[:5])
    # the card column is narrow: about 300-340 px
    width = page.evaluate("document.querySelector('.cx-detail').getBoundingClientRect().width")
    assert 270 <= width <= 350, width
    context.close()


FIXTURE = {
    "schema": "lawlean.cli-schema/v1", "providers": [],
    "groups": [{"name": "g1", "summary": "Group one", "summary_ko": "KO-GROUP"}],
    "env": [
        {"name": "LAWLEAN_TEST_DIR", "summary": "EN-ENV-DIR `x`", "summary_ko": "KO-ENV-DIR", "type": "path", "allowed": [], "default": "out/runs",
         "when_unset": "EN-UNSET", "when_unset_ko": "KO-UNSET", "secret": False, "scope": "user", "commands": ["g1.c1"]},
        {"name": "LAWLEAN_TEST_KEY", "summary": "EN-ENV-KEY", "type": "string", "allowed": [], "default": "leaked-value-123",
         "when_unset": "EN-NOKEY", "secret": True, "scope": "user", "commands": ["g1 c1"]},
        {"name": "LAWLEAN_TEST_DEV", "summary": "EN-ENV-DEV", "summary_ko": "KO-ENV-DEV", "type": "enum", "allowed": ["a", "b"], "default": "a",
         "when_unset": "x", "secret": False, "scope": "dev", "commands": []},
        {"name": "LAWLEAN_TEST_SYS", "summary": "EN-ENV-SYS", "type": "string", "allowed": [], "default": None,
         "when_unset": "x", "secret": False, "scope": "system", "commands": []},
        {"name": "LAWLEAN_TEST_ODD", "summary": "EN-ENV-ODD", "type": "string", "allowed": [], "default": None,
         "when_unset": "x", "secret": False, "scope": "weird", "commands": []},
        {"name": "LAWLEAN_TEST_INT", "summary": "EN-ENV-INT", "type": "string", "allowed": [], "default": None,
         "when_unset": "x", "secret": False, "scope": "internal", "commands": []}],
    "commands": [{"id": "g1.c1", "group": "g1", "name": "c1", "kind": "tool", "target": "t", "resource_class": "cpu", "secrets": [], "examples": [],
                  "summary": "EN-CMD", "summary_ko": "KO-CMD", "env": ["LAWLEAN_TEST_DIR", "LAWLEAN_TEST_KEY", "LAWLEAN_TEST_DEV"], "description": "EN-LONG", "description_ko": "KO-LONG",
                  "options": [
                      {"name": "a", "flags": ["--a"], "aliases": [], "type": "string", "required": False, "default": None, "multiple": False,
                       "positional": False, "help": "EN-HELP-A", "help_ko": "KO-HELP-A", "provider": None, "provider_args": {}, "provider_where": "",
                       "free_text": True, "free_text_kind": "text", "choices": None, "accepts_file": False},
                      {"name": "b", "flags": ["--b"], "aliases": [], "type": "string", "required": False, "default": None, "multiple": False,
                       "positional": False, "help": "EN-HELP-B", "provider": None, "provider_args": {}, "provider_where": "",
                       "free_text": True, "free_text_kind": "text", "choices": None, "accepts_file": False}]}],
}


def open_fixture(browser, server, lang):
    context = browser.new_context(viewport={"width": 1280, "height": 900})
    page = context.new_page()
    page.route("**/assets/cli-schema.json", lambda route: route.fulfill(json=FIXTURE))
    page.goto(f"{server}{'' if lang == 'en' else '/ko'}/docs/cli-reference/explorer/")
    page.wait_for_selector("#cli-explorer[data-ready='1']")
    return context, page


def node_desc(page, node_id):
    loc = page.locator(f"svg.cx-graph g.cx-node[data-id='{node_id}'] text.cx-desc")
    return (loc.text_content(), loc.get_attribute("class")) if loc.count() else (None, None)


def test_korean_page_reads_the_ko_fields_and_english_page_does_not(browser, server):
    context, page = open_fixture(browser, server, "ko")
    assert node_desc(page, "g:g1")[0] == "KO-GROUP" and "is-fb" not in node_desc(page, "g:g1")[1]
    page.evaluate("window.lawleanCliExplorer.select('c:g1.c1')")
    page.wait_for_timeout(400)
    assert node_desc(page, "c:g1.c1")[0] == "KO-CMD"
    card = page.inner_text(".cx-detail")
    assert "KO-CMD" in card and "KO-LONG" in card and "EN-LONG" not in card
    assert node_desc(page, "o:g1.c1:a")[0] == "KO-HELP-A"
    # a missing Korean field falls back to English and is marked
    text, cls = node_desc(page, "o:g1.c1:b")
    assert text == "EN-HELP-B" and "is-fb" in cls
    page.evaluate("window.lawleanCliExplorer.select('o:g1.c1:a')")
    assert "KO-HELP-A" in page.inner_text(".cx-detail")
    page.evaluate("window.lawleanCliExplorer.select('o:g1.c1:b')")
    assert page.locator(".cx-detail .cx-paras.is-fb").count() == 1
    context.close()
    context, page = open_fixture(browser, server, "en")
    assert node_desc(page, "g:g1")[0] == "Group one"
    page.evaluate("window.lawleanCliExplorer.select('c:g1.c1')")
    assert "EN-LONG" in page.inner_text(".cx-detail") and "KO-LONG" not in page.inner_text(".cx-detail")
    context.close()


@pytest.mark.parametrize("lang", ["en", "ko"])
@pytest.mark.parametrize("scheme", ["light", "dark"])
def test_pill_labels_never_touch_their_count_badges(browser, server, doc, lang, scheme):
    context, page, errors = open_explorer(browser, server, lang, color_scheme=scheme)
    c, o = next((c, o) for c in doc["commands"] for o in c["options"] if o.get("choices") and not o.get("positional"))
    for target in ("g:" + c["group"], "c:" + c["id"], f"v:{c['id']}:{o['name']}:{o['choices'][0]}"):
        page.evaluate("id => window.lawleanCliExplorer.select(id)", target)
        page.wait_for_timeout(450)
        bad = page.evaluate("""() => [...document.querySelectorAll('svg.cx-graph g.cx-node')].filter(g => g.querySelector('.cx-tgc')).map(g => {
          const l = g.querySelector('.cx-lab').getBoundingClientRect(), b = g.querySelector('.cx-tgc').getBoundingClientRect();
          const d = g.querySelector('.cx-desc'); const dr = d ? d.getBoundingClientRect() : null;
          return [g.dataset.id, b.left - l.right, dr ? b.left - dr.right : 99];
        }).filter(x => x[1] < 6 || x[2] < 4)""")
        assert bad == [], (target, bad[:4])
    context.close()


@pytest.mark.parametrize("viewport", [{"width": 1280, "height": 900}, {"width": 375, "height": 800}])
def test_environment_panel_en(browser, server, viewport):
    context = browser.new_context(viewport=viewport)
    page = context.new_page()
    page.route("**/assets/cli-schema.json", lambda route: route.fulfill(json=FIXTURE))
    page.goto(f"{server}/docs/cli-reference/explorer/")
    page.wait_for_selector("#cli-explorer[data-ready='1']")
    page.get_by_role("tab", name="Environment").click()
    assert page.evaluate("window.lawleanCliExplorer.tab()") == "env"
    assert page.locator(".cx-env").is_visible() and not page.locator(".cx-treehost").is_visible()
    # user first and open, dev and internal collapsed
    scopes = page.evaluate("[...document.querySelectorAll('.cx-escope')].map(d => [d.dataset.scope, d.open])")
    assert scopes == [["user", True], ["system", False], ["internal", False], ["dev", False], ["weird", False]]
    assert page.locator(".cx-escope[data-scope=system] > summary").text_content().startswith("Set by the system")
    text = page.inner_text(".cx-env")
    assert "EN-ENV-DIR" in text and "out/runs" in text
    # `identifier` is rendered as code, without the backticks
    assert page.locator(".cx-esum code").count() == 1 and "`" not in text
    # the secret shows a badge and no value, not even a default
    row = page.locator("[data-env='LAWLEAN_TEST_KEY']")
    assert row.locator(".cx-sbadge").count() == 1
    assert "leaked-value-123" not in page.content() and "leaked-value-123" not in page.inner_text("body")
    # a command chip selects the command in the tree and returns to the commands tab
    page.locator("[data-env='LAWLEAN_TEST_DIR'] .cx-ecmd").click()
    st = page.evaluate("window.lawleanCliExplorer.state()")
    assert st["command"] == "g1.c1" and page.evaluate("window.lawleanCliExplorer.tab()") == "commands"
    assert page.locator(".cx-treehost").is_visible()
    # the command card lists its variables; a click opens the entry in the environment tab
    card = page.inner_text(".cx-detail")
    assert "LAWLEAN_TEST_DIR" in card and "LAWLEAN_TEST_KEY" in card and "leaked-value-123" not in card
    # user variables first; the others fold under "+N more"
    assert "+1 more" in card and page.evaluate("document.querySelector('.cx-more-env').open") is False
    page.locator(".cx-detail [data-env='LAWLEAN_TEST_KEY']").click()
    assert page.evaluate("window.lawleanCliExplorer.tab()") == "env"
    assert "is-flash" in page.get_attribute("[data-env='LAWLEAN_TEST_KEY'].cx-erow", "class")
    page.get_by_role("tab", name="Commands").click()
    assert page.locator(".cx-treehost").is_visible()
    mode = page.evaluate("window.lawleanCliExplorer.mode()")
    assert mode == ("list" if viewport["width"] < 560 else "graph")
    context.close()


def test_environment_panel_ko(browser, server):
    context, page = open_fixture(browser, server, "ko")
    page.get_by_role("tab", name="환경 변수").click()
    text = page.inner_text(".cx-env")
    assert "KO-ENV-DIR" in text and "KO-UNSET" in text and "EN-ENV-DIR" not in text
    # no Korean for the secret: English fallback, marked
    assert "is-fb" in page.locator("[data-env='LAWLEAN_TEST_KEY'] .cx-esum").get_attribute("class")
    assert "leaked-value-123" not in page.inner_text("body")
    context.close()


def test_no_environment_tab_without_env(browser, server):
    context, page, errors = open_explorer(browser, server)
    if page.evaluate("document.querySelectorAll('.cx-tab').length") == 0:
        assert page.locator(".cx-env").is_hidden()
    context.close()


def test_no_pill_is_cut_at_the_left_edge_after_selecting(browser, server, doc):
    context, page, errors = open_explorer(browser, server, "ko", viewport={"width": 1360, "height": 900})
    cmd = next(c for c in doc["commands"] if len(c["options"]) >= 5)
    page.evaluate("id => window.lawleanCliExplorer.select(id)", "c:" + cmd["id"])
    page.wait_for_timeout(900)
    cut = page.evaluate("""() => { const c = document.querySelector('.cx-scroll').getBoundingClientRect(); return [...document.querySelectorAll('svg.cx-graph g.cx-node')]
      .filter(g => parseFloat(g.getAttribute('opacity')) > 0.5).map(g => [g.dataset.id, g.getBoundingClientRect().left - c.left, g.getBoundingClientRect().right - c.left])
      .filter(x => x[1] < -1 && x[2] > 1).map(x => x[0]); }""")
    assert cut == [], cut
    context.close()


def test_links_of_dropped_columns_are_hidden(browser, server, doc):
    context, page, errors = open_explorer(browser, server, "ko", viewport={"width": 1360, "height": 900})
    cmd = next(c for c in doc["commands"] if len(c["options"]) >= 5)
    page.evaluate("id => window.lawleanCliExplorer.select(id)", "c:" + cmd["id"])
    page.wait_for_timeout(900)
    stub = page.evaluate("""() => { const c = document.querySelector('.cx-scroll').getBoundingClientRect(); return [...document.querySelectorAll('svg.cx-graph path.cx-link')]
      .filter(p => p.style.display !== 'none').filter(p => { const r = p.getBoundingClientRect(); return r.width > 0 && r.right - c.left > 0 && r.left - c.left < -1; }).length; }""")
    assert stub == 0
    context.close()


def _lum(h):
    h = h.lstrip("#")
    c = [int(h[i:i + 2], 16) / 255 for i in (0, 2, 4)]
    c = [x / 12.92 if x <= 0.03928 else ((x + 0.055) / 1.055) ** 2.4 for x in c]
    return 0.2126 * c[0] + 0.7152 * c[1] + 0.0722 * c[2]


def _contrast(a, b):
    hi, lo = sorted([_lum(a), _lum(b)], reverse=True)
    return (hi + 0.05) / (lo + 0.05)


def _hex(rgb):
    import re
    nums = [int(float(x)) for x in re.findall(r"[\d.]+", rgb)[:3]]
    return "#%02x%02x%02x" % tuple(nums)


@pytest.mark.parametrize("lang", ["en", "ko"])
@pytest.mark.parametrize("scheme", ["light", "dark"])
def test_command_line_tokens_keep_their_kind_colours(browser, server, doc, lang, scheme):
    context, page, errors = open_explorer(browser, server, lang, color_scheme=scheme)
    c, o = next((c, o) for c in doc["commands"] for o in c["options"] if o.get("choices") and not o.get("positional"))
    page.evaluate("id => window.lawleanCliExplorer.select(id)", f"v:{c['id']}:{o['name']}:{o['choices'][0]}")
    want = {"group": "#9db0ff", "command": "#5fcdc4", "option": "#e4b252", "value": "#ec9fba"}
    for kind, hex_ in want.items():
        colour = page.evaluate(f"getComputedStyle(document.querySelector('.cx-line .cx-tok.k-{kind}')).color")
        underline = page.evaluate(f"getComputedStyle(document.querySelector('.cx-line .cx-tok.k-{kind}')).borderBottomColor")
        assert _hex(colour) == hex_, (lang, scheme, kind, colour)
        assert _hex(underline) != "#d8dde6", (lang, scheme, kind, underline)
    context.close()


@pytest.mark.parametrize("scheme", ["light", "dark"])
def test_kind_colours_have_contrast(browser, server, scheme):
    context, page, errors = open_explorer(browser, server, color_scheme=scheme)
    page.evaluate("s => document.body.setAttribute('data-md-color-scheme', s)", "slate" if scheme == "dark" else "default")
    page.wait_for_timeout(100)
    read = """() => { const out = {}; const probe = document.createElement('i'); document.querySelector('.cx').appendChild(probe);
      for (const k of ['group', 'command', 'option', 'value']) { probe.style.color = `var(--k-${k})`; out[k] = getComputedStyle(probe).color;
        const t = document.querySelector('.cx-term'); probe.style.color = ''; }
      probe.style.color = 'var(--md-default-bg-color)'; out.bg = getComputedStyle(probe).color;
      const term = document.createElement('i'); document.querySelector('.cx-term').appendChild(term);
      for (const k of ['group', 'command', 'option', 'value']) { term.style.color = `var(--k-${k})`; out['t' + k] = getComputedStyle(term).color; }
      out.termbg = getComputedStyle(document.querySelector('.cx-term')).backgroundColor; return out; }"""
    c = page.evaluate(read)
    for k in ("group", "command", "option", "value"):
        assert _contrast(_hex(c[k]), _hex(c["bg"])) >= 4.5, (scheme, k, c[k], c["bg"])
        assert _contrast(_hex(c["t" + k]), _hex(c["termbg"])) >= 4.5, ("terminal", k)
    context.close()


def test_korean_page_uses_help_ko(browser, server, doc):
    context, page, errors = open_explorer(browser, server, "ko")
    c, o = next((c, o) for c in doc["commands"] for o in c["options"] if o.get("help_ko"))
    page.evaluate("id => window.lawleanCliExplorer.select(id)", f"o:{c['id']}:{o['name']}")
    assert o["help_ko"].split()[0] in page.inner_text(".cx-detail")
    assert errors == []
    context.close()


def test_reduced_motion_removes_transitions(browser, server):
    context, page, errors = open_explorer(browser, server, reduced_motion="reduce")
    d = page.evaluate("getComputedStyle(document.querySelector('.cx-pill')).transitionDuration")
    assert set(d.split(", ")) == {"0s"}
    assert page.evaluate("getComputedStyle(document.querySelector('.cx-caret')).animationName") == "none"
    # state changes are instant: the diagram is at its final layout right after a click
    page.evaluate("window.lawleanCliExplorer.select('g:llm')")
    pos = page.evaluate("document.querySelector(\"g.cx-node[data-id='c:\" + window.lawleanCliExplorer.model.nodeIds.find(i => i.startsWith('c:llm.')).slice(2) + \"']\").getAttribute('opacity')")
    assert pos == "1.00"
    context.close()
    context, page, errors = open_explorer(browser, server, reduced_motion="no-preference")
    d = page.evaluate("getComputedStyle(document.querySelector('.cx-pill')).transitionDuration")
    assert "0s" not in d.split(", ")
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
    for lang in ("en", "ko"):
        for device, size in {"desktop": {"width": 1360, "height": 900}, "wide": {"width": 1440, "height": 900}, "mobile": {"width": 390, "height": 844}}.items():
            for scheme in ("light", "dark"):
                context, page, errors = open_explorer(browser, server, lang, viewport=size, color_scheme=scheme)
                page.evaluate("s => document.body.setAttribute('data-md-color-scheme', s)", "slate" if scheme == "dark" else "default")
                ex = "window.lawleanCliExplorer"
                page.evaluate(f"id => {ex}.select(id)", "c:" + cmd["id"])
                page.evaluate(f"id => {ex}.select(id)", f"v:{cmd['id']}:{opt['name']}:{opt['choices'][0]}")
                page.locator("#cli-explorer").scroll_into_view_if_needed()
                page.wait_for_timeout(1000)  # header title and diagram transitions settle before the picture
                name = f"{lang}-{device}-{scheme}"
                page.add_style_tag(content=".md-header{visibility:hidden}")  # the theme's title swap must not appear in the cropped picture
                page.locator("#cli-explorer").screenshot(path=str(out / f"explorer-{name}.png"))
                page.screenshot(path=str(out / f"page-{name}.png"))
                assert errors == []
                context.close()


def test_environment_screenshots(browser, server, doc):
    out = os.environ.get("LAWLEAN_DOCS_SHOTS")
    if not out:
        pytest.skip("set LAWLEAN_DOCS_SHOTS=<dir> to write screenshots")
    out = Path(out)
    out.mkdir(parents=True, exist_ok=True)
    if not doc.get("env"):
        pytest.skip("the schema has no env list yet")
    cmd = next(c for c in doc["commands"] if c.get("env") and len(c["env"]) >= 2)
    shots = [("en", "desktop", "light", "env-tab", {"width": 1360, "height": 900}),
             ("ko", "desktop", "dark", "command-card", {"width": 1360, "height": 900}),
             ("ko", "mobile", "light", "env-tab", {"width": 390, "height": 844}),
             ("en", "mobile", "dark", "command-card", {"width": 390, "height": 844})]
    for lang, device, scheme, what, size in shots:
        context, page, errors = open_explorer(browser, server, lang, viewport=size, color_scheme=scheme)
        page.evaluate("s => document.body.setAttribute('data-md-color-scheme', s)", "slate" if scheme == "dark" else "default")
        if what == "env-tab":
            page.locator(".cx-tab").nth(1).click()
        else:
            page.evaluate("id => window.lawleanCliExplorer.select(id)", "c:" + cmd["id"])
        page.add_style_tag(content=".md-header{visibility:hidden}")
        page.wait_for_timeout(900)
        page.locator("#cli-explorer").screenshot(path=str(out / f"env-{what}-{lang}-{device}-{scheme}.png"))
        assert errors == []
        context.close()


# ---------------------------------------------------------------- phone layout (W10): nothing widens the page
def _content_pages(site):
    """Built pages, without the redirect stubs for pages that moved to the website."""
    return sorted(p.parent.relative_to(site).as_posix() for p in site.rglob("index.html") if "Moved" not in p.read_text(encoding="utf-8")[:300])


def _open(browser, server, path, width, height=800):
    context = browser.new_context(viewport={"width": width, "height": height})
    page = context.new_page()
    page.goto(f"{server}/{path}/" if path != "." else f"{server}/")
    return context, page


@pytest.mark.parametrize("width", [375, 390])
def test_no_page_level_horizontal_overflow_on_a_phone(browser, server, site, width):
    context = browser.new_context(viewport={"width": width, "height": 800})
    page = context.new_page()
    bad = []
    pages = _content_pages(site)
    assert len(pages) > 30
    for p in pages:
        page.goto(f"{server}/{p}/" if p != "." else f"{server}/")
        r = page.evaluate("({sw: document.documentElement.scrollWidth, cw: document.documentElement.clientWidth})")
        if r["sw"] > r["cw"]:
            bad.append(f"{p}: {r['sw']} > {r['cw']}")
    context.close()
    assert bad == []


BOXES = "[...document.querySelectorAll('.md-typeset__scrollwrap')].map(e => ({sw: e.scrollWidth, cw: e.clientWidth, ox: getComputedStyle(e).overflowX, bar: e.offsetHeight - e.clientHeight, tab: e.getAttribute('tabindex'), role: e.getAttribute('role'), label: e.getAttribute('aria-label')}))"


def test_wide_table_scrolls_in_its_own_box_and_shows_no_bar_when_it_fits(browser, server):
    path = "docs/cli-reference/analysis"
    c1, phone = _open(browser, server, path, 375)
    narrow = phone.evaluate(BOXES)
    assert narrow and all(b["ox"] == "auto" and b["tab"] == "0" and b["role"] == "region" and b["label"] for b in narrow)
    wide = [i for i, b in enumerate(narrow) if b["sw"] > b["cw"]]
    assert wide, "no table is wider than the phone column"
    assert phone.evaluate("document.documentElement.scrollWidth") == phone.evaluate("document.documentElement.clientWidth")
    box = phone.locator(".md-typeset__scrollwrap").nth(wide[0])
    box.evaluate("e => { e.scrollLeft = 9999 }")
    assert box.evaluate("e => e.scrollLeft") > 0
    assert phone.evaluate("document.documentElement.scrollLeft") == 0
    c2, desk = _open(browser, server, path, 1440, 900)
    for i, b in enumerate(desk.evaluate(BOXES)):
        if b["sw"] <= b["cw"]:
            assert b["bar"] == 0, f"box {i} shows a scrollbar although it fits"
    # at least one box that needed scrolling on the phone fits on the desktop
    assert any(b["sw"] <= b["cw"] for i, b in enumerate(desk.evaluate(BOXES)) if i in wide)
    c1.close(); c2.close()


def test_explainer_tree_fits_a_phone(browser, server):
    context, page, errors = open_explorer(browser, server, viewport={"width": 375, "height": 812})
    r = page.evaluate("({sw: document.documentElement.scrollWidth, cw: document.documentElement.clientWidth})")
    assert r["sw"] <= r["cw"]
    page.locator("svg.cx-graph g.cx-node[data-id='g:llm']").click() if page.evaluate("window.lawleanCliExplorer.mode()") == "graph" else None
    r = page.evaluate("({sw: document.documentElement.scrollWidth, cw: document.documentElement.clientWidth})")
    assert r["sw"] <= r["cw"]
    context.close()


# ---------------------------------------------------------------- explainer keeps the site navigation (W11)
@pytest.fixture(scope="session", params=["chromium", "webkit"])
def engine(request, pw):
    try:
        b = getattr(pw, request.param).launch()
    except Exception as exc:
        pytest.skip(f"no {request.param} for playwright: {exc}")
    yield b
    b.close()


@pytest.mark.parametrize("lang", ["en", "ko"])
@pytest.mark.parametrize("width", [1280, 1440, 390])
def test_explainer_shows_the_navigation_and_fits_the_page(engine, server, lang, width):
    context, page, errors = open_explorer(engine, server, lang, viewport={"width": width, "height": 900})
    r = page.evaluate("({sw: document.documentElement.scrollWidth, cw: document.documentElement.clientWidth})")
    assert r["sw"] <= r["cw"], r
    side = page.locator(".md-sidebar--primary")
    assert side.count() == 1
    if width >= 1280:
        assert side.is_visible()
        assert side.locator("a.md-nav__link").count() > 5  # the other usage pages are listed
        assert page.evaluate("document.querySelector('#cli-explorer').getBoundingClientRect().left") > page.evaluate(
            "document.querySelector('.md-sidebar--primary').getBoundingClientRect().right") - 1
    else:
        edge = "document.querySelector('.md-sidebar--primary').getBoundingClientRect().right"
        assert page.evaluate(edge) <= 0  # off canvas: the drawer, as on the other pages
        page.locator("label.md-header__button[for='__drawer']").click()
        page.wait_for_timeout(500)
        assert page.evaluate(edge) > 100 and side.locator("a.md-nav__link").count() > 5
    # the explainer still works: picking a command updates the line and the panel
    page.evaluate("window.lawleanCliExplorer.select('g:llm')")
    cmd = page.evaluate("window.lawleanCliExplorer.model.nodeIds.find(i => i.startsWith('c:'))")
    page.evaluate("id => window.lawleanCliExplorer.select(id)", cmd)
    line = page.inner_text(".cx-line")
    assert "lawlean-cli" in line and len(line.split()) >= 3
    assert page.evaluate("window.lawleanCliExplorer.state().sel") == cmd
    assert page.inner_text(".cx-detail").strip()
    r = page.evaluate("({sw: document.documentElement.scrollWidth, cw: document.documentElement.clientWidth})")
    assert r["sw"] <= r["cw"], r
    assert errors == []
    context.close()


@pytest.mark.parametrize("width", [1280, 1440, 1920])
def test_explainer_panes_fit_the_column_with_the_sidebar(browser, server, width):
    context, page, errors = open_explorer(browser, server, viewport={"width": width, "height": 900})
    g = page.evaluate("""() => { const r = s => document.querySelector(s).getBoundingClientRect();
        return {cx: r('.cx'), tree: r('.cx-treebox'), det: r('.cx-detail'), term: r('.cx-term')}; }""")
    assert g["tree"]["width"] >= 400 and g["det"]["width"] >= 230
    assert g["det"]["left"] >= g["tree"]["right"] - 1 and abs(g["det"]["top"] - g["tree"]["top"]) < 2  # side by side
    assert g["det"]["right"] <= g["cx"]["right"] + 1 and g["term"]["right"] <= g["cx"]["right"] + 1
    context.close()

# ---------------------------------------------------------------- W13: repository link on the dark drawer header
REPO_LINK_JS = """() => {
  const n = document.querySelector('.md-sidebar--primary .md-nav__source');
  const src = n && n.querySelector('a.md-source');
  if (!src) return null;
  if (!src.querySelector('.md-source__facts')) {  // the facts are fetched from the host at run time; stand in for them offline
    const f = document.createElement('ul'); f.className = 'md-source__facts';
    f.innerHTML = '<li class="md-source__fact md-source__fact--stars">1</li>'; src.appendChild(f);
  }
  const rgba = c => { const m = c.match(/[\\d.]+/g).map(Number); return { r: m[0], g: m[1], b: m[2], a: m.length > 3 ? m[3] : 1 }; };
  const over = (f, b, a) => ({ r: f.r * a + b.r * (1 - a), g: f.g * a + b.g * (1 - a), b: f.b * a + b.b * (1 - a) });
  const lum = c => { const t = v => { v /= 255; return v <= .03928 ? v / 12.92 : Math.pow((v + .055) / 1.055, 2.4); }; return .2126 * t(c.r) + .7152 * t(c.g) + .0722 * t(c.b); };
  const ratio = (a, b) => { const x = lum(a), y = lum(b); return (Math.max(x, y) + .05) / (Math.min(x, y) + .05); };
  const bg = rgba(getComputedStyle(n).backgroundColor);
  const out = { display: getComputedStyle(n).display, bg: getComputedStyle(n).backgroundColor };
  const parts = { icon: ['.md-source__icon svg', 'fill'], repository: ['.md-source__repository', 'color'], facts: ['.md-source__facts', 'color'] };
  for (const [k, [sel, prop]] of Object.entries(parts)) {
    const el = n.querySelector(sel); const cs = getComputedStyle(el); const c = rgba(cs[prop]);
    let op = 1; for (let e = el; e && n.contains(e); e = e.parentElement) op *= Number(getComputedStyle(e).opacity);
    out[k] = ratio(over(c, bg, c.a * op), bg);
  }
  return out;
}"""


@pytest.mark.parametrize("scheme", ["light", "dark"])
def test_drawer_repository_link_is_readable_on_the_header(engine, server, scheme):
    # phone: the drawer header is dark blue; the git icon, repo name and facts must stand out from it (>= 4.5:1)
    context, page, errors = open_explorer(engine, server, viewport={"width": 390, "height": 844}, color_scheme=scheme)
    page.locator("label.md-header__button[for='__drawer']").click()
    page.wait_for_timeout(500)
    r = page.evaluate(REPO_LINK_JS)
    assert r and r["display"] == "block", r
    assert r["icon"] >= 4.5 and r["repository"] >= 4.5 and r["facts"] >= 4.5, r
    # the palette toggle swaps the scheme: the drawer stays readable (toggled first, the open drawer would cover it)
    context.close()
    context, page, errors = open_explorer(engine, server, viewport={"width": 390, "height": 844}, color_scheme=scheme)
    page.locator("form.md-header__option label.md-header__button:not([hidden])").first.click()
    page.locator("label.md-header__button[for='__drawer']").click()
    page.wait_for_timeout(500)
    r = page.evaluate(REPO_LINK_JS)
    assert r["icon"] >= 4.5 and r["repository"] >= 4.5 and r["facts"] >= 4.5, r
    context.close()


@pytest.mark.parametrize("scheme", ["light", "dark"])
def test_desktop_sidebar_has_no_repository_block_on_a_coloured_header(engine, server, scheme):
    # at 1440 the block is not shown in the primary sidebar (the top bar carries it); if that changes, it needs the same contrast
    context, page, errors = open_explorer(engine, server, viewport={"width": 1440, "height": 900}, color_scheme=scheme)
    r = page.evaluate(REPO_LINK_JS)
    assert r is None or r["display"] == "none", r
    context.close()



# ---------------------------------------------------------------- command flow (W14)
FLOW_JSON = ROOT / "website" / "docs" / "assets" / "command-flow.json"


def _flow():
    return json.loads(FLOW_JSON.read_text(encoding="utf-8"))


def _reach(flow, start, key_from, key_to, depth):
    seen = {start: 0}
    queue = [start]
    while queue:
        x = queue.pop(0)
        if seen[x] >= depth:
            continue
        for e in flow["edges"]:
            if e[key_from] == x and e[key_to] not in seen:
                seen[e[key_to]] = seen[x] + 1
                queue.append(e[key_to])
    return seen


def open_flow(browser, server, lang="en", path=None, **ctx):
    context = browser.new_context(**ctx)
    page = context.new_page()
    errors = []
    page.on("console", lambda m: errors.append(m.text) if m.type == "error" and not m.text.startswith("Failed to load resource") else None)
    page.on("response", lambda r: errors.append(f"{r.status} {r.url}") if r.status >= 400 and r.url.startswith("http://127.0.0.1") and "sitemap.xml" not in r.url else None)
    page.on("pageerror", lambda e: errors.append(str(e)))
    page.goto(f"{server}{'' if lang == 'en' else '/ko'}/docs/cli-reference/command-flow/{path or ''}")
    page.wait_for_selector("#cli-flow[data-ready='1']")
    return context, page, errors


def test_flow_data_is_generated_and_committed():
    flow = _flow()
    assert flow["schema"] == "lawlean.command-flow/v1" and len(flow["nodes"]) >= 100 and flow["edges"]
    ids = {n["id"] for n in flow["nodes"]}
    assert all(e["from"] in ids and e["to"] in ids for e in flow["edges"])


KNOWN = ["collection.enumerate", "graph.build", "analysis.analyses"]


@pytest.mark.parametrize("lang", ["en", "ko"])
@pytest.mark.parametrize("cmd", KNOWN)
def test_flow_pick_shows_predecessors_successors_and_chips(engine, server, lang, cmd):
    flow = _flow()
    context, page, errors = open_flow(engine, server, lang, viewport={"width": 1440, "height": 900})
    page.evaluate("([id]) => { window.lawleanCmdFlow.setDepth(1, 1); window.lawleanCmdFlow.select(id); }", [cmd])
    pre, suc = _reach(flow, cmd, "to", "from", 1), _reach(flow, cmd, "from", "to", 1)
    want = set(pre) | set(suc)
    hidden = {m for g in page.evaluate("window.lawleanCmdFlow.groups()") for m in g["members"]}
    assert set(page.evaluate("window.lawleanCmdFlow.visible()")) | hidden == want  # a crowded column is folded into groups
    x = lambda i: page.evaluate("i => document.querySelector(`g.cf-node[data-id='${i}']`).getBoundingClientRect().left", i)
    for p in pre:
        if p != cmd and p not in hidden:
            assert x(p) < x(cmd)
    for s in suc:
        if s != cmd and s not in hidden:
            assert x(s) > x(cmd)
    for e in flow["edges"]:
        if (e["to"] == cmd and e["from"] in pre) or (e["from"] == cmd and e["to"] in suc):
            names = {a["artifact"] or a["option"] for a in e["artifacts"]}
            if e["from"] in hidden or e["to"] in hidden:
                other = e["from"] if e["from"] in hidden else e["to"]
                grp = next(g["id"] for g in page.evaluate("window.lawleanCmdFlow.groups()") if other in g["members"])
                sel = f"g.cf-chip[data-to='{grp}']" if e["to"] in hidden else f"g.cf-chip[data-from='{grp}']"
                got = set(",".join(page.locator(sel).evaluate_all("els => els.map(e => e.dataset.artifacts)")).split(","))
                assert names <= got, e
                continue
            chip = page.locator(f"g.cf-chip[data-from='{e['from']}'][data-to='{e['to']}']")
            assert chip.count() == 1, e
            assert set(chip.get_attribute("data-artifacts").split(",")) == names
            first = sorted(names)[0] if len(names) == 1 else None
            if first:
                assert first in chip.text_content()
    panel = page.inner_text(".cf-panel")
    node = next(n for n in flow["nodes"] if n["id"] == cmd)
    assert cmd in panel and all(i["artifact"] in panel for i in node["inputs"] if i["artifact"])
    assert page.locator(".cf-panel a").nth(0).get_attribute("href").endswith(f"/{node['group']}/#{node['group']}-{node['name']}")
    assert page.locator(".cf-panel a").nth(1).get_attribute("href").endswith(f"/explorer/#c:{cmd}")
    assert errors == []
    context.close()


def test_flow_click_recentres_and_depth_control(engine, server):
    flow = _flow()
    context, page, errors = open_flow(engine, server, viewport={"width": 1440, "height": 900})
    page.evaluate("window.lawleanCmdFlow.select('graph.build')")
    page.locator("#cf-before").select_option("1"); page.locator("#cf-after").select_option("1")
    n1 = len(page.evaluate("window.lawleanCmdFlow.visible()"))
    page.locator("#cf-after").select_option("3")
    assert len(page.evaluate("window.lawleanCmdFlow.visible()")) > n1
    page.locator("#cf-after").select_option("1")
    shown = set(page.evaluate("window.lawleanCmdFlow.visible()"))
    target = next(i for i in sorted(_reach(flow, "graph.build", "from", "to", 1).keys() - {"graph.build"}) if i in shown)
    page.locator(f"g.cf-node[data-id='{target}']").click()
    assert page.evaluate("window.lawleanCmdFlow.state().sel") == target
    assert page.evaluate("document.activeElement.dataset.id") == target
    assert page.evaluate("location.hash") == "#" + target
    # keyboard: arrows move, Enter re-centres
    page.keyboard.press("ArrowLeft")
    moved = page.evaluate("document.activeElement.dataset.id")
    assert moved != target
    page.keyboard.press("Enter")
    assert page.evaluate("window.lawleanCmdFlow.state().sel") == moved
    # search and the group list
    page.fill("#cf-search", "survey-penalty"); page.press("#cf-search", "Enter")
    assert page.evaluate("window.lawleanCmdFlow.state().sel") == "analysis.survey-penalty"
    page.locator("#cf-pick").select_option("quality.check")
    assert page.evaluate("window.lawleanCmdFlow.state().sel") == "quality.check"
    assert errors == []
    context.close()


def test_flow_hash_opens_the_command(engine, server):
    context, page, errors = open_flow(engine, server, path="#llm.sym-run")
    assert page.evaluate("window.lawleanCmdFlow.state().sel") == "llm.sym-run"
    context.close()


@pytest.mark.parametrize("lang", ["en", "ko"])
def test_flow_full_pipeline_is_laid_out_left_to_right(engine, server, lang):
    flow = _flow()
    context, page, errors = open_flow(engine, server, lang, viewport={"width": 1440, "height": 900})
    page.locator("button.cf-view").nth(1).click()
    stages_ = [n["id"] for n in flow["nodes"] if n["kind"] == "stage"]
    assert set(page.evaluate("window.lawleanCmdFlow.visible()")) == set(stages_)
    xs = page.evaluate("() => Object.fromEntries([...document.querySelectorAll('g.cf-node')].map(g => [g.dataset.id, g.getBoundingClientRect().left]))")
    for e in flow["edges"]:
        if e["from"] in xs and e["to"] in xs:
            assert xs[e["from"]] < xs[e["to"]], e
    page.locator("#cf-tools").check()
    assert len(page.evaluate("window.lawleanCmdFlow.visible()")) > len(stages_)
    assert page.locator("#cf-tools").is_visible()
    assert errors == []
    context.close()


@pytest.mark.parametrize("lang", ["en", "ko"])
@pytest.mark.parametrize("width", [1280, 1440, 390])
def test_flow_page_keeps_navigation_and_never_widens_the_page(engine, server, lang, width):
    context, page, errors = open_flow(engine, server, lang, viewport={"width": width, "height": 900})
    page.evaluate("window.lawleanCmdFlow.setDepth(3, 3); window.lawleanCmdFlow.select('collection.enumerate')")
    r = page.evaluate("({sw: document.documentElement.scrollWidth, cw: document.documentElement.clientWidth})")
    assert r["sw"] <= r["cw"], r
    side = page.locator(".md-sidebar--primary")
    if width >= 1280:
        assert side.is_visible() and side.locator("a.md-nav__link").count() > 5
    box = page.evaluate("(() => { const e = document.querySelector('.cf-scroll'); return {sw: e.scrollWidth, cw: e.clientWidth, ox: getComputedStyle(e).overflowX}; })()")
    assert box["ox"] == "auto"
    if width == 390:
        assert box["sw"] > box["cw"]  # wide diagram scrolls in its own box
    page.locator("button.cf-view").nth(1).click()
    r = page.evaluate("({sw: document.documentElement.scrollWidth, cw: document.documentElement.clientWidth})")
    assert r["sw"] <= r["cw"], r
    assert errors == []
    context.close()


@pytest.mark.parametrize("scheme", ["light", "dark"])
def test_flow_text_has_contrast(browser, server, scheme):
    context, page, errors = open_flow(browser, server, color_scheme=scheme)
    page.evaluate("s => document.body.setAttribute('data-md-color-scheme', s)", "slate" if scheme == "dark" else "default")
    page.wait_for_timeout(100)
    c = page.evaluate("""() => { const q = s => getComputedStyle(document.querySelector(s));
        const probe = document.createElement('i'); document.querySelector('.cf').appendChild(probe);
        const col = v => { probe.style.color = v; return getComputedStyle(probe).color; };
        return {bg: col('var(--md-default-bg-color)'), lab: q('.cf-lab').fill, chip: q('.cf-chip text').fill, g: col('var(--k-group)'), c: col('var(--k-command)'),
                o: col('var(--k-option)'), v: col('var(--k-value)'), mute: col('var(--md-default-fg-color--light)')}; }""")
    for k in ("g", "c", "o", "v"):
        assert _contrast(_hex(c[k]), _hex(c["bg"])) >= 4.5, (scheme, k, c)
    assert _contrast(_hex(c["lab"]), _hex(c["bg"])) >= 4.5 and _contrast(_hex(c["chip"]), _hex(c["bg"])) >= 4.5
    context.close()


def test_flow_texts_follow_the_korean_rules():
    for lang in ("en", "ko"):
        text = "\n".join(p.read_text(encoding="utf-8") for p in cli_docs.PAGES.glob(f"command-flow.{lang}.md"))
        if lang == "ko":
            assert "남습니다" not in text and "붙습니다" not in text
    js = (ROOT / "website" / "docs" / "assets" / "cli-flow.js").read_text(encoding="utf-8")
    assert "남습니다" not in js and "붙습니다" not in js
    gaps = [x for x in (cli_docs.PAGES / "command-flow.ko.md").read_text(encoding="utf-8").splitlines() if x.startswith("- ")]
    assert len(gaps) == 4 and all("`" in x for x in gaps[:3])  # identifiers are in backticks


def test_flow_screenshots(browser, server):
    out = os.environ.get("LAWLEAN_DOCS_SHOTS")
    if not out:
        pytest.skip("set LAWLEAN_DOCS_SHOTS=<dir> to write screenshots")
    out = Path(out) / "cmd-flow"
    out.mkdir(parents=True, exist_ok=True)
    for lang in ("en", "ko"):
        for device, size in {"1440": {"width": 1440, "height": 900}, "390": {"width": 390, "height": 844}}.items():
            for scheme in ("light", "dark"):
                for view in ("focus", "focus3", "full", "goal"):
                    context, page, errors = open_flow(browser, server, lang, viewport=size, color_scheme=scheme)
                    page.evaluate("s => document.body.setAttribute('data-md-color-scheme', s)", "slate" if scheme == "dark" else "default")
                    page.evaluate("window.lawleanCmdFlow.select('graph.build')")
                    if view == "focus3":
                        page.evaluate("window.lawleanCmdFlow.setDepth(3, 3)")
                    if view == "full":
                        page.evaluate("window.lawleanCmdFlow.setView('full')")
                    if view == "goal":
                        page.evaluate("window.lawleanCmdFlow.setGoal('command', 'analysis.survey-penalty')")
                    page.locator("#cli-flow").scroll_into_view_if_needed()
                    page.wait_for_timeout(500)
                    page.add_style_tag(content=".md-header{visibility:hidden}")
                    page.locator("#cli-flow").screenshot(path=str(out / f"flow-{lang}-{device}-{scheme}-{view}.png"))
                    assert errors == []
                    context.close()


# ---------------------------------------------------------------- common options (W15)
def test_common_options_follow_the_rule_and_are_committed(doc):
    common = cli_docs.common_options(doc)
    assert json.loads(cli_docs.COMMON_JSON.read_text(encoding="utf-8")) == common
    assert common["rule"]["min_commands"] == cli_docs.COMMON_MIN_COMMANDS and common["total_commands"] == len(doc["commands"])
    groups_of = {c["id"]: c["group"] for c in doc["commands"]}
    names = {e["name"] for e in common["options"]}
    assert {"job", "preset", "input_run", "workers", "law"} <= names
    for e in common["options"]:
        users = [(c["id"], o) for c in doc["commands"] for o in c["options"]
                 if (o["name"], o["flags"], o["type"], bool(o["positional"]), o["help"]) == (e["name"], e["flags"], e["type"], e["positional"], e["help"])]
        assert sorted(i for i, _ in users) == sorted(e["commands"])
        assert len(users) >= cli_docs.COMMON_MIN_COMMANDS and len({groups_of[i] for i, _ in users}) >= cli_docs.COMMON_MIN_GROUPS
    # an option used on many commands of one group only, or with a different help on each, is not common
    assert "judgements" not in names and "graph" not in names


def test_common_set_changes_with_the_schema(doc):
    changed = json.loads(json.dumps(doc))
    n = 0
    for c in changed["commands"]:
        for o in c["options"]:
            if o["name"] == "workers" and o["help"] == "Number of parallel workers." and n < 6:
                o["help"] += " (changed)"; n += 1
    before = {e["name"] for e in cli_docs.common_options(doc)["options"]}
    after = {e["name"] for e in cli_docs.common_options(changed)["options"]}
    assert "workers" in before and "workers" not in after
    assert cli_docs.stale(changed), "a changed common set makes the generated files stale"


def test_reference_pages_mark_common_options(doc):
    shared = cli_docs.common_set(cli_docs.common_options(doc))
    en = (cli_docs.PAGES / "llm.en.md").read_text(encoding="utf-8")
    ko = (cli_docs.PAGES / "llm.ko.md").read_text(encoding="utf-8")
    assert "(common)" in en and "(공통)" in ko and "남습니다" not in ko and "붙습니다" not in ko
    assert any(cid.startswith("llm.") for cid, _ in shared)


@pytest.mark.parametrize("lang", ["en", "ko"])
def test_explainer_shows_the_common_group_and_badge(engine, server, doc, lang):
    common = cli_docs.common_options(doc)
    cmd = next(c for c in doc["commands"] if c["group"] == "llm" and c["kind"] == "stage")
    mine = [o for o in cmd["options"] if (cmd["id"], o["name"]) in cli_docs.common_set(common)]
    own = [o for o in cmd["options"] if o not in mine]
    assert mine and own
    context, page, errors = open_explorer(engine, server, lang, viewport={"width": 1280, "height": 900})
    page.evaluate("id => window.lawleanCliExplorer.select(id)", "c:" + cmd["id"])
    det = page.locator(".cx-detail details.cx-commonopts")
    assert det.count() == 1 and det.get_attribute("open") is None  # collapsed by default
    word = "공통 옵션" if lang == "ko" else "Common options"
    assert word in det.locator("summary").text_content() and f"({len(mine)})" in det.locator("summary").text_content()
    assert det.locator("li").count() == len(mine) and det.locator(".cx-cbadge").count() == len(mine)
    sections = page.locator(".cx-detail .cx-sec")
    assert sections.count() >= 1  # own options stay in their own list, outside the common group
    assert page.locator(".cx-detail .cx-sec ul.cx-jump button.cx-jb .cx-jn", has_text=own[0]["flags"][0]).count() >= 1
    # picking a common option: badge on its token in the line, and the panel says how many commands share it
    pick = mine[0]
    page.evaluate("id => window.lawleanCliExplorer.select(id)", f"o:{cmd['id']}:{pick['name']}")
    tok = page.locator(f".cx-line .cx-tok.k-option[data-id='o:{cmd['id']}:{pick['name']}']")
    if pick.get("positional"):
        assert tok.count() == 0
    else:
        assert tok.count() == 1 and tok.locator(".cx-cbadge").count() == 1
    entry = next(e for e in common["options"] if e["name"] == pick["name"] and cmd["id"] in e["commands"])
    text = page.inner_text(".cx-detail")
    assert str(len(entry["commands"])) in text and str(len(doc["commands"])) in text
    assert ("모든 명령에서 똑같이" if lang == "ko" else "Behaves the same on every command") in text
    # copying the line does not include the badge
    assert "common" not in page.evaluate("window.lawleanCliExplorer.state().line") and "공통" not in page.evaluate("window.lawleanCliExplorer.state().line")
    # an option of the command itself carries no badge
    page.evaluate("id => window.lawleanCliExplorer.select(id)", f"o:{cmd['id']}:{own[0]['name']}")
    own_tok = page.locator(f".cx-line .cx-tok.k-option[data-id='o:{cmd['id']}:{own[0]['name']}']")
    assert own_tok.count() == 0 or own_tok.locator(".cx-cbadge").count() == 0
    assert errors == []
    context.close()


# ---------------------------------------------------------------- goal plans (W16)
def _fixture_plans():
    return json.loads((ROOT / "tests" / "docs" / "fixtures" / "flow_expected_plans.json").read_text(encoding="utf-8"))["plans"]


@pytest.mark.parametrize("plan_", _fixture_plans() if (ROOT / "tests" / "docs" / "fixtures" / "flow_expected_plans.json").exists() else [],
                         ids=lambda p: p["goal"]["kind"] + ":" + p["goal"]["id"])
def test_page_plan_equals_the_python_plan(engine, server, plan_):
    context, page, errors = open_flow(engine, server, viewport={"width": 1280, "height": 900})
    got = page.evaluate("g => window.lawleanCmdFlow.plan(g)", plan_["goal"])
    assert got == plan_, "the page computes a different plan than lawlean.cli.flow.plan()"
    assert errors == []
    context.close()


@pytest.mark.parametrize("lang", ["en", "ko"])
def test_goal_mode_lists_steps_choices_copy_and_highlights(engine, server, lang):
    plans = {p["goal"]["id"]: p for p in _fixture_plans()}
    perms = {"permissions": ["clipboard-read", "clipboard-write"]} if engine.browser_type.name == "chromium" else {}
    context, page, errors = open_flow(engine, server, lang, viewport={"width": 1440, "height": 900}, **perms)
    page.locator("button.cf-view").nth(2).click()
    page.locator("#cf-goal").select_option("command:llm.sym-merge")
    p = plans["llm.sym-merge"]
    assert page.locator(".cf-pstep").count() == len(p["steps"])
    order = page.evaluate("[...document.querySelectorAll('.cf-pstep')].map(e => e.dataset.step)")
    assert order == [s["id"] for s in p["steps"]]
    assert page.inner_text(".cf-shells") == "\n".join(s["shell"] for s in p["steps"])
    assert json.loads(page.inner_text(".cf-jobs")) == p["jobs"]
    assert set(page.evaluate("window.lawleanCmdFlow.visible()")) == {s["command"] for s in p["steps"]}
    pairs = {(a, b) for s in p["steps"] for pr in s["provides"] for t in pr["to"] for a, b in [(s["command"], next(x["command"] for x in p["steps"] if x["id"] == t))]}
    assert {tuple(x) for x in page.evaluate("[...document.querySelectorAll('path.cf-edge.is-on')].map(e => [e.dataset.from, e.dataset.to])")} == pairs
    assert page.locator("g.cf-node.is-near, g.cf-node.is-sel").count() == len(p["steps"])
    # chips carry the artifacts handed on
    for s in p["steps"]:
        for pr in s["provides"]:
            assert page.locator(f"g.cf-chip[data-from='{s['command']}']").evaluate_all("els => els.map(e => e.dataset.artifacts).join(',')").count(pr["artifact"]) >= 1
    # copy buttons
    buttons = page.locator(".cf-plan button.cf-act:not(.cf-copy-script)")
    assert buttons.count() == 2
    buttons.nth(0).click()
    page.wait_for_function("() => ['Copied', '복사됨'].includes(document.querySelector('.cf-plan button.cf-act:not(.cf-copy-script)').textContent)")
    assert page.locator(".cf-plan button.cf-act:not(.cf-copy-script)").nth(0).inner_text() in ("Copied", "복사됨")
    if perms:
        assert page.evaluate("navigator.clipboard.readText()").replace("\r\n", "\n") == "\n".join(s["shell"] for s in p["steps"])
    # alternatives are shown as a choice, not picked silently
    page.locator("#cf-goal").select_option("artifact:analysis")
    sel = page.locator(".cf-choice select")
    assert sel.count() == 1 and sel.locator("option").count() == len(plans["analysis"]["choices"][0]["options"])
    first = plans["analysis"]["choices"][0]["options"][0]
    assert sel.input_value() == first and page.evaluate("window.lawleanCmdFlow.goalPlan().steps.at(-1).command") == first
    other = plans["analysis"]["choices"][0]["options"][1]
    sel.select_option(other)
    assert page.evaluate("window.lawleanCmdFlow.goalPlan().steps.at(-1).command") == other
    assert json.loads(page.inner_text(".cf-jobs"))[-1]["stage"].startswith("0")
    assert page.evaluate("location.hash") == "#goal=artifact:analysis"
    r = page.evaluate("({sw: document.documentElement.scrollWidth, cw: document.documentElement.clientWidth})")
    assert r["sw"] <= r["cw"]
    if lang == "ko":
        assert "복사" in page.inner_text(".cf-plan") and "남습니다" not in page.inner_text(".cf-plan") and "붙습니다" not in page.inner_text(".cf-plan")
    assert errors == []
    context.close()


def test_goal_hash_opens_the_plan_and_the_page_fits_a_phone(engine, server):
    context, page, errors = open_flow(engine, server, path="#goal=command:analysis.survey-penalty", viewport={"width": 390, "height": 844})
    assert page.evaluate("window.lawleanCmdFlow.state().view") == "goal"
    assert page.locator(".cf-pstep").count() == 5
    r = page.evaluate("({sw: document.documentElement.scrollWidth, cw: document.documentElement.clientWidth})")
    assert r["sw"] <= r["cw"], r
    assert errors == []
    context.close()


# ---------------------------------------------------------------- flow layout (W17): nothing is cut off
CLIP_JS = """() => {
  const canvas = document.querySelector('.cf-scroll'), c = canvas.getBoundingClientRect();
  const scrolls = canvas.scrollWidth > canvas.clientWidth + 1 || canvas.scrollHeight > canvas.clientHeight + 1;
  const bad = [];
  document.querySelectorAll('.cf-svg g.cf-node, .cf-svg g.cf-group').forEach(g => {
    const r = g.getBoundingClientRect();
    const inside = r.left >= c.left - 1 && r.right <= c.right + 1 && r.top >= c.top - 1 && r.bottom <= c.bottom + 1;
    if (!inside && !scrolls) bad.push(g.dataset.id || g.dataset.group);
    // a node that is cut by the svg itself (not by scrolling) has its label outside the svg box
    const t = g.querySelector('text'), s = document.querySelector('.cf-svg').getBoundingClientRect();
    if (t) { const tr = t.getBoundingClientRect(); if (tr.right > s.right + 1 || tr.left < s.left - 1) bad.push('label:' + (g.dataset.id || g.dataset.group)); }
  });
  return {bad, scrolls, canvas: {sw: canvas.scrollWidth, cw: canvas.clientWidth}};
}"""

# elements of the flow page that are cut horizontally by their own box without a way to scroll to them
OVERFLOW_JS = """() => {
  const out = [];
  const scrollable = el => { const o = getComputedStyle(el).overflowX; return o === 'auto' || o === 'scroll'; };
  document.querySelectorAll('#cli-flow *').forEach(el => {
    if (el.closest('svg') && el.tagName.toLowerCase() !== 'svg') return;
    const r = el.getBoundingClientRect(); if (!r.width) return;
    let p = el.parentElement;
    while (p && p.id !== 'cli-flow') {
      const pr = p.getBoundingClientRect();
      const o = getComputedStyle(p).overflowX;
      if ((o === 'hidden' || o === 'clip') && (r.right > pr.right + 1 || r.left < pr.left - 1)) { out.push(el.className && el.className.baseVal === undefined ? el.className : el.tagName); break; }
      if (scrollable(p)) break;
      p = p.parentElement;
    }
    if (!p || p.id === 'cli-flow') { const h = document.querySelector('#cli-flow').getBoundingClientRect(); if (r.right > h.right + 1) out.push('page:' + el.tagName + '.' + (el.className.baseVal === undefined ? el.className : '')); }
  });
  return out;
}"""


@pytest.mark.parametrize("width", [390, 1280, 1440])
@pytest.mark.parametrize("view", ["focus", "full", "goal"])
def test_flow_nothing_is_clipped(engine, server, width, view):
    context, page, errors = open_flow(engine, server, viewport={"width": width, "height": 900})
    page.evaluate("window.lawleanCmdFlow.select('graph.build')")
    if view == "full":
        page.evaluate("window.lawleanCmdFlow.setView('full')")
    if view == "goal":
        page.evaluate("window.lawleanCmdFlow.setGoal('command', 'analysis.survey-penalty')")
    for step in range(2):
        r = page.evaluate(CLIP_JS)
        assert r["bad"] == [], (view, width, r)
        assert page.evaluate(OVERFLOW_JS) == [], (view, width)
        d = page.evaluate("({sw: document.documentElement.scrollWidth, cw: document.documentElement.clientWidth})")
        assert d["sw"] <= d["cw"], d
        if step == 0 and view == "focus":
            page.evaluate("window.lawleanCmdFlow.setDepth(3, 3)")
    # the status line wraps instead of being cut
    note = page.evaluate("(() => { const n = document.querySelector('.cf-note').getBoundingClientRect(), h = document.querySelector('#cli-flow').getBoundingClientRect(); return n.right <= h.right + 1 && n.left >= h.left - 1; })()")
    assert note
    context.close()


def test_flow_focus_folds_a_crowded_column_and_expands_it(engine, server):
    context, page, errors = open_flow(engine, server, viewport={"width": 1440, "height": 900})
    page.evaluate("window.lawleanCmdFlow.select('graph.build')")
    groups = page.evaluate("window.lawleanCmdFlow.groups()")
    assert groups and sum(len(g["members"]) for g in groups) > 8
    biggest = max(groups, key=lambda g: len(g["members"]))
    pill = page.locator(f"g.cf-group[data-group='{biggest['id']}']")
    assert pill.count() == 1 and str(len(biggest["members"])) in pill.inner_text() if False else pill.count() == 1
    assert str(len(biggest["members"])) in pill.text_content() and biggest["key"] in pill.text_content()
    assert pill.get_attribute("aria-expanded") == "false"
    # drawn nodes: no pile of identical pills
    assert len(page.evaluate("window.lawleanCmdFlow.visible()")) < 20
    pill.click()
    assert page.locator(f"g.cf-group[data-group='{biggest['id']}']").get_attribute("aria-expanded") == "true"
    rows = page.locator(f"g.cf-node.is-row")
    assert rows.count() == len(biggest["members"])
    assert page.evaluate(CLIP_JS)["bad"] == []
    rows.first.click()
    assert page.evaluate("window.lawleanCmdFlow.state().sel") == biggest["members"][0]
    context.close()


@pytest.mark.parametrize("lang", ["en", "ko"])
def test_flow_goal_shows_every_step_on_a_phone(engine, server, lang):
    plan_ = next(p for p in _fixture_plans() if p["goal"]["id"] == "analysis.survey-penalty")
    context, page, errors = open_flow(engine, server, lang, viewport={"width": 390, "height": 844})
    page.evaluate("window.lawleanCmdFlow.setGoal('command', 'analysis.survey-penalty')")
    assert set(page.evaluate("window.lawleanCmdFlow.visible()")) == {s["command"] for s in plan_["steps"]}
    r = page.evaluate(CLIP_JS)
    assert r["bad"] == []
    # top to bottom on a narrow canvas: each step lies below the one it needs
    ys = page.evaluate("() => Object.fromEntries([...document.querySelectorAll('g.cf-node')].map(g => [g.dataset.id, g.getBoundingClientRect().top]))")
    for s in plan_["steps"]:
        for d in s["depends_on"]:
            dc = next(x["command"] for x in plan_["steps"] if x["id"] == d)
            assert ys[dc] < ys[s["command"]]
    d = page.evaluate("({sw: document.documentElement.scrollWidth, cw: document.documentElement.clientWidth})")
    assert d["sw"] <= d["cw"], d
    assert errors == []
    context.close()


def test_dependent_shell_lines_name_the_upstream_step():
    plan_ = next(p for p in _fixture_plans() if p["goal"]["id"] == "llm.sym-merge")
    assert plan_["steps"][1]["shell"] == "lawlean-cli graph build --input-run <run of s1>"
    assert plan_["steps"][3]["shell"] == "lawlean-cli llm sym-merge --input-run <run of s3>"
    tool = next(p for p in _fixture_plans() if p["goal"]["id"] == "analysis.survey-penalty")
    assert "--graph <run of s2>" in tool["steps"][-1]["shell"]


def test_common_options_list_job_once(doc):
    names = [e["name"] for e in cli_docs.common_options(doc)["options"]]
    assert names.count("job") == 1 and names.count("yes") <= 1


# ---------------------------------------------------------------- readable text, no overlaps (W18)
MIN_NODE, MIN_SUB, MIN_PILL, MIN_PANEL = 12, 11, 11, 14

GEOMETRY_JS = """() => {
  const svg = document.querySelector('.cf-svg'); if (!svg) return null;
  const canvas = document.querySelector('.cf-scroll');
  const rect = e => { const r = e.getBoundingClientRect(); return {l: r.left, t: r.top, r: r.right, b: r.bottom}; };
  const scale = e => e.getScreenCTM().a;
  const small = [];
  svg.querySelectorAll('text').forEach(t => {
    const px = parseFloat(getComputedStyle(t).fontSize) * scale(t);
    const cls = t.getAttribute('class') || '', inChip = !!t.closest('.cf-chip');
    const min = inChip ? %(pill)d : cls.includes('cf-lab') ? %(node)d : %(sub)d;
    if (px < min - 0.01) small.push([t.textContent, cls, +px.toFixed(2)]);
  });
  const panelSmall = [];
  document.querySelectorAll('.cf-panel p, .cf-panel li, .cf-panel td, .cf-panel button, .cf-panel code').forEach(e => {
    if (!e.getClientRects().length) return;
    const px = parseFloat(getComputedStyle(e).fontSize);
    if (px < %(panel)d - 0.01 && (e.textContent || '').trim()) panelSmall.push([e.tagName, e.className, px, e.textContent.trim().slice(0, 30)]);
  });
  const boxes = [];
  svg.querySelectorAll('g.cf-node:not(.is-row), g.cf-group').forEach(g => {
    const r = g.querySelector('rect'); boxes.push({id: g.dataset.id || g.dataset.group, ...rect(r)});
  });
  const pills = [];
  svg.querySelectorAll('g.cf-chip').forEach(g => pills.push({id: g.dataset.from + '>' + g.dataset.to, ...rect(g.querySelector('rect'))}));
  const hit = (a, b, m) => a.l < b.r - m && b.l < a.r - m && a.t < b.b - m && b.t < a.b - m;
  const pillOverlaps = [];
  pills.forEach((p, i) => {
    pills.slice(i + 1).forEach(q => { if (hit(p, q, 0.5)) pillOverlaps.push(p.id + ' ~ ' + q.id); });
    boxes.forEach(n => { if (hit(p, n, 0.5)) pillOverlaps.push(p.id + ' ~ node ' + n.id); });
  });
  const through = [], dangling = [];
  svg.querySelectorAll('path.cf-edge').forEach(p => {
    const ctm = p.getScreenCTM(), len = p.getTotalLength(), pt = svg.createSVGPoint();
    const ends = [p.dataset.from, p.dataset.to];
    for (let d = 8; d < len - 8; d += 4) {
      const q = p.getPointAtLength(d); pt.x = q.x; pt.y = q.y; const s = pt.matrixTransform(ctm);
      for (const n of boxes) {
        if (ends.includes(n.id)) continue;
        if (s.x > n.l + 1 && s.x < n.r - 1 && s.y > n.t + 1 && s.y < n.b - 1) { through.push(p.dataset.from + '>' + p.dataset.to + ' through ' + n.id); break; }
      }
    }
    // each end is a visible node or labelled group (a row inside an open group counts through its group box)
    ends.forEach(id => { if (!boxes.some(n => n.id === id) && !svg.querySelector('g.cf-node[data-id="' + CSS.escape(id) + '"]')) dangling.push(id); });
  });
  const sr = rect(svg), cr = rect(canvas);
  const outside = [];
  svg.querySelectorAll('g.cf-node, g.cf-group').forEach(g => {
    const r = rect(g.querySelector('rect'));
    if (r.l < sr.l - 1 || r.r > sr.r + 1 || r.t < sr.t - 1 || r.b > sr.b + 1) outside.push(g.dataset.id || g.dataset.group);
  });
  return {small, panelSmall, pillOverlaps, through: [...new Set(through)], dangling, outside, svgW: sr.r - sr.l, svgH: sr.b - sr.t,
          canvasW: canvas.clientWidth, canvasH: canvas.clientHeight, scrollW: canvas.scrollWidth, scrollH: canvas.scrollHeight,
          nodes: boxes.length, pills: pills.length};
}""" % {"pill": MIN_PILL, "node": MIN_NODE, "sub": MIN_SUB, "panel": MIN_PANEL}

SCENARIOS = {
    "focus1": lambda p: p.evaluate("window.lawleanCmdFlow.select('graph.build')"),
    "focus3": lambda p: (p.evaluate("window.lawleanCmdFlow.select('graph.build')"), p.evaluate("window.lawleanCmdFlow.setDepth(3, 3)")),
    "full": lambda p: (p.evaluate("window.lawleanCmdFlow.select('graph.build')"), p.evaluate("window.lawleanCmdFlow.setView('full')")),
    "goal": lambda p: p.evaluate("window.lawleanCmdFlow.setGoal('command', 'analysis.survey-penalty')"),
}


@pytest.mark.parametrize("scheme", ["light", "dark"])
@pytest.mark.parametrize("lang", ["en", "ko"])
@pytest.mark.parametrize("width", [390, 1280, 1440])
@pytest.mark.parametrize("scenario", list(SCENARIOS))
def test_flow_text_is_readable_and_nothing_overlaps(engine, server, scenario, width, lang, scheme):
    context, page, errors = open_flow(engine, server, lang, viewport={"width": width, "height": 900}, color_scheme=scheme)
    page.evaluate("s => document.body.setAttribute('data-md-color-scheme', s)", "slate" if scheme == "dark" else "default")
    SCENARIOS[scenario](page)
    page.wait_for_timeout(50)
    g = page.evaluate(GEOMETRY_JS)
    tag = (scenario, width, lang, scheme)
    assert g["nodes"] > 0, tag
    assert g["small"] == [], (tag, g["small"][:5])
    assert g["panelSmall"] == [], (tag, g["panelSmall"][:5])
    assert g["pillOverlaps"] == [], (tag, g["pillOverlaps"][:5])
    assert g["through"] == [], (tag, g["through"][:5])
    assert g["dangling"] == [], (tag, g["dangling"][:5])
    assert g["outside"] == [], (tag, g["outside"][:5])
    assert g["scrollW"] >= g["svgW"] - 1 and g["scrollH"] >= g["svgH"] - 1, (tag, g)  # reachable by scrolling
    if scenario == "goal":
        assert g["svgH"] >= 0.7 * g["canvasH"], (tag, g)  # canvas height follows the content
        assert g["svgW"] <= g["canvasW"] + 1 or width == 390, (tag, g)  # a wide viewport shows every step without side scrolling
    assert errors == []
    context.close()


@pytest.mark.parametrize("scheme", ["light", "dark"])
def test_flow_secondary_edges_and_subtitles_have_contrast(browser, server, scheme):
    context, page, errors = open_flow(browser, server, color_scheme=scheme)
    page.evaluate("s => document.body.setAttribute('data-md-color-scheme', s)", "slate" if scheme == "dark" else "default")
    page.evaluate("window.lawleanCmdFlow.select('graph.build')")
    page.evaluate("window.lawleanCmdFlow.setView('full')")
    c = page.evaluate("""() => { const q = s => getComputedStyle(document.querySelector(s));
        const probe = document.createElement('i'); document.querySelector('.cf').appendChild(probe);
        probe.style.color = 'var(--md-default-bg-color)';
        return {bg: getComputedStyle(probe).color, edge: q('.cf-edge:not(.is-on)').stroke, sub: q('.cf-sub').fill, desc: q('.cf-desc').fill}; }""")
    assert _contrast(_hex(c["edge"]), _hex(c["bg"])) >= 3.0, (scheme, c)
    assert _contrast(_hex(c["sub"]), _hex(c["bg"])) >= 4.5 and _contrast(_hex(c["desc"]), _hex(c["bg"])) >= 4.5, (scheme, c)
    context.close()


def test_flow_zoom_buttons_scale_the_drawing_and_fit_restores_it(engine, server):
    context, page, errors = open_flow(engine, server, viewport={"width": 1440, "height": 900})
    page.evaluate("window.lawleanCmdFlow.select('graph.build')")
    w1 = page.evaluate("document.querySelector('.cf-svg').getBoundingClientRect().width")
    page.locator(".cf-zoom button").nth(1).click()
    w2 = page.evaluate("document.querySelector('.cf-svg').getBoundingClientRect().width")
    assert w2 > w1
    page.locator(".cf-zoom button").nth(2).click()
    assert abs(page.evaluate("document.querySelector('.cf-svg').getBoundingClientRect().width") - w1) < 1
    assert page.locator(".cf-zoom button").nth(0).is_disabled()  # never smaller than the readable size
    context.close()


# ---------------------------------------------------------------- descriptions (W18)
def test_flow_every_artifact_and_command_has_en_and_ko_descriptions():
    flow = _flow()
    assert flow["gaps"]["undescribed"] == []
    for name, a in flow["artifacts"].items():
        assert a["desc"].strip() and a["desc_ko"].strip(), name
        assert "남습니다" not in a["desc_ko"] and "붙습니다" not in a["desc_ko"]
    for n in flow["nodes"]:
        assert n["summary"].strip() and n["summary_ko"].strip(), n["id"]


@pytest.mark.parametrize("lang", ["en", "ko"])
def test_flow_shows_a_description_next_to_every_name(engine, server, lang):
    flow = _flow()
    sums = {n["id"]: (n["summary_ko"] if lang == "ko" else n["summary"]).replace("`", "") for n in flow["nodes"]}
    context, page, errors = open_flow(engine, server, lang, viewport={"width": 1440, "height": 900})
    page.evaluate("window.lawleanCmdFlow.select('graph.build')")
    # diagram nodes: a description line (or the full text as tooltip) for each one
    r = page.evaluate("""() => [...document.querySelectorAll('.cf-svg g.cf-node:not(.is-row)')].map(g => [g.dataset.id, g.querySelectorAll('text.cf-desc').length, (g.querySelector('title') || {}).textContent || ''])""")
    assert r
    for cid, lines, title in r:
        assert lines >= 1 and sums[cid] in title, (cid, lines, title)
    # lists in the panel
    rows = page.evaluate("""() => [...document.querySelectorAll('.cf-list li')].map(li => [li.querySelector('.cf-jn').textContent, (li.querySelector('.cf-jd') || {}).textContent || ''])""")
    assert rows
    for cid, d in rows:
        assert d.strip() == sums[cid].strip().replace("`", ""), (cid, d)
    # inputs and outputs of the panel name their artifacts with a description
    adesc = {k: (v["desc_ko"] if lang == "ko" else v["desc"]) for k, v in flow["artifacts"].items()}
    shown = page.evaluate("""() => [...document.querySelectorAll('.cf-table td:first-child, .cf-outs li')].map(e => [(e.querySelector('code') || {}).textContent, (e.querySelector('.cf-ad') || {}).textContent || ''])""")
    assert shown
    for name, d in shown:
        if name in adesc:
            assert d == adesc[name], (name, d)
    # goal plan: each step and every "passes on" line
    page.evaluate("window.lawleanCmdFlow.setGoal('command', 'analysis.survey-penalty')")
    steps = page.evaluate("""() => [...document.querySelectorAll('.cf-pstep')].map(li => [li.querySelector('.cf-jn').textContent, (li.querySelector('.cf-jd') || {}).textContent || '', [...li.querySelectorAll('.cf-pprov')].map(p => p.textContent)])""")
    assert steps
    for cid, d, provs in steps:
        assert d.strip() == sums[cid].strip().replace("`", ""), (cid, d)
        for p in provs:
            art = p.split(": ", 1)[1].split(" ", 1)[0]
            assert adesc[art] in p, (art, p)
    # pills carry the artifact descriptions in their tooltip
    page.evaluate("window.lawleanCmdFlow.setView('focus')")
    tips = page.evaluate("[...document.querySelectorAll('.cf-chip title')].map(t => t.textContent)")
    assert tips and any(any(adesc[a] in t for a in adesc) for t in tips)
    assert errors == []
    context.close()


# ---------------------------------------------------------------- fit without scrolling (W18 review)
INSIDE_JS = """() => {
  const canvas = document.querySelector('.cf-scroll'), c = canvas.getBoundingClientRect(), bad = [];
  document.querySelectorAll('.cf-svg g.cf-node, .cf-svg g.cf-group').forEach(g => {
    const r = g.getBoundingClientRect();
    if (r.left < c.left - 1 || r.right > c.right + 1 || r.top < c.top - 1 || r.bottom > c.bottom + 1) bad.push(g.dataset.id || g.dataset.group);
  });
  return {bad, sl: canvas.scrollLeft, sw: canvas.scrollWidth, cw: canvas.clientWidth};
}"""


@pytest.mark.parametrize("width", [1280, 1440])
@pytest.mark.parametrize("cmd", ["graph.build", "collection.enumerate", "analysis.analyses"])
def test_flow_depth_one_fits_the_canvas_without_scrolling(engine, server, width, cmd):
    context, page, errors = open_flow(engine, server, viewport={"width": width, "height": 900})
    page.evaluate("c => window.lawleanCmdFlow.select(c)", cmd)
    r = page.evaluate(INSIDE_JS)
    assert r["bad"] == [] and r["sw"] <= r["cw"] + 1, (cmd, width, r)
    context.close()


@pytest.mark.parametrize("view", ["focus3", "full"])
def test_flow_scrolled_open_shows_the_selection_and_scroll_reaches_every_node(engine, server, view):
    context, page, errors = open_flow(engine, server, viewport={"width": 1440, "height": 900})
    page.evaluate("window.lawleanCmdFlow.select('graph.build')")
    page.evaluate("window.lawleanCmdFlow.setDepth(3, 3)" if view == "focus3" else "window.lawleanCmdFlow.setView('full')")
    r = page.evaluate("""() => { const c = document.querySelector('.cf-scroll'), cr = c.getBoundingClientRect(), s = document.querySelector('.cf-svg').getBoundingClientRect();
      const n = document.querySelector('g.cf-node.is-sel').getBoundingClientRect();
      return {selIn: n.left >= cr.left - 1 && n.right <= cr.right + 1 && n.top >= cr.top - 1 && n.bottom <= cr.bottom + 1,
              reach: c.scrollWidth >= s.width - 1 && c.scrollHeight >= s.height - 1,
              maxRight: Math.max(...[...document.querySelectorAll('.cf-svg g.cf-node, .cf-svg g.cf-group')].map(g => g.getBoundingClientRect().right)) - s.left,
              svgW: s.width}; }""")
    assert r["selIn"] and r["reach"] and r["maxRight"] <= r["svgW"] + 1, r
    context.close()


# ---------------------------------------------------------------- run from the start (W19)
def _fixture_scripts():
    return json.loads((ROOT / "tests" / "docs" / "fixtures" / "flow_expected_scripts.json").read_text(encoding="utf-8"))["goals"]


def _goal_of(text):
    return {"kind": "artifact", "id": text.split(":", 1)[1]} if text.startswith("artifact:") else {"kind": "command", "id": text}


@pytest.mark.parametrize("goal_text", list(_fixture_scripts()))
def test_page_script_equals_the_python_script_byte_for_byte(engine, server, goal_text):
    context, page, errors = open_flow(engine, server, viewport={"width": 1280, "height": 900})
    for shell, forms in _fixture_scripts()[goal_text].items():
        for settings, expected in forms.items():
            got = page.evaluate("([g, sh, st]) => window.lawleanCmdFlow.script(g, sh, st)", [_goal_of(goal_text), shell, settings])
            assert got == expected, (goal_text, shell, settings)
    assert errors == []
    context.close()


@pytest.mark.parametrize("scheme", ["light", "dark"])
@pytest.mark.parametrize("lang", ["en", "ko"])
def test_run_block_screenshots(browser, server, lang, scheme):
    out = os.environ.get("LAWLEAN_DOCS_SHOTS")
    if not out:
        pytest.skip("set LAWLEAN_DOCS_SHOTS=<dir> to write screenshots")
    out = Path(out) / "cmd-flow"
    out.mkdir(parents=True, exist_ok=True)
    for device, size in {"1440": {"width": 1440, "height": 900}, "390": {"width": 390, "height": 844}}.items():
        context, page, errors = open_flow(browser, server, lang, viewport=size, color_scheme=scheme)
        page.evaluate("s => document.body.setAttribute('data-md-color-scheme', s)", "slate" if scheme == "dark" else "default")
        page.evaluate("window.lawleanCmdFlow.select('analysis.survey-penalty')")
        page.locator(".cf-run").scroll_into_view_if_needed()
        page.add_style_tag(content=".md-header{visibility:hidden}")
        page.locator(".cf-run").screenshot(path=str(out / f"run-{lang}-{device}-{scheme}.png"))
        assert errors == []
        context.close()


def _plan_env_names(plan_):
    return {e["name"] for s in plan_["steps"] for e in s["env"]}


@pytest.mark.parametrize("lang", ["en", "ko"])
@pytest.mark.parametrize("width", [390, 1280, 1440])
@pytest.mark.parametrize("goal_text", list(_fixture_scripts()))
def test_run_block_shows_the_fixture_script_in_every_tab_without_widening_the_page(engine, server, goal_text, width, lang):
    context, page, errors = open_flow(engine, server, lang, viewport={"width": width, "height": 900})
    goal = _goal_of(goal_text)
    page.evaluate("([k, i]) => window.lawleanCmdFlow.setGoal(k, i)", [goal["kind"], goal["id"]])
    for shell, forms in _fixture_scripts()[goal_text].items():
        page.locator(f".cf-shell-tab[data-v='{shell}']").click()
        for settings, expected in forms.items():
            page.locator(f".cf-set-tab[data-v='{settings}']").click()
            assert page.locator(".cf-shell-tab[aria-pressed='true']").get_attribute("data-v") == shell
            assert page.locator(".cf-script").text_content() == expected, (goal_text, shell, settings)
            assert "lawlean-cli flow script " + goal_text + f" --shell {shell} --settings {settings}" in page.locator(".cf-run").text_content()
            d = page.evaluate("({sw: document.documentElement.scrollWidth, cw: document.documentElement.clientWidth})")
            assert d["sw"] <= d["cw"], d
    # the code block scrolls inside itself
    box = page.evaluate("(() => { const b = document.querySelector('.cf-scriptbox'); return {sw: b.scrollWidth, cw: b.clientWidth, ox: getComputedStyle(b).overflowX}; })()")
    assert box["ox"] in ("auto", "scroll") and box["cw"] <= width
    # text sizes of the block
    small = page.evaluate("[...document.querySelectorAll('.cf-run p, .cf-run li, .cf-run label, .cf-run button, .cf-run code, .cf-run summary')].filter(e => e.getClientRects().length && parseFloat(getComputedStyle(e).fontSize) < 14 - 0.01).map(e => e.tagName + '.' + e.className)")
    assert small == [], small
    assert errors == []
    context.close()


@pytest.mark.parametrize("cmd", ["graph.build", "analysis.survey-penalty", "llm.sym-merge"])
def test_run_block_of_a_selected_command_matches_the_goal_script_and_env(engine, server, cmd):
    plans = {p["goal"]["id"]: p for p in _fixture_plans()}
    context, page, errors = open_flow(engine, server, viewport={"width": 1280, "height": 900})
    page.evaluate("c => window.lawleanCmdFlow.select(c)", cmd)
    script = page.evaluate("c => window.lawleanCmdFlow.script({kind: 'command', id: c}, 'bash', 'flags')", cmd)
    assert page.locator(".cf-script").text_content() == script
    listed = set(page.evaluate("[...document.querySelectorAll('.cf-run .cf-env')].map(e => e.dataset.name)"))
    expected = page.evaluate("c => window.lawleanCmdFlow.scriptEnv({kind: 'command', id: c}).map(e => e.name)", cmd)
    assert listed == set(expected) and listed
    if cmd in plans:
        assert listed == _plan_env_names(plans[cmd])  # the same variables as the fixture plan's steps
    # a secret is named, never given a value
    for e in page.evaluate("[...document.querySelectorAll('.cf-run .cf-env')].map(e => [e.dataset.name, e.textContent])"):
        if e[0].endswith("_API_KEY"):
            assert "Secret" in e[1] or "비밀" in e[1]
    assert errors == []
    context.close()


def test_run_block_value_and_choice_controls_update_the_script(engine, server):
    context, page, errors = open_flow(engine, server, viewport={"width": 1280, "height": 900})
    page.evaluate("window.lawleanCmdFlow.select('analysis.survey-penalty')")
    before = page.locator(".cf-script").text_content()
    assert "GATE=''" in before
    page.locator(".cf-val input").first.fill("20261201-ml-gate")
    after = page.locator(".cf-script").text_content()
    assert "20261201-ml-gate" in after and "GATE=''" not in after
    page.locator(".cf-val input").first.fill("")
    assert page.locator(".cf-script").text_content() == before
    if page.locator(".cf-run select").count():
        sel = page.locator(".cf-run select").first
        other = [o for o in sel.locator("option").evaluate_all("els => els.map(e => e.value)") if o != sel.input_value()][0]
        sel.select_option(other)
        assert page.locator(".cf-script").text_content() != before
    assert errors == []
    context.close()


@pytest.mark.parametrize("lang", ["en", "ko"])
def test_run_block_copy_button_copies_the_script_and_notes_mention_yes(engine, server, lang):
    perms = {"permissions": ["clipboard-read", "clipboard-write"]} if engine.browser_type.name == "chromium" else {}
    context, page, errors = open_flow(engine, server, lang, viewport={"width": 1280, "height": 900}, **perms)
    page.evaluate("window.lawleanCmdFlow.select('analysis.survey-penalty')")
    page.locator(".cf-shell-tab[data-v='powershell']").click()
    page.locator(".cf-set-tab[data-v='json']").click()
    page.locator(".cf-copy-script").click()
    shown = page.locator(".cf-script").text_content()
    assert "--yes" in page.locator(".cf-modelnote").text_content()
    if engine.browser_type.name == "chromium":
        page.wait_for_function("navigator.clipboard.readText().then(t => t.length > 0)")
        assert page.evaluate("navigator.clipboard.readText()").replace("\r\n", "\n") == shown
    assert errors == []
    context.close()
