// SPDX-License-Identifier: Apache-2.0
// A stand-in for lawleand that follows docs/contracts/daemon-api.md, for tests and UI work. Not a daemon:
// jobs only step through progress, and /v1/query returns canned rows.
// Usage: node scripts/mock-daemon.mjs [port] [allowed origin ...]
import { createHash, randomUUID } from "node:crypto";
import { createReadStream, existsSync, readFileSync, statSync } from "node:fs";
import { createServer } from "node:http";
import { dirname, join, resolve, sep } from "node:path";
import { fileURLToPath, pathToFileURL } from "node:url";

const fixtures = join(dirname(fileURLToPath(import.meta.url)), "..", "fixtures", "export");
const now = () => new Date().toISOString().replace(/\.\d+Z$/, "Z");

const STAGES = [
  {
    id: "01_enumerate", version: 1, title: "Enumerate units", status: "current", inputs: [], outputs: [{ artifact: "units", path: "units.jsonl" }],
    params: { type: "object", properties: { only: { type: "array", default: [] }, workers: { type: "integer" } } }, parallel_unit: "law", resource_class: "cpu", resumable: true,
  },
  {
    id: "13_sym_run", version: 1, title: "Symbolic IR (model)", status: "current", inputs: [], outputs: [{ artifact: "sym_answers", path: "answers.jsonl" }],
    params: {
      type: "object",
      properties: {
        model: { type: "string", default: "example-model" }, backend: { type: "string" }, workers: { type: "integer" }, scope: { type: "string" },
        kinds: { type: "string" }, max_articles: { type: "integer" }, retries: { type: "integer" }, budget_usd: { type: "number" },
        sync: { type: "boolean" }, per_law: { type: "boolean" },
      },
    },
    parallel_unit: "article", resource_class: "llm",
  },
  // Stages the run forms of the GUI start (tests of the forms built from the command schema): a tool stage and
  // the last two steps of `pipeline rules`.
  {
    id: "tool_analysis_sym_analyze", version: 1, title: "Analyse symbolic answers (tool)", status: "current", inputs: [], outputs: [{ artifact: "tool", path: "tool/" }],
    params: { type: "object", properties: { run: { type: "string" }, out: { type: "string" }, tasks: { type: "string" } }, required: ["run", "out"] },
    parallel_unit: "none", resource_class: "cpu",
  },
  {
    id: "04_llm_batch", version: 1, title: "Per-article model tasks", status: "current", inputs: [], outputs: [{ artifact: "llm_answers", path: "answers.jsonl" }],
    params: { type: "object", properties: { task: { type: "string" } } }, parallel_unit: "article", resource_class: "llm",
  },
  ...["03g_implicit_terms", "06_conflicts"].map((id) => ({
    id, version: 1, title: id, status: "current", inputs: [], outputs: [{ artifact: id, path: `${id}.json` }],
    params: { type: "object", properties: {} }, parallel_unit: "none", resource_class: "cpu",
  })),
];

const RUN_FILES = {
  "analysis/hub_laws.csv": "law_uid,title,in_edges\nL011357,개인정보 보호법,12\nL011468,\"시행령, 개인정보\",3\n",
  "conflicts/conflicts.json": JSON.stringify({
    schema: "lawlean.conflicts/v1",
    items: [{ id: "C0001", bucket: "needs_interpretation", kind: "term_definition", a: "L011357.A2.I1", b: "L011468.A17", why: "example", a_law: "개인정보 보호법", b_law: "개인정보 보호법 시행령" }],
  }),
  "legal/periods.jsonl": JSON.stringify({ src: "L011357.A15.P1", amount: 14, unit: "일", surface: "14일" }) + "\n",
  "legal/cc_decisions.jsonl": "",
  "logs/stage.log": "enumerate: 2 laws\n",
};

const SEED_RUN = "20261212-101500-01_enumerate-3fa9";

// Two runs of the lawmap stage whose `lawmap.json` was written by the stage (fixtures/runs, scripts/make-run-fixtures.py).
const LAWMAP_RUNS = [
  { run_id: "20261213-000002-lawmap-0002", dir: "lawmap-b", created_at: "2026-12-13T00:02:00Z", current: false },
  { run_id: "20261213-000001-lawmap-0001", dir: "lawmap-a", created_at: "2026-12-13T00:01:00Z", current: true },
];
const LAWMAP_STAGE = {
  id: "lawmap", version: 1, title: "Law map", status: "current", inputs: [], outputs: [{ artifact: "lawmap", path: "lawmap.json" }],
  params: { type: "object", properties: {} }, parallel_unit: "law", resource_class: "cpu",
};

const CLI_SCHEMA_FILE = join(dirname(fileURLToPath(import.meta.url)), "..", "..", "..", "website", "docs", "assets", "cli-schema.json");
const LAW_CHOICES = [
  { value: "L011357", label: "개인정보 보호법" }, { value: "L011468", label: "개인정보 보호법 시행령" },
  ...Array.from({ length: 298 }, (_, i) => ({ value: `L9${String(i).padStart(5, "0")}`, label: `시험 법령 ${i}` })),
];
// What the daemon lists for the providers that read local state (docs/contracts/daemon-api.md section 3a).
const CHOICES = {
  models: [{ value: "example-model", label: "mock backend" }, { value: "llama3", label: "ollama" }],
  profiles: [{ value: "laptop", label: "4 workers" }, { value: "workstation", label: "16 workers" }],
  backend_profiles: [{ value: "local", label: "[backends.local]" }, { value: "hosted", label: "[backends.hosted]" }],
  out_dirs: [{ value: "out/runs/a", label: "out/runs/a" }, { value: "out/runs/b", label: "out/runs/b" }],
  data_dirs: [{ value: "data/collection", label: "data/collection" }],
  lean_dirs: [{ value: "lean/lawlean-lean", label: "lean/lawlean-lean" }],
  batches: [{ value: "msgbatch_01", label: "ended, 3 requests" }],
  lawgo_targets: [{ value: "law", label: "statute" }, { value: "eflaw", label: "statute by effective date" }, { value: "admrul", label: "administrative rule" }],
  workspace_repos: [{ value: "lawlean-ml", label: "../lawlean-ml" }],
  corpora: [{ value: "legalize-kr", label: "430ea6e8" }],
  corpus_kinds: [{ value: "admrule", label: "" }, { value: "ordinance", label: "" }],
};

/** `lawmapRuns: true` adds the two lawmap runs and the lawmap stage; off by default so that other tests see the same runs. */
export function startMock({ port = 0, origins = [], step = 30, workspace = "mock", lawmapRuns = false, cli = true, failChoices = [] } = {}) {
  // cli: serve /v1/cli/schema and /v1/cli/choices; failChoices: providers whose choices answer with a server error
  const epoch = randomUUID();
  let seq = 0;
  const sockets = new Set();
  const history = [];
  const jobs = [];
  const runs = [{
    run_id: SEED_RUN, stage: "01_enumerate", status: "succeeded", origin: "executed", created_at: "2026-12-12T01:15:00Z", ended_at: "2026-12-12T01:16:00Z", current: false,
  }];
  const lawmapDirs = new Map();
  if (lawmapRuns) {
    for (const r of LAWMAP_RUNS) {
      lawmapDirs.set(r.run_id, join(fixtures, "..", "runs", r.dir));
      runs.unshift({ run_id: r.run_id, stage: "lawmap", status: "succeeded", origin: "executed", created_at: r.created_at, ended_at: r.created_at, current: r.current });
    }
    runs.sort((x, y) => (x.created_at < y.created_at ? 1 : -1));
  }
  const presets = [];
  const requests = [];
  /** The bodies of POST /v1/jobs as sent. */
  const submitted = [];
  const keys = new Map();
  let actualPort = port;

  const frame = (text) => {
    const data = Buffer.from(text);
    const n = data.length;
    const head = n < 126 ? Buffer.from([0x81, n]) : n < 65536 ? Buffer.from([0x81, 126, n >> 8, n & 255])
      : Buffer.concat([Buffer.from([0x81, 127, 0, 0, 0, 0]), Buffer.from([n >>> 24, (n >> 16) & 255, (n >> 8) & 255, n & 255])]);
    return Buffer.concat([head, data]);
  };
  const message = (type, data, job_id) => ({ epoch, seq: ++seq, type, time: now(), data, ...(job_id ? { job_id } : {}) });
  const emit = (type, data, job_id) => {
    const m = message(type, data, job_id);
    history.push(m);
    for (const s of sockets) s.write(frame(JSON.stringify(m)));
  };

  // The excerpt of the step in progress (daemon-api.md section 4). Any stage sends one, not only analyses;
  // the rows grow with `done`, most recent last. The last one stays on the finished job.
  function peekOf(job, done) {
    const laws = ["L011357", "L011468", "L900010"].slice(0, done);
    const llm = job.stage === "13_sym_run";
    return {
      title: llm ? "Answers" : "Units found", step: "run", note: `step ${done} of 3`, t: Date.now() / 1000,
      columns: llm ? ["law", "article", "answer"] : ["law", "units"],
      rows: laws.map((l, i) => (llm ? [l, `A${i + 1}`, "ok"] : [l, 10 * (i + 1)])),
      counts: { done, failed: 0 },
    };
  }

  function advance(job, done) {
    if (job.status === "cancelled") return;
    if (done === 0) {
      job.status = "running";
      job.started_at = now();
      emit("job.started", job, job.job_id);
    } else {
      job.progress = { done, total: 3, unit: "law", phase: "run", peek: peekOf(job, done) };
      emit("job.progress", job.progress, job.job_id);
      emit("job.log", { line: `processed ${done}/3`, stream: "stdout" }, job.job_id);
    }
    if (done < 3) return void setTimeout(() => advance(job, done + 1), step);
    job.status = "succeeded";
    job.ended_at = now();
    const run = { run_id: job.run_id, stage: job.stage, status: "succeeded", origin: "executed", created_at: job.created_at, ended_at: job.ended_at, current: false };
    runs.unshift(run);
    emit("job.finished", job, job.job_id);
    emit("run.updated", run);
  }

  const dataset = (res, rel) => {
    const bad = rel.split("/").some((s) => !s || s === "." || s === ".." || /[\\:]/.test(s));
    // source/<corpus>/<file>: the local corpus files a daemon's dataset carries
    const base = rel.startsWith("source/") ? join(fixtures, "..") : fixtures;
    const file = resolve(base, rel);
    if (bad || !file.startsWith(base + sep) || !existsSync(file) || !statSync(file).isFile()) return fail(res, 404, "not_found", rel);
    res.writeHead(200, { "content-type": "text/plain; charset=utf-8" });
    createReadStream(file).pipe(res);
  };
  const json = (res, status, body) => {
    res.writeHead(status, { "content-type": "application/json" });
    res.end(body === undefined ? undefined : JSON.stringify(body));
  };
  const fail = (res, status, code, text) => json(res, status, { error: { code, message: text } });

  const allowed = (req) => {
    const host = req.headers.host;
    if (host !== `127.0.0.1:${actualPort}` && host !== `localhost:${actualPort}`) return false;
    const origin = req.headers.origin;
    return origin === undefined || origins.includes(origin);
  };

  const server = createServer((req, res) => {
    requests.push({ method: req.method, url: req.url, headers: req.headers });
    res.setHeader("Lawlean-Api-Version", "1");
    if (!allowed(req)) return fail(res, 403, "forbidden", "origin or host not allowed");
    const origin = req.headers.origin;
    if (origin) {
      res.setHeader("access-control-allow-origin", origin);
      res.setHeader("access-control-expose-headers", "Lawlean-Api-Version, ETag, Content-Range");
    }
    if (req.method === "OPTIONS") {
      res.writeHead(204, {
        "access-control-allow-methods": "GET, POST, PUT, DELETE",
        "access-control-allow-headers": "Content-Type, Lawlean-Client, Lawlean-Api-Version, Idempotency-Key, If-None-Match, Range",
      });
      return res.end();
    }
    const url = new URL(req.url, "http://x");
    const path = url.pathname;
    if ((req.method !== "GET" || path === "/v1/query") && !req.headers["lawlean-client"]) return fail(res, 400, "bad_request", "Lawlean-Client required");
    let text = "";
    req.setEncoding("utf8");
    req.on("data", (c) => (text += c));
    req.on("end", () => route(req, res, path, text ? JSON.parse(text) : undefined));
  });

  function route(req, res, path, body) {
    const [, , head, id, action] = path.split("/");
    if (path.startsWith("/v1/dataset/")) return dataset(res, decodeURIComponent(path.slice("/v1/dataset/".length)));
    if (path === "/v1/health") return json(res, 200, { name: "lawleand", version: "mock", api_version: 1, workspace });
    if (path === "/v1/stages") return json(res, 200, { items: lawmapRuns ? [...STAGES, LAWMAP_STAGE] : STAGES });
    if (path === "/v1/cli/schema" || path === "/v1/cli/choices") {
      if (!cli) return fail(res, 404, "not_found", path);
      const schema = JSON.parse(readFileSync(CLI_SCHEMA_FILE, "utf8"));
      if (path === "/v1/cli/schema") return json(res, 200, schema);
      const q = new URL(req.url, "http://x").searchParams;
      let provider = q.get("provider");
      let option = null;
      if (!provider) {
        const c = schema.commands.find((x) => x.group === q.get("group") && x.name === q.get("command"));
        option = c?.options.find((o) => o.name === q.get("option"));
        if (!option) return fail(res, 404, "not_found", "no such option");
        provider = option.provider;
        if (provider === "enum") return json(res, 200, { provider, option: option.name, total: option.choices.length, items: option.choices.map((v) => ({ value: v, label: v })) });
      }
      if (failChoices.includes(provider)) return fail(res, 500, "internal", `cannot list ${provider}`);
      let items;
      if (provider === "laws") items = LAW_CHOICES;
      else if (provider === "presets") items = presets.map((p) => ({ value: p.name, label: p.stage }));
      else if (provider === "runs" || provider === "sym_runs") {
        const stages = q.get("stage")?.split(",");
        items = runs.filter((r) => r.status === "succeeded" && (stages ? stages.includes(r.stage) : provider === "runs" || r.stage === "13_sym_run"))
          .map((r) => ({ value: r.run_id, label: r.stage }));
      } else if (provider in CHOICES) items = CHOICES[provider];
      else return fail(res, 404, "not_found", `no provider ${provider}`);
      const f = (q.get("filter") ?? "").toLowerCase();
      if (f) items = items.filter((i) => i.value.toLowerCase().includes(f) || i.label.toLowerCase().includes(f));
      const limit = Math.min(Math.max(Number(q.get("limit") ?? 200) || 200, 1), 1000);
      return json(res, 200, { provider, ...(option ? { option: option.name } : {}), where: `mock ${provider}`, free_text: null, total: items.length, items: items.slice(0, limit) });
    }
    if (path === "/v1/runs") return json(res, 200, { items: runs, next_cursor: null });
    if (head === "runs" && action === "view") {
      const job = jobs.find((j) => j.run_id === decodeURIComponent(id) && j.status === "succeeded");
      if (!job) return fail(res, 404, "not_found", "no view.json");
      return json(res, 200, {
        schema: "lawlean.view/v1", stage: job.stage, run_id: job.run_id, title: `Run of ${job.stage}`, title_ko: `${job.stage} 실행`,
        steps: [
          { id: "read", title: "Read the laws", title_ko: "법령 읽기", status: "done", counts: { laws: 3 } },
          { id: "write", title: "Write the units", title_ko: "단위 쓰기", status: "done", counts: { units: 60 }, note: "all written" },
        ],
        outputs: [], views: [],
      });
    }
    if (head === "runs" && action === "files") {
      const rel = decodeURIComponent(path.split("/").slice(5).join("/"));
      const dir = lawmapDirs.get(decodeURIComponent(id));
      const own = dir && rel === "lawmap.json" ? join(dir, rel) : null;
      if (!own && !(rel in RUN_FILES)) return fail(res, 404, "not_found", rel);
      const bytes = own ? readFileSync(own) : Buffer.from(RUN_FILES[rel]);
      const end = Number(/^bytes=0-(\d+)$/.exec(req.headers.range ?? "")?.[1] ?? NaN);
      if (!bytes.length && !Number.isNaN(end)) return fail(res, 416, "bad_request", "range");
      const part = Number.isNaN(end) ? bytes : bytes.subarray(0, end + 1);
      res.writeHead(Number.isNaN(end) ? 200 : 206, {
        "content-type": "application/octet-stream",
        ...(Number.isNaN(end) ? {} : { "content-range": `bytes 0-${part.length - 1}/${bytes.length}` }),
      });
      return res.end(part);
    }
    if (head === "runs" && id) {
      const run = runs.find((r) => r.run_id === id);
      if (!run) return fail(res, 404, "not_found", id);
      if (lawmapDirs.has(id)) return json(res, 200, { run_id: id, stage: { id: "lawmap", version: 1 }, status: run.status, outputs: [{ artifact: "lawmap", path: "lawmap.json" }] });
      return json(res, 200, { run_id: id, stage: { id: run.stage, version: 1 }, status: run.status, outputs: ["analysis", "legal", "conflicts"].map((d) => ({ artifact: "analysis", path: d + "/" })) });
    }
    if (head === "current" && req.method === "PUT") {
      const run = runs.find((r) => r.run_id === body.run_id && r.stage === id);
      if (!run) return fail(res, 404, "not_found", "no such run");
      for (const r of runs) if (r.stage === id) r.current = r === run;
      emit("current.changed", { stage: id, run_id: run.run_id });
      res.writeHead(204);
      return res.end();
    }
    if (path === "/v1/jobs" && req.method === "GET") return json(res, 200, { items: jobs, next_cursor: null });
    if (path === "/v1/jobs") {
      const stage = STAGES.find((s) => s.id === body.stage);
      if (!stage) return fail(res, 400, "invalid_params", "unknown stage");
      submitted.push(body);
      const key = req.headers["idempotency-key"];
      if (key && keys.has(key)) return json(res, 201, keys.get(key));
      const n = jobs.length + 1;
      const job = {
        job_id: `j${n}`, run_id: `20261212-12000${n % 10}-${stage.id}-000${n % 10}`, stage: stage.id, status: "queued",
        resource_class: stage.resource_class, created_at: now(), params: body.params, scope: body.scope,
      };
      jobs.unshift(job);
      keys.set(key, job);
      json(res, 201, job);
      emit("job.queued", job, job.job_id);
      return void setTimeout(() => advance(job, 0), step);
    }
    if (head === "jobs" && (action === "cancel" || action === "pause" || action === "resume")) {
      const job = jobs.find((j) => j.job_id === id);
      if (!job) return fail(res, 404, "not_found", id);
      job.status = action === "cancel" ? "cancelled" : action === "pause" ? "interrupted" : "queued";
      emit(action === "resume" ? "job.queued" : "job.finished", job, job.job_id);
      return json(res, 200, job);
    }
    if (path === "/v1/presets") return json(res, 200, { items: presets });
    if (head === "presets") {
      const i = presets.findIndex((p) => p.name === id);
      if (i >= 0) presets.splice(i, 1);
      if (req.method === "PUT") presets.push(body);
      res.writeHead(204);
      return res.end();
    }
    if (path === "/v1/query") {
      return json(res, 200, { columns: [{ name: "kind", type: "VARCHAR" }, { name: "n", type: "BIGINT" }], rows: [["법률", 2]], truncated: false, elapsed_ms: 1 });
    }
    fail(res, 404, "not_found", path);
  }

  server.on("upgrade", (req, socket) => {
    requests.push({ method: "UPGRADE", url: req.url, headers: req.headers });
    const url = new URL(req.url, "http://x");
    if (!allowed(req) || url.pathname !== "/v1/events") return socket.end("HTTP/1.1 403 Forbidden\r\n\r\n");
    const accept = createHash("sha1").update(req.headers["sec-websocket-key"] + "258EAFA5-E914-47DA-95CA-C5AB0DC85B11").digest("base64");
    socket.write(`HTTP/1.1 101 Switching Protocols\r\nUpgrade: websocket\r\nConnection: Upgrade\r\nSec-WebSocket-Accept: ${accept}\r\n\r\n`);
    socket.write(frame(JSON.stringify({ epoch, seq, type: "hello", time: now(), data: {} })));
    const since = url.searchParams.get("since");
    if (since !== null) {
      if (url.searchParams.get("epoch") !== epoch) socket.write(frame(JSON.stringify(message("reset", {}))));
      else for (const m of history) if (m.seq > Number(since)) socket.write(frame(JSON.stringify(m)));
    }
    sockets.add(socket);
    // Any frame from the client is a close (the UI sends nothing else).
    socket.on("data", () => socket.end(Buffer.from([0x88, 0])));
    socket.on("close", () => sockets.delete(socket));
    socket.on("error", () => sockets.delete(socket));
  });

  return new Promise((done) => {
    server.listen(port, "127.0.0.1", () => {
      actualPort = server.address().port;
      done({
        port: actualPort, requests, submitted, jobs, runs, emit,
        dropSockets: () => { for (const s of sockets) s.destroy(); },
        close: () => new Promise((r) => { for (const s of sockets) s.destroy(); server.closeAllConnections(); server.close(r); }),
      });
    });
  });
}

if (process.argv[1] && import.meta.url === pathToFileURL(process.argv[1]).href) {
  const [port = "8765", ...origins] = process.argv.slice(2);
  const mock = await startMock({ port: Number(port), origins, step: 500 });
  console.log(`mock lawleand on http://127.0.0.1:${mock.port}`);
}
