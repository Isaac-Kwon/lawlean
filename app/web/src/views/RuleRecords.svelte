<script lang="ts">
  // What the rules alone say about the same units, to set beside the model's norms (export.md §8).
  import type { RuleRecord, UnitNode } from "@lawlean/data/contract";
  import { RULE, trace } from "@lawlean/data/provenance";
  import type { Source } from "@lawlean/data/source";
  import { slicePoints, unitLabel } from "@lawlean/data/uid";
  import Async from "../lib/Async.svelte";
  import { t } from "../lib/i18n.svelte";
  import Prov from "../lib/Prov.svelte";
  import { unitHref } from "../lib/router.svelte";

  let { source, article }: { source: Source; article: string } = $props();

  const flatten = (u: UnitNode): UnitNode[] => [u, ...u.children.flatMap(flatten)];
  async function load(id: string) {
    const [records, found] = await Promise.all([source.ruleRecords(id), source.article(id)]);
    if (!records) return null;
    const texts = new Map((found ? flatten(found.article) : []).filter((u) => u.textStatus === "ok").map((u) => [u.uid, u.text]));
    // Differences first: they are what there is to look at.
    const rows = [...records].sort((a, b) => Number(b.type === "sanction_difference") - Number(a.type === "sanction_difference"));
    return rows.map((record) => {
      const { type, rule, unit, ...rest } = record;
      const text = texts.get(unit);
      const values = Object.entries(rest).map(([k, v]): [string, string] => {
        if (/(^|_)span$/.test(k) && text && Array.isArray(v)) return [k.replace(/_?span$/, "") || "words", slicePoints(text, v as [number, number])];
        return [k, typeof v === "object" ? JSON.stringify(v) : String(v)];
      });
      return { record, type, rule, unit, values };
    });
  }
  const data = $derived(load(article));
  const TYPES: Record<string, string> = {
    sanction: "Sanction", mutatis: "Mutatis mutandis", deeming_official: "Deemed public official",
    delegation: "Delegation", admrule_delegation: "Delegation to an administrative rule",
    sanction_difference: "Rules and model differ",
  };
  const name = (r: RuleRecord) => `${t(TYPES[r.type] ?? r.type)} ${unitLabel(r.unit)}`;
</script>

<Async promise={data}>
  {#snippet children(rows)}
    {#if rows}
      <h3>{t("Rule-made records")} <span class="muted">{rows.length}</span></h3>
      <p class="muted small">{t("Made by rules without a model, to compare with the analysis above. They do not replace it.")}</p>
      {#each rows as r, i (i)}
        <article data-testid="rule-record" class:differs={r.type === "sanction_difference"}>
          <h4>
            <span class="badge" class:warn={r.type === "sanction_difference"}>{t(TYPES[r.type] ?? r.type)}</span>
            <a href={unitHref(r.unit)}>{unitLabel(r.unit)}</a>
            <Prov origin={RULE} title={name(r.record)} trace={() => trace(source, { type: "rule", record: r.record })} />
          </h4>
          <dl>
            {#each r.values as [k, v] (k)}<dt>{t(k)}</dt><dd>{v}</dd>{/each}
          </dl>
        </article>
      {:else}
        <p class="muted">{t("No rule-made record for this article.")}</p>
      {/each}
    {/if}
  {/snippet}
</Async>

<style>
  article { border-left: 2px solid var(--border); padding-left: var(--sp-2); margin: var(--sp-2) 0; }
  article.differs { border-left: 2px dashed var(--warn); }
  h4 { display: flex; flex-wrap: wrap; gap: var(--sp-2); align-items: center; margin: var(--sp-1) 0; }
  dl { display: grid; grid-template-columns: max-content minmax(0, 1fr); gap: 0 var(--sp-2); margin: 0; font-size: var(--fs-sm); }
  dt { color: var(--muted); }
  dd { margin: 0; overflow-wrap: anywhere; }
</style>
