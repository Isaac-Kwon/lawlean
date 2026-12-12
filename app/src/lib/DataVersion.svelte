<script lang="ts">
  import type { Source } from "../data/source";
  import { version } from "../data/stamp";
  import { t } from "./i18n.svelte";

  let { source }: { source: Source } = $props();
  const data = $derived(Promise.all([source.info(), source.exporterCommit()])
    .then(([info, commit]) => version(__DATA_STAMP__, info, commit, source.canRun)));
</script>

{#await data then v}
  <span class="version" data-testid="data-version">
    {t(v.kind === "data" ? "Data version" : "Code commit that built the data")}:
    {#if v.hash}<code title={v.hash}>{v.hash.slice(0, 7)}</code> · {v.time ?? t("time not recorded")}
    {:else}{t("not recorded")}{/if}
  </span>
{/await}

<style>
  .version { font-weight: 400; font-size: var(--fs-sm); }
</style>
