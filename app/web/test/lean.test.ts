// SPDX-License-Identifier: Apache-2.0
import { describe, expect, it } from "vitest";
import { termMap, tokenize } from "../src/lib/lean";

const conversion = [{ term: "<<동의>>", ident: "Consented" }];

describe("tokenize", () => {
  const code = "/-- Consented -/\ndef f : Prop := Consented y x → Consented' -- 1";
  it("keeps the code intact", () => {
    expect(tokenize(code).map((t) => t.text).join("")).toBe(code);
    expect(tokenize(code).filter((t) => t.kind === "keyword").map((t) => t.text)).toEqual(["def", "Prop"]);
  });
  it("shows <<term>> names for whole identifiers outside comments", () => {
    const shown = tokenize(code, termMap(conversion)).map((t) => t.text).join("");
    expect(shown).toBe("/-- Consented -/\ndef f : Prop := <<동의>> y x → Consented' -- 1");
  });
});
