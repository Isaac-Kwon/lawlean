// SPDX-License-Identifier: Apache-2.0
// DataSource over the local daemon (daemon-api.md): the export tree under /v1/dataset plus run control and query.
import {
  DataSourceError,
  type DaemonDataSource, type Job, type JobRequest, type Preset, type RunControl, type RunEvent, type JobStatus, type RunStatus, type RunView, type Plan, type CliFlow, type CliScript, type FlowPlan, type CliChoices,
  type InterpBlob, type RunFile, type RunManifest, type RunSummary, type StageInfo, type StatsQuery, type StatsResult,
} from "./contract";
import { ExportReader, type Fetch, type Source } from "./static";

export type DaemonFetch = (url: string, init?: RequestInit) => Promise<Response>;

const CLIENT = "gui";
const RETRY_MS = [500, 1000, 2000, 5000];

const CODES: Record<string, DataSourceError["code"]> = {
  not_found: "not_found", forbidden: "forbidden", query_error: "query_error", query_timeout: "query_error",
  conflict: "conflict", missing_input: "conflict", pin_mismatch: "conflict", invalid_params: "bad_data",
  bad_request: "bad_data", api_version_mismatch: "unsupported",
};

async function failure(res: Response, what: string): Promise<DataSourceError> {
  try {
    const { error } = (await res.json()) as { error: { code: string; message: string } };
    return new DataSourceError(CODES[error.code] ?? "network", `${error.code}: ${error.message}`);
  } catch {
    return new DataSourceError("network", `${what}: HTTP ${res.status}`);
  }
}

const query = (params: Record<string, string | number | boolean | string[] | undefined>) => {
  const q = new URLSearchParams();
  for (const [k, v] of Object.entries(params)) {
    if (Array.isArray(v)) for (const x of v) q.append(k, x);
    else if (v !== undefined) q.set(k, String(v));
  }
  const s = q.toString();
  return s ? "?" + s : "";
};

interface Wire {
  epoch: string;
  seq: number;
  type: string;
  job_id?: string;
  data: unknown;
}

/** Wire event (daemon-openapi.yaml JobEvent) -> RunEvent; null for the ones the UI does not see. */
export function toRunEvent(w: Wire): RunEvent | null {
  const data = w.data as Record<string, unknown>;
  switch (w.type) {
    case "job.queued":
    case "job.started":
    case "job.finished":
      return { type: "job", job: data as unknown as Job };
    case "job.progress":
      return { type: "progress", job_id: w.job_id!, progress: data as never };
    case "job.log":
      return { type: "log", job_id: w.job_id!, line: String(data.line), stream: String(data.stream) };
    case "run.updated":
      return { type: "run", run: data as unknown as RunSummary };
    case "current.changed":
      return { type: "current", stage: String(data.stage), run_id: String(data.run_id) };
    case "reset":
      return { type: "reset" };
    default:
      return null;
  }
}

export class DaemonSource extends ExportReader implements DaemonDataSource {
  readonly kind = "daemon";
  readonly canRun = true;
  private readonly api: string;
  private readonly send: DaemonFetch;
  private readonly listeners = new Set<(e: RunEvent) => void>();
  /** Keys of submits that have not been answered, so a retry after a network error cannot queue twice. */
  private readonly pending = new Map<string, string>();
  private socket: WebSocket | null = null;
  private retry: ReturnType<typeof setTimeout> | undefined;
  private attempts = 0;
  private position: { epoch: string; seq: number } | null = null;

  constructor(port: number, send: DaemonFetch = (url, init) => fetch(url, init)) {
    const origin = `http://127.0.0.1:${port}`;
    const headers = { "Lawlean-Client": CLIENT, "Lawlean-Api-Version": "1" };
    // Cached files are revalidated with the daemon's ETag.
    const read: Fetch = (url) => send(url, { headers, cache: "no-cache" });
    super(`${origin}/v1/dataset/`, read);
    this.api = `${origin}/v1`;
    this.send = (url, init) => send(url, { ...init, headers: { ...headers, ...(init?.headers as object) } });
  }

  private async call<T>(method: string, path: string, body?: unknown, extra: Record<string, string> = {}): Promise<T> {
    let res: Response;
    try {
      res = await this.send(this.api + path, {
        method,
        headers: body === undefined ? extra : { "Content-Type": "application/json", ...extra },
        body: body === undefined ? undefined : JSON.stringify(body),
      });
    } catch (e) {
      throw new DataSourceError("network", `daemon not reachable: ${(e as Error).message}`);
    }
    if (!res.ok) throw await failure(res, path);
    return (res.status === 204 || res.status === 202 ? undefined : await res.json()) as T;
  }

  /** A submit keeps its Idempotency-Key until the daemon answers it; without an answer the error says the outcome is unknown. */
  private async submitOnce<T>(path: string, request: unknown, what: "job" | "plan"): Promise<T> {
    const key = path + JSON.stringify(request);
    const id = this.pending.get(key) ?? crypto.randomUUID();
    this.pending.set(key, id);
    try {
      const done = await this.call<T>("POST", path, request, { "Idempotency-Key": id });
      this.pending.delete(key);
      return done;
    } catch (e) {
      if (e instanceof DataSourceError && e.code !== "network") {
        this.pending.delete(key);
        throw e;
      }
      throw new DataSourceError(
        "network",
        `outcome unknown: it is not known whether the ${what} was queued; repeating it is safe, it is not queued twice (${(e as Error).message})`,
      );
    }
  }

  /** The daemon's dataset carries the files of the local pinned corpus. */
  protected sourceLocation(source: Source): [string, string] {
    return [this.baseUrl, `source/${source.corpus}/${source.file}`];
  }

  stats(q: StatsQuery): Promise<StatsResult> {
    return this.call("POST", "/query", q);
  }

  // The interpretation outputs (interp-export.md) are published data, not part of the daemon's dataset: empty here.
  override interpIndex(): Promise<null> {
    return Promise.resolve(null);
  }

  override interpProvenance(): Promise<null> {
    return Promise.resolve(null);
  }

  override interpBlob(): Promise<InterpBlob> {
    return Promise.resolve({ kind: "missing", message: "The interpretation outputs are not available in the desktop data set." });
  }

  private async items<T>(path: string): Promise<T[]> {
    return (await this.call<{ items: T[] }>("GET", path)).items;
  }

  private async file(runId: string, path: string, maxBytes = 2_000_000): Promise<RunFile> {
    const rel = path.split("/").map(encodeURIComponent).join("/");
    let res: Response;
    try {
      res = await this.send(`${this.api}/runs/${encodeURIComponent(runId)}/files/${rel}`, { headers: { Range: `bytes=0-${maxBytes - 1}` } });
    } catch (e) {
      throw new DataSourceError("network", `daemon not reachable: ${(e as Error).message}`);
    }
    // No range of an empty file can be satisfied (a stage with no findings writes one).
    if (res.status === 416) return { text: "", truncated: false };
    if (!res.ok) throw await failure(res, path);
    const total = Number(res.headers.get("content-range")?.split("/")[1] ?? 0);
    return { text: await res.text(), truncated: res.status === 206 && total > maxBytes };
  }

  readonly run: RunControl = {
    stages: () => this.items<StageInfo>("/stages"),
    runs: (f: { stage?: string; status?: RunStatus; limit?: number } = {}) => this.items<RunSummary>("/runs" + query(f)),
    jobs: (f: { status?: JobStatus; limit?: number } = {}) => this.items<Job>("/jobs" + query(f)),
    manifest: (runId) => this.call<RunManifest>("GET", `/runs/${encodeURIComponent(runId)}`),
    cliSchema: () => this.call<unknown>("GET", "/cli/schema"),
    cliChoices: (q) =>
      this.call<CliChoices>("GET", "/cli/choices" + query({
        ...q.args, provider: q.provider, group: q.group, command: q.command, option: q.option, filter: q.filter || undefined, limit: q.limit,
      })),
    runView: async (runId) => {
      try {
        return await this.call<RunView>("GET", `/runs/${encodeURIComponent(runId)}/view`);
      } catch (e) {
        if (e instanceof DataSourceError && e.code === "not_found") return null;
        throw e;
      }
    },
    runFile: (runId, path, maxBytes) => this.file(runId, path, maxBytes),
    submit: (request: JobRequest) => this.submitOnce<Job>("/jobs", request, "job"),
    cancel: (id) => this.call<Job>("POST", `/jobs/${encodeURIComponent(id)}/cancel`, {}),
    pause: (id) => this.call<Job>("POST", `/jobs/${encodeURIComponent(id)}/pause`, {}),
    resume: (id) => this.call<Job>("POST", `/jobs/${encodeURIComponent(id)}/resume`, {}),
    submitPlan: (steps) => this.submitOnce<Plan>("/plans", { steps }, "plan"),
    plan: (id) => this.call<Plan>("GET", `/plans/${encodeURIComponent(id)}`),
    cancelPlan: (id) => this.call<Plan>("POST", `/plans/${encodeURIComponent(id)}/cancel`, {}),
    cliFlow: () => this.call<CliFlow>("GET", "/cli/flow"),
    cliPlan: (q) =>
      this.call<FlowPlan>("GET", "/cli/plan" + query({ goal: q.goal, choose: q.choose, set: q.set, reuse: q.reuse || undefined })),
    cliScript: (q) =>
      this.call<CliScript>(
        "GET",
        "/cli/script" + query({ goal: q.goal, choose: q.choose, set: q.set, reuse: q.reuse || undefined, shell: q.shell, settings: q.settings }),
      ),
    adopt: async (stage, runId) => {
      await this.call("PUT", `/current/${encodeURIComponent(stage)}`, { run_id: runId });
      this.clearCache();
    },
    presets: () => this.items<Preset>("/presets"),
    savePreset: (p) => this.call("PUT", `/presets/${encodeURIComponent(p.name)}`, p),
    deletePreset: (name) => this.call("DELETE", `/presets/${encodeURIComponent(name)}`),
    subscribe: (listener) => {
      this.listeners.add(listener);
      if (!this.socket && this.retry === undefined) this.connect();
      return () => {
        this.listeners.delete(listener);
        if (!this.listeners.size) this.disconnect();
      };
    },
  };

  private connect(): void {
    const at = this.position ? query({ epoch: this.position.epoch, since: this.position.seq }) : "";
    const socket = new WebSocket(this.api.replace(/^http/, "ws") + "/events" + at);
    this.socket = socket;
    socket.onmessage = (m) => {
      let wire: Wire;
      try {
        wire = JSON.parse(String(m.data)) as Wire;
      } catch {
        return;
      }
      this.attempts = 0;
      this.position = { epoch: wire.epoch, seq: wire.seq };
      if (wire.type === "current.changed" || wire.type === "reset") this.clearCache();
      const event = toRunEvent(wire);
      if (event) for (const l of this.listeners) l(event);
    };
    socket.onclose = () => {
      if (this.socket !== socket) return;
      this.socket = null;
      const wait = RETRY_MS[Math.min(this.attempts++, RETRY_MS.length - 1)]!;
      this.retry = setTimeout(() => {
        this.retry = undefined;
        this.connect();
      }, wait);
    };
  }

  private disconnect(): void {
    clearTimeout(this.retry);
    this.retry = undefined;
    const socket = this.socket;
    this.socket = null;
    socket?.close();
  }
}
