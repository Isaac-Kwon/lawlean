<script lang="ts">
  import type { TextStatus } from "@lawlean/data/contract";
  import { t } from "./i18n.svelte";

  let { status, url }: { status: TextStatus; url: string } = $props();
</script>

<!-- Always links the official text; says why when the text is not shown here. -->
{#if status === "ok"}
  <p class="small"><a href={url} target="_blank" rel="noreferrer">{t("Open on law.go.kr")}</a></p>
{:else}
  <p class="notice" role="note" data-testid="text-notice">
    {t(status === "differs"
      ? "The source has a different version from the analysed one, so the text that differs is not shown."
      : "The statute text could not be loaded from its source.")}
    <a href={url} target="_blank" rel="noreferrer">{t("Open on law.go.kr")}</a>
  </p>
{/if}

<style>
  .notice { border-left: 2px solid var(--warn); padding-left: var(--sp-2); }
</style>
