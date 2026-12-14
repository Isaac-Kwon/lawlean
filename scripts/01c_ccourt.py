# SPDX-License-Identifier: Apache-2.0
"""Stage 1c: Constitutional Court decisions (위헌·헌법불합치) → OUT/ccourt.jsonl

legalize-kr / precedent-kr do not include Constitutional Court decisions, and statute text carries only a
handful of "[… 헌법재판소에서 위헌 결정된 …]" notes (03d picks those up). Full coverage needs an external source.
legalize-kr·precedent-kr 에는 헌재 결정례가 없고, 법령 본문의 위헌 표시는 몇 건뿐이라 외부 데이터가 필요하다.

Modes / 방식
  import  --file decisions.csv|jsonl   Columns/keys: case_no, decided (YYYY-MM-DD), result
          (단순위헌|위헌|헌법불합치|한정위헌|한정합헌|합헌|각하), law (법령명), article (예: 제15조제1항), deadline (불합치 시한, optional)
  fetch   --oc <ID>   National Law Information Center open API (open.law.go.kr, 헌재결정례 target=detc).
          UNVERIFIED from here: endpoint and field names follow the published DRF pattern; check the guide at
          https://open.law.go.kr and adjust FIELD_MAP if the response differs. Needs your registered OC id.

Output rows (one per decision × target article):
  {"target": "L011357.A15" | null, "law": "...", "article": "제15조", "case_no": "2012헌바105", "decided": "2014-07-24",
   "kind": "unconstitutional|nonconforming|limited_unconstitutional|limited_constitutional|constitutional|dismissed",
   "deadline": "2025-12-31" | null, "source": "import|open.law.go.kr"}
03d_legal_checks merges this file into legal/cc_decisions.jsonl; Lean: Legal.lean CCDecision.
"""
from __future__ import annotations

import argparse
import csv
import json
import os
import re
import sys
import time
import urllib.parse
import urllib.request
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from lawlean.platform import log  # noqa: E402
from lawlean.corpus.ids import normalize_title  # noqa: E402

KIND = {"단순위헌": "unconstitutional", "위헌": "unconstitutional", "헌법불합치": "nonconforming",
        "한정위헌": "limited_unconstitutional", "한정합헌": "limited_constitutional", "합헌": "constitutional",
        "각하": "dismissed", "기각": "constitutional"}
RE_ART = re.compile(r"제(\d+)조(?:의(\d+))?")
FIELD_MAP = {"case_no": ["사건번호", "case_no"], "decided": ["종국일자", "선고일자", "decided"],
             "result": ["종국결과", "결정유형", "result"], "law": ["심판대상법령", "law"], "article": ["심판대상조문", "article"],
             "id": ["헌재결정례일련번호", "id"]}


def pick(d: dict, key: str) -> str:
    for k in FIELD_MAP[key]:
        if d.get(k):
            return str(d[k])
    return ""


def norm_date(s: str) -> str:
    n = re.findall(r"\d+", s or "")
    if len(n) == 1 and len(n[0]) == 8:
        return f"{n[0][:4]}-{n[0][4:6]}-{n[0][6:]}"
    return f"{int(n[0]):04d}-{int(n[1]):02d}-{int(n[2]):02d}" if len(n) >= 3 else ""


def rows_from(rec: dict, title_index: dict[str, str], source: str):
    res = pick(rec, "result")
    kind = next((v for k, v in KIND.items() if k in res), "other")
    law = pick(rec, "law")
    base = title_index.get(normalize_title(law))
    arts = RE_ART.findall(pick(rec, "article")) or [("", "")]
    for n, b in arts:
        tgt = f"{base}.A{n}" + (f"_{b}" if b else "") if base and n else base
        yield {"target": tgt, "law": law, "article": f"제{n}조" + (f"의{b}" if b else "") if n else "",
               "case_no": pick(rec, "case_no"), "decided": norm_date(pick(rec, "decided")), "kind": kind,
               "deadline": norm_date(rec.get("deadline", "")) or None, "source": source}


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("mode", choices=["import", "fetch"])
    ap.add_argument("--out", required=True, type=Path)
    ap.add_argument("--file", type=Path)
    ap.add_argument("--oc", help="open.law.go.kr OC id (fetch)")
    ap.add_argument("--max-pages", type=int, default=2000)
    log.add_args(ap)
    args = ap.parse_args()
    log.setup(args)
    title_index = {l["title_norm"]: l["uid"] for l in map(json.loads, (args.out / "laws.jsonl").open(encoding="utf-8"))}
    n = 0
    with (args.out / "ccourt.jsonl").open("w", encoding="utf-8") as fh:
        if args.mode == "import":
            if not args.file:
                ap.error("--file 필요")
            recs = (list(csv.DictReader(args.file.open(encoding="utf-8-sig"))) if args.file.suffix == ".csv"
                    else [json.loads(l) for l in args.file.open(encoding="utf-8") if l.strip()])
            for r in log.track(recs, desc="헌재 결정례"):
                for row in rows_from(r, title_index, "import"):
                    fh.write(json.dumps(row, ensure_ascii=False) + "\n"); n += 1
        else:
            args.oc = args.oc or os.environ.get("LAWGO_OC")        # the executor passes the key by environment, never as a flag
            if not args.oc:
                ap.error("--oc 필요 (open.law.go.kr 에서 발급) 또는 환경변수 LAWGO_OC")
            bar = log.Bar(None, "헌재 결정례 페이지", "쪽")
            for page in range(1, args.max_pages + 1):
                q = urllib.parse.urlencode({"OC": args.oc, "target": "detc", "type": "JSON", "display": 100, "page": page})
                with urllib.request.urlopen(f"https://www.law.go.kr/DRF/lawSearch.do?{q}", timeout=60) as r:
                    data = json.loads(r.read().decode("utf-8"))
                body = data.get("DetcSearch") or data
                items = body.get("detc") or body.get("Detc") or []
                if isinstance(items, dict):
                    items = [items]
                if not items:
                    break
                for it in items:
                    for row in rows_from(it, title_index, "open.law.go.kr"):
                        fh.write(json.dumps(row, ensure_ascii=False) + "\n"); n += 1
                bar.update(1)
                time.sleep(0.3)
            bar.close()
            log.say(1, "주의: 목록 API 에 심판대상조문이 없으면 target 이 비어 있다. 상세 조회(lawService.do?target=detc&ID=…)로 보강 필요.")
    print(f"{n}건 → {args.out / 'ccourt.jsonl'}", file=sys.stderr)


if __name__ == "__main__":
    main()
