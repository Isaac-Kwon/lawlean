<script lang="ts">
  import type { RunControl } from "@lawlean/data/contract";
  import { latestFile, NOTE_SOURCES, rowsAbout, toConflicts } from "@lawlean/data/notes";
  import { unitLabel } from "@lawlean/data/uid";
  import { t } from "../lib/i18n.svelte";
  import ResultTable from "../lib/ResultTable.svelte";
  import { conflictHref, unitHref } from "../lib/router.svelte";

  let { control, scope }: { control: RunControl; scope: string } = $props();
  const TOP = 100;

  const load = (about: string) => Promise.all(NOTE_SOURCES.map(async (s) => {
    const file = await latestFile(control, s.stage, s.path);
    return { ...s, run_id: file?.run_id ?? "", about: file ? rowsAbout(file.table, about) : null };
  }));
  const data = $derived(load(scope));
</script>

<p class="muted small">{t("From local runs. These are review candidates, not established errors.")}
  {t("They come from rule analyses; a model verdict, where a column shows one, does not record its model here.")}</p>
{#await data}
  <p class="muted" role="status">{t("Loading…")}</p>
{:then sources}
  {#each sources.filter((s) => s.about?.rows.length) as s (s.path)}
    <details open data-testid="note">
      <summary>{t(s.title)} <span class="muted">{s.about!.rows.length}</span></summary>
      <p class="muted small">{s.run_id} · {s.path}</p>
      {#if s.stage === "06_conflicts"}
        <ul class="plain">
          {#each toConflicts(s.about!).slice(0, TOP) as c (c.id)}
            <li><a href={conflictHref(c.id)}>{c.id}</a> <span class="badge">{c.bucket}</span> {c.why}
              <span class="small"><a href={unitHref(c.a)}>{c.a_law} {unitLabel(c.a)}</a> / <a href={unitHref(c.b)}>{c.b_law} {unitLabel(c.b)}</a></span></li>
          {/each}
        </ul>
      {:else}
        <div class="wide"><ResultTable result={{ ...s.about!, rows: s.about!.rows.slice(0, TOP), truncated: s.about!.rows.length > TOP }} /></div>
      {/if}
    </details>
  {:else}
    <p class="muted">{t("No notes in the local runs.")}</p>
  {/each}
  {@const missing = sources.filter((s) => !s.about)}
  {#if missing.length}
    <p class="muted small">{t("No run yet")}: {[...new Set(missing.map((s) => s.stage))].join(", ")}</p>
  {/if}
{:catch error}
  <p class="error" role="alert">{error.message}</p>
{/await}

<style>
  .wide { overflow-x: auto; }
  summary { cursor: pointer; font-weight: 600; }
</style>
