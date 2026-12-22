// SPDX-License-Identifier: Apache-2.0
import type { DataSource } from "./contract";
import { DaemonSource } from "./daemon";
import { StaticSource, type ExportReader } from "./static";

/** Set by the desktop shell's preload; the public web page never has it. */
declare global {
  interface Window {
    lawleanDaemon?: { port: number };
  }
}

/**
 * Where the export tree lives. VITE_DATA_URL at build time, else the sibling `lawlean-data/` of the site,
 * resolved against the page, so no host or site path is built in.
 */
export const dataUrl = (page: string, configured: string | undefined): string =>
  new URL(configured || "../lawlean-data/", page).href;

export const createSource = (): Source => {
  const port = typeof window === "undefined" ? undefined : window.lawleanDaemon?.port;
  return Number.isInteger(port)
    ? new DaemonSource(port!)
    : new StaticSource(dataUrl(document.baseURI, import.meta.env.VITE_DATA_URL as string | undefined));
};

/** The contract plus what this viewer also reads from the export. */
export type Source = DataSource & Pick<ExportReader, 
  "analysisText" | "relations" | "lawCounts" | "lawParts" | "clauses" | "records" | "leanFiles" | "unitTerms" | "exporterCommit" | "dataVersion" | "leanVersion" | "leanApart"
  | "interpIndex" | "interpProvenance" | "interpLaws" | "interpAliases" | "interpLawTracks" | "interpStages" | "interpStudies" | "interpStudy" | "interpBlob">;
