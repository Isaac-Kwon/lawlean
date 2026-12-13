// SPDX-License-Identifier: Apache-2.0
import type { Origin } from "@lawlean/data/provenance";
import { t } from "./i18n.svelte";

export function originLabel(origin: Origin): string {
  switch (origin.method) {
    case "rule": return t("Rules");
    case "model": return `${t("Model")}: ${origin.detail || t("not recorded")}`;
    case "api": return origin.detail ? `${t("law.go.kr API")}: ${t(origin.detail)}` : t("law.go.kr API");
    case "file": return t("File, author not recorded");
    case "browser": return t("Computed in browser");
    default: return t("Origin unknown");
  }
}

/** What law.go.kr said about an edge, in a few words; the code itself is in the dialog. */
export const apiWords = (api: string): string =>
  api === "confirmed" ? "confirmed" : api.startsWith("graph_only:") ? "does not list it" : api.startsWith("flag:") ? "flagged" : api;
