<script lang="ts">
  import { t } from "../lib/i18n.svelte";

  let { desktop, onretry }: { desktop: boolean; onretry: () => void } = $props();
</script>

<div class="page" data-testid="no-data">
  <h1>{t("No data yet")}</h1>
  {#if desktop}
    <p>{t("The workspace has no analysis results. Run 01_enumerate and 02_build_graph under Jobs and adopt the runs.")}</p>
  {:else}
    <p>{t("The analysis data has not been published yet. It will appear here once it is.")}</p>
  {/if}
  <p><button type="button" onclick={onretry}>{t("Check again")}</button></p>
</div>
