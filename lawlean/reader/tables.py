# SPDX-License-Identifier: Apache-2.0
"""The pinned vocabulary tables of RE2: ``vocab/actors.tsv`` and ``vocab/filings.tsv``.

Both are plain tab-separated files, ``#`` lines are comments, and every row has a ``reason`` column that says where
the row comes from. ``tools`` below regenerates the count columns from a graph run (``from lawlean.reader import tables; tables.generate(graph_run_dir)``);
the choice of rows is made by hand and stays in ``ACTORS`` / ``FILINGS`` there.
"""
from __future__ import annotations

import csv
import hashlib
import json
import re
import sys
from collections import Counter
from pathlib import Path

VOCAB = Path(__file__).resolve().parents[2] / "vocab"

# term, match (exact | suffix), class, group, why the row exists
ACTORS = [
    ("사업자", "suffix", "private", "business", "generic business operator; subject of duties in many statutes"),
    ("사업주", "exact", "private", "business", "employer-side business owner of labour and safety statutes"),
    ("사업시행자", "exact", "private", "business", "project implementer of land, housing and public-works statutes"),
    ("영업자", "exact", "private", "business", "food and sanitation statutes name the business operator this way"),
    ("운송사업자", "exact", "private", "business", "transport statutes"),
    ("제조업자", "exact", "private", "business", "manufacturer of regulated goods"),
    ("수입업자", "exact", "private", "business", "importer of regulated goods"),
    ("판매업자", "exact", "private", "business", "seller of regulated goods"),
    ("중개업자", "exact", "private", "business", "broker"),
    ("개설자", "suffix", "private", "business", "opener of a medical or similar establishment"),
    ("운영자", "suffix", "private", "business", "operator of a facility or service"),
    ("시설운영자", "exact", "private", "business", "operator of a facility"),
    ("건축주", "exact", "private", "construction", "client of a building work (건축법)"),
    ("설계자", "exact", "private", "construction", "designer"),
    ("시공자", "exact", "private", "construction", "contractor"),
    ("공사시공자", "exact", "private", "construction", "contractor of a building work"),
    ("감리자", "exact", "private", "construction", "supervisor of a work"),
    ("공사감리자", "exact", "private", "construction", "supervisor of a building work"),
    ("수급인", "exact", "private", "construction", "contractor in a contract of work"),
    ("도급인", "exact", "private", "construction", "client in a contract of work"),
    ("원사업자", "exact", "private", "construction", "prime contractor (하도급법)"),
    ("신청인", "suffix", "private", "applicant", "person who applies"),
    ("신청자", "suffix", "private", "applicant", "person who applies"),
    ("신고인", "suffix", "private", "applicant", "person who files a report"),
    ("청구인", "exact", "private", "applicant", "person who makes a claim"),
    ("대리인", "exact", "private", "applicant", "agent of a person"),
    ("업자", "suffix", "private", "business", "any …업자 (제조업자, 판매업자, 건설업자 ...): operator of a regulated trade"),
    ("설립자", "suffix", "private", "legal person", "founder"),
    ("신고자", "suffix", "private", "applicant", "person who files a report"),
    ("대표자", "exact", "private", "representative", "representative of a legal person or group"),
    ("법인", "suffix", "private", "legal person", "legal person as subject"),
    ("단체", "suffix", "private", "legal person", "association or group as subject"),
    ("기업", "exact", "private", "business", "enterprise as subject"),
    ("금융회사등", "exact", "private", "finance", "financial company defined in the finance statutes"),
    ("금융기관", "exact", "private", "finance", "financial institution"),
    ("의료기관", "exact", "private", "health", "medical institution"),
    ("의료인", "exact", "private", "health", "medical professional"),
    ("소유자", "suffix", "private", "owner", "owner of a thing, building or ship"),
    ("관리자", "suffix", "private", "owner", "manager of a thing or facility"),
    ("관리인", "exact", "private", "owner", "caretaker or manager"),
    ("점유자", "exact", "private", "owner", "possessor"),
    ("선박소유자", "exact", "private", "owner", "ship owner"),
    ("선장", "exact", "private", "owner", "master of a ship"),
    ("임차인", "exact", "private", "owner", "tenant"),
    ("상속인", "exact", "private", "family", "heir"),
    ("후견인", "exact", "private", "family", "guardian"),
    ("보호자", "exact", "private", "family", "guardian or carer"),
    ("근로자", "exact", "private", "worker", "worker"),
    ("종사자", "exact", "private", "worker", "person working in a regulated field"),
    ("사용자", "exact", "private", "worker", "user of labour, or user of a service (context decides)"),
    ("운전자", "exact", "private", "worker", "driver"),
    ("취급자", "exact", "private", "worker", "handler of regulated goods"),
    ("이용자", "exact", "private", "citizen", "user of a service"),
    ("국민", "exact", "private", "citizen", "citizen"),
    ("당사자", "exact", "private", "citizen", "party to a procedure"),
    ("피해자", "exact", "private", "citizen", "victim"),
    ("채권자", "exact", "private", "citizen", "creditor"),
    ("채무자", "exact", "private", "citizen", "debtor"),
    ("수탁자", "exact", "private", "citizen", "trustee"),
    # authorities: the recipient of a filing or the body that decides
    ("장관", "suffix", "authority", "minister", "head of a ministry (…부장관)"),
    ("청장", "suffix", "authority", "agency head", "head of an agency (…청장)"),
    ("처장", "suffix", "authority", "agency head", "head of an office (…처장)"),
    ("시ㆍ도지사", "exact", "authority", "local", "head of a metropolitan or provincial government"),
    ("지사", "suffix", "authority", "local", "governor (…지사)"),
    ("시장", "suffix", "authority", "local", "mayor (…시장)"),
    ("군수", "suffix", "authority", "local", "head of a county"),
    ("구청장", "suffix", "authority", "local", "head of a district"),
    ("교육감", "exact", "authority", "local", "superintendent of education"),
    ("지방자치단체의 장", "exact", "authority", "local", "head of a local government"),
    ("지방자치단체", "exact", "authority", "local", "local government"),
    ("세관장", "exact", "authority", "agency head", "customs office head"),
    ("허가권자", "exact", "authority", "local", "authority that grants a permit (건축법 and others)"),
    ("관리청", "exact", "authority", "agency head", "managing authority"),
    ("정부", "exact", "authority", "government", "the government as a whole"),
    ("국가", "exact", "authority", "government", "the State"),
    ("행정기관의 장", "exact", "authority", "agency head", "head of an administrative body"),
    ("중앙행정기관의 장", "exact", "authority", "agency head", "head of a central administrative body"),
    ("협회", "suffix", "body", "organization", "association (…협회)"),
    ("재단", "suffix", "body", "organization", "foundation (…재단)"),
    ("조합", "suffix", "body", "organization", "cooperative or union (…조합)"),
    ("공제회", "suffix", "body", "organization", "mutual-aid association"),
    ("중앙회", "suffix", "body", "organization", "federation (…중앙회)"),
    ("협의회", "suffix", "body", "organization", "council (…협의회)"),
    ("시행자", "suffix", "private", "business", "implementer (…사업시행자, 시행자)"),
    ("청산인", "exact", "private", "legal person", "liquidator"),
    ("주무관청", "exact", "authority", "agency head", "competent authority"),
    ("서장", "suffix", "authority", "agency head", "head of an office (…세무서장, 경찰서장)"),
    ("총장", "suffix", "body", "agency head", "president of a university or office"),
    ("중앙관서의 장", "suffix", "authority", "agency head", "head of a central government office (각 중앙관서의 장)"),
    ("공공기관의 장", "exact", "authority", "agency head", "head of a public institution"),
    ("사법경찰관", "suffix", "body", "court", "judicial police officer"),
    ("검사", "exact", "body", "court", "prosecutor (as subject only)"),
    ("소장", "exact", "body", "agency head", "head of a facility"),
    ("회사", "exact", "private", "legal person", "company (상법 and company statutes)"),
    ("이사", "exact", "private", "legal person", "director of a company"),
    ("감사", "exact", "private", "legal person", "auditor"),
    ("발기인", "exact", "private", "legal person", "promoter of a company"),
    ("주주", "exact", "private", "legal person", "shareholder"),
    ("검사인", "exact", "private", "legal person", "inspector appointed by a court"),
    ("공개매수자", "exact", "private", "finance", "tender offeror"),
    ("재결청", "exact", "authority", "agency head", "appeal-deciding authority"),
    ("관리기관", "exact", "authority", "agency head", "managing body"),
    ("관리주체", "exact", "private", "owner", "managing party of a building"),
    ("사업주체", "exact", "private", "business", "project owner"),
    ("인증기관", "exact", "body", "public body", "certifying body"),
    ("시장등", "exact", "authority", "local", "mayor and similar heads (시장등)"),
    ("시장ㆍ군수등", "exact", "authority", "local", "mayor, county head and similar (시장ㆍ군수등)"),
    ("군검사", "exact", "body", "court", "military prosecutor"),
    ("대행자", "suffix", "private", "business", "agent carrying out a task for another (…대행자)"),
    ("도급인", "suffix", "private", "construction", "client in a contract of work (…도급인)"),
    ("기관의 장", "suffix", "authority", "agency head", "head of an institution (…기관의 장)"),
    ("연합회", "suffix", "body", "organization", "federation (…연합회)"),
    ("보험자", "exact", "private", "finance", "insurer"),
    ("보험계약자", "exact", "private", "finance", "policyholder"),
    ("의무자", "suffix", "private", "citizen", "person under a statutory obligation (원천징수의무자, 납세의무자 ...)"),
    ("참모총장", "exact", "body", "agency head", "chief of staff of a military branch"),
    ("위원회", "suffix", "body", "committee", "committee as subject"),
    ("위원장", "exact", "body", "committee", "chair of a committee"),
    ("원장", "suffix", "body", "agency head", "head of an institute or similar (…원장)"),
    ("공단", "suffix", "body", "public body", "public corporation"),
    ("공사", "exact", "body", "public body", "public corporation"),
    ("법원", "exact", "body", "court", "court"),
]

# noun, kind, reason
FILINGS = [
    ("신고", "report", "notification the person must make to an authority (변경신고, 폐업신고 and similar compounds match)"),
    ("허가", "permit", "permission that must be obtained before an act"),
    ("등록", "register", "entry in a register that is required"),
    ("보고", "report", "report to an authority"),
    ("제출", "submit", "submission of a document"),
    ("승인", "approval", "approval that must be obtained"),
    ("인가", "approval", "authorization that must be obtained"),
    ("신청", "apply", "application to an authority"),
    ("통보", "notify", "notice given to a person or body"),
    ("통지", "notify", "notice given to a person or body"),
    ("면허", "permit", "licence that must be obtained"),
    ("인증", "certify", "certification that must be obtained"),
    ("지정", "designate", "designation that must be obtained (only 지정을 받아야 counts: 지정하여야 is an act of the authority)"),
    ("검사", "inspect", "inspection that must be received (only 검사를 받아야 counts: 검사하여야 is the act of the inspector)"),
]


def _read(path: Path) -> list[dict]:
    with path.open(encoding="utf-8", newline="") as fh:
        rows = [ln for ln in fh if ln.strip() and not ln.startswith("#")]
    return list(csv.DictReader(rows, delimiter="\t"))


def load_actors(path: Path | None = None) -> list[dict]:
    return _read(path or VOCAB / "actors.tsv")


def load_filings(path: Path | None = None) -> list[dict]:
    return _read(path or VOCAB / "filings.tsv")


def sha(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def generate(graph: Path) -> None:
    """Rewrite both tables: the hand-chosen rows plus counts from the graph run (units where the term is the subject)."""
    terms = {}
    for t in (json.loads(x) for x in (graph / "terms.jsonl").open(encoding="utf-8")):
        if t["form"] == "main":
            terms.setdefault(t["term"], t["defined_in"])
    laws = {d["uid"]: d["title"] for d in (json.loads(x) for x in (graph / "laws.jsonl").open(encoding="utf-8"))}
    sub = Counter()
    fil = Counter()
    pats = {a[0]: re.compile(("[가-힣ㆍ]*" if a[1] == "suffix" else "") + re.escape(a[0]) + r"(?:은|는|이|가|도|만)(?![가-힣])") for a in ACTORS}
    fpat = {f[0]: re.compile(re.escape(f[0]) + r"(?:을|를)?\s*(?:하여야|해야|받아야|하려|받으려)") for f in FILINGS}
    for line in (graph / "units.jsonl").open(encoding="utf-8"):
        if "하여야" not in line and "해야" not in line and "받아야" not in line and "하려" not in line:
            continue
        d = json.loads(line)
        if d.get("deleted"):
            continue
        t = d.get("text") or ""
        for k, p in pats.items():
            if p.search(t[:80]):
                sub[k] += 1
        for k, p in fpat.items():
            if p.search(t):
                fil[k] += 1

    def where(term):
        u = terms.get(term)
        if not u:
            return ""
        law = laws.get(u.split(".")[0], "")
        m = re.match(r"L\d+\.A(\d+)(?:_(\d+))?", u)
        return f"{law} 제{m.group(1)}조" + (f"의{m.group(2)}" if m.group(2) else "") if m else ""
    VOCAB.mkdir(exist_ok=True)
    with (VOCAB / "actors.tsv").open("w", encoding="utf-8", newline="\n") as fh:
        fh.write("# RE2 actor table: who a duty or filing is addressed to. match=exact: the term as a subject; suffix: any word ending in it.\n")
        fh.write("# class: private (person or business), authority (the one who receives or decides), body (committee, corporation, court).\n")
        fh.write("# subject_units: units of the pinned corpus whose first 80 characters have the term as a subject of a duty (regenerated by lawlean.reader.tables).\n")
        fh.write("# defined_in: first main-form definition of the term in the graph, if any. reason: why the row exists.\n")
        fh.write("term\tmatch\tclass\tgroup\tsubject_units\tdefined_in\treason\n")
        for term, match, cls, grp, why in ACTORS:
            fh.write(f"{term}\t{match}\t{cls}\t{grp}\t{sub[term]}\t{where(term)}\t{why}\n")
    with (VOCAB / "filings.tsv").open("w", encoding="utf-8", newline="\n") as fh:
        fh.write("# RE2 filing nouns: the act a person must do towards an authority. A unit counts as a filing duty when the noun\n")
        fh.write("# is followed by 하여야 / 해야 / 받아야 / 하려 / 받으려 (optionally after 을/를), or by 하여야 directly (신고하여야).\n")
        fh.write("# duty_units: units of the pinned corpus where that holds (regenerated by lawlean.reader.tables).\n")
        fh.write("noun\tkind\tduty_units\treason\n")
        for noun, kind, why in FILINGS:
            fh.write(f"{noun}\t{kind}\t{fil[noun]}\t{why}\n")

