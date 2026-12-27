# SPDX-License-Identifier: Apache-2.0
"""The reading sheets and their count, on invented articles."""
import json

import pytest

from lawlean.llmops import irbatch as IB
from lawlean.llmops import irsheet as SH

USER = """### 조문
[규범 슬롯] 코드가 문장 단위로 나눈 것.
  N1 L1.A1 (sanction) …처한다.
      (코드가 읽음 — 읽은 제재: 벌금 100원)
"""


class Stub:
    """What build_sheets needs of a run: its directory, its articles and their progress."""
    def __init__(self, rd, n, rejected=(), empty=()):
        self.rd, self.articles = rd, {f"L1.A{i}": ("L1", 1) for i in range(1, n + 1)}
        reqs = [{"key": k, "law": "L1", "user": USER, "text": "본문 " + k, "slots": [{"slot": "N1", "unit": k, "hint": "sanction"}]}
                for k in self.articles]
        reqs += [dict(r, user=r["user"] + "\n\n[이전 답의 오류 — 고칠 것]\n- x") for r in reqs]
        (rd / "requests").mkdir()
        import gzip
        with gzip.open(rd / "requests" / "part-0001.jsonl.gz", "wt", encoding="utf-8") as fh:
            fh.write(IB.dumps_lines(reqs))
        ans = {"sanctions": [{"src": "x", "review": "code says", "penalties": [{"kind": "벌금", "review": "code says"}]}]}
        self.rows = {k: {"final": True, "rows": [] if k in empty else
                         [{"status": "rejected" if k in rejected else "accepted", "answer": ans}]} for k in self.articles}

    def progress(self):
        return self.rows


def fill(text, value="right", condition="kept"):
    head, *rows = text.strip("\n").split("\n")
    out = []
    for r in rows:
        c = r.split("\t")
        c[7], c[8] = value, condition
        out.append("\t".join(c))
    return "\n".join([head, *out]) + "\n"


def test_whole_articles_on_two_sheets_with_shared_ones_and_no_hints(tmp_path):
    run = Stub(tmp_path, 12, rejected={"L1.A2"}, empty={"L1.A3"})
    sheets, sealed = SH.build_sheets(run, list(run.articles), "seed", 4)
    assert sealed["no_accepted_answer"] == ["L1.A2"] and sealed["no_rows"] == ["L1.A3"]
    assert sorted(sealed["shared"].values()) == ["A", "A", "B", "B"] and sealed["rows"] == {"A": 7, "B": 7}
    text = sheets["A"]["sheet"] + sheets["B"]["sheet"]
    body = text[text.index("\n---\n"):]
    assert "code says" not in body and "(코드가" not in body and "이전 답" not in body
    assert sheets["A"]["sheet"].count("\n## ") == 7


def test_the_count_takes_each_shared_article_once_and_refuses_gaps(tmp_path):
    run = Stub(tmp_path, 12, rejected={"L1.A2"}, empty={"L1.A3"})
    sheets, sealed = SH.build_sheets(run, list(run.articles), "seed", 4)
    for s, value in (("A", "right"), ("B", "wrong")):
        (tmp_path / f"{s}.tsv").write_text(fill(sheets[s]["verdicts"], value), encoding="utf-8")
    a, b = (SH.verdicts(tmp_path / f"{s}.tsv", sealed["expected"][s]) for s in "AB")
    got = SH.reading_counts(sealed, a, b)
    assert got["rows"] == 10 and got["faulty_rows"] == 5 and got["sanction_wrong"] == 5      # 3 own of B and 2 shared
    assert got["articles"] == 11 and got["faulty_articles"] == 6
    assert got["shared"]["agreement"] == 0 and got["shared"]["faulty_row_share_if_either"] == 0.7 \
        and got["shared"]["faulty_row_share_if_both"] == 0.3
    lines = fill(sheets["A"]["verdicts"]).strip("\n").split("\n")
    (tmp_path / "A.tsv").write_text("\n".join(lines[:-1]) + "\n", encoding="utf-8")
    with pytest.raises(IB.Stop, match="missing"):
        SH.verdicts(tmp_path / "A.tsv", sealed["expected"]["A"])
    (tmp_path / "A.tsv").write_text(fill(sheets["A"]["verdicts"], "fine"), encoding="utf-8")
    with pytest.raises(IB.Stop, match="fine"):
        SH.verdicts(tmp_path / "A.tsv", sealed["expected"]["A"])


def test_the_bars_fixed_before_the_answers():
    run = {"articles_of_run": 1000, "articles_sent": 1000, "failed_after_repair": 10, "first_rejected": 50, "spent_usd": 1.9}
    read = {"rows": 200, "faulty_row_share": 0.05, "sanction_wrong": 0, "sanction_rows": 80, "reversed_rows": 1,
            "condition_lost_or_reversed": 2, "condition_rows": 80}
    assert SH.decide(run, read, 82866)["outcome"] == "for"
    assert SH.decide(run, dict(read, faulty_row_share=0.15), 82866)["outcome"] == "between"
    assert SH.decide(run, dict(read, reversed_rows=5), 82866)["outcome"] == "against"
