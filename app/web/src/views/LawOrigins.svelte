<script lang="ts">
  import { lawSummary } from "@lawlean/data/provenance";
  import type { Source } from "@lawlean/data/source";
  import Async from "../lib/Async.svelte";
  import { t } from "../lib/i18n.svelte";
  import OriginLegend from "../lib/OriginLegend.svelte";
  import Prov from "../lib/Prov.svelte";

  let { source, law }: { source: Source; law: string } = $props();
  // Counting reads every file of the law, so it starts when the table is opened.
  let open = $state(false);
  const load = () => Promise.all([source.lawParts(law), source.provenance()]).then(([x, p]) => lawSummary(x, p));
</script>

<details ontoggle={(e) => (open ||= e.currentTarget.open)}>
  <summary>{t("How each part was made")}</summary>
  {#if open}
    <OriginLegend />
    <Async promise={load()}>
      {#snippet children(rows)}
        <table data-testid="law-origins">
          <thead><tr><th>{t("Part")}</th><th>{t("Made by")}</th><th class="num">{t("Count")}</th></tr></thead>
          <tbody>
            {#each rows as row, i (i)}
              <tr><td>{t(row.part)}</td><td><Prov origin={row.origin} title={t(row.part)} /></td><td class="num">{row.count.toLocaleString()}</td></tr>
            {:else}
              <tr><td colspan="3" class="muted">{t("None")}</td></tr>
            {/each}
          </tbody>
        </table>
      {/snippet}
    </Async>
  {/if}
</details>
