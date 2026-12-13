<script lang="ts">
  import { latestFile, toConflicts, type Conflict } from "@lawlean/data/notes";
  import type { Source } from "@lawlean/data/source";
  import { unitLabel } from "@lawlean/data/uid";
  import { t } from "../lib/i18n.svelte";
  import { conflictHref, unitHref } from "../lib/router.svelte";
  import ConflictSide from "./ConflictSide.svelte";

  let { source, id }: { source: Source; id: string } = $props();

  const data = $derived(source.canRun
    ? latestFile(source.run, "06_conflicts", "conflicts/conflicts.json").then((f) => (f ? toConflicts(f.table) : []))
    : Promise.resolve([] as Conflict[]));

  const FIELDS = [
    ["bucket", "Bucket"], ["kind", "Kind"], ["why", "Reason"], ["rule_resolution", "Rule resolution"], ["rule_winner", "Rule winner"],
    ["llm_verdict", "Model verdict"], ["resolution", "Final resolution"], ["winner", "Winner"], ["confidence", "Confidence"],
    ["reasoning", "Reasoning"], ["counterexample", "Counterexample"], ["precedents", "Decisions"],
  ] as const;
</script>

<div class="page wide">
  <p><a href="#/analysis/conflicts">{t("All conflicts")}</a></p>
  {#await data}
    <p class="muted" role="status">{t("Loading…")}</p>
  {:then items}
    {@const i = items.findIndex((c) => c.id === id)}
    {@const c = items[i]}
    {#if !c}
      <p class="muted">{t("Not found")}: <code>{id}</code></p>
    {:else}
      <p class="toolbar">
        {#if items[i - 1]}<a href={conflictHref(items[i - 1]!.id)}>← {items[i - 1]!.id}</a>{/if}
        {#if items[i + 1]}<a href={conflictHref(items[i + 1]!.id)}>{items[i + 1]!.id} →</a>{/if}
      </p>
      <h1>{c.id}</h1>
      <p class="muted small">{t("Candidates come from rules. A model verdict, where a field shows one, does not record its model here.")}</p>
      <table data-testid="conflict">
        <tbody>
          {#each FIELDS as [key, name] (key)}
            {#if c[key]}
              <tr>
                <th>{t(name)}</th>
                <td>{#if (key === "winner" || key === "rule_winner") && c[key].includes(".")}<a href={unitHref(c[key])}>{unitLabel(c[key])}</a>{:else}{c[key]}{/if}</td>
              </tr>
            {/if}
          {/each}
        </tbody>
      </table>
      <div class="sides">
        {#key c.id}
          <section data-testid="side-a"><ConflictSide {source} uid={c.a} law={c.a_law} /></section>
          <section data-testid="side-b"><ConflictSide {source} uid={c.b} law={c.b_law} /></section>
        {/key}
      </div>
    {/if}
  {:catch error}
    <p class="error" role="alert">{error.message}</p>
  {/await}
</div>

<style>
  .wide { max-width: none; }
  .sides { display: grid; grid-template-columns: repeat(auto-fit, minmax(320px, 1fr)); gap: var(--sp-4); }
  section { min-width: 0; }
</style>
