// SPDX-License-Identifier: Apache-2.0
// What the law map keeps while another page is open (the law, the network), so that going back finds it as it was.
import type { Selection } from "@lawlean/data/lawmap";

export interface MapView {
  k: number;
  tx: number;
  ty: number;
}

export const mapUi = $state({
  sel: null as Selection,
  /** Ids of the "+N" cells that are open. */
  expanded: [] as string[],
  /** Law kinds shown; null for all. */
  kinds: null as string[] | null,
  /** Only laws with review candidates from this source; "" = from any source; null = no filter. */
  finding: null as string | null,
  emphasise: false,
  arcs: true,
  /** Metric the law boxes are coloured by (id of METRICS), null for none; and its scale. */
  metric: null as string | null,
  scale: "seq" as "seq" | "div",
  mode: "map" as "map" | "table",
  q: "",
  view: null as MapView | null,
});
