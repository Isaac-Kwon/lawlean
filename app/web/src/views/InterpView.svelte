<script lang="ts">
  import type { Source } from "@lawlean/data/source";
  import Async from "../lib/Async.svelte";
  import { t } from "../lib/i18n.svelte";
  import "../lib/interpKo";
  import { interpHref, lawHref } from "../lib/router.svelte";
  import InterpEntries from "./InterpEntries.svelte";
  import InterpPanel from "./InterpPanel.svelte";

  // `#/interp`: study stages and the laws that have outputs; `#/interp/study/<stage>`; `#/interp/law/<law or slug>`.
  let { source, kind, id }: { source: Source; kind: "" | "study" | "law"; id: string } = $props();
  const overview = $derived(source.interpIndex().then(async (index) => (index ? ([index, await source.interpLaws(), await source.interpProvenance()] as const) : ([null, [], null] as const))));
  let filter = $state("");
  const LIMIT = 300;
</script>

<div class="page" data-testid="interp-view">
  <h1>{t("Interpretation outputs")}</h1>
  <p class="notice small">{t("Model output, not compiled and not legal advice. Lean files here were not checked by the Lean compiler; findings are candidates for review.")}</p>
  {#if kind === "study"}
    <p class="small"><a href={interpHref()}>{t("Back to the list")}</a></p>
    <h2>{id}</h2>
    <Async promise={source.interpStudy(id)}>
      {#snippet children(entries)}<InterpEntries {source} track="studies" {entries} />{/snippet}
    </Async>
  {:else if kind === "law"}
    <p class="small"><a href={interpHref()}>{t("Back to the list")}</a></p>
    <h2>{id} {#if /^L\d+$/.test(id)}<a class="small" href={lawHref(id)}>→</a>{/if}</h2>
    <InterpPanel {source} law={id} />
  {:else}
    <Async promise={overview}>
      {#snippet children([index, laws, prov])}
        {#if !index}
          <p class="state" data-testid="interp-empty">{t("This data set has no interpretation outputs.")}</p>
        {:else}
          <h2>{t("Study stages")}</h2>
          {#if index.studies.length}
            <ul class="plain" data-testid="interp-studies">
              {#each index.studies as s (s)}<li><a href={interpHref("study", s)}>{s}</a></li>{/each}
            </ul>
          {:else}<p class="muted">{t("No study stages in this data set.")}</p>{/if}
          <h2>{t("Laws and code slugs with outputs")} <span class="muted small">{laws.length}</span></h2>
          {@const q = filter.trim().toLowerCase()}
          {@const shown = laws.filter((l) => !q || l.law.toLowerCase().includes(q))}
          <p class="toolbar"><label class="small">{t("Filter by law id")} <input type="search" bind:value={filter} data-testid="interp-filter" /></label></p>
          <ul class="plain laws">
            {#each shown.slice(0, LIMIT) as l (l.law)}
              <li><a href={interpHref("law", l.law)}>{l.law}</a>
                {#each l.tracks as x (x.track)}<span class="badge">{t(x.track)} {x.entries}</span> {/each}</li>
            {/each}
          </ul>
          {#if shown.length > LIMIT}<p class="muted small">{t("Only the first rows are shown.")}</p>{/if}
          {#if prov}
            <details>
              <summary>{t("Provenance")}</summary>
              {#if prov.exporter}<p class="small">{t("Exporter")}: {prov.exporter.repo ?? ""} {prov.exporter.commit ?? ""}</p>{/if}
              {#each Object.entries(prov.run_ids ?? {}) as [track, ids] (track)}
                <p class="small"><b>{t(track)}</b> <span class="muted">{ids.length} {t("Run ids").toLowerCase()}</span></p>
              {/each}
            </details>
          {/if}
        {/if}
      {/snippet}
    </Async>
  {/if}
</div>

<style>
  .notice { border-left: 3px solid var(--warn); padding: var(--sp-1) var(--sp-3); background: var(--surface); }
  .laws { display: grid; grid-template-columns: repeat(auto-fill, minmax(15rem, 1fr)); gap: var(--sp-1) var(--sp-4); }
</style>
