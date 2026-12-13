<script lang="ts">
  import { fields, FINDING_KINDS, KIND_TITLES, NOTE_KINDS, type Quoted } from "@lawlean/data/records";
  import type { Source } from "@lawlean/data/source";
  import { RULE, trace, UNKNOWN } from "@lawlean/data/provenance";
  import { articleOf, lawOf, unitLabel, within } from "@lawlean/data/uid";
  import Prov from "../lib/Prov.svelte";
  import Async from "../lib/Async.svelte";
  import { t } from "../lib/i18n.svelte";
  import { lawHref, pairHref, unitHref } from "../lib/router.svelte";

  interface Props {
    source: Source;
    /** A law or unit id: its records and those of the units below it. */
    scope: string;
    open?: boolean;
    only?: "findings";
  }
  let { source, scope, open = false, only }: Props = $props();
  const TOP = 100;

  async function load(at: string, findingsOnly: boolean) {
    const [records, laws, prov] = await Promise.all([source.records(lawOf(at)), source.listLaws(), source.provenance()]);
    const all = [...(findingsOnly ? [] : records.notes), ...records.findings].filter((r) => within(r.unit, at));
    const kinds = [...NOTE_KINDS, ...FINDING_KINDS];
    for (const r of all) if (!kinds.includes(r.kind)) kinds.push(r.kind);
    return {
      origin: prov ? RULE : UNKNOWN,
      titles: new Map(laws.items.map((l) => [l.law_uid, l.title])),
      groups: kinds.map((kind) => ({ kind, rows: all.filter((r) => r.kind === kind) })).filter((g) => g.rows.length),
    };
  }
  const data = $derived(load(scope, only === "findings"));
  const href = (uid: string) => (articleOf(uid) ? unitHref(uid) : lawHref(uid));
  const name = (uid: string, titles: Map<string, string>) =>
    [lawOf(uid) === lawOf(scope) && articleOf(uid) ? "" : (titles.get(lawOf(uid)) ?? lawOf(uid)), articleOf(uid) ? unitLabel(uid) : ""]
      .filter(Boolean).join(" ");
</script>

<Async promise={data}>
  {#snippet children(r)}
    {#if r.groups.length}<p class="muted small">{t("These are review candidates, not established errors.")}</p>{/if}
    {#each r.groups as g (g.kind)}
      <details {open} data-testid="record-{g.kind}">
        <summary>{t(KIND_TITLES[g.kind] ?? g.kind)} <span class="muted">{g.rows.length}</span></summary>
        <ul class="plain">
          {#each g.rows.slice(0, TOP) as row, i (i)}{@render line(row, r.titles, r.origin)}{/each}
        </ul>
        {#if g.rows.length > TOP}<p class="muted small">{t("Only the first rows are shown.")}</p>{/if}
      </details>
    {:else}
      <p class="muted">{t("The data has no notes or findings here.")}</p>
    {/each}
  {/snippet}
</Async>

{#snippet line(row: Quoted, titles: Map<string, string>, origin: typeof RULE)}
  <li>
    <a href={href(row.unit)}>{name(row.unit, titles) || t("This law")}</a>
    {#if row.quote}<q>{row.quote}</q>{/if}
    {#each fields(row) as [k, v] (k)}<span class="badge">{k}: {v}</span> {/each}
    {#each row.refs ?? [] as ref (ref)}<a class="small" href={href(ref)}>→ {name(ref, titles)}</a> {/each}
    {#each row.targets ?? [] as x (x.target + x.kind)}<a class="small" href={href(x.target)}>→ {name(x.target, titles)}</a> <span class="muted small">{x.kind} {x.conf_pct}%</span> {/each}
    {#if row.kind === "conflict" && row.refs?.[0]}<a class="small" href={pairHref(row.unit, row.refs[0])}>{t("Compare")}</a>{/if}
    <Prov {origin} title="{t(KIND_TITLES[row.kind] ?? row.kind)} {row.unit}" trace={() => trace(source, { type: "analysis", record: row })} />
  </li>
{/snippet}

<style>
  summary { cursor: pointer; font-weight: 600; }
</style>
