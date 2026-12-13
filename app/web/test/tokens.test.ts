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

describe("law map colours", () => {
  const ramp = ["map-0", "map-1", "map-2", "map-3", "map-4"];
  it("keeps every arc colour and the basis line visible against the page in every theme", () => {
    for (const [name, theme] of Object.entries({ light, dark, ...styles })) {
      for (const c of [...ramp, "map-basis"]) {
        for (const b of ["bg", "surface"]) expect(contrast(theme[c]!, theme[b]!), `${name} ${c} on ${b}`).toBeGreaterThanOrEqual(3);
      }
    }
  });
  it("makes the bins strictly stronger from weak to strong, so the order reads without hue", () => {
    for (const [name, theme] of Object.entries({ light, dark, ...styles })) {
      const strength = ramp.map((c) => contrast(theme[c]!, theme.bg!));
      for (let i = 1; i < strength.length; i++) expect(strength[i]!, `${name} ${ramp[i]}`).toBeGreaterThan(strength[i - 1]! + 0.3);
    }
  });
  it("keeps the mono ramp free of hue (checked above) and the dashed delegation line readable on the page", () => {
    for (const theme of [light, dark, ...Object.values(styles)]) expect(contrast(theme.deleg!, theme.bg!)).toBeGreaterThanOrEqual(3);
  });
});

describe("metric colours", () => {
  const all = { light, dark, ...styles };
  const steps = [0, 1, 2, 3, 4];
  it("keeps the ink readable on every sequential and diverging fill", () => {
    for (const [name, theme] of Object.entries(all)) {
      for (const f of ["mseq", "mdiv"]) {
        for (const i of steps) expect(contrast(theme[`${f}-ink-${i}`]!, theme[`${f}-${i}`]!), `${name} ${f}-${i}`).toBeGreaterThanOrEqual(4.5);
      }
    }
  });
  it("orders the sequential fills by lightness, light to dark on the light theme and dark to light on the others", () => {
    for (const [name, theme] of Object.entries(all)) {
      const l = steps.map((i) => luminance(theme[`mseq-${i}`]!));
      for (let i = 1; i < l.length; i++) {
        if (name === "light") expect(l[i]!, `${name} ${i}`).toBeLessThan(l[i - 1]!);
        else expect(l[i]!, `${name} ${i}`).toBeGreaterThan(l[i - 1]!);
      }
    }
  });
  it("keeps neighbouring steps apart and the diverging midpoint between its two arms", () => {
    for (const [name, theme] of Object.entries(all)) {
      for (const f of ["mseq", "mdiv"]) {
        for (const i of [1, 2, 3, 4]) {
          expect(contrast(theme[`${f}-${i}`]!, theme[`${f}-${i - 1}`]!), `${name} ${f}-${i}`).toBeGreaterThanOrEqual(1.25);
        }
      }
      expect(theme["mdiv-2"], `${name} midpoint is neutral`).toMatch(/^#([0-9a-f]{2})\1\1$/);
    }
  });
  it("keeps the diverging arms apart in the mono theme by lightness alone", () => {
    const l = steps.map((i) => luminance(styles.mono![`mdiv-${i}`]!));
    for (let i = 1; i < l.length; i++) expect(l[i]!).toBeGreaterThan(l[i - 1]!);
  });
});

describe("chart series colours", () => {
  it("keeps both series visible against the page and the surface in every theme, and apart from each other", () => {
    for (const [name, theme] of Object.entries({ light, dark, ...styles })) {
      for (const c of ["viz-1", "viz-2"]) {
        for (const b of ["bg", "surface"]) expect(contrast(theme[c]!, theme[b]!), `${name} ${c} on ${b}`).toBeGreaterThanOrEqual(3);
      }
      if (name === "mono") expect(contrast(theme["viz-1"]!, theme["viz-2"]!)).toBeGreaterThanOrEqual(1.8);
      else expect(theme["viz-1"]).not.toBe(theme["viz-2"]);
    }
  });
});

describe("Korean strings", () => {
  it("avoids the excluded sentence endings", () => {
    for (const text of Object.values(koreanStrings)) expect(text).not.toMatch(/(남|붙)습니다/);
  });
});
