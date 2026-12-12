export interface Commit {
  hash: string;
  time: string | null;
}
export interface Stamp {
  data: (Commit & { key: string | null }) | null;
  code: Commit | null;
}
export function dataStamp(dataDir: string, env?: Record<string, string | undefined>, root?: string): Stamp;
