<script lang="ts" generics="T">
  import type { Snippet } from "svelte";
  import { t } from "./i18n.svelte";

  let { promise, children }: { promise: Promise<T>; children: Snippet<[T]> } = $props();
</script>

{#await promise}
  <div class="page loading" role="status">
    <span class="sr-only">{t("Loading…")}</span>
    <i></i><i></i><i></i>
  </div>
{:then value}
  {@render children(value)}
{:catch error}
  <div class="page">
    <p class="state error" role="alert">{t(error.message)} <button type="button" onclick={() => location.reload()}>{t("Reload")}</button></p>
  </div>
{/await}

<style>
  /* Placeholder lines, shown only when loading takes noticeably long. */
  .loading { animation: appear 0.1s 0.15s both; }
  i { display: block; height: 12px; margin: var(--sp-3) 0; border-radius: var(--radius); background: var(--surface); }
  i:first-of-type { width: 40%; height: 20px; }
  i:last-of-type { width: 75%; }
  @keyframes appear { from { opacity: 0; } }
</style>
