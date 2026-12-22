<script lang="ts">
  import type { InterpTrack } from "@lawlean/data/contract";
  import type { Source } from "@lawlean/data/source";
  import Async from "../lib/Async.svelte";
  import { t } from "../lib/i18n.svelte";
  import "../lib/interpKo";
  import InterpEntries from "./InterpEntries.svelte";

  // The interpretation outputs of one law (a uid, or a code slug such as `civil`): a track chooser, then the stage entries.
  let { source, law }: { source: Source; law: string } = $props();
  let chosen = $state<InterpTrack | "">("");
  const tracks = $derived(source.interpLaws().then((ls) => ls.find((l) => l.law === law)?.tracks ?? []));
  const track = (all: { track: InterpTrack }[]): InterpTrack | "" => (all.some((x) => x.track === chosen) ? chosen : (all[0]?.track ?? ""));
</script>

<div data-testid="interp-panel">
  <Async promise={tracks}>
    {#snippet children(all)}
      {#if !all.length}
        <p class="muted" data-testid="interp-none">{t("No interpretation outputs for this law.")}</p>
      {:else}
        {@const cur = track(all)}
        <p class="notice small" data-testid="interp-notice">{t("Model output, not compiled and not legal advice. Lean files here were not checked by the Lean compiler; findings are candidates for review.")}</p>
        <div class="toolbar" role="tablist" aria-label={t("Track")}>
          {#each all as x (x.track)}
            <button type="button" role="tab" aria-selected={cur === x.track} class:on={cur === x.track} data-testid="interp-track-{x.track}" onclick={() => (chosen = x.track)}>{t(x.track)} <span class="muted small">{x.entries}</span></button>
          {/each}
        </div>
        <p class="muted small">{t("Tracks are kept side by side and never merged.")}</p>
        {#key cur}
          <Async promise={source.interpStages(law, cur)}>
            {#snippet children(entries)}<InterpEntries {source} track={cur as InterpTrack} {entries} />{/snippet}
          </Async>
        {/key}
      {/if}
    {/snippet}
  </Async>
</div>

<style>
  .notice { border-left: 3px solid var(--warn); padding: var(--sp-1) var(--sp-3); background: var(--surface); }
  button.on { font-weight: 700; border-color: var(--accent); }
</style>
