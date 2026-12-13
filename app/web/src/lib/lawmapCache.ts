// SPDX-License-Identifier: Apache-2.0
// The law map file is large and read by two views; it is parsed once per data source.
import { parseLawMap, type LawMap } from "@lawlean/data/lawmap";
import type { Source } from "@lawlean/data/source";

const cache = new WeakMap<Source, Promise<LawMap | null>>();

/** The parsed law map, or null when the data set has none. */
export function loadLawMap(source: Source): Promise<LawMap | null> {
  let hit = cache.get(source);
  if (!hit) {
    hit = source.analysisText("map/lawmap.light.json").then((text) => (text ? parseLawMap(text) : null));
    cache.set(source, hit);
    hit.catch(() => cache.delete(source));
  }
  return hit;
}
