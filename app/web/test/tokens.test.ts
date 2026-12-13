// SPDX-License-Identifier: Apache-2.0
import { readFileSync } from "node:fs";
import { describe, expect, it } from "vitest";
import { koreanStrings } from "../src/lib/i18n.svelte";
import { THEMES } from "../src/lib/theme";

const css = readFileSync(new URL("../src/styles/tokens.css", import.meta.url), "utf8");
function block(selector: string): Record<string, string> {
  const start = css.indexOf(selector + " {");
  const body = css.slice(start, css.indexOf("}", start));
  return Object.fromEntries([...body.matchAll(/--([\w-]+):\s*(#[0-9a-f]{6})/g)].map((m) => [m[1]!, m[2]!]));
}
const luminance = (hex: string) =>
  [1, 3, 5].map((i) => parseInt(hex.slice(i, i + 2), 16) / 255)
    .map((c) => (c <= 0.04045 ? c / 12.92 : ((c + 0.055) / 1.055) ** 2.4))
    .reduce((sum, c, i) => sum + c * [0.2126, 0.7152, 0.0722][i]!, 0);
function contrast(a: string, b: string): number {
  const [hi, lo] = [luminance(a), luminance(b)].sort((x, y) => y - x);
  return (hi! + 0.05) / (lo! + 0.05);
}

const light = block(":root");
const dark = block(':root[data-theme="dark"]');
const styles = Object.fromEntries(["console", "modern", "mono"].map((n) => [n, block(`:root[data-theme="${n}"]`)]));

describe("tokens", () => {
  it("declares the same dark values for explicit and system theme", () => {
    expect(block(':root:not([data-theme="light"])')).toEqual(dark);
    expect(Object.keys(dark).sort()).toEqual(Object.keys(light).sort());
  });
  it("gives every other theme every colour", () => {
    expect(Object.keys(styles).sort()).toEqual(THEMES.filter((n) => !["system", "light", "dark"].includes(n)).sort());
    for (const theme of Object.values(styles)) expect(Object.keys(theme).sort()).toEqual(Object.keys(light).sort());
  });
  it("keeps the mono theme free of hue", () => {
    for (const [name, value] of Object.entries(styles.mono!)) expect(value, name).toMatch(/^#([0-9a-f]{2})\1\1$/);
  });
  it("keeps text readable in every theme", () => {
    const fg = ["text", "muted", "accent", "deleg", "warn", "danger", "syn-kw", "syn-comment", "syn-str", "syn-num"];
    for (const theme of [light, dark, ...Object.values(styles)]) {
      for (const f of fg) {
        for (const b of ["bg", "surface"]) expect(contrast(theme[f]!, theme[b]!), `${f} on ${b}`).toBeGreaterThanOrEqual(4.5);
      }
      for (const f of ["text", "accent"]) {
        for (const b of ["mark", "slot"]) expect(contrast(theme[f]!, theme[b]!), `${f} on ${b}`).toBeGreaterThanOrEqual(4.5);
      }
      expect(contrast(theme["accent-on"]!, theme.accent!)).toBeGreaterThanOrEqual(4.5);
      expect(contrast(theme["bar-text"]!, theme.bar!)).toBeGreaterThanOrEqual(4.5);
    }
  });
});

describe("Korean strings", () => {
  it("avoids the excluded sentence endings", () => {
    for (const text of Object.values(koreanStrings)) expect(text).not.toMatch(/(남|붙)습니다/);
  });
});
