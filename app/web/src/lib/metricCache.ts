// SPDX-License-Identifier: Apache-2.0
// One metric table is read once per data source and metric.
import { metricPath, parseMetric, type MetricDef } from "@lawlean/data/metrics";
import type { Source } from "@lawlean/data/source";

const cache = new WeakMap<Source, Map<string, Promise<Map<string, number> | null>>>();

/** The values of a metric by law uid, or null when the data set has no such table. */
export function loadMetric(source: Source, def: MetricDef): Promise<Map<string, number> | null> {
  let per = cache.get(source);
  if (!per) cache.set(source, (per = new Map()));
  let hit = per.get(def.id);
  if (!hit) {
    hit = source.analysisText(metricPath(def)).then((text) => (text ? parseMetric(text, def) : null));
    per.set(def.id, hit);
    hit.catch(() => per!.delete(def.id));
  }
  return hit;
}
