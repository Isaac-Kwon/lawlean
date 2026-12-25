# SPDX-License-Identifier: Apache-2.0
"""Span-keyed annotation layer: labels attached to predicate occurrences of the pinned statute text.

Contract: docs/contracts/annot.md. Public API:
  record.validate, record.codebooks, record.key_of
  store.AnnotStore, store.write_records, store.latest_run
  corpus.unit_texts, corpus.text_sha256, corpus.text_of
Labels are readings for review, not errors and not ground truth.
"""
