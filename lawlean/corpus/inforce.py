# SPDX-License-Identifier: Apache-2.0
"""In-force versions at a reference date, and their conversion to the legalize-kr markdown layout (PLAN F7.1, F7.2).

The pinned legalize-kr snapshot holds the latest promulgated text of every law. For laws whose latest text takes
effect after the reference date (or that have no articles) the text in force on the date is an older version. The
law.go.kr response cache lists every version (`eflawList`: 법령ID, 법령일련번호 = MST, 시행일자) and holds bodies as
`eflaw/<MST>-<efYd>.json` (the same shape as a fresh `lawService.do?target=eflaw` answer).

  select_versions   pure: which version of a law is in force on a date (latest 시행일자 <= date)
  classify_zero     zero-article laws: repeal stub / table only / other
  convert           eflaw JSON -> markdown with the frontmatter and heading structure of legalize-kr
  fetch_missing     fill the cache through the existing collector (scripts/collect_lawgo_all.py `request`)

No HTTP client lives here: the request, its refusal checks and the cache layout are those of the collector; this
module only names the jobs and writes what the collector's `request` returns. The API key is never written.
"""
from __future__ import annotations

import glob
import json
import re
import time
from pathlib import Path
from typing import Callable, Iterable

DATE = "20261209"
MAX_DATE = "99990101"


# ── F7.1: which version is in force ─────────────────────────────────────────────────────────────────

def read_list(cache: Path) -> dict[str, list[dict]]:
    """Rows of every cached `eflawList` page, by 법령ID (a 6-digit string). Rows hold MST and 시행일자 as strings."""
    rows: dict[str, list[dict]] = {}
    for f in sorted(glob.glob(str(Path(cache) / "eflawList" / "all*.json"))):
        doc = json.loads(Path(f).read_text(encoding="utf-8"))
        part = (doc.get("LawSearch") or {}).get("law") or []
        for r in [part] if isinstance(part, dict) else part:
            rows.setdefault(str(r.get("법령ID", "")), []).append(
                {"mst": str(r.get("법령일련번호", "")), "ef": str(r.get("시행일자", "")),
                 "promulgated": str(r.get("공포일자", "")), "no": str(r.get("공포번호", "")),
                 "code": str(r.get("현행연혁코드", "")), "amend": str(r.get("제개정구분명", "")),
                 "title": str(r.get("법령명한글", ""))})
    return rows


def select_versions(rows: list[dict], date: str = DATE) -> dict:
    """The version in force on `date` (YYYYMMDD) among the rows of one law.

    In force = latest 시행일자 <= date; ties (same day) go to the latest promulgation, then the larger MST.
    A version listed with several 시행일자 (parts taking effect on different days) appears as several rows with the
    same MST: `multi_ef` lists them. `status`: in_force | not_yet (every version later) | no_versions.
    """
    uniq = {(r["mst"], r["ef"]): r for r in rows}
    rows = list(uniq.values())
    if not rows:
        return {"status": "no_versions", "n_versions": 0}
    ok = [r for r in rows if r["ef"] <= date]
    out = {"n_versions": len(rows), "next_ef": min((r["ef"] for r in rows if r["ef"] > date), default=None)}
    if not ok:
        return {**out, "status": "not_yet", "first_ef": min(r["ef"] for r in rows)}
    best = max(ok, key=lambda r: (r["ef"], r["promulgated"], int(r["mst"] or 0)))
    same = sorted({r["ef"] for r in rows if r["mst"] == best["mst"]})
    same_day = [r["mst"] for r in ok if r["ef"] == best["ef"]]
    return {**out, "status": "in_force", "mst": best["mst"], "ef": best["ef"], "promulgated": best["promulgated"],
            "no": best["no"], "title": best["title"], "amend": best["amend"], "code": best["code"],
            "multi_ef": same if len(same) > 1 else [],
            "same_day_msts": sorted(set(same_day)) if len(set(same_day)) > 1 else []}


def zero_class(text: str, title: str = "") -> tuple[str, str]:
    """(class, detail) of a law file without article headings.

    class: repeal_stub (the text outside the 부칙 says the law is repealed, or only the 부칙 does),
    table_only (appendix tables listed in the frontmatter, no text), other.
    detail (for other): plain_text (unnumbered text, no 제N조), buchik_only, empty.
    """
    fm, _, body = text.lstrip("\ufeff").partition("\n---\n")
    main, _, rest = ("\n" + body).partition("\n## 부칙")
    main = re.sub(r"(?m)^#\s.*$", "", main).strip()
    if re.search(r"폐지한다|폐지함", main) or (not main and re.search(r"법.{0,30}폐지한다", rest)):
        return "repeal_stub", "repeal_clause_in_" + ("text" if main else "buchik")
    if "- 별표번호" in fm and not main:
        return "table_only", ""
    return "other", "plain_text" if main else ("buchik_only" if rest.strip() else "empty")


def plan(laws: Iterable[dict], versions: dict[str, list[dict]], date: str = DATE,
         read_text: Callable[[dict], str] | None = None) -> list[dict]:
    """One record per law that needs an in-force version at `date`.

    Every law is judged. It is listed when its pinned text takes effect after the date (late, or no effective date),
    has zero articles, or is stale (the version in force on the date has another MST than the pinned file). `laws` are rows of the graph run's laws.jsonl (uid, law_id, mst, title, kind, effective, n_articles,
    file). `need_overlay` is False only when the in-force version is the pinned text itself.
    """
    iso_date = f"{date[:4]}-{date[4:6]}-{date[6:]}"
    out = []
    for law in laws:
        late = not law.get("effective") or law["effective"] > iso_date
        zero = law.get("n_articles", 1) == 0
        sel = select_versions(versions.get(str(law["law_id"]), []), date)
        pinned_ef = str(law.get("effective") or "").replace("-", "")
        in_force = sel["status"] == "in_force"
        # stale pin: the pinned text is older than the version in force (another MST); same MST with a later
        # 시행일자 than the date (late) is a pin that is ahead
        stale = in_force and not late and sel["mst"] != str(law["mst"])
        if not (late or zero or stale):
            continue
        rec = {"uid": law["uid"], "law_id": str(law["law_id"]), "title": law["title"], "kind": law.get("kind"),
               "file": str(law["file"]).replace("\\", "/"), "pinned_mst": str(law["mst"]), "pinned_effective": pinned_ef,
               "n_articles": law.get("n_articles"), "reason": [r for r, f in (("late", late), ("stale_pin", stale), ("zero_articles", zero)) if f],
               **sel}
        if zero and read_text:
            rec["zero_class"], rec["zero_detail"] = zero_class(read_text(law), law["title"])
        else:
            rec["zero_class"] = rec["zero_detail"] = None
        rec["found"] = sel["status"] != "no_versions"
        same = in_force and sel["mst"] == rec["pinned_mst"] and (sel["ef"] == pinned_ef or not late)
        rec["need_overlay"] = sel["status"] == "in_force" and not same
        rec["pinned_is_in_force"] = same
        out.append(rec)
    return out


def plan_staged(laws: Iterable[dict], versions: dict[str, list[dict]], staged: dict[str, list[str]], date: str = DATE) -> list[dict]:
    """XK1: records for laws whose pinned MST is the one in force but that hold staged (not yet in force) articles.

    `staged` maps a law uid to its staged article uids (from `unitdates.staged_articles`). The record asks for the body of
    the version in force (its MST and 시행일자), the one `eflaw` request that shows which articles are in force; the
    builder only names the request, it fetches nothing. Same fields as `plan`, reason `staged_articles`.
    """
    out = []
    for law in laws:
        arts = staged.get(law["uid"])
        if not arts:
            continue
        sel = select_versions(versions.get(str(law["law_id"]), []), date)
        pinned_ef = str(law.get("effective") or "").replace("-", "")
        in_force = sel["status"] == "in_force"
        out.append({"uid": law["uid"], "law_id": str(law["law_id"]), "title": law["title"], "kind": law.get("kind"),
                    "file": str(law["file"]).replace("\\", "/"), "pinned_mst": str(law["mst"]), "pinned_effective": pinned_ef,
                    "n_articles": law.get("n_articles"), "reason": ["staged_articles"], **sel,
                    "zero_class": None, "zero_detail": None, "staged_articles": sorted(arts),
                    "found": sel["status"] != "no_versions", "need_overlay": in_force,
                    "pinned_is_in_force": False, "same_mst": in_force and sel["mst"] == str(law["mst"])})
    return out


def merge_plans(base: list[dict], extra: list[dict]) -> list[dict]:
    """`plan` rows plus `plan_staged` rows: a law in both keeps its row and gains the reason and the staged list."""
    rows = {r["uid"]: r for r in base}
    for e in extra:
        r = rows.get(e["uid"])
        if r is None:
            rows[e["uid"]] = e
        else:
            r["reason"] = [*r["reason"], *[x for x in e["reason"] if x not in r["reason"]]]
            r["staged_articles"] = e["staged_articles"]
    return list(rows.values())


# ── F7.2: eflaw JSON -> legalize-kr markdown ────────────────────────────────────────────────────────

def _list(x) -> list:
    return [] if x in (None, "") else x if isinstance(x, list) else [x]


def _flat(x) -> list[str]:
    out: list[str] = []
    for v in _list(x):
        out += _flat(v) if isinstance(v, list) else [str(v)]
    return out


def iso(d: str) -> str:
    d = str(d or "")
    return f"{d[:4]}-{d[4:6]}-{d[6:8]}" if len(d) == 8 and d.isdigit() else d


def _yaml_str(s: str) -> str:
    """Scalar as the pinned files write it: plain unless it would read back as another type or is empty."""
    s = str(s)
    if s == "" or re.fullmatch(r"[0-9]+", s) or re.fullmatch(r"[0-9]{4}-[0-9]{2}-[0-9]{2}", s) and False:
        return "'" + s.replace("'", "''") + "'"
    if re.match(r"^[\s\-?:,\[\]{}#&*!|>'\"%@`]", s) or re.search(r": | #|:$", s) or s != s.strip() \
            or s.lower() in ("true", "false", "null", "yes", "no", "on", "off", "~"):
        return "'" + s.replace("'", "''") + "'"
    return s


def _fix(s: str) -> str:
    """Text is kept as the API gives it (spacing differences between API snapshots are not normalized)."""
    return s


def _esc(s: str) -> str:
    return re.sub(r"^(\s*)((?:\d+(?:의\d+)*|[가-힣])\.)", lambda m: m.group(1) + m.group(2)[:-1] + "\\.", s, count=1)


def _article_head(a: dict) -> str:
    no = str(a.get("조문번호", "")).strip()
    br = str(a.get("조문가지번호", "") or "").strip()
    title = str(a.get("조문제목", "") or "").strip()
    head = f"제{no}조" + (f"의{br}" if br else "")
    return f"##### {head} ({title})" if title else f"##### {head}"


def _body_after_head(content: str, a: dict) -> str:
    """조문내용 starts with '제N조(제목)' (and 의N); what follows is the article's own text."""
    no = str(a.get("조문번호", "")).strip()
    br = str(a.get("조문가지번호", "") or "").strip()
    m = re.match(r"\s*제\s*" + re.escape(no) + r"조" + (r"의\s*" + re.escape(br) if br else "") + r"\s*(\([^)]*\))?\s*", content)
    return content[m.end():].strip() if m else content.strip()


def _text(v) -> str:
    """A text field: a string, or a list of lines (first line, then indented continuation lines)."""
    if isinstance(v, str):
        return _fix(v.strip())
    lines = [x for x in _flat(v)]
    if not lines:
        return ""
    cont = [" " + x.strip() for x in lines[1:] if x.strip()]
    return _fix("\n".join([lines[0].strip(), *cont]))


def _items(units: list, indent: str, lines: list[str]) -> None:
    for u in units:
        if not isinstance(u, dict):
            continue
        if "호내용" in u:
            lines.append(indent + _esc(_text(u["호내용"])))
            for m in _list(u.get("목")):
                if isinstance(m, dict):
                    lines.append(indent + "  " + _esc(_text(m.get("목내용", ""))))
        elif "목내용" in u:
            lines.append(indent + "  " + _esc(_text(u["목내용"])))


def convert_article(a: dict) -> list[str]:
    """Markdown blocks (separated by a blank line) of one 조문단위."""
    content = str(a.get("조문내용", "") or "")
    if a.get("조문여부") == "전문":
        txt = _fix(content.strip())
        m = re.match(r"제\s*\d+(?:의\d+)?\s*([편장절관])", txt)
        return ["#" * {"편": 1, "장": 2, "절": 3, "관": 4}[m.group(1)] + " " + txt] if m else [txt]
    blocks = [_article_head(a)]
    first = _fix(_body_after_head(content, a))
    paras = _list(a.get("항"))
    if isinstance(a.get("항"), dict):
        paras = [a["항"]]
    if first:
        blocks.append(first)
    for p in paras:
        if not isinstance(p, dict):
            continue
        lines: list[str] = []
        if "항내용" in p:
            txt = _text(p["항내용"])
            m = re.match(r"^([①-⑳㉑-㉟㊱-㊿]|\(\d+\)|<\d+>)\s*", txt)
            blocks.append(("**" + m.group(1) + "** " + txt[m.end():]) if m and m.group(1)[0] in "①②③④⑤⑥⑦⑧⑨⑩⑪⑫⑬⑭⑮⑯⑰⑱⑲⑳㉑㉒㉓㉔㉕㉖㉗㉘㉙㉚㉛㉜㉝㉞㉟㊱㊲㊳㊴㊵㊶㊷㊸㊹㊺㊻㊼㊽㊾㊿"
                          else txt)
        _items(_list(p.get("호")), "  ", lines)
        if lines:
            blocks.append("\n".join(lines))
    return blocks


def frontmatter(doc: dict, title_path: tuple[str, str] | None = None) -> str:
    info = doc["기본정보"]
    kind = info["법종구분"]["content"] if isinstance(info.get("법종구분"), dict) else str(info.get("법종구분", ""))
    ministry = info.get("소관부처")
    mins = [ministry.get("content", "")] if isinstance(ministry, dict) else _list(ministry)
    title = str(info.get("법령명_한글", "")).strip()
    lines = ["---", f"제목: {_yaml_str(title)}", f"법령MST: {info.get('법령MST') or doc.get('_mst', '')}",
             f"법령ID: {_yaml_str(info.get('법령ID', ''))}", f"법령구분: {_yaml_str(kind)}", "법령구분코드: ''",
             "소관부처:" if mins else "소관부처: ''"]
    lines += [f"- {m}" for m in mins]
    lines += [f"공포일자: {iso(info.get('공포일자'))}", f"공포번호: {_yaml_str(info.get('공포번호', ''))}",
              f"시행일자: {iso(info.get('시행일자'))}", "법령분야: ''", "상태: 시행",
              f"출처: https://www.law.go.kr/법령/{title.replace(' ', '')}"]
    tables = _list((doc.get("별표") or {}).get("별표단위")) if isinstance(doc.get("별표"), dict) else []
    if not tables:
        lines.append("첨부파일: []")
    else:
        lines.append("첨부파일:")
        for t in tables:
            lines += [f"- 별표번호: {_yaml_str(t.get('별표번호', ''))}", f"  별표가지번호: {_yaml_str(t.get('별표가지번호', ''))}",
                      f"  별표구분: {_yaml_str(t.get('별표구분', ''))}", f"  제목: {_yaml_str(t.get('별표제목', ''))}"]
            for key, label in (("별표서식파일링크", "파일링크"), ("별표서식PDF파일링크", "PDF링크")):
                if t.get(key):
                    lines.append(f"  {label}: https://www.law.go.kr{t[key]}")
    lines.append("---")
    return "\n".join(lines)


def convert(response: dict, mst: str | int | None = None) -> str:
    """Markdown text of one eflaw answer (`{"법령": {...}}`)."""
    doc = response["법령"]
    if mst is not None:
        doc = {**doc, "_mst": str(mst)}
    title = str(doc["기본정보"].get("법령명_한글", "")).strip()
    parts = [frontmatter(doc), "# " + title]
    units = (doc.get("조문") or {}).get("조문단위") if isinstance(doc.get("조문"), dict) else None
    for a in _list(units):
        if isinstance(a, dict):
            parts += convert_article(a)
    buchik = _list((doc.get("부칙") or {}).get("부칙단위")) if isinstance(doc.get("부칙"), dict) else []
    text = "\n\n".join(parts) + "\n"
    if buchik:
        units = ["\n\n\n".join(re.sub(r"^ {1,2}", "", _fix(p)) for p in _flat(b.get("부칙내용"))) for b in buchik]
        text += "\n## 부칙\n\n" + "\n\n".join(units) + "\n\n"
    return text
