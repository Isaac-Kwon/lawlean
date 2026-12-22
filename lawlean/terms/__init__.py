# SPDX-License-Identifier: Apache-2.0
"""Term-relations layer: terms, senses, scopes and the relations between terms, with source and status.

The data files under ``vocab/terms/`` are the source of truth (terms.tsv, relations.jsonl, anchors.tsv, families.tsv,
policy.json). Modules: ``model`` (records, scopes), ``load`` (files, graph validation), ``closure`` (derived relations
with provenance), ``check`` (consistency checks C0-C8), ``apply`` (join with the holders survey), ``leangen``
(``Lawlean.Terms`` Lean modules), ``cli`` (``lawlean-cli terms build|check|apply|lean|status``).

Relations are review candidates: a relation marked ``inferred`` is a reading of the text, not law.

[한국어] 용어 관계 층. 용어, 용어 뜻(sense), 적용 범위, 용어 사이의 관계를 출처와 상태와 함께 기록한다.
"""
