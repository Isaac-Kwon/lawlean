# SPDX-License-Identifier: Apache-2.0
"""HS3: modal study on invented sentences of every modality, sampling determinism and caps, packet sizes."""
import re

from lawlean.nlp.actions import MODAL_TAILS
from lawlean.survey.modal import extract, run, sample


def hits(text: str) -> list[dict]:
    return list(extract.hits_in_unit(text))


def only(text: str, modality: str) -> dict:
    hs = [h for h in hits(text) if h["modality"] == modality]
    assert len(hs) == 1, (text, hs)
    return hs[0]


def test_modalities_come_from_the_harness():
    assert set(extract.MODALITIES) == {m for _, m in MODAL_TAILS} | {"declarative", "amendment", "non_predicate"}


def test_every_modality_on_invented_sentences():
    cases = {
        "prohibition": "사업자는 허가 없이 영업을 하여서는 아니 된다.",
        "cannot": "위원회는 확정된 결정을 스스로 취소할 수 없다.",
        "obligation": "사업자는 변경 사항을 신고하여야 한다.",
        "may": "위원장은 필요하면 회의를 소집할 수 있다.",
        "negation": "이 조의 규정은 제3항에는 적용하지 아니한다.",
        "deeming": "제1항의 기간이 지나면 동의한 것으로 본다.",
        "presumption": "반대의 증거가 없으면 사실로 추정한다.",
        "declarative": "이 법은 공포한 날부터 시행한다.",
    }
    for m, text in cases.items():
        h = only(text, m)
        assert h["role"] == "assertion" and h["sentence"] == text
        assert h["attached"] and h["form"]
    assert only(cases["obligation"], "obligation")["attached"] == "신고하다"
    assert only(cases["cannot"], "cannot")["attached"] == "취소하다"
    assert only(cases["deeming"], "deeming")["attached_source"] in ("tail", "tail_keot")       # lemma() gives no verb for "것으로 본다"


def test_coordinated_clauses_and_declarative_only_last():
    hs = hits("국가는 이를 신고하여야 하며, 이를 보관하고 공개한다.")
    mods = [(h["modality"], h["role"]) for h in hs]
    assert ("obligation", "coordinated") in mods
    assert [h for h in hs if h["modality"] == "declarative"] and all(h["role"] == "assertion" for h in hs if h["modality"] == "declarative")
    assert len({h["offset"] for h in hs}) == len(hs)


def test_negated_flag_and_fields():
    h = only("위원장은 그 사실을 통지하지 아니할 수 있다.", "may")
    assert h["negated"] and h["modality_full"] == "may+not" and h["attached"] == "통지하다"
    hs = hits("누구든지 이를 하여야 한다. 다만, 대통령령으로 정하는 경우에는 이를 준용하여 취임하여야 한다.")
    assert not hs[0]["proviso"] and hs[1]["proviso"] and hs[1]["junyong"]


def test_no_hit_on_blank_or_tail_free_noise():
    assert hits("") == [] and hits("   ") == []
    h = hits("제2조 생략")
    assert len(h) == 1 and h[0]["modality"] == "non_predicate" and h[0]["attached"] == extract.NONE


def _rows(n_laws=6, per=20, modality="may", attached="하다"):
    rows = []
    for li in range(n_laws):
        for i in range(per):
            rows.append({"pid": f"p{li}_{i}", "uid": f"L{li}.A{i}", "law_uid": f"L{li}", "offset": i, "kind": "법률" if li % 2 else "시행령",
                         "modality": modality, "attached": attached, "force": "in_force"})
    return rows


def test_sampling_determinism_caps_and_spread():
    rows = _rows()
    a = sample.sample_group(rows, 12, 7, "may|하다")
    assert a == sample.sample_group(list(reversed(rows)), 12, 7, "may|하다")        # row order does not matter
    assert len(a) == 12 and len({h["pid"] for h in a}) == 12
    assert len({h["law_uid"] for h in a}) == 6 and {h["kind"] for h in a} == {"법률", "시행령"}      # spread over laws and kinds
    assert a != sample.sample_group(rows, 12, 8, "may|하다")                         # another seed, another draw
    assert len(sample.sample_group(rows, 500, 7, "x")) == len(rows)                   # at most K: in full
    assert len(sample.sample_group(rows, len(rows), 7, "x")) == len(rows)


def test_choose_k_respects_target():
    sizes = [1, 3, 10, 50, 400, 4000]
    for target in (30, 100, 1000, 3000):
        k = sample.choose_k(sizes, target)
        assert sample.total_at(sizes, k) <= target < sample.total_at(sizes, k + 1)
    assert sample.choose_k(sizes, 10 ** 9) == 4000


def test_rare_pools_and_budget():
    pools = {"may|A": _rows(5, 30), "may|B": _rows(2, 10), "may|(rare)": _rows(5, 40, attached="x")}
    pools["may|A"] = [{**h, "attached": "A"} for h in pools["may|A"]]
    assert sample.pool_of("may", "v", 3, 10) == "may|(rare)" and sample.pool_of("may", "v", 10, 10) == "may|v"
    k, out = sample.sample_pools(pools, 150, 1, rare_cap=50)
    assert len(out["may|(rare)"]) == 50 and sum(len(v) for v in out.values()) <= 150 and len(out["may|A"]) == min(150, k)
    k2, out2 = sample.sample_pools(pools, 150, 1, rare_cap=50)
    assert (k, out) == (k2, out2)


def test_packets_and_opencode_sizes():
    lines = _rows(10, 100)
    pk = sample.build_packets(lines, "may", 250)
    assert [n for n, _ in pk] == ["may_01", "may_02", "may_03", "may_04"]
    assert sum(len(r) for _, r in pk) == len(lines) and all(re.fullmatch(r"may_\d\d", n) for n, _ in pk)
    assert max(len(r) for _, r in pk) - min(len(r) for _, r in pk) <= 1 and all(200 <= len(r) <= 300 for _, r in pk)
    assert sample.build_packets([], "may") == []
    assert all(len({h['attached'] for h in r}) > 1 for _, r in sample.build_packets([{**h, 'attached': f'v{i % 7}'} for i, h in enumerate(lines)], 'may', 250))
    big = [{**h, "attached": f"v{i % 40}"} for i, h in enumerate(lines)]
    oc = sample.opencode_sample(big, 3, "may")
    assert len(oc) == 300 and len({h["pid"] for h in oc}) == 300
    assert oc == sample.opencode_sample(list(reversed(big)), 3, "may")
    assert len(sample.opencode_sample(lines[:50], 3, "may")) == 50


def test_run_on_a_tiny_corpus(tmp_path):
    corpus = tmp_path / "legalize-kr" / "kr" / "가나다법"
    corpus.mkdir(parents=True)
    (corpus / "법률.md").write_text(
        "---\n제목: 가나다법\n법령ID: '999001'\n법령MST: 1\n법령구분: 법률\n공포일자: '2020-01-01'\n시행일자: '2020-01-01'\n---\n\n# 가나다법\n\n"
        "##### 제1조 (신고)\n사업자는 변경 사항을 신고하여야 한다.\n\n##### 제2조 (허가)\n위원장은 허가를 취소할 수 있다.\n", encoding="utf-8")
    out = tmp_path / "out"
    out.mkdir()
    s = run.run(tmp_path / "legalize-kr", out, "2026-12-09", workers=1, target=100)
    assert s["by_modality"]["obligation"]["hits"] == 1 and s["by_modality"]["may"]["hits"] == 1
    assert (out / "packets" / "obligation_01.jsonl").exists() and (out / "opencode" / "opencode_may.jsonl").exists()
    assert s["sampling"]["excluded_modalities"] == ["cannot", "non_predicate"] and s["sampling"]["seed"] == run.SEED


def test_amendment_and_non_predicate():
    for t in ("제3조 중 「가」를 「나」로 한다.", "「가」를 「나」로 한다.", "제5조제2항 중 \"가\"를 \"나\"로 한다.", "다음과 같이 개정한다.",
              "별표 1을 별지와 같이 한다.", "제7조제3항을 삭제한다."):
        hs = hits(t)
        assert [h["modality"] for h in hs] == ["amendment"], (t, hs)
    # quoted modal text inside an amendment is not read as an obligation
    assert [h["modality"] for h in hits("제9조 중 「신고하여야 한다」를 「신고할 수 있다」로 한다.")] == ["amendment"]
    assert [h["modality"] for h in hits("이 법은 공포한 날부터 시행한다.")] == ["declarative"]
    assert [h["modality"] for h in hits("「민법」에 따라 신고하여야 한다.")] == ["obligation"]
    assert [h["modality"] for h in hits("제2조 생략")] == ["non_predicate"]
    assert [h["modality"] for h in hits("발생한 경우")] == ["non_predicate"]


def test_condition_role():
    hs = hits("의무를 이행하지 아니하거나 허위로 신고한 경우에는 과태료를 부과한다.")
    assert all(h["role"] in ("assertion", "condition") for h in hs) and any(h["role"] == "condition" for h in hs)
    c = [h for h in hits("영업을 하지 아니하고 영업을 한 자는 처벌한다.") if h["modality"] == "negation"]
    assert c and c[0]["role"] == "condition"
    rule = [h for h in hits("국가는 이를 신고하여야 하며, 이를 보관하고 공개한다.") if h["modality"] == "obligation"]
    assert rule and rule[0]["role"] == "coordinated" and rule[0]["joiner"].startswith("하며")


def test_parenthesis_does_not_start_a_clause():
    t = '소방청장(이하 "청장"이라 한다. 이하 같다)에게 통지하여야 한다.'
    hs = hits(t)
    assert hs and all(h["sentence"] == t for h in hs)
    assert extract.merge_paren_splits([(0, "가(이하 나라 한다."), (9, "이하 같다)는 한다.")]) == [(0, "가(이하 나라 한다. 이하 같다)는 한다.")]


def test_attached_quality():
    q = extract.attached_quality
    assert q("신고하다") == "ok" and q("기간 하다") == "suspicious" and q("31일까지 하다") == "suspicious"
    assert q("없 하다") == "suspicious" and q("이내여") == "suspicious" and q(extract.NONE) == "none" and q("전 하다") == "suspicious"


def test_keot_group_uses_the_verb_before():
    h = only("제1항에 따라 허가를 받은 것으로 본다.", "deeming")
    assert h["attached"] == "받다" and h["attached_source"] == "tail_keot"
    assert only("그 기간에 동의한 것으로 본다.", "deeming")["attached"] == "동의하다"


def test_opencode_not_alphabetical():
    # 40 groups of 30 sample lines each (the sample is capped at K, so sample counts tie); the big groups by population are the LAST names
    lines = []
    for g in range(40):
        for i in range(30):
            lines.append({"pid": f"p{g:02d}_{i}", "uid": f"L{g}", "law_uid": f"L{g}", "offset": i, "kind": "법률", "modality": "may",
                          "attached": f"v{g:02d}", "force": "in_force"})
    weight = {f"v{g:02d}": 1000 + g for g in range(40)}
    oc = sample.opencode_sample(lines, 5, "may", weight=weight)
    per = {}
    for h in oc:
        per[h["attached"]] = per.get(h["attached"], 0) + 1
    top = {f"v{g:02d}" for g in range(30, 40)}
    assert all(per.get(v, 0) >= 15 for v in top)                      # the ten biggest, not the ten first
    assert sum(per.get(f"v{g:02d}", 0) for g in range(0, 10)) < 70
    assert [h["attached"] for h in oc] != sorted(h["attached"] for h in oc)                 # no sort order in the file
    assert oc == sample.opencode_sample(lines, 5, "may", weight=weight) and oc != sample.opencode_sample(lines, 6, "may", weight=weight)
    # without weights, tied groups are not ranked by name
    nw = sample.opencode_sample(lines, 5, "may")
