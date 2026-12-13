export function startMock(options?: { port?: number; origins?: string[]; step?: number; workspace?: string; lawmapRuns?: boolean }): Promise<{
  port: number;
  requests: { method: string; url: string; headers: Record<string, string | undefined> }[];
  jobs: unknown[];
  runs: unknown[];
  emit(type: string, data: unknown, job_id?: string): void;
  dropSockets(): void;
  close(): Promise<void>;
}>;
