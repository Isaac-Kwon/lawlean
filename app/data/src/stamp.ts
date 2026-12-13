// SPDX-License-Identifier: Apache-2.0
// The version line at the top of every page.
import type { CodeStamp } from "../data-stamp.mjs";

/** version.json of the data: the commit it was published from. */
export interface DataCommit {
  commit: string;
  time: string;
}

export interface Version {
  /** "data": a commit of the published data; "code": the lawlean commit that exported it. */
  kind: "data" | "code";
  hash: string | null;
  time: string | null;
}

/** "2026-12-13T00:16:57+01:00" -> "2026-12-12 23:16 UTC"; null when it is no time. */
export function utc(time: string | null): string | null {
  const at = time ? new Date(time) : null;
  return at && !Number.isNaN(at.getTime()) ? `${at.toISOString().slice(0, 16).replace("T", " ")} UTC` : null;
}

/** The content of version.json, or null when it is not in the expected form. */
export function parseVersion(text: string): DataCommit | null {
  try {
    const v = JSON.parse(text) as Partial<DataCommit> | null;
    return v && typeof v.commit === "string" && /^[0-9a-f]{40}$/.test(v.commit) && typeof v.time === "string"
      ? { commit: v.commit, time: v.time } : null;
  } catch {
    return null;
  }
}

export function version(data: DataCommit | null, code: CodeStamp | null, exporter: string | null): Version {
  if (data) return { kind: "data", hash: data.commit, time: utc(data.time) };
  return { kind: "code", hash: exporter, time: code && code.hash === exporter ? utc(code.time) : null };
}
