# SPDX-License-Identifier: Apache-2.0
"""F6: the six basic codes (헌법, 민법, 상법, 형법, 민사소송법, 형사소송법) prepared for interpretation.

  units.py      exact unit lister: ids, normalized text hashes, deleted flags, future tags (F6.1)
  futures.py    부칙 start dates and the `future:<date>` tag (F6.1)
  record.py     JSON schema of the per-unit interpretation record and its validator (F6.2)
  chunker.py    ordered chunks of about 20 live 조 cut at 편/장/절 boundaries, `state.json` with resume (F6.5)

Nothing here calls a model. Results are review candidates, not verdicts.
"""
