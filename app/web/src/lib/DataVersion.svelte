<script lang="ts">
  import type { Source } from "@lawlean/data/source";
  import { version, type Version } from "@lawlean/data/stamp";
  import { t } from "./i18n.svelte";

  let { source }: { source: Source } = $props();
  const data = $derived(Promise.all([source.dataVersion(), source.exporterCommit()])
    .then(([published, commit]) => version(published, __CODE_STAMP__, commit)));
  // A split data set has a Lean site with its own version.json; a single tree holds its Lean itself.
  const lean = $derived(Promise.all([data, source.leanApart(), source.leanVersion()])
    .then(([own, apart, published]) => (apart ? (published ? version(published, null, null) : null) : own)));
</script>

{#snippet line(label: string, v: Version | null, id: string)}
  <span class="version" data-testid={id}>
    {label}:
    {#if v?.hash}<code title={v.hash}>{v.hash.slice(0, 7)}</code> · {v.time ?? t("time not recorded")}
    {:else}{t("not recorded")}{/if}
  </span>
{/snippet}

{#await Promise.all([data, lean]) then [d, l]}
  {@render line(t("Data"), d, "data-version")}
  {@render line(t("Lean"), l, "lean-version")}
{/await}

<style>
  .version { font-weight: 400; font-size: var(--fs-sm); }
</style>
