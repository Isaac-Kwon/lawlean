// SPDX-License-Identifier: Apache-2.0
// DuckDB-WASM over the Parquet files of a static data tree (export.md §7). Loaded only by StaticSource.stats.
import { AsyncDuckDB, VoidLogger, type AsyncDuckDBConnection } from "@duckdb/duckdb-wasm";
import workerUrl from "@duckdb/duckdb-wasm/dist/duckdb-browser-eh.worker.js?url";
import wasmUrl from "@duckdb/duckdb-wasm/dist/duckdb-eh.wasm?url";
import { DataSourceError, type LoadProgress, type StatsQuery, type StatsResult } from "./contract";
import { gunzip } from "./gzip";

type Progress = (p: LoadProgress) => void;

interface Table {
  table: string;
  files: string[];
  rows: number;
  bytes: number;
}

interface Engine {
  db: AsyncDuckDB;
  conn: AsyncDuckDBConnection;
  tables: Table[];
  loaded: Map<string, Promise<void>>;
}

const engines = new Map<string, Promise<Engine>>();

// In a packed tree the listing and the tables are stored as `<path>.gz` (gzip.ts).
const stored = (path: string, packed: boolean) => (packed ? path + ".gz" : path);

async function listing(baseUrl: string, packed: boolean): Promise<Table[]> {
  const res = await fetch(baseUrl + stored("parquet/tables.json", packed));
  if (res.status === 404) throw new DataSourceError("unsupported", "this data tree has no query tables (parquet/tables.json)");
  if (!res.ok) throw new DataSourceError("network", `parquet/tables.json: HTTP ${res.status}`);
  return JSON.parse(new TextDecoder().decode(await gunzip(new Uint8Array(await res.arrayBuffer())))) as Table[];
}

async function start(baseUrl: string, packed: boolean, onProgress?: Progress): Promise<Engine> {
  const tables = await listing(baseUrl, packed);
  const db = new AsyncDuckDB(new VoidLogger(), new Worker(workerUrl));
  await db.instantiate(new URL(wasmUrl, document.baseURI).href, null, (p) =>
    onProgress?.({ loadedBytes: p.bytesLoaded, totalBytes: p.bytesTotal || null, label: "query engine" }));
  return { db, conn: await db.connect(), tables, loaded: new Map() };
}

async function download(url: string, onBytes: (n: number) => void): Promise<Uint8Array> {
  const res = await fetch(url);
  if (!res.ok || !res.body) throw new DataSourceError("network", `${url}: HTTP ${res.status}`);
  const chunks: Uint8Array[] = [];
  const reader = res.body.getReader();
  for (let part = await reader.read(); !part.done; part = await reader.read()) {
    chunks.push(part.value);
    onBytes(part.value.length);
  }
  const all = new Uint8Array(chunks.reduce((n, c) => n + c.length, 0));
  let at = 0;
  for (const c of chunks) {
    all.set(c, at);
    at += c.length;
  }
  return all;
}

/** Downloads the tables the statement names and makes them views of the same name. */
async function load(engine: Engine, baseUrl: string, packed: boolean, sql: string, onProgress?: Progress): Promise<void> {
  const wanted = engine.tables.filter((t) => new RegExp(`\\b${t.table}\\b`, "i").test(sql));
  const missing = wanted.filter((t) => !engine.loaded.has(t.table));
  const totalBytes = missing.reduce((n, t) => n + t.bytes, 0);
  let loadedBytes = 0;
  for (const t of missing) {
    if (!/^[a-z_]+$/.test(t.table)) throw new DataSourceError("bad_data", `bad table name ${t.table}`);
    const job = (async () => {
      const names: string[] = [];
      for (const [i, file] of t.files.entries()) {
        const got = await download(baseUrl + stored(file, packed), (n) => {
          loadedBytes += n;
          // The listing gives unpacked sizes, so a packed download has no known total.
          onProgress?.({ loadedBytes, totalBytes: packed ? null : totalBytes, label: t.table });
        });
        const bytes = await gunzip(got);
        const name = `${t.table}.${i}.parquet`;
        await engine.db.registerFileBuffer(name, bytes);
        names.push(name);
      }
      await engine.conn.query(`CREATE VIEW ${t.table} AS SELECT * FROM read_parquet([${names.map((n) => `'${n}'`).join(", ")}])`);
    })();
    engine.loaded.set(t.table, job);
    job.catch(() => engine.loaded.delete(t.table));
  }
  await Promise.all(wanted.map((t) => engine.loaded.get(t.table)));
}

function plain(value: unknown, type: string): unknown {
  if (value === null || value === undefined) return null;
  if (typeof value === "bigint") return Number(value);
  if (type.startsWith("Date")) return new Date(Number(value)).toISOString().slice(0, 10);
  return typeof value === "object" ? String(value) : value;
}

export async function runQuery(baseUrl: string, q: StatsQuery, onProgress?: Progress, packed = false): Promise<StatsResult> {
  let starting = engines.get(baseUrl);
  if (!starting) {
    starting = start(baseUrl, packed, onProgress);
    engines.set(baseUrl, starting);
    starting.catch(() => engines.delete(baseUrl));
  }
  const engine = await starting;
  await load(engine, baseUrl, packed, q.sql, onProgress);
  const begin = performance.now();
  const limit = q.limit ?? 1000;
  try {
    const statement = await engine.conn.prepare(q.sql);
    try {
      const result = await statement.query(...(q.params ?? []));
      const columns = result.schema.fields.map((f) => ({ name: f.name, type: String(f.type) }));
      const rows = result.slice(0, limit).toArray()
        .map((row) => columns.map((c) => plain((row as Record<string, unknown>)[c.name], c.type)));
      return { columns, rows, truncated: result.numRows > limit, elapsed_ms: Math.round(performance.now() - begin) };
    } finally {
      await statement.close();
    }
  } catch (e) {
    throw new DataSourceError("query_error", (e as Error).message);
  }
}
