<script lang="ts">
  import type { RunControl } from "@lawlean/data/contract";
  import { latestFile, toConflicts, type Conflict } from "@lawlean/data/notes";
  import { unitLabel } from "@lawlean/data/uid";
  import { t } from "../lib/i18n.svelte";
  import { conflictHref, unitHref } from "../lib/router.svelte";

  let { control }: { control: RunControl } = $props();
  const TOP = 300;
  let bucket = $state("");
  let kind = $state("");
  let filter = $state("");

  const data = $derived(latestFile(control, "06_conflicts", "conflicts/conflicts.json")
    .then((f) => f && { run_id: f.run_id, items: toConflicts(f.table) }));

  const values = (items: Conflict[], key: "bucket" | "kind") => [...new Set(items.map((c) => c[key]))].sort();
  const shown = (items: Conflict[]) => {
    const q = filter.toLowerCase();
    return items.filter((c) => (!bucket || c.bucket === bucket) && (!kind || c.kind === kind) &&
      (!q || Object.values(c).some((v) => v.toLowerCase().includes(q))));
  };
</script>

{#await data}
  <p class="muted" role="status">{t("Loading…")}</p>
{:then file}
  {#if !file}
    <p class="muted">{t("No conflict report yet. Run 06_conflicts (collect, then report) under Jobs.")}</p>
  {:else}
    {@const items = shown(file.items)}
    <p class="toolbar">
      <select bind:value={bucket} aria-label={t("Bucket")}>
        <option value="">{t("Bucket")}: {t("all")}</option>
        {#each values(file.items, "bucket") as v (v)}<option>{v}</option>{/each}
      </select>
      <select bind:value={kind} aria-label={t("Kind")}>
        <option value="">{t("All kinds")}</option>
        {#each values(file.items, "kind") as v (v)}<option>{v}</option>{/each}
      </select>
      <input type="search" bind:value={filter} placeholder={t("Filter rows")} aria-label={t("Filter rows")} />
      <span class="muted small">{items.length}/{file.items.length} · {file.run_id}</span>
    </p>
    <table data-testid="conflicts">
      <thead><tr><th>ID</th><th>{t("Bucket")}</th><th>{t("Kind")}</th><th>A</th><th>B</th><th>{t("Reason")}</th></tr></thead>
      <tbody>
        {#each items.slice(0, TOP) as c (c.id)}
          <tr>
            <td><a href={conflictHref(c.id)}>{c.id}</a></td><td>{c.bucket}</td><td>{c.kind}</td>
            <td>{c.a_law} <a href={unitHref(c.a)}>{unitLabel(c.a)}</a></td>
            <td>{c.b_law} <a href={unitHref(c.b)}>{unitLabel(c.b)}</a></td>
            <td>{c.why}</td>
          </tr>
        {:else}
          <tr><td colspan="6" class="muted">{t("No results")}</td></tr>
        {/each}
      </tbody>
    </table>
    {#if items.length > TOP}<p class="muted small">{t("Only the first rows are shown.")}</p>{/if}
  {/if}
{:catch error}
  <p class="error" role="alert">{error.message}</p>
{/await}
