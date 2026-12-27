# SPDX-License-Identifier: Apache-2.0
""""제N조부터 제M조까지" (sym/p9): all the articles of the range reach the request and a deeming's scope, read from the
text at the pin. The reference extractor records the two ends only; a range whose law or articles cannot be decided is
marked as a range, and its two ends are not passed off as the whole of it."""
from __future__ import annotations

import re

_ART = r"제(\d+)조(?:의(\d+))?(?:제\d+항)?(?:제\d+호(?:의\d+)?)?"
RANGE = re.compile(_ART + r"\s*부터\s*(?:같은\s*(?:법|영|규칙)\s*)?" + _ART + r"\s*까지")


def _art(uid: str) -> tuple[str, int, int] | None:
    m = re.match(r"([^.]+)\.A(\d+)(?:_(\d+))?(?:\.|$)", uid or "")
    return (m[1], int(m[2]), int(m[3] or 0)) if m else None


def find(store, art_uid: str, text: str) -> list[dict]:
    """[{"text", "from", "to", "uids": [...] or None}] for each article range in the text. `from` and `to` are the ids of
    the ends where the references give one law for both, else None."""
    cited = [a for e in store.edges_from(art_uid) if e.get("kind") == "ref" for a in [_art(e.get("dst") or "")] if a]
    out, seen = [], set()
    for m in RANGE.finditer(text or ""):
        if m[0] in seen:
            continue
        seen.add(m[0])
        lo, hi = (int(m[1]), int(m[2] or 0)), (int(m[3]), int(m[4] or 0))
        laws = {law for law, a, b in cited if (a, b) == lo} & {law for law, a, b in cited if (a, b) == hi}
        item = {"text": m[0], "from": None, "to": None, "uids": None}
        if len(laws) == 1 and lo < hi:
            law = next(iter(laws))
            item["from"], item["to"] = (f"{law}.A{a}" + (f"_{b}" if b else "") for a, b in (lo, hi))
            have = {_art(uid)[1:]: (uid, art) for uid, art in (store.articles(law) if law in store.laws else ())}
            if lo in have and hi in have:
                item["uids"] = [uid for key, (uid, art) in sorted(have.items())
                                if lo <= key <= hi and not str(art.get("text") or "").strip().startswith("삭제")]
        out.append(item)
    return out


def block(found: list[dict]) -> str:
    """The lines a request carries about its ranges."""
    if not found:
        return ""
    lines = ["[범위 참조] \"…부터 …까지\" 는 사이의 조문을 모두 포함한다. scope 에는 아래의 조문을 전부 넣는다."]
    for r in found:
        lines.append(f"  - \"{r['text']}\" → " + (", ".join(r["uids"]) if r["uids"] else
                     "범위를 풀지 못함: 양 끝만 uids 에 넣지 말고 scope 에 \"ranges\": [원문] 으로 적는다"))
    return "\n".join(lines)


def expand(ans: dict | None, found: list[dict]) -> int:
    """A scope that names both ends of a resolved range gets every article of it; the ends of an unresolved one are
    replaced by the range itself (`scope["ranges"]`). Safe to apply again. Returns the scopes changed."""
    n = 0
    for d in (ans or {}).get("deemings") or []:
        scope = d.get("scope") if isinstance(d, dict) else None
        uids = scope.get("uids") if isinstance(scope, dict) else None
        if not isinstance(uids, list) or not all(isinstance(u, str) for u in uids):
            continue
        for r in found or []:
            if not (r["from"] and r["from"] in uids and r["to"] in uids):
                continue
            if r["uids"]:
                more = [u for u in r["uids"] if u not in uids]
                if not more:
                    continue
                at = uids.index(r["to"])
                uids[at:at] = more
            else:
                uids[:] = [u for u in uids if u not in (r["from"], r["to"])]
                scope.setdefault("ranges", []).append(r["text"])
            n += 1
    return n
