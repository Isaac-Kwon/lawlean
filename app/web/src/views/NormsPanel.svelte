<script lang="ts">
  import type { ArticleNorms, Norm } from "@lawlean/data/contract";
  import { RULE, recordOrigin, symbolOrigin, trace, type SymKind } from "@lawlean/data/provenance";
  import type { Source } from "@lawlean/data/source";
  import { unitLabel } from "@lawlean/data/uid";
  import Prov from "../lib/Prov.svelte";
  import RuleRecords from "./RuleRecords.svelte";
  import { t } from "../lib/i18n.svelte";
  import { unitHref, wordHref } from "../lib/router.svelte";

  interface Props {
    source: Source;
    article: string;
    record: ArticleNorms | null;
    activeSlot: string | null;
    onslot: (slot: string) => void;
    onlean: (slot: string) => void;
  }
  let { source, article, record, activeSlot, onslot, onlean }: Props = $props();
  const prov = $derived(source.provenance());
  const origin = $derived(recordOrigin(record));
  const sym = (kind: SymKind, item?: { id?: string; src?: string; slot?: string }) => () =>
    trace(source, { type: "sym", kind, record: record!, item });

  const FIELDS: [keyof Norm, string][] = [
    ["subject", "subject"], ["cond", "condition"], ["act", "act"], ["exempt", "exemption"], ["alt", "alternative"],
    ["obj", "object"], ["obj_class", "object class"], ["tgt", "target"], ["tgt_class", "target class"], ["note", "note"],
  ];
  const slotOf = (id: string) => record?.slots.find((s) => s.slot === id);
  const rest = (x: object) => Object.entries(x).filter(([k]) => k !== "id" && k !== "src")
    .map(([k, v]) => [k, typeof v === "string" ? v : JSON.stringify(v)]);
</script>

{#if !record}
  <p class="muted">{t("No analysis for this article.")}</p>
{:else}
  <p class="muted small">
    <Prov {origin} title="{t('Analysis of')} {unitLabel(record.article)}" trace={sym("record")} /> {record.run_id}
  </p>
  {#if !record.ok}
    <p class="error">{t("Analysis failed for this article.")}</p>
    <ul>{#each record.errors ?? [] as e, i (i)}<li class="small">{e}</li>{/each}</ul>
  {/if}
  {#each record.norms as norm (norm.id)}
    <article class:active={activeSlot === norm.slot} data-testid="norm">
      <h4>
        <button aria-pressed={activeSlot === norm.slot} onclick={() => onslot(norm.slot)}>{norm.slot}</button>
        <span class="badge">{norm.kind}</span>
        <a href={unitHref(norm.src)}>{unitLabel(norm.src)}</a>
        {#if !slotOf(norm.slot)?.span}<span class="badge warn">{t("not located")}</span>{/if}
        <Prov {origin} title="{t('Norm')} {norm.id}" trace={sym("norm", norm)} />
        <button class="to-lean" onclick={() => onlean(norm.slot)}>Lean</button>
      </h4>
      <dl>
        {#each FIELDS as [field, name] (field)}
          {#if norm[field]}<dt>{t(name)}</dt><dd><code>{norm[field]}</code></dd>{/if}
        {/each}
        {#each Object.entries(norm.axes ?? {}).filter(([k]) => !["tgt", "tgt_class", "obj", "obj_class"].includes(k)) as [k, v] (k)}
          <dt>{k}</dt><dd><code>{v}</code></dd>
        {/each}
      </dl>
    </article>
  {/each}
  {#each [["Sanctions", record.sanctions], ["Deemings", record.deemings]] as const as [heading, list] (heading)}
    {#if list.length}
      <h3>{t(heading)}</h3>
      {#each list as item (item.id)}
        <article>
          <h4>
            <span class="badge">{item.id}</span> <a href={unitHref(item.src)}>{unitLabel(item.src)}</a>
            <Prov {origin} title="{t(heading)} {item.id}" trace={sym(heading === "Sanctions" ? "sanction" : "deeming", item)} />
          </h4>
          <dl>{#each rest(item) as [k, v] (k)}<dt>{k}</dt><dd><code>{v}</code></dd>{/each}</dl>
        </article>
      {/each}
    {/if}
  {/each}
  {#if record.skipped.length}
    <h3>{t("Skipped")}</h3>
    <ul class="plain">
      {#each record.skipped as s (s.slot)}<li>
          <span class="badge">{s.slot}</span> {s.reason}
          <Prov {origin} title="{t('Skipped')} {s.slot}" trace={sym("skipped", { slot: s.slot })} />
        </li>{/each}
    </ul>
  {/if}
  {#if record.vocab.length}
    <h3>{t("Symbols used")}</h3>
    <ul class="plain">
      {#each record.vocab as v (v.name)}
        <li>
          <a href={wordHref(v.name)}><code>{v.name}</code></a>/{v.arity} <span class="badge">{v.kind}</span>
          <a class="small" href={unitHref(v.src)}>{unitLabel(v.src)}</a>
          {#await prov then p}
            <Prov origin={symbolOrigin(v, record, p)} title="{t('Symbol')} {v.name}"
              trace={() => trace(source, { type: "symbol", symbol: v, record })} />
          {/await}
          {#if v.def}<div class="small"><code>{v.def}</code></div>{/if}
          {#if v.gloss}<div class="small muted">{v.gloss}</div>{/if}
        </li>
      {/each}
    </ul>
  {/if}
{/if}
<RuleRecords {source} {article} />

<style>
  article { border-left: 2px solid var(--border); padding-left: var(--sp-2); margin: var(--sp-2) 0; }
  article.active { border-left-color: var(--accent); }
  h4 { display: flex; flex-wrap: wrap; gap: var(--sp-2); align-items: center; margin: var(--sp-1) 0; }
  .to-lean { margin-left: auto; }
  dl { display: grid; grid-template-columns: max-content minmax(0, 1fr); gap: 0 var(--sp-2); margin: 0; }
  dt { color: var(--muted); font-size: var(--fs-sm); }
  dd { margin: 0; overflow-wrap: anywhere; }
</style>
