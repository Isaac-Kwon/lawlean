// SPDX-License-Identifier: Apache-2.0
import type { Ref } from "@lawlean/data/contract";
import { lawHref, unitHref } from "./router.svelte";

/** Where a reference leads, or null when it has no target in the data. */
export function refHref(e: Ref): string | null {
  if (e.dst) return unitHref(e.dst);
  return e.dst_law ? lawHref(e.dst_law) : null;
}
