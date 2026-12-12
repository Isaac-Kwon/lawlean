<script lang="ts" generics="T">
  import type { Snippet } from "svelte";
  import { t } from "./i18n.svelte";

  let { promise, children }: { promise: Promise<T>; children: Snippet<[T]> } = $props();
</script>

{#await promise}
  <p class="muted page" role="status">{t("Loading…")}</p>
{:then value}
  {@render children(value)}
{:catch error}
  <p class="error page" role="alert">{error.message}</p>
{/await}
