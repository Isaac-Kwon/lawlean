<!-- SPDX-License-Identifier: Apache-2.0 -->
<script lang="ts">
  import type { Source } from "@lawlean/data/source";
  import { loadImpact, loadTitles, summariseImpact, type ImpactEntry } from "@lawlean/data/reader";
  import { lawOf, unitLabel } from "@lawlean/data/uid";
  import Async from "../lib/Async.svelte";
  import { t } from "../lib/i18n.svelte";
  import "../lib/readerKo";
  import { egoHref, unitHref } from "../lib/router.svelte";

  let { source, article }: { source: Source; article: string } = $props();
  const data = $derived(Promise.all([loadImpact(source, article), loadTitles(source)]));
  const label = (id: string, titles: Map<string, string>) => `${titles.get(lawOf(id)) ?? lawOf(id)} ${unitLabel(id)}`;
  const LIMIT = 12;
</script>

{#snippet list(items: ImpactEntry[], titles: Map<string, string>, testid: string)}
  <ul class="small" data-testid={testid}>
    {#each items.slice(0, LIMIT) as e (e.article)}
      <li><a href={unitHref(e.article)}>{label(e.article, titles)}</a>
        <span class="muted">{e.via.join(", ")}</span></li>
    {/each}
    {#if items.length > LIMIT}<li class="muted">+{items.length - LIMIT}</li>{/if}
  </ul>
{/snippet}

<Async promise={data}>
  {#snippet children([impact, titles])}
    {@const s = summariseImpact(impact)}
    <section class="impact" data-testid="impact-panel">
      <h2>{t("Impact")}</h2>
      <p class="small"><a href={egoHref(article)} data-testid="impact-ego-link">{t("Open the network")}</a></p>
      {#if !impact}
        <p class="muted small">{t("No dependents recorded")}</p>
      {:else}
        {#if s.counts.length}
          <p class="small muted" data-testid="impact-counts">{t("More at depth")}: {s.counts.map((c) => `${c.depth}: ${c.all}${c.later ? ` (${c.later} later)` : ""}`).join(", ")}</p>
        {/if}
        <h3>{t("Direct citations")} ({s.reverseRefs.length})</h3>
        {@render list(s.reverseRefs, titles, "impact-refs")}
        {#if s.mutatisDependents.length}
          <h3>{t("준용 dependents")} ({s.mutatisDependents.length})</h3>
          {@render list(s.mutatisDependents, titles, "impact-mutatis")}
        {/if}
        <h3>{t("Lower rules resting on it")} ({s.lowerArticles.length})</h3>
        {@render list(s.lowerArticles, titles, "impact-basis")}
        <h3>{t("Delegated lower rules")} ({s.lower.length})</h3>
        <ul class="small" data-testid="impact-lower">
          {#each s.lower as r (r.level + r.dst + r.unit)}
            <li>{r.level} <a href={r.dst.startsWith("L") ? `#/law/${r.dst}` : undefined}>{titles.get(r.dst) ?? r.dst}</a>
              <span class="muted">{r.instrument || r.targetKind} {unitLabel(r.unit)}{r.uncertain ? " (?)" : ""}</span></li>
          {/each}
        </ul>
        {#if s.bodies.length}
          <h3>{t("Bodies")} ({s.bodies.length})</h3>
          <ul class="small">{#each s.bodies as b (b)}<li>{b}</li>{/each}</ul>
        {/if}
        {#if s.truncated}<p class="muted small">{t("List cut at the export limit")}</p>{/if}
      {/if}
    </section>
  {/snippet}
</Async>

<style>
  .impact h3 { font-size: 0.9rem; margin: var(--sp-3) 0 var(--sp-1); }
  ul { margin: 0; padding-left: var(--sp-4); }
</style>
