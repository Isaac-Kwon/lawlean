export interface CodeStamp {
  hash: string;
  time: string;
}
export function headVersion(dataDir: string): { commit: string; time: string } | null;
export function codeStamp(dataDir: string, env?: Record<string, string | undefined>, root?: string): CodeStamp | null;
