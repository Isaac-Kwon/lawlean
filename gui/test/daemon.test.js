// SPDX-License-Identifier: Apache-2.0
import assert from "node:assert/strict";
import { createServer } from "node:http";
import { mkdirSync, mkdtempSync, rmSync, writeFileSync } from "node:fs";
import { tmpdir } from "node:os";
import { join, resolve } from "node:path";
import { after, before, test } from "node:test";
import { attach, cmdLine, daemonCommand, findWorkspace, outDir, probe, readDaemonFile } from "../src/daemon.js";

let ws, server, port;

before(async () => {
  ws = mkdtempSync(join(tmpdir(), "lawlean-ws-"));
  writeFileSync(join(ws, "lawlean.toml"), '[paths]\nout = "results"\n[presets.a]\nout = "no"\n');
  server = createServer((_q, res) => res.end(JSON.stringify({ name: "lawleand", api_version: 1, workspace: ws })));
  await new Promise((r) => server.listen(0, "127.0.0.1", r));
  port = server.address().port;
});
after(() => {
  server.close();
  rmSync(ws, { recursive: true, force: true });
});

test("finds the workspace and its out directory", () => {
  const inside = join(ws, "a", "b");
  mkdirSync(inside, { recursive: true });
  assert.equal(findWorkspace({ env: {}, start: inside }), ws);
  assert.equal(findWorkspace({ env: { LAWLEAN_WORKSPACE: "x" }, start: inside }), resolve("x"));
  assert.equal(outDir(ws, {}), join(ws, "results"));
  assert.equal(outDir(ws, { LAWLEAN_OUT: join(ws, "o") }), join(ws, "o"));
});

test("accepts only a daemon of the same workspace", async () => {
  assert.equal(await probe(port, ws), true);
  assert.equal(await probe(port, join(ws, "other")), false);
});

test("attaches to a running daemon, and starts one when the file is stale", async () => {
  const out = join(ws, "results");
  mkdirSync(out, { recursive: true });
  const write = (p) => writeFileSync(join(out, "daemon.json"), JSON.stringify({ port: p }));
  write(port);
  assert.equal(await attach(ws, { env: {}, start: () => assert.fail("must not start") }), port);
  write(1);
  const started = () => (write(port), { failure: () => null });
  assert.equal(await attach(ws, { env: {}, start: started }), port);
  write("nonsense");
  assert.equal(readDaemonFile(out), null);
  await assert.rejects(attach(ws, { env: {}, timeoutMs: 700, start: () => ({ failure: () => null }) }), /did not start/);
});

test("builds the daemon command", () => {
  assert.deepEqual(daemonCommand(ws, {}, "linux"), ["lawleand"]);
  assert.deepEqual(daemonCommand(ws, { LAWLEAN_DAEMON_CMD: '["py","-m","lawlean.daemon"]' }), ["py", "-m", "lawlean.daemon"]);
  assert.throws(() => daemonCommand(ws, { LAWLEAN_DAEMON_CMD: '"lawleand"' }));
});

test("quotes the Windows command line and refuses what cmd.exe would expand", () => {
  assert.equal(cmdLine(["C:\\a b\\lawleand.exe"], "C:\\o\\d.log"), '/d /s /c ""C:\\a b\\lawleand.exe" >> "C:\\o\\d.log" 2>&1"');
  assert.throws(() => cmdLine(["%PATH%"], "x"), /cannot pass/);
});
