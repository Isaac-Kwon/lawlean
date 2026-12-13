// SPDX-License-Identifier: Apache-2.0
// Small pure parts of the job form.
import type { JobRequest, StageInfo } from "./contract";

/** The stage's default parameter values as editable JSON. */
export function defaults(stage: StageInfo | undefined): string {
  const out: Record<string, unknown> = {};
  for (const [name, schema] of Object.entries(stage?.params.properties ?? {})) {
    const value = (schema as { default?: unknown }).default;
    if (value !== undefined) out[name] = value;
  }
  return JSON.stringify(out, null, 1);
}

/** Ids separated by spaces or commas; undefined when nothing was given, which means everything. */
export function scopeOf(laws: string, articles: string): JobRequest["scope"] {
  const split = (s: string) => s.split(/[\s,]+/).filter(Boolean);
  const scope = { laws: split(laws), articles: split(articles) };
  if (!scope.laws.length && !scope.articles.length) return undefined;
  return { ...(scope.laws.length ? { laws: scope.laws } : {}), ...(scope.articles.length ? { articles: scope.articles } : {}) };
}
