// SPDX-License-Identifier: Apache-2.0
import { readFile } from "node:fs/promises";
import { join } from "node:path";
import { RAW, StaticSource, type Fetch } from "../src/static";

export const fixtures = join(import.meta.dirname, "..", "fixtures", "export");
export const BASE = "http://data.test/x/";

export const sources = join(import.meta.dirname, "..", "fixtures", "source");

export const fileFetch: Fetch = async (url) => {
  const file = url.startsWith(RAW)
    ? join(sources, ...decodeURIComponent(url.slice(RAW.length)).split("/").filter((_, i) => i !== 0 && i !== 2))
    : join(fixtures, decodeURIComponent(url.slice(BASE.length)));
  try {
    return new Response(await readFile(file, "utf8"));
  } catch {
    return new Response("", { status: 404 });
  }
};

export const fixtureSource = () => new StaticSource(BASE, fileFetch);
