// SPDX-License-Identifier: Apache-2.0
import { gzipSync } from "node:zlib";
import { describe, expect, it } from "vitest";
import { StaticSource, type Fetch } from "../src/static";
import { BASE, fileFetch, fixtureSource } from "./helpers";

/** The fixtures as a packed tree. `decoded`: a server with Content-Encoding, so the browser hands over plain bytes. */
function packed(decoded: boolean, asked: string[] = []): Fetch {
  return async (url) => {
    if (!url.startsWith(BASE)) return fileFetch(url);
    const path = url.slice(BASE.length);
    asked.push(path);
    if (path === "export.json") return Response.json({ ...(await (await fileFetch(url)).json()), encoding: "gzip" });
    if (path === "version.json") return new Response("", { status: 404 });
    if (!path.endsWith(".gz")) return new Response("", { status: 404 });
    const res = await fileFetch(url.slice(0, -3));
    if (!res.ok) return res;
    const bytes = new Uint8Array(await res.arrayBuffer());
    return new Response(decoded ? bytes : gzipSync(bytes));
  };
}

describe("a gzip data tree", () => {
  for (const [name, decoded] of [["compressed bytes", false], ["already decompressed", true]] as const) {
    it(`reads the same data from ${name}`, async () => {
      const asked: string[] = [];
      const source = new StaticSource(BASE, packed(decoded, asked));
      const plain = fixtureSource();
      expect(await source.article("L011357.A15")).toEqual(await plain.article("L011357.A15"));
      expect(await source.lean("L011357.A15", "pure")).toEqual(await plain.lean("L011357.A15", "pure"));
      expect(await source.lawParts("L011357")).toEqual(await plain.lawParts("L011357"));
      expect(asked.filter((p) => p !== "export.json" && !p.endsWith(".gz"))).toEqual([]);
    });
  }

  it("rejects an encoding it does not know", async () => {
    const source = new StaticSource(BASE, async () => Response.json({ schema: "lawlean.export/v2", encoding: "br" }));
    await expect(source.info()).rejects.toMatchObject({ code: "unsupported" });
  });
});
