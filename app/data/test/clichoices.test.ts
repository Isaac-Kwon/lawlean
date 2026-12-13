// SPDX-License-Identifier: Apache-2.0
import { describe, expect, it } from "vitest";
import { parseCliSchema } from "../src/cliform";
import { DaemonSource } from "../src/daemon";
import { startMock } from "./mock-daemon.mjs";

describe("the daemon's command schema and choices", () => {
  it("serves the schema, lists a provider with filter and limit, and by the option a command takes", async () => {
    const mock = await startMock({ failChoices: ["models"] });
    try {
      const run = new DaemonSource(mock.port).run;
      expect(parseCliSchema(await run.cliSchema()).commands.length).toBeGreaterThan(100);

      const all = await run.cliChoices({ provider: "laws" });
      expect(all.total).toBe(300);
      expect(all.items).toHaveLength(200);
      const some = await run.cliChoices({ provider: "laws", filter: "개인정보", limit: 1 });
      expect(some.total).toBe(2);
      expect(some.items).toEqual([{ value: "L011357", label: "개인정보 보호법" }]);

      const byOption = await run.cliChoices({ group: "llm", command: "sym-run", option: "scope" });
      expect(byOption.items.map((i) => i.value)).toEqual(["cited", "all"]);
      expect((await run.cliChoices({ provider: "runs", args: { stage: "nothing" } })).items).toEqual([]);

      // providers no option of the schema uses yet are listed too
      expect((await run.cliChoices({ provider: "batches" })).items[0]?.value).toBe("msgbatch_01");
      await expect(run.cliChoices({ provider: "models" })).rejects.toThrow(/cannot list models/);
      await expect(run.cliChoices({ provider: "nope" })).rejects.toMatchObject({ code: "not_found" });
    } finally {
      await mock.close();
    }
  });
  it("answers 404 without the endpoints, so a client falls back to its bundled schema", async () => {
    const mock = await startMock({ cli: false });
    try {
      await expect(new DaemonSource(mock.port).run.cliSchema()).rejects.toMatchObject({ code: "not_found" });
    } finally {
      await mock.close();
    }
  });
});
