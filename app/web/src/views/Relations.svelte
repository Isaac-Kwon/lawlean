<script lang="ts">
  import type { Source } from "@lawlean/data/source";
  import type { Relation } from "@lawlean/data/static";
  import Async from "../lib/Async.svelte";
  import { t } from "../lib/i18n.svelte";
  import { RULE, UNKNOWN } from "@lawlean/data/provenance";
  import { lawHref } from "../lib/router.svelte";
  import Prov from "../lib/Prov.svelte";

  let { source, law, title }: { source: Source; law: string; title: string } = $props();
  const TOP = 100;
  const data = $derived(source.relations(law));
  const name = (r: Relation) => r.title ?? r.law;
  const cut = (s: string) => (s.length > 16 ? s.slice(0, 15) + "…" : s);

  /** The most connected documents around this one. */
  function ring(cites: Relation[], citedBy: Relation[]) {
    const all = new Map<string, { r: Relation; total: number; out: boolean; in: boolean }>();
    for (const [list, side] of [[cites, "out"], [citedBy, "in"]] as const) {
      for (const r of list) {
        const node = all.get(r.law) ?? { r, total: 0, out: false, in: false };
        node.total += r.total;
        node[side] = true;
        all.set(r.law, node);
      }
    }
    const top = [...all.values()].sort((a, b) => b.total - a.total).slice(0, 24);
    return top.map((n, i) => {
      const angle = (i / top.length) * Math.PI * 2 - Math.PI / 2;
      const x = 410 + Math.cos(angle) * 240;
      const y = 220 + Math.sin(angle) * 180;
      const anchor = Math.cos(angle) > 0.05 ? "start" : Math.cos(angle) < -0.05 ? "end" : "middle";
      const tx = x + (anchor === "start" ? 8 : anchor === "end" ? -8 : 0);
      const ty = y + (anchor === "middle" ? (y > 220 ? 16 : -8) : 4);
      return { ...n, x, y, anchor, tx, ty };
    });
  }
</script>

<h3>
  {t("Related documents")}
  {#await source.provenance() then p}<Prov origin={p ? RULE : UNKNOWN} title={t("Related documents")} />{/await}
</h3>
<Async promise={data}>
  {#snippet children(r)}
    {#if r.cites.length || r.citedBy.length}
      <svg viewBox="0 0 820 440" role="group" aria-label={t("Related documents")} data-testid="relations-graph">
        {#each ring(r.cites, r.citedBy) as n (n.r.law)}
          <line x1="410" y1="220" x2={n.x} y2={n.y} class:in={!n.out} class:both={n.out && n.in} />
          {#if n.r.title}<a href={lawHref(n.r.law)}><text x={n.tx} y={n.ty} text-anchor={n.anchor}>{cut(name(n.r))}</text></a>
          {:else}<text x={n.tx} y={n.ty} text-anchor={n.anchor}>{cut(name(n.r))}</text>{/if}
          <circle cx={n.x} cy={n.y} r="4"><title>{name(n.r)} {n.total}</title></circle>
        {/each}
        <circle cx="410" cy="220" r="8" /><text x="410" y="244" text-anchor="middle">{cut(title)}</text>
      </svg>
      <p class="muted small">{t("Solid: cites. Dashed: cited by. Thick: both.")}</p>
    {/if}
    {#each [["rel-cites", "Cites", r.cites], ["rel-cited-by", "Cited by", r.citedBy]] as const as [id, heading, list] (id)}
      <h4>{t(heading)} <span class="muted">{list.length}</span></h4>
      {#if list.length}
        <table data-testid={id}>
          <tbody>
            {#each list.slice(0, TOP) as row (row.law)}
              <tr>
                <td>{#if row.title}<a href={lawHref(row.law)}>{row.title}</a>{:else}<code>{row.law}</code>{/if}</td>
                <td class="num">{row.total}</td>
                <td class="small muted">{Object.entries(row.kinds).map(([k, n]) => `${k} ${n}`).join(", ")}</td>
              </tr>
            {/each}
          </tbody>
        </table>
        {#if list.length > TOP}<p class="muted small">{t("Only the first rows are shown.")}</p>{/if}
      {:else}<p class="muted">{t("None")}</p>{/if}
    {/each}
  {/snippet}
</Async>

<style>
  svg { width: 100%; max-width: 820px; height: auto; }
  line { stroke: var(--muted); }
  line.in { stroke-dasharray: 4 3; }
  line.both { stroke-width: 2.5; }
  circle { fill: var(--accent); }
  text { fill: var(--text); font-size: 12px; }
</style>
