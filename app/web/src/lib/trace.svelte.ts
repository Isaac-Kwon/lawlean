// SPDX-License-Identifier: Apache-2.0
// The one open lineage dialog. Badges only say what to load; LineageDialog shows it.
import type { Step } from "@lawlean/data/provenance";

export const lineage = $state<{ open: { title: string; load: Promise<Step[]> } | null }>({ open: null });

export function showLineage(title: string, load: () => Promise<Step[]>): void {
  lineage.open = { title, load: load() };
}
