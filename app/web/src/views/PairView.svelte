<script lang="ts">
  import { fields } from "@lawlean/data/records";
  import type { Source } from "@lawlean/data/source";
  import { lawOf } from "@lawlean/data/uid";
  import Async from "../lib/Async.svelte";
  import { t } from "../lib/i18n.svelte";
  import ConflictSide from "./ConflictSide.svelte";

  let { source, a, b }: { source: Source; a: string; b: string } = $props();

  async function load(left: string, right: string) {
    const [records, laws] = await Promise.all([source.records(lawOf(left)), source.listLaws()]);
    const titles = new Map(laws.items.map((l) => [l.law_uid, l.title]));
    return {
      found: records.findings.filter((f) => f.kind === "conflict" && f.unit === left && f.refs?.includes(right)),
      a: titles.get(lawOf(left)) ?? "", b: titles.get(lawOf(right)) ?? "",
    };
  }
  const data = $derived(load(a, b));
</script>

<div class="page wide">
  <p><a href="#/analysis/conflicts">{t("All conflicts")}</a></p>
  <Async promise={data}>
    {#snippet children(r)}
      <p class="muted small">{t("Found by rules or a model. These are review candidates, not established errors.")}</p>
      {#each r.found as f, i (i)}
        <table data-testid="conflict">
          <tbody>{#each fields({ ...f, quote: "" }) as [k, v] (k)}<tr><th>{k}</th><td>{v}</td></tr>{/each}</tbody>
        </table>
      {/each}
      <div class="sides">
        {#key a + b}
          <section data-testid="side-a"><ConflictSide {source} uid={a} law={r.a} /></section>
          <section data-testid="side-b"><ConflictSide {source} uid={b} law={r.b} /></section>
        {/key}
      </div>
    {/snippet}
  </Async>
</div>

<style>
  .wide { max-width: none; }
  .sides { display: grid; grid-template-columns: repeat(auto-fit, minmax(320px, 1fr)); gap: var(--sp-4); }
  section { min-width: 0; }
</style>
