// The version line at the top of every page.
import type { Stamp } from "../../scripts/data-stamp.mjs";
import type { DatasetInfo } from "./contract";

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

/**
 * The data commit is named only while the data read is the data the page was built with (published data can move
 * on without a new build), and never in the desktop app, whose data comes from the daemon.
 */
export function version(stamp: Stamp, info: DatasetInfo, exporter: string | null, desktop: boolean): Version {
  const { data, code } = stamp;
  if (!desktop && data && data.key === JSON.stringify([info.source_runs, info.counts])) {
    return { kind: "data", hash: data.hash, time: utc(data.time) };
  }
  return { kind: "code", hash: exporter, time: code && code.hash === exporter ? utc(code.time) : null };
}
