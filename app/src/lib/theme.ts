export type Theme = "console" | "modern" | "mono" | "system" | "light" | "dark";
export const THEMES: Theme[] = ["console", "modern", "mono", "system", "light", "dark"];
const KEY = "lawlean-viewer:theme";

export function savedTheme(): Theme {
  try {
    const v = localStorage.getItem(KEY) as Theme | null;
    if (v && THEMES.includes(v)) return v;
  } catch {
    // storage may be blocked
  }
  return "console";
}

export function applyTheme(theme: Theme): void {
  document.documentElement.dataset.theme = theme;
  try {
    localStorage.setItem(KEY, theme);
  } catch {
    // storage may be blocked
  }
}
