<script lang="ts">
  import { BROWSER } from "@lawlean/data/provenance";
  import Prov from "../lib/Prov.svelte";
  import type { LoadProgress, StatsResult } from "@lawlean/data/contract";
  import type { Source } from "@lawlean/data/source";
  import { NORM_KINDS, phrases, statsQueries, type Aggregate, type StatsFilter } from "@lawlean/data/stats";
  import { t } from "../lib/i18n.svelte";
  import LoadBar from "../lib/LoadBar.svelte";
  import ResultTable from "../lib/ResultTable.svelte";

  let { source }: { source: Source } = $props();

  let include = $state("");
  let exclude = $state("");
  let normKinds: string[] = $state([]);
  let lawKinds: string[] = $state([]);
  let busy = $state(false);
  let progress: LoadProgress | null = $state(null);
  let error = $state("");
  let results: (Record<Aggregate, StatsResult> & { sql: string }) | null = $state.raw(null);

  const kinds = $derived(source.listLaws().then((p) => [...new Set(p.items.map((l) => l.kind))].sort()));

  async function run(e: SubmitEvent): Promise<void> {
    e.preventDefault();
    const filter: StatsFilter = {
      include: phrases(include), exclude: phrases(exclude), normKinds: [...normKinds], lawKinds: [...lawKinds],
    };
    busy = true;
    progress = null;
    error = "";
    try {
      const queries = statsQueries(filter);
      const out = {} as Record<Aggregate, StatsResult>;
      // One at a time: the first call loads the engine and tables, and its progress is the one shown.
      for (const [name, q] of Object.entries(queries)) out[name as Aggregate] = await source.stats(q, (p) => (progress = p));
      results = { ...out, sql: `${queries.matches.sql}\n-- ${JSON.stringify(queries.matches.params)}` };
    } catch (e) {
      results = null;
      error = (e as Error).message;
    } finally {
      busy = false;
    }
  }
</script>

<div class="page">
  <h1>{t("Statistics")}</h1>
  <p class="muted small">
    <Prov origin={BROWSER} title={t("Statistics")} />
    {t("Counts are computed in your browser from the exported tables. The norms counted were written by models; each law page says which.")}
  </p>
  <form onsubmit={run}>
    <label class="field">{t("Contains phrases (comma separated)")}<input bind:value={include} disabled={!source.canRun} /></label>
    <label class="field">{t("Excludes phrases")}<input bind:value={exclude} disabled={!source.canRun} /></label>
    {#if !source.canRun}<p class="muted small">{t("Phrase filters need the statute text, which the published data does not carry. The desktop app has them.")}</p>{/if}
    <fieldset>
      <legend>{t("Norm kinds")}</legend>
      {#each NORM_KINDS as k (k)}<label><input type="checkbox" value={k} bind:group={normKinds} /> {k}</label>{/each}
    </fieldset>
    <fieldset>
      <legend>{t("Law categories")}</legend>
      {#await kinds then options}
        {#each options as k (k)}<label><input type="checkbox" value={k} bind:group={lawKinds} /> {k}</label>{/each}
      {/await}
    </fieldset>
    <button type="submit" disabled={busy}>{t("Count")}</button>
  </form>

  {#if busy}<LoadBar {progress} />{/if}
  {#if error}<p class="error" role="alert">{error}</p>{/if}
  {#if results}
    <p data-testid="totals"><strong>{results.totals.rows[0]?.[0]}</strong> {t("articles")} · <strong>{results.totals.rows[0]?.[1]}</strong> {t("laws")}</p>
    <h2>{t("By law category")}</h2>
    <ResultTable result={results.byKind} bar="articles" testid="by-kind" />
    <h2>{t("By law")}</h2>
    <ResultTable result={results.byLaw} bar="articles" />
    <h2>{t("Norm kinds")}</h2>
    <ResultTable result={results.byNorm} bar="norms" testid="by-norm" />
    <h2>{t("Matching articles")}</h2>
    <ResultTable result={results.matches} testid="matches" />
    <details><summary>SQL</summary><pre>{results.sql}</pre></details>
  {/if}
</div>

<style>
  form { display: grid; gap: var(--sp-2); justify-items: start; }
  .field { display: grid; gap: 2px; width: min(520px, 100%); }
  fieldset { border: 1px solid var(--border); border-radius: var(--radius); display: flex; flex-wrap: wrap; gap: var(--sp-3); }
  pre { white-space: pre-wrap; }
</style>
