import { describe, expect, it } from "vitest";
import { annotate, declaredAt, identOf, usedAt, type Marks } from "../src/data/annotate";
import type { ArticleNorms, SymbolInfo } from "../src/data/contract";

const text = "처리자는 동의를 받은 경우에는 개인정보를 수집할 수 있다.";
const symbol = (name: string, more: Partial<SymbolInfo> = {}): SymbolInfo =>
  ({ group: "L1", name, kind: "prim", arity: 1, src: "L1.A1", ...more });
const record: ArticleNorms = {
  article: "L1.A1", ok: true, run_id: "r", model: "", sanctions: [], deemings: [], skipped: [],
  slots: [{ slot: "N1", unit: "L1.A1", span: [0, [...text].length] }],
  norms: [{ id: "A1.N1", src: "L1.A1", slot: "N1", kind: "permission", vars: [] }],
  vocab: [symbol("개인정보"), symbol("동의받음"), symbol("수집요건", { phrase: "받은 경우" }), symbol("무관")],
};
const marks: Marks = {
  clauses: [
    { uid: "L1.A1", n: 0, span: [0, 17], kind: "condition", modality: "declarative", proviso: false, predicate: [9, 11], roles: [{ role: "subject", span: [0, 3], head: 0 }] },
    { uid: "L1.A1", n: 1, span: [18, 33], kind: "main", modality: "may", proviso: false, predicate: [25, 28] },
  ],
  refs: [], terms: new Map([["L1.A1", ["개인정보"]]]), notes: [], record,
};

describe("annotate", () => {
  const { words, unlocated } = annotate("L1.A1", text, marks);
  const word = (w: string) => words.find((x) => x.text === w)!;
  const roles = (w: string) => word(w).roles.map((r) => r.role);
  const symbols = (w: string) => word(w).symbols.map((s) => `${s.symbol.name}:${s.match}`);

  it("marks roles, the condition and the deontic ending", () => {
    expect(roles("처리자는")).toEqual(["subject"]);
    expect(roles("경우에는")).toEqual(["condition"]);
    expect(roles("수집할")).toEqual(["act"]);
    expect(roles("있다.")).toEqual(["deontic"]);
    expect(word("있다.").roles[0]!.detail).toBe("may");
    expect(roles("개인정보를")).toEqual(["term"]);
  });
  it("separates quoted phrases from guesses and leaves other words unmapped", () => {
    expect(symbols("받은")).toEqual(["수집요건:phrase"]);
    expect(symbols("개인정보를")).toEqual(["개인정보:name"]);
    expect(symbols("동의를")).toEqual(["동의받음:part"]);
    expect(symbols("수")).toEqual([]);
    expect(unlocated.map((s) => s.name)).toEqual(["무관"]);
  });
  it("puts the norm on its whole source clause, labelled once", () => {
    expect(words.every((w) => w.norms.length === 1)).toBe(true);
    expect(words.filter((w) => w.starts.length).map((w) => w.text)).toEqual(["처리자는"]);
  });
  it("finds the Lean lines of a symbol in both variants", () => {
    const conversion = [{ term: "<<동의>>", ident: "Dongui" }];
    const files = [{ file: "pure.lean", lines: ["", "opaque Dongui : World → Prop"] }];
    const decl = (code: string) => [{ norm_id: "A1.N1", file: "f", startLine: 10, code }];
    const quoted = decl('    cond := (Sym.evaluative2 "관련 범위" "L1" w x)');
    expect(usedAt("관련", conversion, quoted, "관련 범위")).toMatchObject([{ field: "cond" }]);
    expect(identOf("동의", conversion)).toBe("Dongui");
    expect(declaredAt("동의", conversion, files)).toMatchObject({ line: 2 });
    expect(usedAt("동의", conversion, decl("def x\n    cond := fun w x => (Dongui w x)"))).toMatchObject([{ line: 11, field: "cond" }]);
    expect(usedAt("동의", conversion, decl("    act := («동의» w x)\n    act := («동의받음» w x)\n    --| 동의: «동의»"))).toHaveLength(1);
  });
});
