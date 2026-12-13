// SPDX-License-Identifier: Apache-2.0
import { describe, expect, it } from "vitest";
import { parseTsv } from "../src/parse";
import { dataUrl } from "../src/source";
import { StaticSource } from "../src/static";
import { compareUid } from "../src/uid";
import { BASE, fixtureSource } from "./helpers";

const ACT = "L011357";

describe("files", () => {
  it("orders unit ids naturally", () => {
    expect(["L1.A10", "L1.A2_1", "L1.A3", "L1.A2.P1", "L1.A2"].sort(compareUid))
      .toEqual(["L1.A2", "L1.A2.P1", "L1.A2_1", "L1.A3", "L1.A10"]);
  });
  it("unescapes TSV fields", () => {
    expect(parseTsv("a\tb\nx\\ty\tz\\\\n\n", "t")).toEqual([{ a: "x\ty", b: "z\\n" }]);
    expect(() => parseTsv("a\tb\nx\n", "t")).toThrow(/fields/);
  });
  it("resolves the data URL against the page", () => {
    expect(dataUrl("https://h/any/viewer/index.html", undefined)).toBe("https://h/any/lawlean-data/");
    expect(dataUrl("https://h/v/", "https://d/x/")).toBe("https://d/x/");
  });
});

describe("StaticSource", () => {
  it("reads dataset info and filters laws", async () => {
    const s = fixtureSource();
    expect((await s.info()).schema).toBe("lawlean.export/v2");
    expect((await s.listLaws({ q: "보호법시행" })).items.map((l) => l.law_uid)).toEqual(["L011468"]);
    expect((await s.listLaws({ hasSym: true })).total).toBe(1);
    expect((await s.listLaws({ limit: 1, offset: 1 })).total).toBe(2);
  });

  it("builds the division tree", async () => {
    const tree = (await fixtureSource().lawTree(ACT))!;
    expect(tree.root.children.map((c) => c.label)).toEqual(["제1장", "제3장"]);
    expect(tree.root.children[1]!.children.map((c) => c.label)).toEqual(["제1절", "제2절"]);
    expect(tree.root.children[1]!.children[0]!.children[0]).toMatchObject({ level: "article", label: "제15조", uid: `${ACT}.A15` });
  });

  it("assembles an article with its references", async () => {
    const a = (await fixtureSource().article(`${ACT}.A15.P1.I1`))!;
    expect(a.article.children.map((c) => c.uid)).toEqual([`${ACT}.A15.P1`, `${ACT}.A15.P2`, `${ACT}.A15.P3`]);
    expect(a.cites).toHaveLength(2);
    expect(a.delegations.map((d) => d.dst_law)).toEqual(["L011468"]);
    expect(a.citedBy.map((e) => e.src)).toEqual([`${ACT}.A15.P2`, `${ACT}.A22.P1.I1`]);
    expect([a.prev, a.next]).toEqual([`${ACT}.A2`, `${ACT}.A22`]);
  });

  it("reads sharded unit files", async () => {
    const a = (await fixtureSource().article("L011468.A17"))!;
    expect(a.article.children[0]!.children[0]!.uid).toBe("L011468.A17.P1.I1");
  });

  it("returns norms with the symbols they use", async () => {
    const n = (await fixtureSource().norms(`${ACT}.A22`))!;
    expect(n.norms.map((x) => x.id)).toEqual(["A22.P1.N1"]);
    expect(n.vocab.map((v) => v.name)).toEqual(["개인정보처리자", "동의", "알림"]);
    expect(await fixtureSource().norms("L011468.A17")).toBeNull();
  });

  it("cuts Lean declarations by line range", async () => {
    const s = fixtureSource();
    const pure = (await s.lean(`${ACT}.A15`, "pure"))!;
    const human = (await s.lean(`${ACT}.A15`, "human"))!;
    expect(pure.decls.map((d) => d.norm_id)).toEqual(["A15.P1.N1", "A15.P2.N2"]);
    expect(pure.decls[0]!.code).toMatch(/^def A15_P1_N1 .*\n.*May \(Collects x\)$/);
    expect(human.decls[0]!.code.startsWith("/--")).toBe(true);
    expect(pure.conversion).toContainEqual({ term: "<<동의>>", ident: "Consented" });
    expect(await s.lean("L011468.A17", "pure")).toBeNull();
  });

  it("links terms to their uses", async () => {
    const s = fixtureSource();
    const [term] = await s.findTerms("정보 주체");
    const u = (await s.termUsages(term!.term_id))!;
    expect(u.definitionText).toContain("정보주체");
    expect(u.uses).toHaveLength(4);
    expect(u.uses.at(-1)).toEqual({ src: "L011468.A17.P1", lawTitle: "개인정보 보호법 시행령" });
  });

  it("links a word to symbols and their articles", async () => {
    const s = fixtureSource();
    const w = await s.wordUsages("동의");
    expect(w.symbols.map((x) => x.name)).toEqual(["동의"]);
    expect(w.symbols[0]!.uses.map((u) => u.article)).toEqual([`${ACT}.A15`, `${ACT}.A15`, `${ACT}.A22`]);
    expect((await s.frequentSymbols(1))[0]!.name).toBe("개인정보처리자");
  });

  it("returns null for what is missing and rejects other failures", async () => {
    const s = fixtureSource();
    expect(await s.lawTree("L999999")).toBeNull();
    expect(await s.article("L999999.A1")).toBeNull();
    expect(await s.article(`${ACT}.A99`)).toBeNull();
    expect(await s.termUsages("x#y")).toBeNull();
    await expect(s.stats({ sql: "SELECT 1" })).rejects.toMatchObject({ code: "unsupported" });
    const down = new StaticSource(BASE, () => Promise.reject(new Error("offline")));
    await expect(down.info()).rejects.toMatchObject({ code: "network" });
  });
});
