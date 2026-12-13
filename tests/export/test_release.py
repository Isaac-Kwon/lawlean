# SPDX-License-Identifier: Apache-2.0
"""Release bundle from a tiny hand-made catalog."""
from __future__ import annotations

import json
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))

duckdb = pytest.importorskip("duckdb")

from lawlean.export import release  # noqa: E402
from lawlean.export.serial import ExportError  # noqa: E402
from lawlean.platform.catalog import TABLES  # noqa: E402


@pytest.fixture()
def inputs(tmp_path):
    db = tmp_path / "c.duckdb"
    con = duckdb.connect(str(db))
    for name, cols in TABLES.items():
        con.execute(f"CREATE TABLE {name} ({cols})")
    con.execute("CREATE TABLE catalog_sources (artifact VARCHAR, run_id VARCHAR, sha256 VARCHAR)")
    con.execute("INSERT INTO laws (law_uid, title, kind) VALUES ('L1', '법', '법률'), ('L2', '령', '대통령령')")
    con.execute("INSERT INTO units (uid, law_uid, text) VALUES ('L2.A1', 'L2', '둘'), ('L1.A1', 'L1', '하나')")
    con.execute("INSERT INTO term_uses VALUES ('L1#x', 'L2.A1')")
    con.execute("INSERT INTO clauses (uid, clause) VALUES ('L1.A1', 0)")
    con.close()
    repo = tmp_path / "data"
    repo.mkdir()
    (repo / "LICENSE").write_text("license\\n", encoding="utf-8")
    (repo / "CITATION.cff").write_text("cff-version: 1.2.0\\n", encoding="utf-8")
    return db, repo


def test_bundle(inputs, tmp_path):
    db, repo = inputs
    a, b = tmp_path / "a" / "r0", tmp_path / "b" / "r0"
    m = release.build(db, a, "r0", repo, "0" * 40)
    release.build(db, b, "r0", repo, "0" * 40)
    assert a.with_name("r0.zip").read_bytes() == b.with_name("r0.zip").read_bytes()
    assert sorted(m["tables"]) == ["clauses", "laws", "term_uses", "units"]
    assert (a / "tables/units/corpus=legalize-kr/law_kind=decree/part-0.parquet").is_file()
    text = (a / "DATA_DICTIONARY.md").read_text(encoding="utf-8")
    for info in m["tables"].values():
        assert all(f"| `{c}` |" in text for c in info["columns"])
    glob = (a / "tables/units/**/*.parquet").as_posix()
    assert duckdb.sql(f"SELECT count(*), count(law_kind) FROM read_parquet('{glob}', hive_partitioning=true)"
                      ).fetchall() == [(2, 2)]
    assert json.loads((a / "manifest.json").read_bytes())["corpus_pins"]
    with pytest.raises(ExportError):
        release.build(db, a, "r0", repo, "0" * 40)


def test_dictionary_covers_the_catalog():
    for name, cols in TABLES.items():
        documented = set(release.TABLES[name][1])
        assert documented == {c.split()[0].strip('"') for c in cols.split(", ")}, name
