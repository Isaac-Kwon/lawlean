# SPDX-License-Identifier: Apache-2.0
"""Generate the Lean modules of the treaty extension (Lawlean.Treaty) from a treaty_ext run.

Inputs (read only): `extension.jsonl` (one review record per constitutional unit, with the treaty provisions it was read against),
`treaties.tsv` (the treaty instruments of the cache) and `rights.tsv` (the right of each unit in one line).

  Lawlean/Treaty/Gen/Units.lean      the treaty instruments and every treaty provision as a unit (`ProvisionUnit`)
  Lawlean/Treaty/Gen/Records.lean    one `ExtRecord` per constitutional unit (verdict, partial flag, status inferred, links to the
                                     provision units), `holdsByTreaty_*` per record, and per eligible link a theorem that takes the
                                     domestic-effect hypothesis `DomesticEffect` of the provision as an argument

`Lawlean/Treaty/Basic.lean` and `Lawlean/Treaty.lean` are hand-written. Policy (PLAN_F6 section 17): the relation has status
`inferred`; the treaty provision is a unit to be interpreted like a statute unit; whether the treaty has domestic legal effect
(헌법 제6조제1항) is a separate open hypothesis that no relation assumes. The verdicts are data, not axioms of truth.
The output depends only on the three input files: the same files give the same bytes.

[한국어] 조약 확장 Lean 모듈 생성기. 확장 관계의 상태는 추론(inferred)이고, 조약 조항은 해석할 단위이며, 국내법적 효력은
어떤 관계도 전제하지 않는 열린 가설(`DomesticEffect`)로 정리의 인자가 된다.
"""
from __future__ import annotations

import csv
import hashlib
import json
import re
from dataclasses import dataclass, field
from pathlib import Path

FILES = ("Gen/Units.lean", "Gen/Records.lean")
INPUTS = ("extension.jsonl", "treaties.tsv", "rights.tsv")

VERDICT = {"treaty_extends": "treatyExtends", "treaty_same_class": "sameClass", "treaty_narrower": "narrower",
           "no_counterpart": "noCounterpart", "unclear": "unclear", "not_applicable": "notApplicable"}
ROLE = {"counterpart": "counterpart", "context": "context", "limit": "limit", "narrower_class": "narrowerClass",
        "analogue": "analogue", "adds_right_for_foreigners": "addsRightForForeigners"}
SENTENCE = {"first sentence": "S1", "second sentence": "S2", "third sentence": "S3", "last sentence": "SL",
            "second and third sentences": "S2S3", "chapeau": "Chapeau", "text": "Text"}
_ART = re.compile(r"^(\d+)((?:\([A-Za-z0-9]+\))*)(?:\s+(.+))?$")


def ident(s: str) -> str:
    return re.sub(r"[^0-9A-Za-z_]", "_", s)


def lit(s: str) -> str:
    """A Lean string literal."""
    s = s.replace("\\", "\\\\").replace('"', '\\"').replace("\r", "").replace("\n", "\\n").replace("\t", "\\t")
    return f'"{s}"'


def doc(*parts: str) -> str:
    s = " ".join(p for p in parts if p).replace("-/", "- /").replace("/-", "/ -").replace("\r", " ").replace("\n", " ")
    return f"/-- {s} -/"


def unit_id(serial: str, article: str) -> str:
    """Id of a treaty provision unit: T<serial>.A<article>[.P<paragraph>][.I<item>][.<subitem>][.<sentence>].
    `9(1)` is T231.A9.P1, `14(3)(g)` is T231.A14.P3.Ig, `40(2)(b)(i)` is T188.A40.P2.Ib.i (the pointer ids of treaty_units.tsv)."""
    m = _ART.match(article.strip())
    if not m:
        return f"T{serial}.A{ident(article.strip())}"
    parts = [f"A{m.group(1)}"]
    letters = 0
    for tok in re.findall(r"\(([A-Za-z0-9]+)\)", m.group(2)):
        if tok.isdigit():
            parts.append(f"P{tok}")
        elif letters == 0:
            parts.append(f"I{tok}")
            letters = 1
        else:
            parts.append(tok)
    if m.group(3):
        parts.append(SENTENCE.get(m.group(3).strip(), ident(m.group(3).strip())))
    return f"T{serial}." + ".".join(parts)


def sha256(p: Path) -> str:
    return hashlib.sha256(p.read_bytes()).hexdigest()


def reserved(text: str | None) -> bool:
    """A recorded reservation stands unless its record says it was withdrawn (and not 'no withdrawal record')."""
    if not text:
        return False
    t = text.lower()
    return not ("withdrawn" in t and "no withdrawal" not in t)


@dataclass
class Unit:
    id: str
    serial: str
    treaty: str
    article: str
    text_ko: str = ""
    in_force: str = ""
    reservation: str = ""


@dataclass
class Link:
    unit: str
    role: str
    holder: str


@dataclass
class Rec:
    unit: str
    article: str
    paragraph: str
    part: str
    holder: str
    holder_class: str
    kind: str
    right_summary: str
    verdict: str
    partial: bool
    limits_to_citizens: bool
    extends_to: str
    links: list[Link] = field(default_factory=list)

    @property
    def lean(self) -> str:
        return ident(self.unit)


@dataclass
class Data:
    run: str
    hashes: dict[str, str]
    instruments: list[dict]
    units: list[Unit]
    records: list[Rec]
    notes: dict


def read_tsv(p: Path) -> list[dict]:
    with p.open(encoding="utf-8", newline="") as fh:
        return list(csv.DictReader(fh, delimiter="\t"))


def load(run: Path) -> Data:
    for n in INPUTS:
        if not (run / n).exists():
            raise FileNotFoundError(f"{n} not found in run {run}")
    rows = [json.loads(line) for line in (run / "extension.jsonl").read_text(encoding="utf-8").splitlines() if line.strip()]
    rights = {r["unit"]: r for r in read_tsv(run / "rights.tsv")}
    treaties = read_tsv(run / "treaties.tsv")
    units: dict[str, Unit] = {}
    ids_by_key: dict[tuple, str] = {}
    records: list[Rec] = []
    for row in rows:
        if row["verdict"] not in VERDICT:
            raise ValueError(f"unknown verdict {row['verdict']!r} in unit {row['unit']}")
        nt = row.get("nationality_tied")
        rec = Rec(unit=row["unit"], article=row.get("article") or "", paragraph=row.get("paragraph") or "", part=row.get("part") or "",
                  holder=row.get("holder") or "", holder_class=row.get("holder_class") or "", kind=row.get("kind") or "",
                  right_summary=(rights.get(row["unit"]) or {}).get("right_summary", ""), verdict=VERDICT[row["verdict"]],
                  partial=bool(row.get("partial")), limits_to_citizens=bool(isinstance(nt, dict) and nt.get("treaty_limits_to_citizens")),
                  extends_to=row.get("extends_to") or "")
        for tp in row.get("treaty_provisions") or []:
            if tp["role"] not in ROLE:
                raise ValueError(f"unknown role {tp['role']!r} in unit {row['unit']}")
            key = (tp["treaty"], str(tp["serial"]), tp["article"])
            uid = ids_by_key.get(key)
            if uid is None:
                uid = unit_id(str(tp["serial"]), tp["article"])
                if uid in units:
                    raise ValueError(f"unit id {uid} is made from two articles: {tp['article']!r} and {units[uid].article!r}")
                ids_by_key[key] = uid
                units[uid] = Unit(uid, str(tp["serial"]), tp["treaty"], tp["article"])
            u = units[uid]
            if len(tp.get("text_ko") or "") > len(u.text_ko):          # excerpts differ per record: keep the fullest
                u.text_ko = tp["text_ko"]
            u.in_force = u.in_force or (tp.get("in_force_for_korea_from") or "")
            u.reservation = u.reservation or (tp.get("reservation") or "")
            rec.links.append(Link(uid, tp["role"], tp.get("holder") or ""))
        records.append(rec)
    idents = [r.lean for r in records]
    if len(set(idents)) != len(idents):
        raise ValueError("two constitutional units give the same Lean identifier")
    ulist = sorted(units.values(), key=lambda u: u.id)
    if len({ident(u.id) for u in ulist}) != len(ulist):
        raise ValueError("two treaty units give the same Lean identifier")
    serials = {u.serial for u in ulist}
    inst = [t for t in treaties if t["serial"] in serials]
    inst.sort(key=lambda t: int(t["serial"]) if t["serial"].isdigit() else 0)
    notes = {"units_without_instrument": sorted(serials - {t["serial"] for t in inst}),
             "units_without_text": [u.id for u in ulist if not u.text_ko],
             "records_without_rights_row": [r.unit for r in records if r.unit not in rights]}
    return Data(run.name, {n: sha256(run / n) for n in INPUTS}, inst, ulist, records, notes)


def header(d: Data, what: str) -> list[str]:
    return ["-- SPDX-License-Identifier: Apache-2.0",
            f"-- GENERATED by `lawlean-cli terms treaty-lean` from treaty_ext run {d.run}. Do not edit: fix the data and regenerate.",
            "-- Inputs (sha256 prefix): " + ", ".join(f"{n} {h[:12]}" for n, h in d.hashes.items()) + ".",
            f"-- {what}", ""]


def units_file(d: Data) -> str:
    L = header(d, "Treaty instruments and treaty provisions as units to be interpreted. No provision is asserted to have domestic effect.")
    L += ["import Lawlean.Treaty.Basic", "", "namespace Lawlean.Treaty", "", "namespace Gen", ""]
    for t in d.instruments:
        L += [doc(f"Instrument {t['serial']}: {t['name_ko']}"),
              f"def instrument_{ident(t['serial'])} : Instrument where",
              f"  serial := {lit(t['serial'])}", f"  treatyNo := {lit(t['treaty_no'])}", f"  nameKo := {lit(t['name_ko'])}",
              f"  nameEn := {lit(t['name_en'])}", f"  group := {lit(t['group'])}",
              f"  inForceForKorea := {lit(t['in_force_for_korea_from'])}", f"  reservations := {lit(t['reservations_in_cache'])}", ""]
    L += ["/-- The instruments of the run. -/", "def instruments : List Instrument :=",
          "  [" + ", ".join(f"instrument_{ident(t['serial'])}" for t in d.instruments) + "]", ""]
    for u in d.units:
        L += [doc(f"{u.treaty} art. {u.article} (unit {u.id}). Status of its domestic effect: open (`DomesticEffect`)."),
              f"def unit_{ident(u.id)} : ProvisionUnit where",
              f"  id := {lit(u.id)}", f"  treatySerial := {lit(u.serial)}", f"  treaty := {lit(u.treaty)}", f"  article := {lit(u.article)}",
              f"  textKo := {lit(u.text_ko)}", f"  inForceForKorea := {lit(u.in_force)}", f"  reservation := {lit(u.reservation)}",
              f"  reserved := {'true' if reserved(u.reservation) else 'false'}",
              f"  holders := [{', '.join(lit(h) for h in unit_holders(d, u.id))}]", ""]
    L += ["/-- Every treaty provision unit of the run. -/", "def units : List ProvisionUnit :=",
          "  [" + ", ".join(f"unit_{ident(u.id)}" for u in d.units) + "]", "",
          "set_option maxRecDepth 8192 in", f"theorem units_length : units.length = {len(d.units)} := rfl",
          "set_option maxRecDepth 8192 in", f"theorem instruments_length : instruments.length = {len(d.instruments)} := rfl",
          "", "end Gen", "", "end Lawlean.Treaty"]
    return "\n".join(L) + "\n"


def unit_holders(d: Data, uid: str) -> list[str]:
    """The holders of a provision as the review read them (distinct, sorted): the provision's own holder reading as data."""
    return sorted({l.holder for r in d.records for l in r.links if l.unit == uid and l.holder})


def eligible(r: Rec, link: Link, units: dict[str, Unit]) -> bool:
    return (r.verdict == "treatyExtends" and ROLE[link.role] in ("counterpart", "addsRightForForeigners")
            and not reserved(units[link.unit].reservation) and not r.limits_to_citizens and not r.partial)


def records_file(d: Data) -> str:
    units = {u.id: u for u in d.units}
    L = header(d, "One extension record per constitutional unit (status inferred; verdict and partial flag are data), the relation `holdsByTreaty` per record, and the theorems that derive a right through a treaty provision under its domestic-effect hypothesis.")
    L += ["import Lawlean.Treaty.Gen.Units", "", "namespace Lawlean.Treaty", "", "namespace Gen", ""]
    n_thm = 0
    thms: list[str] = []
    for r in d.records:
        names = []
        for i, k in enumerate(r.links):
            ln = f"link_{r.lean}_{i}"
            names.append(ln)
            L += [f"def {ln} : Link where", f"  unit := unit_{ident(k.unit)}", f"  role := Role.{ROLE[k.role]}", f"  holder := {lit(k.holder)}", ""]
        L += [doc(f"{r.article}{r.paragraph} {r.part}".strip() + f" (unit {r.unit}): {r.right_summary}".rstrip(": ") + f". Verdict {r.verdict}" + (", partial" if r.partial else "") + ". Status inferred."),
              f"def rec_{r.lean} : ExtRecord where",
              f"  unit := {lit(r.unit)}", f"  article := {lit(r.article)}", f"  paragraph := {lit(r.paragraph)}", f"  part := {lit(r.part)}",
              f"  writtenHolder := {lit(r.holder)}", f"  holderClass := {lit(r.holder_class)}", f"  kind := {lit(r.kind)}",
              f"  rightSummary := {lit(r.right_summary)}", f"  verdict := Verdict.{r.verdict}", f"  isPartial := {'true' if r.partial else 'false'}",
              "  status := Status.inferred", f"  limitsToCitizens := {'true' if r.limits_to_citizens else 'false'}",
              f"  extendsTo := {lit(r.extends_to)}", "  links := [" + ", ".join(names) + "]", ""]
        if r.links:
            L += [doc(f"The relation holdsByTreaty of unit {r.unit}: the holder of a linked treaty provision covers the person. No domestic effect, no verdict."),
                  f"def holdsByTreaty_{r.lean} (M : Model) (p : M.Person) : Prop := rec_{r.lean}.holdsByTreaty M p", ""]
        for i, k in enumerate(r.links):
            if not eligible(r, k, units):
                continue
            u = f"unit_{ident(k.unit)}"
            mem = "".join("List.Mem.tail _ (" for _ in range(i)) + "List.Mem.head _" + ")" * i
            thms += [doc(f"Unit {r.unit} read through {k.unit}: the right is held by a person the provision covers, GIVEN that the provision has domestic effect (헌법 제6조제1항), which is an argument and not assumed."),
                     f"theorem via_{r.lean}__{ident(k.unit)} (M : Model) (p : M.Person) (hde : DomesticEffect {u}) (hc : M.covers {u} p) :",
                     f"    RightHeld M rec_{r.lean} p :=",
                     f"  right_held_of_treaty M rec_{r.lean} link_{r.lean}_{i} p hde ⟨rfl, Or.inl rfl, rfl, rfl, rfl⟩ ({mem}) hc", ""]
            n_thm += 1
    L += ["/-- Every extension record of the run. -/", "def records : List ExtRecord :=",
          "  [" + ", ".join(f"rec_{r.lean}" for r in d.records) + "]", "",
          "set_option maxRecDepth 8192 in", f"theorem records_length : records.length = {len(d.records)} := rfl", ""]
    L += thms
    L += ["end Gen", "", "end Lawlean.Treaty"]
    return "\n".join(L) + "\n"


def generate(d: Data) -> dict[str, str]:
    return {"Gen/Units.lean": units_file(d), "Gen/Records.lean": records_file(d)}


def counts(d: Data, files: dict[str, str]) -> dict:
    units = {u.id: u for u in d.units}
    return {"modules": len(files), "records": len(d.records), "instruments": len(d.instruments), "provision_units": len(d.units),
            "links": sum(len(r.links) for r in d.records), "theorems": sum(1 for r in d.records for k in r.links if eligible(r, k, units)),
            "reserved_units": sum(1 for u in d.units if reserved(u.reservation)),
            **{f"verdict_{v}": sum(1 for r in d.records if r.verdict == v) for v in sorted(set(VERDICT.values()))}}


def write(files: dict[str, str], dest: Path) -> list[Path]:
    out = []
    for rel, text in files.items():
        p = dest / rel
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(text, encoding="utf-8", newline="\n")
        out.append(p)
    return out
