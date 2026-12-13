// SPDX-License-Identifier: Apache-2.0
import { describe, expect, it } from "vitest";
import { parseVersion, utc, version } from "../src/stamp";
import { BASE, fileFetch } from "./helpers";
import { StaticSource } from "../src/static";

const data = { commit: "a".repeat(40), time: "2026-12-13T00:16:57+01:00" };
const code = { hash: "b".repeat(40), time: "2026-12-12T10:00:00Z" };

describe("version line", () => {
  it("names the data commit when the data has one", () => {
    expect(version(data, code, code.hash)).toEqual({ kind: "data", hash: data.commit, time: "2026-12-12 23:16 UTC" });
  });
  it("falls back to the code commit, with a time only for the commit it was looked up for", () => {
    expect(version(null, code, code.hash)).toEqual({ kind: "code", hash: code.hash, time: "2026-12-12 10:00 UTC" });
    expect(version(null, code, "c".repeat(40)).time).toBeNull();
    expect(utc("nonsense")).toBeNull();
  });
  it("reads version.json at run time, and nothing else as one", async () => {
    const serving = (body: string, status = 200) => new StaticSource(BASE, async (url) =>
      url.endsWith("version.json") ? new Response(body, { status }) : fileFetch(url)).dataVersion();
    expect(await serving(JSON.stringify(data))).toEqual(data);
    expect(await serving("not found", 404)).toBeNull();
    expect(await serving("<html></html>")).toBeNull();
    expect(parseVersion('{"commit":"abc","time":"x"}')).toBeNull();
  });
});
