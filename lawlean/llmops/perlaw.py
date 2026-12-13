# SPDX-License-Identifier: Apache-2.0
"""Per-law batching (13_sym_run --per-law): plan order, definition articles, law glossary.

Plan order: the laws keep their first-appearance order, each law's articles are contiguous and its definition
articles come first. A batch run submits the definition articles of every law in the first round and the rest
after they are validated, so the other articles see the symbols the definitions introduced.

The glossary (the defined terms of the law and of its parent law) is a second system block, identical for every
article of the law. Without --per-law the system block holds no glossary: a defined term reaches the model only
through the [정의어] section of the packet of an article that uses it.

This mode is not replayed by batch_recover (it relies on batch_state.json, which the run keeps).
"""
from __future__ import annotations

import re

DEF_TITLE = re.compile(r"정의|용어")
GLOSSARY_CHARS = 12000      # per law; the rest is cut (the packet still lists the terms an article uses)
HEADER = "### 이 법령(및 상위 법령)의 정의어 — 같은 뜻의 말은 이 용어를 쓴다\n"


def _terms(store) -> dict:
    store._load_graph()     # noqa: SLF001
    return store._terms     # noqa: SLF001


def definition_articles(store, plan: list[tuple[str, str, str]]) -> set[str]:
    """Plan articles that are definition articles: titled 정의/용어, or defining two or more terms in full."""
    n: dict[str, int] = {}
    for t in _terms(store).values():
        if t.get("definition_text"):
            n[t.get("article", "")] = n.get(t.get("article", ""), 0) + 1
    arts: dict[str, dict] = {}
    out = set()
    for key, law, _ in plan:
        if law not in arts:
            arts[law] = dict(store.articles(law))
        if n.get(key, 0) >= 2 or DEF_TITLE.search(arts[law].get(key, {}).get("title") or ""):
            out.add(key)
    return out


def order_per_law(plan: list[tuple[str, str, str]], defs: set[str]) -> list[tuple[str, str, str]]:
    """Stable regrouping: by law (first appearance), definition articles first inside a law."""
    first: dict[str, int] = {}
    for i, (_, law, _) in enumerate(plan):
        first.setdefault(law, i)
    return sorted(plan, key=lambda r: (first[r[1]], r[0] not in defs))


def law_glossary(store, law: str, parent: str = "", limit: int = GLOSSARY_CHARS) -> str:
    """Glossary block of one law: parent law's terms, then its own. "" when neither defines a term."""
    def natural(s: str) -> list:
        return [int(x) if x.isdigit() else x for x in re.split(r"(\d+)", s)]

    lines, size = [], 0
    by_law: dict[str, list] = {}
    for t in _terms(store).values():
        by_law.setdefault(t.get("law_uid", ""), []).append(t)
    for uid in dict.fromkeys(x for x in (parent, law) if x):
        for t in sorted(by_law.get(uid, []), key=lambda t: (natural(t["defined_in"]), t["term"])):
            body = t.get("definition_text") or "(약칭 정의)"
            line = f"- {t['term']} [{t['defined_in']}] {body[:300]}"
            if size + len(line) > limit:
                return HEADER + "\n".join(lines) + "\n" if lines else ""
            lines.append(line)
            size += len(line) + 1
    return HEADER + "\n".join(lines) + "\n" if lines else ""
