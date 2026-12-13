// SPDX-License-Identifier: Apache-2.0
import { describe, expect, it } from "vitest";
import { closureQuery, openTexture } from "../src/analyses";
import { filterRows, parseCsv, parseTable } from "../src/tables";

describe("closure query", () => {
  it("binds start, depth and phrases in order and swaps the direction", () => {
    const base = { start: "L1.A1", depth: 99, include: ["갈음"], exclude: ["과태료"] };
    const q = closureQuery({ ...base, direction: "cites" });
    expect(q.params).toEqual(["L1.A1", 6, "갈음", "과태료"]);
    expect(q.sql.match(/\?/g)).toHaveLength(4);
    expect(closureQuery({ ...base, direction: "citedBy" }).sql).toContain("split_part(dst, '.', 2) AS a");
    expect(openTexture.sql.match(/\?/g)).toHaveLength(openTexture.params!.length);
  });
});

describe("run output tables", () => {
  it("reads quoted CSV", () => {
    expect(parseCsv('a,b\r\n"x, ""y""",z\n')).toEqual([["a", "b"], ['x, "y"', "z"]]);
  });
  it("reads JSONL and the list inside a JSON document, and drops a cut last line", () => {
    expect(parseTable("x.jsonl", '{"a":1}\n{"b":[2]}\n', false)!.rows).toEqual([[1, null], [null, "[2]"]]);
    expect(parseTable("x.json", '{"schema":"s","conflicts":[{"id":"C1"}]}', false)!.rows).toEqual([["C1"]]);
    expect(parseTable("x.csv", "a\n1\n2", true)!.rows).toEqual([["1"]]);
    expect(parseTable("x.lean", "def a", false)).toBeNull();
  });
  it("filters rows by any cell", () => {
    const table = parseTable("x.csv", "a,b\nfoo,1\nbar,2\n", false)!;
    expect(filterRows(table, "BA", 10).rows).toEqual([["bar", "2"]]);
    expect(filterRows(table, "", 1).truncated).toBe(true);
  });
});
