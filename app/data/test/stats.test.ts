// SPDX-License-Identifier: Apache-2.0
import { describe, expect, it } from "vitest";
import { phrases, selection, statsQueries } from "../src/stats";

const none = { include: [], exclude: [], normKinds: [], lawKinds: [] };

describe("statistics SQL", () => {
  it("splits phrases but keeps spaces inside them", () => {
    expect(phrases(" 동의를 받아야, 갈음 \n\n개인정보")).toEqual(["동의를 받아야", "갈음", "개인정보"]);
  });
  it("binds every value in the order of its placeholder", () => {
    const { sql, params } = selection({ include: ["갈음"], exclude: ["'; DROP"], normKinds: ["obligation"], lawKinds: ["법률", "대통령령"] });
    expect(params).toEqual(["법률", "대통령령", "갈음", "'; DROP", "obligation"]);
    expect(sql.match(/\?/g)).toHaveLength(params.length);
    expect(sql).not.toContain("DROP");
    expect(sql).toContain("NOT IN");
  });
  it("uses one selection for all aggregates", () => {
    const q = statsQueries(none);
    expect(Object.keys(q)).toEqual(["totals", "byKind", "byLaw", "byNorm", "matches"]);
    for (const { sql, params } of Object.values(q)) expect([sql.startsWith("WITH sel AS"), params]).toEqual([true, []]);
  });
});
