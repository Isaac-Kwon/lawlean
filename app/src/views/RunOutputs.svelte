<script lang="ts">
  import type { RunControl, RunManifest, RunSummary, StatsResult } from "../data/contract";
  import { filterRows, parseTable } from "../data/tables";
  import { t } from "../lib/i18n.svelte";
  import ResultTable from "../lib/ResultTable.svelte";

  let { control, run = "" }: { control: RunControl; run?: string } = $props();

  let runs: RunSummary[] = $state([]);
  let picked = $derived(run);
  let manifest = $state<RunManifest | null>(null);
  let path = $state("");
  let table: StatsResult | null = $state.raw(null);
  let raw = $state("");
  let filter = $state("");
  let error = $state("");

  const report = (e: unknown) => (error = (e as Error).message);
  const files = $derived(manifest?.outputs.filter((o) => !o.path.endsWith("/")) ?? []);

  $effect(() => {
    void control.runs({ status: "succeeded", limit: 200 }).then((r) => (runs = r), report);
  });
  $effect(() => {
    const id = picked;
    manifest = null;
    path = "";
    table = null;
    raw = "";
    if (id) void control.manifest(id).then((m) => (manifest = m), report);
  });

  async function open(p: string): Promise<void> {
    path = p;
    error = "";
    try {
      const file = await control.runFile(picked, p);
      table = parseTable(p, file.text, file.truncated);
      raw = table ? "" : file.text.slice(0, 100_000);
    } catch (e) {
      report(e);
    }
  }
</script>

<label>{t("Run")}
  <select bind:value={picked} aria-label={t("Run")}>
    <option value="">{t("None")}</option>
    {#each runs as r (r.run_id)}<option value={r.run_id}>{r.run_id}{r.current ? ` (${t("current")})` : ""}</option>{/each}
    {#if picked && !runs.some((r) => r.run_id === picked)}<option value={picked}>{picked}</option>{/if}
  </select>
</label>
{#if error}<p class="error" role="alert">{error}</p>{/if}
{#if manifest}
  <div class="seg" role="group" aria-label={t("Output files")}>
    {#each files as f (f.path)}<button aria-pressed={path === f.path} onclick={() => open(f.path)}>{f.path}</button>{/each}
  </div>
{/if}
{#if table}
  <p class="toolbar"><input type="search" bind:value={filter} placeholder={t("Filter rows")} aria-label={t("Filter rows")} />
    <span class="muted small">{table.rows.length} {t("rows")}{table.truncated ? ` · ${t("Only the first rows are shown.")}` : ""}</span></p>
  <div class="wide"><ResultTable result={filterRows(table, filter, 300)} testid="run-table" /></div>
{:else if raw}
  <pre>{raw}</pre>
{/if}

<style>
  .wide { overflow-x: auto; }
  pre { white-space: pre-wrap; }
</style>
