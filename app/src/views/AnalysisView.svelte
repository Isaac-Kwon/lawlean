<script lang="ts">
  import { hubLaws, closureQuery, notYetInForce, openDelegations, openTexture, sharedTerms, type ClosureFilter } from "../data/analyses";
  import type { LoadProgress, StatsQuery, StatsResult } from "../data/contract";
  import type { Source } from "../data/source";
  import { phrases } from "../data/stats";
  import { t } from "../lib/i18n.svelte";
  import LoadBar from "../lib/LoadBar.svelte";
  import ResultTable from "../lib/ResultTable.svelte";
  import ConflictList from "./ConflictList.svelte";
  import RunOutputs from "./RunOutputs.svelte";

  let { source, arg }: { source: Source; arg: string } = $props();

  const TABS = [
    ["closure", "Closure"], ["hubs", "Most cited laws"], ["delegations", "Delegations without a target"],
    ["terms", "Terms defined in several laws"], ["dates", "Not yet in force"], ["texture", "Open texture"], ["conflicts", "Conflict candidates"], ["run", "Run outputs"],
  ] as const;
  type Tab = (typeof TABS)[number][0];

  let tab: Tab = $derived(arg.startsWith("run") ? "run" : arg === "conflicts" ? "conflicts" : "closure");
  let start = $state("L011357.A15");
  let direction: ClosureFilter["direction"] = $state("cites");
  let depth = $state(2);
  let include = $state("");
  let exclude = $state("");
  let asOf = $state(new Date().toISOString().slice(0, 10));
  let busy = $state(false);
  let progress: LoadProgress | null = $state(null);
  let error = $state("");
  let shown: { tab: Tab; result: StatsResult } | null = $state.raw(null);

  const BARS: Partial<Record<Tab, string>> = { hubs: "refs", terms: "laws", texture: "units" };

  function query(which: Tab): StatsQuery {
    if (which === "closure") return closureQuery({ start: start.trim(), direction, depth, include: phrases(include), exclude: phrases(exclude) });
    if (which === "hubs") return hubLaws;
    if (which === "delegations") return openDelegations;
    if (which === "terms") return sharedTerms;
    if (which === "dates") return notYetInForce(asOf);
    return openTexture;
  }

  async function show(e: SubmitEvent): Promise<void> {
    e.preventDefault();
    const which = tab;
    busy = true;
    progress = null;
    error = "";
    try {
      shown = { tab: which, result: await source.stats(query(which), (p) => (progress = p)) };
    } catch (e) {
      shown = null;
      error = (e as Error).message;
    } finally {
      busy = false;
    }
  }
</script>

<div class="page">
  <h1>{t("Analysis")}</h1>
  <p class="muted small">{t("These lists are review candidates, not established errors.")}</p>
  <div class="seg" role="group" aria-label={t("Analysis")}>
    {#each TABS as [id, name] (id)}
      <button aria-pressed={tab === id} onclick={() => ((tab = id), (error = ""))}>{t(name)}</button>
    {/each}
  </div>

  {#if !source.canRun && (tab === "closure" || tab === "texture")}
    <p class="muted small">{t("Phrase filters need the statute text, which the published data does not carry. The desktop app has them.")}</p>
  {/if}

  {#if tab === "texture" && !source.canRun}
    <!-- counts phrases in the statute text -->
  {:else if tab === "conflicts"}
    {#if source.canRun}
      <ConflictList control={source.run} />
    {:else}
      <p class="muted">{t("Conflict candidates, legal notes and the other pipeline outputs are not in the published data. The desktop app reads them from local runs.")}</p>
    {/if}
  {:else if tab === "run"}
    {#if source.canRun}
      <RunOutputs control={source.run} run={arg.startsWith("run/") ? arg.slice(4) : ""} />
    {:else}
      <p class="muted">{t("Conflict candidates, legal notes and the other pipeline outputs are not in the published data. The desktop app reads them from local runs.")}</p>
    {/if}
  {:else}
    <form class="toolbar" onsubmit={show}>
      {#if tab === "closure"}
        <label>{t("Start article")} <input bind:value={start} /></label>
        <label>{t("Direction")}
          <select bind:value={direction}><option value="cites">{t("Cites")}</option><option value="citedBy">{t("Cited by")}</option></select>
        </label>
        <label>{t("Depth")} <input type="number" min="1" max="6" bind:value={depth} /></label>
        <label>{t("Contains phrases (comma separated)")} <input bind:value={include} disabled={!source.canRun} /></label>
        <label>{t("Excludes phrases")} <input bind:value={exclude} disabled={!source.canRun} /></label>
      {:else if tab === "dates"}
        <label>{t("As of")} <input type="date" bind:value={asOf} required /></label>
      {/if}
      <button type="submit" disabled={busy}>{t("Show")}</button>
    </form>
    {#if busy}<LoadBar {progress} />{/if}
    {#if error}<p class="error" role="alert">{error}</p>{/if}
    {#if shown?.tab === tab}<ResultTable result={shown.result} bar={BARS[tab]} testid="analysis" />{/if}
  {/if}
</div>
