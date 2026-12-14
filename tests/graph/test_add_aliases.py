# SPDX-License-Identifier: Apache-2.0
from lawlean.corpus.ids import normalize_title
from lawlean.graph.refs import add_aliases


def test_title_values_resolve_to_ids_and_keep_real_titles():
    index = {normalize_title("대한민국헌법"): "001444", normalize_title("보조금 관리에 관한 법률"): "000002",
             normalize_title("민법"): "001706"}
    add_aliases(index, {"보조금법": "보조금 관리에 관한 법률", "민법": "대한민국헌법", "없는법": "없는 법률",
                        "구법": "001706"}, {"001444", "000002", "001706"})
    assert index[normalize_title("보조금법")] == "000002"
    assert index[normalize_title("민법")] == "001706"
    assert index[normalize_title("구법")] == "001706"
    assert normalize_title("없는법") not in index
