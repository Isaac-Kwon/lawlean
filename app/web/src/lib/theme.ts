// SPDX-License-Identifier: Apache-2.0
export type Theme = "system" | "light" | "dark" | "console" | "modern" | "mono";
export const THEMES: Theme[] = ["system", "light", "dark", "console", "modern", "mono"];
const KEY = "lawlean-viewer:theme";

export function savedTheme(): Theme {
  try {
    const v = localStorage.getItem(KEY) as Theme | null;
    if (v && THEMES.includes(v)) return v;
  } catch {
    // storage may be blocked
  }
  return "system";
}

export function applyTheme(theme: Theme): void {
  document.documentElement.dataset.theme = theme;
  try {
    localStorage.setItem(KEY, theme);
  } catch {
    // storage may be blocked
  }
}
