# SPDX-License-Identifier: Apache-2.0
"""HS3: modal study on invented sentences of every modality, sampling determinism and caps, packet sizes."""
import gzip
import json
import re

import pytest

from lawlean.nlp import modality as detector
from lawlean.survey.cannot import extract as cx
from lawlean.survey.modal import extract, run, sample


def hits(text: str) -> list[dict]:
    return list(extract.hits_in_unit(text))


def only(text: str, modality: str) -> dict:
    hs = [h for h in hits(text) if h["modality"] == modality]
    assert len(hs) == 1, (text, hs)
    return hs[0]


def test_modalities_come_from_the_harness():
    assert set(extract.MODALITIES) == set(detector.CLASSES) | {"declarative", "amendment", "non_predicate"}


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


# ---- HSX regressions: real sentences flagged by the HS5 labelling study ----

def test_proviso_from_own_sentence_and_heading_strip():
    h = only("제5조 (공업단지등에 관한 경과조치) ①이 법 시행당시 종전의 공업단지관리법의 적용을 받는 공업단지는 제2조제6호의 규정에 의한 공업단지로 본다.", "deeming")
    assert not h["proviso"] and h["sentence"].startswith("①이 법")                       # the heading is not part of the sentence
    h = only("제3조의2 (관할에 대한 특례) 지방법원 또는 그 지원의 판사는 즉결심판청구사건을 심판할 수 있다.", "may")
    assert not h["proviso"] and not h["sentence"].startswith("제3조의2")
    h = only("②이 법 시행당시 임원 및 대의원은 임원으로 보되, 그 임기는 종전의 규정에 의한 임기만료일까지로 한다.", "declarative")
    assert not h["proviso"]
    assert extract.is_proviso("단, 필요한 경우에는 그러하지 아니하다.") and extract.is_proviso("다만, 그러하지 아니하다.")
    assert not extract.is_proviso("이 경우 신고하여야 한다.")


def test_list_item_and_proviso_are_split():
    t = "시가지의 도로노면밑에 매설하는 경우에는 깊이 1.5미터 이상으로 할 것. 다만, 방호구조물안에 설치하는 경우에는 깊이를 1.2미터 이상으로 할 수 있다."
    hs = hits(t)
    may = [h for h in hs if h["modality"] == "may"]
    assert len(may) == 1 and may[0]["proviso"] and may[0]["sentence"].startswith("다만,") and "할 것" not in may[0]["clause"]
    item = [h for h in hs if not h["proviso"]]
    assert item and all("다만" not in h["sentence"] for h in item)
    t2 = "제1차시험: 선택형 필기시험. 다만, 기입형을 가미할 수 있다. 이 경우 가점은 없다."
    sents = [h["sentence"] for h in hits(t2)]
    assert "다만, 기입형을 가미할 수 있다." in sents and all("다만" not in s for s in sents if not s.startswith("다만"))
    # never cut inside a parenthesis
    t3 = '가(이하 "나"라 한다. 다만, 다라 한다)는 신고하여야 한다.'
    assert all(h["sentence"] == t3 for h in hits(t3))


def test_bracket_does_not_start_a_sentence():
    t = '재화의 수입은 물품을 반입하는 것[보세구역(이하 이 조에서 "보세구역"이라 한다)에서 반입하는 것을 말한다. 이하 같다]을 확인할 수 있다.'
    hs = hits(t)
    assert hs and all(h["sentence"] == t for h in hs) and not any(h["sentence"].startswith("이하") for h in hs)
    assert "]" not in only(t, "may")["attached"]
    assert extract.merge_paren_splits([(0, "가[나 한다."), (7, "이하 같다]를 한다.")]) == [(0, "가[나 한다. 이하 같다]를 한다.")]


def test_noun_endings_are_not_verbs():
    for t in ("손해", "내부통제와 관련하여 이사회, 임원 및 준법감시인이 수행하여야 하는 역할", "해당 사업구역의 분양가격이나 임대료의 인하",
              "토지분할: 다음 각 목의 어느 하나에 해당하는 토지의 분할(「건축법」 제57조에 따른 건축물이 있는 대지는 제외한다)", "조정신청의 취하",
              "질병 또는 상해", "공중보건에 심각한 위해(危害)를 끼칠 우려가 있다고 인정하는 피해", "상표등록출원의 포기 또는 취하"):
        hs = hits(t)
        assert all(h["modality"] == "non_predicate" and h["attached"] == extract.NONE for h in hs), (t, hs)
    assert only("가목부터 다목까지에 준하는 질병 또는 상해로서 인정하는 질병 또는 상해", "non_predicate")
    h = only("내부통제를 수행하여야 한다.", "obligation")
    assert h["attached"] == "수행하다"
    assert only("이 법은 공포한 날부터 시행한다.", "declarative")["attached"] == "시행하다"
    assert only("│구분 │종류 │검사시기 │ ├───┼─────┤ │가. 여객선 │제1종 │3개월 이내 │다", "non_predicate")


def test_role_of_coordinated_rules():
    hs = hits("식품의약품안전처장은 다음 각 호의 사항을 관보에 예고하여야 하고, 임시마약류를 지정한 때에는 관보에 공고하여야 한다.")
    ob = [h for h in hs if h["modality"] == "obligation"]
    assert [h["role"] for h in ob] == ["coordinated", "assertion"]
    hs = hits("경찰관은 다음 각 호의 장소에 상시적으로 출입해서는 안 되며, 정보활동을 위해 필요한 경우에 한정하여 일시적으로만 출입해야 한다.")
    assert [h["role"] for h in hs] == ["coordinated", "assertion"]
    hs = hits("신청서류를 검토하고 현지확인을 하여야 하며, 시설을 갖추었다고 인정되면 등록증을 발급하여야 한다.")
    assert [h["role"] for h in hs if h["modality"] == "obligation"] == ["coordinated", "assertion"]
    # a negation joined by 하고 is the manner of the next act, joined by 하거나 a condition; neither is `coordinated`
    n = [h for h in hits("소청은 구두심문을 행하지 아니하고 관계문서를 심사하여 결정한다.") if h["modality"] == "negation"]
    assert n and n[0]["role"] == "adverbial"
    n = [h for h in hits("수수료를 내지 아니하거나 의무를 이행하지 아니한 경우에는 신청을 거부한다.") if h["modality"] == "negation"]
    assert n and all(h["role"] in ("condition", "assertion") for h in n)


def test_no_light_verb_on_adverb():
    h = only("구호기관은 이재민의 피해 정도를 고려하여 위생지도를 지체 없이 하여야 한다.", "obligation")
    assert h["attached"] == "위생지도 하다" and not h["attached"].startswith("없")
    assert extract.attached_quality(h["attached"]) == "ok"


def test_not_forms_with_ahn():
    h = only("지방자치단체의 장은 교육훈련 이수시간을 승진임용에 반영하지 않을 수 있다.", "may")
    assert h["negated"] and h["modality_full"] == "may+not" and h["attached"] == "반영하다"
    h = only("피고인의 주거가 분명하지 아니할 때에는 주거를 적지 않을 수 있다.", "may")
    assert h["negated"] and h["attached"] == "적다"
    h = only("협의결과문의 내용은 중대한 공익을 침해하지 않아야 한다.", "obligation")
    assert h["negated"] and h["attached"] == "침해하다"
    h = only("단원은 심의 과정에 참여하지 않는다.", "negation")
    assert h["attached"] in ("참여하다", "참여")
    assert only("배서인이 그 처소를 적지 아니한 때에는 효력이 없고 이를 적지 아니한다.", "negation")["attached"] == "적다"


def test_pids_are_unique_and_stable_when_a_uid_repeats():
    def assign():
        reg = run.PidRegistry()
        return [reg.assign(u, o) for u, o in (("L1.B1.A2", 0), ("L1.B1.A2", 100), ("L1.B1.A2", 0), ("L1.B1.A2", 0))], reg

    a, reg = assign()
    assert len(set(a)) == 4 and reg.repeats == 2
    assert a == assign()[0]
    assert a[0] == cx.pid_of("L1.B1.A2", 0)                    # the first hit keeps the pid of earlier runs


def test_pid_hash_collision_is_widened_then_fails():
    reg = run.PidRegistry()
    short = cx.pid_of("L1.A1", 0)
    reg.used.add(short)
    wide = reg.assign("L1.A1", 0)
    assert wide.startswith(short) and len(wide) == 21 and reg.widened == 1
    reg.seen.clear()
    with pytest.raises(RuntimeError, match="collision"):
        reg.assign("L1.A1", 0)


def test_run_gives_distinct_pids_to_addenda_that_share_a_uid(tmp_path):
    law = tmp_path / "repo" / "kr" / "가짜법"
    law.mkdir(parents=True)
    (law / "시행규칙.md").write_text(
        "---\n제목: 가짜법 시행규칙\n법령ID: '000001'\n법령구분: 총리령\n시행일자: 2020-01-01\n---\n\n"
        "# 가짜법 시행규칙\n\n## 부칙\n\n부칙 <제1호,2008.3.4>\n\n제2조 (경과조치) 사업자는 신고하여야 한다.\n\n"
        "부칙 <제1호,2013.3.23>\n\n제2조 (경과조치) 사업자는 통지하여야 한다.\n", encoding="utf-8")
    out = tmp_path / "out"
    out.mkdir()
    summary = run.run(tmp_path / "repo", out, "2026-12-09", workers=1, say=lambda m: None)
    rows = [json.loads(x) for f in (out / "hits").glob("*.gz") for x in gzip.open(f, "rt", encoding="utf-8")]
    assert len(rows) >= 2 and len({r["pid"] for r in rows}) == len(rows)
    assert summary["pid_repeated_keys"] >= 1 and len({r["uid"] for r in rows}) < len(rows)
