# SPDX-License-Identifier: Apache-2.0
"""A run of one interpretation analysis: the officialcheck job (snapshot of the cache files read, steps, view.json) plus a
chart on the result view."""
from __future__ import annotations

import json
from pathlib import Path

from lawlean.officialcheck.job import REFERENCE_DATE, Job, jsonl, law_uid, records, write_json, write_jsonl  # noqa: F401
from lawlean.platform import view

__all__ = ["IJob", "REFERENCE_DATE", "jsonl", "law_uid", "records", "write_json", "write_jsonl", "ymd"]


def ymd(value) -> str:
    """The digits of a date written 20061027, 2006.10.27. or 2006-10-27 as YYYYMMDD; "" when there is no full date."""
    digits = "".join(c for c in str(value or "") if c.isdigit())[:8]
    return digits if len(digits) == 8 and "1800" <= digits[:4] <= "2100" else ""


class IJob(Job):
    def finish(self, stage, title, title_ko, method, counts, tables, titles_ko=None, meta=None, chart=None) -> None:
        """As Job.finish; `chart` = (title, title_ko, [(label, value), ...]) adds a horizontal bar chart to the view."""
        super().finish(stage, title, title_ko, method, counts, tables, titles_ko, meta)
        if not chart:
            return
        t_en, t_ko, points = chart
        path = Path(self.dest) / view.FILE
        doc = json.loads(path.read_text(encoding="utf-8"))
        doc["views"].append({"id": "chart", "kind": "chart", "title": t_en, "title_ko": t_ko, "chart": "hbar",
                             "series": [{"name": t_en, "points": [[str(k), v] for k, v in points]}]})
        problems = view.validate(doc)
        if problems:
            raise ValueError("view.json breaks lawlean.view/v1: " + "; ".join(problems[:5]))
        path.write_text(json.dumps(doc, ensure_ascii=False, indent=1) + "\n", encoding="utf-8", newline="\n")
