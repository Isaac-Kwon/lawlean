import { readFile } from "node:fs/promises";
import { join } from "node:path";
import { StaticSource, type Fetch } from "../src/data/static";

export const fixtures = join(import.meta.dirname, "..", "fixtures", "export");
export const BASE = "http://data.test/x/";

export const fileFetch: Fetch = async (url) => {
  const path = decodeURIComponent(url.slice(BASE.length));
  try {
    return new Response(await readFile(join(fixtures, path), "utf8"));
  } catch {
    return new Response("", { status: 404 });
  }
};

export const fixtureSource = () => new StaticSource(BASE, fileFetch);
