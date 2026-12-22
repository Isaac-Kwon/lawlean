# SPDX-License-Identifier: Apache-2.0
"""Multi-code build: validate IR chunks against the unit listing, emit Lean, review sheet and unit records."""
from __future__ import annotations

import hashlib
import json
import re
import shutil
import subprocess
from dataclasses import dataclass, field
from pathlib import Path

from . import emit, irparse, vocab
from .irparse import IRFile
from .model import ArticleIR, Issue, build_article, subject_classes
from .unitlist import CODES, CODE_ORDER, CodeUnits, check_integrity

SCHEMA = "lawlean.codes-unit/v1"
RESERVED = {"Form", "XrefKind", "CandidateKind", "Status", "UnitRecord", "Reading", "Xref", "Candidate", "PrecedentHook",
            "Alternative", "ArticleRecord", "articles", "Source", "Assumption", "Effect", "Period", "Quorum", "Scope",
            "Subject", "Anchor", "Uid", "Pred", "Rel", "World", "Entity", "Norm", "Modality", "Tier", "Vocab", "Framework"}
NOT_RECORDED = "not recorded"


@dataclass
class Result:
    code: str
    issues: list[Issue] = field(default_factory=list)
    articles: list[ArticleIR] = field(default_factory=list)
    coverage: dict = field(default_factory=dict)
    files: list[Path] = field(default_factory=list)
    records: list[dict] = field(default_factory=list)
    lake: dict | None = None

    @property
    def errors(self) -> list[Issue]:
        return [i for i in self.issues if i.severity == "error"]


def code_dir(codes_root: Path, code: str) -> Path:
    return codes_root / CODES[code][1]


def ir_dir(codes_root: Path, code: str) -> Path:
    return code_dir(codes_root, code) / "ir"


def part_name(chunk: str) -> str:
    m = re.search(r"(\d+)$", chunk)
    return f"Part{int(m.group(1)):03d}" if m else "Part" + re.sub(r"\W", "", chunk).title()


def ranges(units: CodeUnits, ids: list[str]) -> list[str]:
    """Compress ids (in listing order) into `A4..A130` runs, using only live articles as neighbours."""
    live = [a["unit_id"] for a in units.articles if not a["deleted"]]
    pos = {u: i for i, u in enumerate(live)}
    idx = sorted(pos[u] for u in ids if u in pos)
    out, i = [], 0
    while i < len(idx):
        j = i
        while j + 1 < len(idx) and idx[j + 1] == idx[j] + 1:
            j += 1
        a, b = units.short(live[idx[i]]), units.short(live[idx[j]])
        out.append(a if i == j else f"{a}..{b}")
        i = j + 1
    return out


def covered_elsewhere(codes_root: Path, code: str, units: CodeUnits) -> set[str]:
    """Articles already accepted for another code (only their `article` statements are read)."""
    done: set[str] = set()
    d = ir_dir(codes_root, code)
    for p in sorted(d.glob("*.codes")) if d.is_dir() else []:
        try:
            for a in irparse.parse_file(p).articles:
                done.add(units.full(a.short))
        except irparse.IRError:
            pass
    return done


def collect_ir(code: str, codes_root: Path, new_files: list[Path]) -> tuple[list[IRFile], list[Issue]]:
    issues: list[Issue] = []
    irs: dict[str, IRFile] = {}
    d = ir_dir(codes_root, code)
    new_stems = {p.stem for p in new_files}
    for p in sorted(d.glob("*.codes")) if d.is_dir() else []:
        if p.stem not in new_stems:
            irs[p.stem] = _parse(p, issues)
    for p in new_files:
        irs[p.stem] = _parse(p, issues)
    out = []
    for stem, ir in sorted(irs.items()):
        if ir is None:
            continue
        if ir.code and ir.code != code:
            issues.append(Issue("other", "error", Path(ir.path).name, f"IR says code {ir.code}, build is for {code}"))
        ir.chunk = ir.chunk or stem
        if not re.match(r"^[a-z_]+-[0-9]{3}$", ir.chunk):
            issues.append(Issue("other", "error", Path(ir.path).name, f"chunk id `{ir.chunk}` is not `<code>-<nnn>`"))
        out.append(ir)
    return out, issues


def _parse(p: Path, issues: list[Issue]) -> IRFile | None:
    try:
        return irparse.parse_file(p)
    except irparse.IRError as e:
        issues.append(Issue("other", "error", p.name, str(e)))
        return None


def verify_corpus(code: str, listing_dir: Path | None, workspace: Path) -> list[Issue]:
    """The unit listing must come from the pinned corpus file: HEAD is the pin and the file hash matches the listing's record."""
    out: list[Issue] = []
    lock = json.loads((workspace / "lawlean" / "corpus.lock.json").read_text(encoding="utf-8")) if (workspace / "lawlean" / "corpus.lock.json").exists() else None
    repo = workspace / "data" / "legalize-kr"
    if lock is None:
        lock_p = next((p for p in [Path(__file__).resolve().parents[3] / "corpus.lock.json"] if p.exists()), None)
        lock = json.loads(lock_p.read_text(encoding="utf-8")) if lock_p else None
    pin = next((c["commit"] for c in lock["corpora"] if c["name"] == "legalize-kr"), None) if lock else None
    try:
        head = subprocess.run(["git", "-C", str(repo), "rev-parse", "HEAD"], capture_output=True, text=True, encoding="utf-8").stdout.strip()
    except OSError:
        head = ""
    if not pin or head != pin:
        out.append(Issue("source_literal", "error", "corpus", f"legalize-kr HEAD {head[:8] or '?'} is not the pin {str(pin)[:8]}"))
    counts = (listing_dir / "counts.json") if listing_dir else None
    if counts and counts.exists():
        c = json.loads(counts.read_text(encoding="utf-8"))["codes"].get(code)
        f = repo / "kr" / c["file"] if c else None
        if not f or not f.exists() or hashlib.sha256(f.read_bytes()).hexdigest() != c["file_sha256"]:
            out.append(Issue("source_literal", "error", code, "corpus file hash differs from the one the unit listing was made from"))
    else:
        out.append(Issue("source_literal", "warn", code, "unit listing has no counts.json: its corpus file hash was not compared"))
    return out


def build_code(code: str, units: dict[str, CodeUnits], codes_root: Path, lean_root: Path, new_files: list[Path], *,
               expected: list[str] | None = None, lineage: dict | None = None, pin: str = "", write: bool = True,
               accept: bool = False, listing_dir: Path | None = None, workspace: Path | None = None,
               check_corpus: bool = True, lake: bool = False, lean_dir: Path | None = None) -> Result:
    res = Result(code)
    cu = units[code]
    bad = check_integrity(cu)
    if bad:
        res.issues.append(Issue("source_literal", "error", "units", f"{len(bad)} listed texts do not match their hash, e.g. {bad[0]}"))
    if check_corpus and workspace:
        res.issues += verify_corpus(code, listing_dir, workspace)
    irs, iss = collect_ir(code, codes_root, new_files)
    res.issues += iss
    classes = subject_classes(lean_root)
    seen: dict[str, str] = {}
    names: dict[str, str] = {}
    for ir in irs:
        for st in ir.articles:
            a = build_article(st, ir, cu, classes)
            res.issues += a.issues
            if a.uid in seen:
                res.issues.append(Issue("coverage", "error", a.src, f"{a.uid} is also interpreted in {seen[a.uid]}"))
                continue
            seen[a.uid] = a.src
            if a.name in names or a.name in RESERVED:
                res.issues.append(Issue("other", "error", a.src, f"declaration name `{a.name}` is {'reserved' if a.name in RESERVED else 'used by ' + names[a.name]}"))
            names[a.name] = a.src
            a.ir_stem = ir.path  # type: ignore[attr-defined]
            a.chunk = ir.chunk  # type: ignore[attr-defined]
            res.articles.append(a)
    res.articles.sort(key=lambda a: cu.by_id[a.uid]["order"] if a.uid in cu.by_id else 1 << 30)
    words, vis = vocab.merge(code, irs, codes_root, lean_root, set(names))
    res.issues += vis
    # cross-references
    done_other = {c: covered_elsewhere(codes_root, c, units[c]) for c in units if c != code}
    done_here = {a.uid for a in res.articles}
    laws = {u.law: c for c, u in units.items()}
    for a in res.articles:
        for x in a.xrefs:
            t = cu.full(x["target"])
            x["target"] = t
            c = laws.get(t.split(".")[0])
            where = f"{a.src} {a.short} xref {t}"
            if c is None:
                res.issues.append(Issue("xref", "warn", where, "law is not one of the six codes: unit existence not verified here", a.uid))
                continue
            if t not in units[c].by_id:
                res.issues.append(Issue("xref", "error", where, f"{t} does not exist in {c}", a.uid))
                continue
            if units[c].by_id[t]["deleted"]:
                res.issues.append(Issue("xref", "warn", where, "target is a deleted unit", a.uid))
            art = ".".join(t.split(".")[:2])
            if art not in (done_here if c == code else done_other[c]):
                x["pending"] = True
                a.repairs.append({"rule": "xref-pending", "detail": f"{t} is not interpreted yet; marked pending"})
    # coverage
    live = [r["unit_id"] for r in cu.articles if not r["deleted"]]
    missing = [u for u in live if u not in done_here]
    covered_units = sum(len(a.units) for a in res.articles)
    text_units = sum(1 for r in cu.rows if r["text"].strip() and not r["deleted"])
    res.coverage = {
        "code": code, "articles_total": len(cu.articles), "articles_live": len(live),
        "articles_deleted": len(cu.articles) - len(live), "articles_done": len(done_here), "articles_missing": len(missing),
        "units_with_text": text_units, "units_covered": covered_units, "missing_ranges": ranges(cu, missing),
    }
    if expected is not None:
        exp = [cu.full(e) for e in expected]
        miss = [u for u in exp if u not in done_here and u in cu.by_id and not cu.by_id[u]["deleted"]]
        extra_ids = [a.uid for a in res.articles if a.uid not in exp and any(Path(a.src.split(":")[0]).stem == Path(f).stem for f in new_files)]
        res.coverage["chunk_expected"] = len(exp)
        res.coverage["chunk_missing"] = [cu.short(u) for u in miss]
        for u in miss:
            res.issues.append(Issue("coverage", "error", "chunk", f"{cu.short(u)} is in the chunk but not interpreted"))
        for u in extra_ids:
            res.issues.append(Issue("coverage", "error", "chunk", f"{cu.short(u)} is interpreted but not in the chunk"))
    if res.errors or not write:
        _records(res, cu, lineage, pin, {})
        return res
    # ---- write
    cdir = code_dir(codes_root, code)
    if accept:
        (cdir / "ir").mkdir(parents=True, exist_ok=True)
        for p in new_files:
            if p.resolve() != (cdir / "ir" / p.name).resolve():
                shutil.copyfile(p, cdir / "ir" / p.name)
    reuse = emit.existing_sources(lean_root)
    law_title = code
    mod = CODES[code][1]
    prior_vocab = [c for c in vocab.earlier_codes(code) if (code_dir(codes_root, c) / "vocab.json").exists() and
                   any(not w["reuse"] for w in vocab.load(codes_root, c))]
    has_vocab = any(not w["reuse"] for w in words)
    vocab_codes = prior_vocab + ([code] if has_vocab else [])
    by_chunk: dict[str, list[ArticleIR]] = {}
    for a in res.articles:
        by_chunk.setdefault(a.chunk, []).append(a)  # type: ignore[attr-defined]
    parts, texts = [], {}
    for ir in irs:
        arts = by_chunk.get(ir.chunk, [])
        imports: set[str] = set()
        blocks = []
        for a in arts:
            txt, rep = emit.article_lean(a, cu.by_id[a.uid], cu, code, reuse, imports)
            a.repairs += rep
            a.lean_text = txt  # type: ignore[attr-defined]
            blocks.append(txt)
        pn = part_name(ir.chunk)
        parts.append(pn)
        rel = f"lean/Lawlean/Codes/{mod}/ir/{Path(ir.path).name}"
        texts[cdir / f"{pn}.lean"] = emit.part_file(code, law_title, ir.chunk, rel, blocks, imports, vocab_codes, pin)
    texts[cdir / "Vocab.lean"] = emit.vocab_file(code, words, prior_vocab) if has_vocab else None
    texts[codes_root / f"{mod}.lean"] = emit.code_module(code, sorted(set(parts)), [a.name for a in res.articles], has_vocab, prior_vocab)
    texts[cdir / "REVIEW.md"] = emit.review_md(code, cu, res.articles, res.coverage, _lineage(lineage))
    if not has_vocab and (cdir / "Vocab.lean").exists():
        (cdir / "Vocab.lean").unlink()
    for p in sorted(cdir.glob("Part*.lean")):
        if p not in texts:
            p.unlink()                     # a chunk whose IR was removed
    for p, t in texts.items():
        if t is not None:
            p.parent.mkdir(parents=True, exist_ok=True)
            p.write_text(t, encoding="utf-8", newline="\n")
            res.files.append(p)
    res.files.append(vocab.write(codes_root, code, words))
    res.files.append(write_top(codes_root))
    if lake and lean_dir:
        res.lake = run_lake(lean_dir, f"Lawlean.Codes.{mod}")
        if res.lake["returncode"] != 0:
            res.issues.append(Issue("other", "error", "lake build", f"lake build Lawlean.Codes.{mod} failed (see log)"))
    _records(res, cu, lineage, pin, {a.uid: emit.sha(getattr(a, "lean_text", "")) for a in res.articles})
    return res


def write_top(codes_root: Path) -> Path:
    mods = [CODES[c][1] for c in CODE_ORDER if (codes_root / f"{CODES[c][1]}.lean").exists()]
    p = codes_root.parent / "Codes.lean"
    p.write_text("-- SPDX-License-Identifier: Apache-2.0\nimport Lawlean.Codes.Framework\n" + "".join(f"import Lawlean.Codes.{m}\n" for m in mods) +
                 "\n/-!\n# Lawlean.Codes -- interpretations of the six basic codes (interpreted, unreviewed)\n\n"
                 "Framework (hand-written): `Codes/Framework.lean`. One generated module per code, written by `scripts/codes_build.py`\n"
                 "from the IR in `Codes/<Code>/ir/`. Format: `docs/method/codes-ir.md`.\n-/\n", encoding="utf-8", newline="\n")
    return p


def run_lake(lean_dir: Path, target: str) -> dict:
    r = subprocess.run(["lake", "build", target], cwd=lean_dir, capture_output=True, text=True, encoding="utf-8", errors="replace")
    return {"target": target, "returncode": r.returncode, "output": (r.stdout + r.stderr)[-6000:]}


def _lineage(lineage: dict | None) -> dict:
    l = dict(lineage or {})
    m = dict(l.get("model") or {})
    return {"model": {"name": m.get("name", NOT_RECORDED), "version": m.get("version", NOT_RECORDED)},
            "prompt_hash": l.get("prompt_hash", NOT_RECORDED), "run_id": l.get("run_id", NOT_RECORDED),
            "chunk_id": l.get("chunk_id", NOT_RECORDED)}


def _records(res: Result, cu: CodeUnits, lineage: dict | None, pin: str, lean_hash: dict[str, str]) -> None:
    """One `lawlean.codes-unit/v1` record per interpreted article (field names of PLAN_F6 section 5)."""
    base = _lineage(lineage)
    mod = CODES[res.code][1]
    for a in res.articles:
        row = cu.by_id.get(a.uid)
        if not row:
            continue
        mine = lambda chk: [i for i in res.issues if i.check == chk and i.severity == "error" and i.article == a.uid]  # noqa: E731
        chk = lambda name, bad: {"name": name, "result": "fail" if bad else "pass"}  # noqa: E731
        checks = [chk("coverage", mine("coverage")), chk("source_literal", [i for i in res.issues if i.check == "source_literal" and i.severity == "error"]),
                  chk("xref", mine("xref")),
                  {"name": "lake_build", "result": NOT_RECORDED if res.lake is None else ("pass" if res.lake["returncode"] == 0 else "fail")},
                  {"name": "judge", "result": NOT_RECORDED}]
        rec = {
            "schema": SCHEMA, "unit_id": a.uid, "code": res.code, "unit_text_hash": row.get("subtree_sha256") or row["text_sha256"],
            "corpus_pin": pin or NOT_RECORDED, "future_tag": row.get("future_tag"),
            "reading": [{"text": t, **({"part": p} if p else {})} for p, t in a.readings],
            "assumptions": [{"name": s["name"], "claim": s["claim"], "basis": s["basis"], **({"alternative": s["alternative"]} if s["alternative"] else {})} for s in a.assumptions],
            "questions": list(a.questions),
            "xrefs": [{"kind": emit_ko(x["kind"]), "target": x["target"], **({"pending": True} if x.get("pending") else {}), **({"note": x["note"]} if x["note"] else {})} for x in a.xrefs],
            "candidates": [{"kind": c["kind"], "text": c["text"], **({"related": c["related"]} if c["related"] else {})} for c in a.candidates],
            "precedent_hooks": list(a.hooks),
            "lean_name": f"Lawlean.Codes.{mod}.{a.name}", "lean_hash": lean_hash.get(a.uid),
            "lineage": {"model": base["model"], "prompt_hash": base["prompt_hash"], "run_id": base["run_id"],
                        "chunk_id": getattr(a, "chunk", base["chunk_id"]), "repairs": a.repairs, "checks": checks, "superseded_by": None},
        }
        res.records.append(rec)


def emit_ko(kind: str) -> str:
    from .model import XREF_EN
    return XREF_EN[kind]
