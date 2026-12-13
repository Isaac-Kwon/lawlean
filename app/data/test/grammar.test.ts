// SPDX-License-Identifier: Apache-2.0
import { DataSourceError } from "../src/contract";
import { describe, expect, it } from "vitest";
import { candidates, clauseQuery, movements, pieces, wordAt, words, type Clause, noClauseTable } from "../src/grammar";
import { fixtureSource } from "./helpers";

const text = "개인정보처리자는 동의를 정보주체에게 알려야 한다.";
const clause: Clause = {
  uid: "L1.A1", clause: 0, start: 0, end: [...text].length, subject: "개인정보처리자", object: "동의",
  target: "정보주체", verb: "알리다", modality: "obligation",
};

describe("a data set without a clause table", () => {
  it("is told apart from a failing query", () => {
    expect(noClauseTable(new DataSourceError("query_error", "Catalog Error: Table with name clauses does not exist!"))).toBe(true);
    expect(noClauseTable(new DataSourceError("unsupported", "this data tree has no query tables"))).toBe(true);
    expect(noClauseTable(new DataSourceError("query_error", "Binder Error: column not found"))).toBe(false);
    expect(noClauseTable(new DataSourceError("network", "HTTP 500"))).toBe(false);
  });
});

describe("clauses", () => {
  it("finds each candidate with its particle and cuts the sentence there", () => {
    const found = candidates(text, clause);
    expect(found.map((c) => [c.role, c.particle])).toEqual([["subject", "는"], ["object", "를"], ["target", "에게"]]);
    const cut = pieces(text, clause, found);
    expect(cut.map((p) => p.text).join("")).toBe(text);
    expect(cut.filter((p) => p.role).map((p) => p.text)).toEqual(["개인정보처리자는", "동의를", "정보주체에게"]);
  });
  it("takes the occurrence that carries the particle, not one inside a compound", () => {
    const t = "개인정보처리자는 개인정보를 수집한다";
    const found = candidates(t, { ...clause, end: [...t].length, subject: null, object: "개인정보", target: null });
    expect(found).toMatchObject([{ start: 9, particle: "를" }]);
    expect(wordAt(t, 9)).toBe("개인정보를");
  });
  it("counts offsets in code points", () => {
    const t = "𠀋 갑은 한다";
    expect(candidates(t, { ...clause, end: [...t].length, subject: "갑", object: null, target: null }))
      .toMatchObject([{ start: 2, end: 3, particle: "은" }]);
  });
  it("matches uids by prefix, not by LIKE pattern", () => {
    expect(clauseQuery("L1.A24_2").params).toEqual(["L1.A24_2", "L1.A24_2."]);
  });
});

describe("keyword movement", () => {
  it("names predicates and terms but not the shared role predicates", () => {
    expect(words("act", "∃ e. 알림(e) ∧ 행위자(e,x) ∧ <<동의>>(y)")).toEqual(["알림", "동의"]);
    expect(words("obj", "개인정보")).toEqual(["개인정보"]);
  });
  it("says where the sentence had each word of a norm", async () => {
    const s = fixtureSource();
    const record = await s.norms("L011357.A15");
    const unit = (await s.article("L011357.A15"))!.article.children[1]!;
    const moved = movements(unit.text, { ...clause, uid: unit.uid, end: [...unit.text].length }, record);
    expect(moved.find((m) => m.word === "동의")).toMatchObject({ field: "cond", slot: "N2" });
    expect(moved.find((m) => m.word === "동의")!.at).toBeGreaterThan(0);
    expect(moved.find((m) => m.word === "알림")!.at).toBeNull();
  });
});
