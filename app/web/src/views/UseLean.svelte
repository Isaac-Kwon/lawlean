<script lang="ts">
  import type { Source } from "@lawlean/data/source";
  import Async from "../lib/Async.svelte";
  import { t } from "../lib/i18n.svelte";
  import LeanCode from "../lib/LeanCode.svelte";

  let { source, article, owners }: { source: Source; article: string; owners: string[] } = $props();
  let open = $state(false);
</script>

<button class="small" aria-expanded={open} onclick={() => (open = !open)}>{t(open ? "Hide Lean" : "Show Lean")}</button>
{#if open}
  <Async promise={source.lean(article, "pure")}>
    {#snippet children(lean)}
      {@const all = lean?.decls ?? []}
      {@const mine = all.filter((d) => d.norm_id !== undefined && owners.includes(d.norm_id))}
      {@const shown = mine.length ? mine : all}
      <!-- A definition or sanction owner has no declaration of its own id: show the article's. -->
      {#each shown as d (d.name)}
        <LeanCode code={d.code} />
      {:else}
        <p class="muted">{t("No Lean for this article.")}</p>
      {/each}
    {/snippet}
  </Async>
{/if}
