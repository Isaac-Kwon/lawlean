<script lang="ts">
  import type { LoadProgress } from "@lawlean/data/contract";
  import { t } from "./i18n.svelte";

  let { progress }: { progress: LoadProgress | null } = $props();
  const mb = (n: number) => (n / 1e6).toFixed(1);
</script>

<div role="status" data-testid="loading">
  <progress value={progress?.totalBytes ? progress.loadedBytes : undefined} max={progress?.totalBytes ?? undefined}
    aria-label={t("Loading…")}></progress>
  <span class="small muted">
    {t("Loading…")}
    {#if progress}{progress.label} {mb(progress.loadedBytes)}{progress.totalBytes ? ` / ${mb(progress.totalBytes)}` : ""} MB{/if}
  </span>
</div>

<style>
  progress { width: min(320px, 100%); vertical-align: middle; margin-right: var(--sp-2); }
</style>
