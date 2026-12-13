export function startMock(options?: { port?: number; origins?: string[]; step?: number; workspace?: string; lawmapRuns?: boolean; cli?: boolean; failChoices?: string[] }): Promise<{
  port: number;
  requests: { method: string; url: string; headers: Record<string, string | undefined> }[];
  /** The bodies of POST /v1/jobs as sent. */
  submitted: Record<string, unknown>[];
  jobs: unknown[];
  runs: unknown[];
  emit(type: string, data: unknown, job_id?: string): void;
  dropSockets(): void;
  close(): Promise<void>;
}>;
