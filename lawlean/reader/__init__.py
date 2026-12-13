# SPDX-License-Identifier: Apache-2.0
"""Reader uses of the statute graph (lane RE): what depends on an article, and what to read with it.

Every derived statement points to its source article (a uid of the pinned corpus). Nothing here is legal advice.
Links that are not certain (unresolved or ambiguous references, rule-based 준용 substitutions, guessed term
scopes) carry ``uncertain: true`` or ``rule_based: true``.

  impact.py   RE3  amendment impact index (``reader impact``)
  bundle.py   RE1  article reading bundle (``reader bundle``)
  graphio.py       shared loading of an adopted graph run
"""
