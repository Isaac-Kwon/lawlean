<script lang="ts">
  import type { StatsResult } from "@lawlean/data/contract";
  import { unitLabel } from "@lawlean/data/uid";
  import { t } from "./i18n.svelte";
  import { unitHref } from "./router.svelte";

  interface Props {
    result: StatsResult;
    /** Column drawn with a proportional bar. */
    bar?: string;
    testid?: string;
  }
  let { result, bar, testid }: Props = $props();

  const barAt = $derived(result.columns.findIndex((c) => c.name === bar));
  const max = $derived(Math.max(1, ...result.rows.map((r) => (barAt < 0 ? 0 : Number(r[barAt])))));
  const UID = /^[LROJ][0-9A-Za-z_]+(\.[APISHY]\d+(_\d+)?)*$/;
  const isUid = (v: unknown): v is string => typeof v === "string" && UID.test(v) && /^[LROJ]\d/.test(v);
</script>

{#if result.rows.length}
  <table data-testid={testid}>
    <thead><tr>{#each result.columns as c (c.name)}<th>{t(c.name)}</th>{/each}</tr></thead>
    <tbody>
      {#each result.rows as row, i (i)}
        <tr>
          {#each row as value, j (j)}
            <td class:num={typeof value === "number"}>
              {#if isUid(value)}<a href={unitHref(value)}>{unitLabel(value) || value}</a>
              {:else if j === barAt}<span class="bar" style:width="{(Number(value) / max) * 8}em"></span>{value}
              {:else}{value ?? ""}{/if}
            </td>
          {/each}
        </tr>
      {/each}
    </tbody>
  </table>
  {#if result.truncated}<p class="muted small">{t("Only the first rows are shown.")}</p>{/if}
{:else}
  <p class="muted">{t("No results")}</p>
{/if}

<style>
  .bar { display: inline-block; height: 0.6em; background: var(--accent); margin-right: var(--sp-2); min-width: 1px; }
</style>
