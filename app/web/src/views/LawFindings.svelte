<script lang="ts">
  import type { Source } from "@lawlean/data/source";
  import { t } from "../lib/i18n.svelte";
  import PublishedRecords from "./PublishedRecords.svelte";

  let { source }: { source: Source } = $props();
  let law = $state("");
  const laws = $derived(source.listLaws());
</script>

{#await laws then page}
  <p class="toolbar">
    <label>{t("Law")}
      <select bind:value={law} aria-label={t("Law")}>
        <option value="">{t("Pick a law")}</option>
        {#each page.items as l (l.law_uid)}<option value={l.law_uid}>{l.title}</option>{/each}
      </select>
    </label>
  </p>
  {#if law}
    <div data-testid="law-findings"><PublishedRecords {source} scope={law} only="findings" /></div>
  {/if}
{/await}
