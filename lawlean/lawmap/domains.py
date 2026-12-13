# SPDX-License-Identifier: Apache-2.0
"""Ministry -> domain table (vocab/ministry_domain.tsv), made by rules from the ministries of the pinned corpus.

The front matter field 법령분야 is empty in every file, so a law's domain comes from its 소관부처. Two rule kinds,
applied in order:
  1. RENAMES: a ministry name that no longer exists (or a spelling variant) maps to its current successor.
     Only the 'relation' and 'successor' columns say so; the domain is then the successor's domain.
  2. DOMAIN_RULES: the first rule whose keyword occurs in the (current) ministry name gives the domain.
A ministry that no rule reaches is an error (UnmappedMinistry), never a silent "other".
Domains group by policy area, not by organisation: a successor and its predecessors share one.
"""
from __future__ import annotations

import csv
import io
import re
from dataclasses import dataclass
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
TABLE = ROOT / "vocab" / "ministry_domain.tsv"

# id -> (ko, en)
DOMAINS: dict[str, tuple[str, str]] = {
    "constitution_legislature": ("헌법·국회", "Constitution and legislature"),
    "justice": ("사법·법무", "Judiciary and justice"),
    "admin_safety": ("행정·안전", "Public administration and safety"),
    "foreign_defense": ("외교·통일·국방", "Foreign affairs, unification and defence"),
    "finance_economy": ("재정·금융·경제", "Finance, taxation and economy"),
    "industry_trade": ("산업·통상·중소기업", "Industry, trade and SMEs"),
    "science_ict": ("과학기술·정보통신", "Science, technology and ICT"),
    "land_transport": ("국토·교통·해양", "Land, transport and construction"),
    "environment_energy": ("환경·기후·에너지", "Environment, climate and energy"),
    "agri_fisheries": ("농림·수산·식품", "Agriculture, forestry and fisheries"),
    "education_culture": ("교육·문화·체육", "Education, culture and sports"),
    "health_welfare": ("보건·복지·가족", "Health, welfare and family"),
    "labour": ("고용·노동", "Employment and labour"),
    "elections_rights": ("선거·인권·과거사", "Elections, human rights and historical commissions"),
    "legacy_orders": ("구법령(군정·총독부)", "Legacy orders (military government, colonial)"),
    "unassigned": ("미분류", "Unassigned"),
}

# old or variant ministry name -> (current name, relation, reason)
RENAMES: dict[str, tuple[str, str, str]] = {
    "건설교통부": ("국토교통부", "renamed", "건설교통부 became 국토해양부 (2008) and 국토교통부 (2013)"),
    "국토해양부": ("국토교통부", "renamed", "국토해양부 became 국토교통부 (2013)"),
    "건설부": ("국토교통부", "renamed", "건설부 (to 1994) is a predecessor of 건설교통부"),
    "행정자치부": ("행정안전부", "renamed", "행정자치부 became 안전행정부 (2013) and 행정안전부 (2017)"),
    "안전행정부": ("행정안전부", "renamed", "안전행정부 became 행정안전부 (2014)"),
    "교육인적자원부": ("교육부", "renamed", "교육인적자원부 became 교육과학기술부 (2008), then 교육부"),
    "교육과학기술부": ("교육부", "renamed", "교육과학기술부 split into 교육부 and 미래창조과학부 (2013)"),
    "문교부": ("교육부", "renamed", "문교부 (to 1990) is a predecessor of 교육부"),
    "문화체육부": ("문화체육관광부", "renamed", "문화체육부 became 문화관광부 and 문화체육관광부"),
    "농림수산식품부": ("농림축산식품부", "renamed", "농림수산식품부 became 농림축산식품부 and 해양수산부 (2013)"),
    "산업통상자원부": ("산업통상부", "renamed", "산업통상자원부 became 산업통상부"),
    "지식경제부": ("산업통상부", "renamed", "지식경제부 became 산업통상자원부 (2013)"),
    "산업자원부": ("산업통상부", "renamed", "산업자원부 became 지식경제부 (2008)"),
    "정보통신부": ("과학기술정보통신부", "renamed", "정보통신부 functions went to 방송통신위원회 and 과학기술정보통신부"),
    "보건사회부": ("보건복지부", "renamed", "보건사회부 became 보건복지부 (1994)"),
    "보건복지부1": ("보건복지부", "variant", "front matter spelling variant with a trailing digit"),
    "여성가족부": ("성평등가족부", "renamed", "여성가족부 became 성평등가족부"),
    "노동부": ("고용노동부", "renamed", "노동부 became 고용노동부 (2010)"),
    "기획재정부": ("재정경제부", "renamed", "기획재정부 split into 재정경제부 and 기획예산처 (2025)"),
    "경제기획원": ("재정경제부", "renamed", "경제기획원 (to 1994) is a predecessor of 재정경제부"),
    "내각수반": ("국무총리", "renamed", "내각수반 is the early name of the prime minister's office"),
    "국무총리비서실": ("국무총리", "renamed", "office of the prime minister"),
}

# (keyword in current ministry name, domain, reason); first hit wins
DOMAIN_RULES: list[tuple[str, str, str]] = [
    ("국회", "constitution_legislature", "National Assembly body"),
    ("헌법재판소", "constitution_legislature", "Constitutional Court"),
    ("선거관리위원회", "elections_rights", "election commission"),
    ("국가인권위원회", "elections_rights", "human rights commission"),
    ("진상규명", "elections_rights", "special investigation commission"),
    ("특별조사위원회", "elections_rights", "special investigation commission"),
    ("과거사", "elections_rights", "historical truth commission"),
    ("국민권익위원회", "admin_safety", "anti-corruption and civil rights commission"),
    ("고위공직자범죄수사처", "justice", "criminal investigation body"),
    ("중대범죄수사청", "justice", "criminal investigation body"),
    ("공소청", "justice", "prosecution service"),
    ("법원행정처", "justice", "court administration"),
    ("대법원", "justice", "Supreme Court"),
    ("법무부", "justice", "Ministry of Justice"),
    ("법제처", "justice", "Ministry of Government Legislation"),
    ("외교", "foreign_defense", "foreign affairs"),
    ("통일", "foreign_defense", "unification"),
    ("국방", "foreign_defense", "defence"),
    ("병무", "foreign_defense", "military manpower"),
    ("방위사업", "foreign_defense", "defence procurement"),
    ("국가정보원", "foreign_defense", "intelligence service"),
    ("국가안보실", "foreign_defense", "national security office"),
    ("민주평화통일", "foreign_defense", "unification advisory council"),
    ("재정경제부", "finance_economy", "finance and economy"),
    ("기획예산처", "finance_economy", "planning and budget"),
    ("금융위원회", "finance_economy", "financial regulator"),
    ("공정거래위원회", "finance_economy", "fair trade regulator"),
    ("국세청", "finance_economy", "tax administration"),
    ("관세청", "finance_economy", "customs"),
    ("조달청", "finance_economy", "public procurement"),
    ("국가데이터처", "finance_economy", "statistics"),
    ("산업통상", "industry_trade", "industry and trade"),
    ("중소벤처", "industry_trade", "SMEs and ventures"),
    ("지식재산", "industry_trade", "intellectual property"),
    ("과학기술정보통신", "science_ict", "science and ICT"),
    ("우주항공", "science_ict", "aerospace"),
    ("방송미디어통신", "science_ict", "broadcasting and communications"),
    ("개인정보보호", "science_ict", "personal data regulator"),
    ("국토교통", "land_transport", "land and transport"),
    ("행정중심복합도시", "land_transport", "planned city construction"),
    ("새만금", "land_transport", "reclamation development"),
    ("해양수산", "agri_fisheries", "oceans and fisheries"),
    ("농림축산식품", "agri_fisheries", "agriculture and food"),
    ("산림청", "agri_fisheries", "forestry"),
    ("농촌진흥청", "agri_fisheries", "rural development"),
    ("기후에너지환경", "environment_energy", "climate, energy, environment"),
    ("환경부", "environment_energy", "environment"),
    ("기상청", "environment_energy", "weather service"),
    ("원자력안전", "environment_energy", "nuclear safety"),
    ("교육", "education_culture", "education"),
    ("문화체육관광", "education_culture", "culture, sports and tourism"),
    ("국가유산", "education_culture", "heritage"),
    ("보건복지", "health_welfare", "health and welfare"),
    ("질병관리", "health_welfare", "disease control"),
    ("식품의약품", "health_welfare", "food and drug safety"),
    ("성평등가족", "health_welfare", "gender equality and family"),
    ("국가보훈", "health_welfare", "veterans welfare"),
    ("고용노동", "labour", "employment and labour"),
    ("행정안전", "admin_safety", "public administration and safety"),
    ("경찰청", "admin_safety", "police"),
    ("소방청", "admin_safety", "fire service"),
    ("해양경찰청", "admin_safety", "coast guard"),
    ("인사혁신처", "admin_safety", "civil service personnel"),
    ("국무조정실", "admin_safety", "prime minister's coordination office"),
    ("국무총리", "admin_safety", "prime minister"),
    ("대통령경호처", "admin_safety", "presidential security"),
    ("감사원", "admin_safety", "audit and inspection"),
    ("재외동포청", "admin_safety", "overseas Koreans agency"),
    ("사행산업", "admin_safety", "gaming industry supervisory commission"),
    ("기타", "unassigned", "front matter value is the literal 기타 (other)"),
]
# rule keywords are matched longest-first inside this order only where listed above; 해양경찰청 must precede 경찰청
DOMAIN_RULES.sort(key=lambda r: 0 if r[0] == "해양경찰청" else 1)   # stable: only moves 해양경찰청 first

# law kinds that give a domain when no ministry or family evidence exists
KIND_RULES: list[tuple[str, str, str]] = [
    ("군정", "legacy_orders", "military government era kind"),
    ("조선총독부", "legacy_orders", "colonial era kind"),
    ("헌법", "constitution_legislature", "the Constitution"),
    ("국회규칙", "constitution_legislature", "National Assembly rules"),
    ("헌법재판소규칙", "constitution_legislature", "Constitutional Court rules"),
    ("대법원규칙", "justice", "Supreme Court rules"),
    ("선거관리위원회규칙", "elections_rights", "election commission rules"),
    ("감사원규칙", "admin_safety", "Board of Audit rules"),
]


class UnmappedMinistry(ValueError):
    pass


@dataclass(frozen=True)
class Row:
    ministry: str
    current: str
    relation: str          # current | renamed | variant
    domain: str
    rule: str
    reason: str


def map_ministry(name: str) -> Row:
    relation, current, why = "current", name, ""
    if name in RENAMES:
        current, relation, why = RENAMES[name]
    for key, domain, reason in DOMAIN_RULES:
        if key in current:
            return Row(name, current, relation, domain, f"keyword:{key}", "; ".join(x for x in (why, reason) if x))
    raise UnmappedMinistry(f"no domain rule for ministry {name!r}")


COLUMNS = ("ministry", "current_ministry", "relation", "domain", "rule", "reason", "n_laws")


def header_lines(corpus_commit: str, n_ministries: int) -> list[str]:
    return [
        "# ministry -> domain table (lawlean.lawmap domains)",
        "# source: the 소관부처 values in the front matter of the pinned legalize-kr corpus "
        f"(commit {corpus_commit}); 법령분야 is empty in every file, so it is not used.",
        f"# method: rule-made by lawlean/lawmap/domains.py (RENAMES, then first matching DOMAIN_RULES keyword); "
        f"{n_ministries} ministries; regenerate with `scripts/lawmap.py domain-table --write`. Do not edit by hand.",
        "# a ministry without a rule is an error, not 'other'. n_laws = laws of the pin with that ministry.",
    ]


def render_table(counts: dict[str, int], corpus_commit: str) -> str:
    rows = [map_ministry(m) for m in sorted(counts)]
    buf = io.StringIO()
    for line in header_lines(corpus_commit, len(rows)):
        buf.write(line + "\n")
    w = csv.writer(buf, delimiter="\t", lineterminator="\n")
    w.writerow(COLUMNS)
    for r in sorted(rows, key=lambda r: (r.domain, r.current, r.ministry)):
        w.writerow([r.ministry, r.current, r.relation, r.domain, r.rule, r.reason, counts[r.ministry]])
    return buf.getvalue()


def load_table(path: Path = TABLE) -> dict[str, Row]:
    lines = [ln for ln in path.read_text(encoding="utf-8").splitlines() if not ln.startswith("#")]
    out = {}
    for d in csv.DictReader(lines, delimiter="\t"):
        out[d["ministry"]] = Row(d["ministry"], d["current_ministry"], d["relation"], d["domain"], d["rule"], d["reason"])
    return out


_MINISTRY_RE = re.compile(r"^소관부처:\s*\n((?:- .*\n)+)", re.M)


def pinned_ministries(repo: Path) -> tuple[str, dict[str, int]]:
    """(commit, ministry -> number of laws) read from the front matter of every law file of the checkout."""
    import subprocess
    commit = subprocess.run(["git", "-C", str(repo), "rev-parse", "HEAD"], capture_output=True, text=True,
                            check=True).stdout.strip()
    counts: dict[str, int] = {}
    for p in sorted((repo / "kr").glob("*/*.md")):
        with p.open(encoding="utf-8") as fh:
            head = fh.read(3000)
        m = _MINISTRY_RE.search(head)
        if not m:
            continue
        for line in m.group(1).splitlines():
            name = line[2:].strip().strip("'\"")
            counts[name] = counts.get(name, 0) + 1
    return commit, counts
