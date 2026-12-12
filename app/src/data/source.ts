import { StaticSource } from "./static";

/**
 * Where the export tree lives. VITE_DATA_URL at build time, else the sibling `lawlean-data/` of the site,
 * resolved against the page, so no host or site path is built in.
 */
export const dataUrl = (page: string, configured: string | undefined): string =>
  new URL(configured || "../lawlean-data/", page).href;

export const createSource = () =>
  new StaticSource(dataUrl(document.baseURI, import.meta.env.VITE_DATA_URL as string | undefined));

export type Source = ReturnType<typeof createSource>;
