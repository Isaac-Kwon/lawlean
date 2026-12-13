<!-- SPDX-License-Identifier: Apache-2.0 -->
<script lang="ts">
  import {
    articleEgo, burdenRadius, forceLayout, lawEgo, loadBundle, loadBurden, loadImpact, radialLayout, REL_ORDER,
    type Burden, type EgoGraph, type EgoNode, type EgoRel, type ImpactRecord, type BundleArticle,
  } from "@lawlean/data/ego";
  import type { Article } from "@lawlean/data/contract";
  import type { LawMap } from "@lawlean/data/lawmap";
  import type { Source } from "@lawlean/data/source";
  import { articleOf, lawOf, unitLabel } from "@lawlean/data/uid";
  import Async from "../lib/Async.svelte";
  import { t } from "../lib/i18n.svelte";
  import { loadLawMap } from "../lib/lawmapCache";
  import { egoHref, lawHref, unitHref } from "../lib/router.svelte";

  let { source, uid }: { source: Source; uid: string } = $props();

  const article = $derived(articleOf(uid));
  const law = $derived(lawOf(uid));

  interface Inputs {
    map: LawMap | null;
    titles: Map<string, string>;
    burden: Burden | null;
    art: Article | null;
    impact: ImpactRecord | null;
    bundle: BundleArticle | null;
  }
  async function load(src: Source, id: string): Promise<Inputs> {
    const a = articleOf(id);
    const [map, all, burden] = await Promise.all([loadLawMap(src), src.listLaws(), loadBurden(src, lawOf(id))]);
    const titles = new Map(all.items.map((l) => [l.law_uid, l.title]));
    if (!a) return { map, titles, burden, art: null, impact: null, bundle: null };
    const [art, impact, bundle] = await Promise.all([src.article(a), loadImpact(src, a), loadBundle(src, a)]);
    return { map, titles, burden, art, impact, bundle };
  }
  const data = $derived(load(source, uid));

  let layoutName = $state<"radial" | "force">("radial");
  let depth = $state<1 | 2>(1);
  let showBurden = $state(true);

  const STEP = 120;

  function build(i: Inputs): { g: EgoGraph; r1: number } | null {
    const titleOf = (l: string) => i.titles.get(l) ?? i.map?.byUid.get(l)?.title ?? l;
    const g = article
      ? articleEgo({ uid: article, titleOf, cites: i.art?.cites ?? [], citedBy: i.art?.citedBy ?? [], impact: i.impact, bundle: i.bundle, burden: i.burden })
      : i.map ? lawEgo(i.map, law, { depth, burden: i.burden }) : null;
    if (!g) return null;
    const { r1 } = radialLayout(g, { step: STEP });
    if (layoutName === "force") forceLayout(g);
    return { g, r1 };
  }

  const bounds = (g: EgoGraph, r1: number, burdenR: number) => {
    let r = Math.max(r1 + 60, ...g.nodes.map((n) => Math.hypot(n.x, n.y) + n.r + 70));
    if (burdenR) r = Math.max(r, burdenR + 30);
    return r;
  };

  const RELS: Record<EgoRel, { name: string; dash: string; width: number; tone: string }> = {
    cites: { name: "Cites", dash: "", width: 1.4, tone: "text" },
    cited_by: { name: "Cited by", dash: "", width: 1.4, tone: "accent" },
    delegates: { name: "Delegates to", dash: "7 4", width: 1.8, tone: "deleg" },
    delegated_by: { name: "Delegated by", dash: "7 4", width: 1.8, tone: "deleg" },
    basis_of: { name: "Lower rule resting on it", dash: "", width: 2.6, tone: "accent" },
    basis_on: { name: "Rests on", dash: "", width: 2.6, tone: "text" },
    mutatis: { name: "Applied by 준용", dash: "2 3", width: 2, tone: "warn" },
    admrule: { name: "Administrative rule", dash: "7 3 2 3", width: 1.6, tone: "warn" },
    ordinance: { name: "Ordinance", dash: "7 3 2 3", width: 1.6, tone: "deleg" },
    body: { name: "Body", dash: "1 4", width: 1.6, tone: "muted" },
  };
  const TYPES: Record<string, string> = { law: "Law", article: "Article", admrule: "Administrative rule", ordinance: "Ordinance", body: "Body", more: "More", center: "Centre" };
  const label = (n: EgoNode) => (n.label.length > 16 ? n.label.slice(0, 15) + "…" : n.label);

  /** Polygon points of a node shape around (0, 0). */
  const shape = (n: EgoNode): string => {
    const r = n.r;
    if (n.type === "admrule") return `0,${-r * 1.25} ${r * 1.25},0 0,${r * 1.25} ${-r * 1.25},0`;
    if (n.type === "ordinance") return [0, 1, 2, 3, 4, 5].map((k) => `${(Math.cos((k * Math.PI) / 3) * r * 1.2).toFixed(1)},${(Math.sin((k * Math.PI) / 3) * r * 1.2).toFixed(1)}`).join(" ");
    if (n.type === "body") return `0,${-r * 1.2} ${r * 1.1},${r * 0.9} ${-r * 1.1},${r * 0.9}`;
    return "";
  };
  /** An edge from node to node, stopped at the edge of the shapes so that the arrow is seen. */
  function line(g: EgoGraph, e: { from: string; to: string }) {
    const a = g.nodes.find((n) => n.id === e.from)!, b = g.nodes.find((n) => n.id === e.to)!;
    const d = Math.hypot(b.x - a.x, b.y - a.y) || 1;
    const ux = (b.x - a.x) / d, uy = (b.y - a.y) / d;
    return { x1: a.x + ux * (a.r + 2), y1: a.y + uy * (a.r + 2), x2: b.x - ux * (b.r + 5), y2: b.y - uy * (b.r + 5) };
  }
  const href = (n: EgoNode) => (n.uid && n.type !== "center" ? egoHref(n.uid) : null);
  const usedRels = (g: EgoGraph) => REL_ORDER.filter((r) => g.edges.some((e) => e.rel === r));
</script>

<Async promise={data}>
  {#snippet children(inputs)}
    {@const built = build(inputs)}
    {#if !built}
      <div class="page" data-testid="ego-missing">
        <h1>{t("Network")}</h1>
        <p class="state">{inputs.map ? t("Not found") : t("This data set has no law map, so there is no network to draw for a law.")}: <code>{uid}</code></p>
      </div>
    {:else}
      {@const g = built.g}
      {@const R1 = built.r1}
      {@const burdenR = showBurden && g.burden ? burdenRadius(g.burden, R1, R1 + STEP * 2.6) : 0}
      {@const R = bounds(g, R1, burdenR)}
      {@const title = inputs.titles.get(law) ?? law}
      <div class="ego" data-testid="ego">
        <div class="head">
          <h1>{t("Network around")} {article ? `${title} ${unitLabel(article)}` : title}</h1>
          <p class="toolbar">
            <a href={article ? unitHref(article) : lawHref(law)}>{article ? t("Open article") : t("Open law")}</a>
            {#if article}<a href={egoHref(law)}>{t("Network of the law")}</a>{/if}
            <a href="#/map">{t("Law map")}</a>
            <span class="seg" role="group" aria-label={t("Layout")}>
              <button type="button" aria-pressed={layoutName === "radial"} onclick={() => (layoutName = "radial")}>{t("Radial")}</button>
              <button type="button" aria-pressed={layoutName === "force"} onclick={() => (layoutName = "force")}>{t("Force")}</button>
            </span>
            {#if !article}
              <span class="seg" role="group" aria-label={t("Depth")}>
                <button type="button" aria-pressed={depth === 1} onclick={() => (depth = 1)}>{t("Depth")} 1</button>
                <button type="button" aria-pressed={depth === 2} onclick={() => (depth = 2)}>{t("Depth")} 2</button>
              </span>
            {/if}
            <label><input type="checkbox" bind:checked={showBurden} /> {t("Reading burden")}</label>
          </p>
          <p class="muted small">
            {#if g.burden}
              <span data-testid="ego-burden">{t("Reading burden of the law")}: {g.burden.laws} {t("laws")}, {g.burden.articles} {t("articles")}, {t("depth")} {g.burden.depth}
                ({t("laws at distance 1, 2, 3")}: {g.burden.d1}, {g.burden.d2}, {g.burden.d3}). {t("Descriptive, not a finding: what the law depends on by following references, 준용, delegations and bases.")}</span>
            {:else}
              {t("The reading burden is not in this data set.")}
            {/if}
            {#if article && inputs.impact?.c}
              <span data-testid="ego-impact">{t("Articles reached by a change here, by distance")}: {Object.entries(inputs.impact.c).map(([d, v]) => `${d}: ${v.all}`).join(", ")}.</span>
            {/if}
            {#if g.omitted}{g.omitted} {t("neighbours are folded into +N nodes")}.{/if}
          </p>
        </div>
        <svg viewBox="{-R} {-R} {2 * R} {2 * R}" role="group" aria-label={t("Network")} data-testid="ego-graph" data-nodes={g.nodes.length} data-layout={layoutName}>
          <defs>
            {#each REL_ORDER as r (r)}
              <marker id="arrow-{r}" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="7" markerHeight="7" orient="auto-start-reverse">
                <path d="M0,0 L10,5 L0,10 z" class="fill-{RELS[r].tone}" />
              </marker>
            {/each}
          </defs>
          {#if layoutName === "radial"}
            <circle class="guide" r={R1} />
            {#if g.nodes.some((n) => n.ring === 2)}<circle class="guide" r={R1 + STEP} />{/if}
          {/if}
          {#if burdenR}
            <circle class="burden" r={burdenR} data-testid="ego-burden-circle" />
            <text class="burden-label" y={-burdenR - 6} text-anchor="middle">{t("Reading burden")}: {g.burden?.articles} {t("articles")}</text>
          {/if}
          {#each g.edges as e (e.from + e.to + e.rel)}
            {@const l = line(g, e)}
            <line {...l} class="edge tone-{RELS[e.rel].tone}" data-rel={e.rel} stroke-width={RELS[e.rel].width} stroke-dasharray={RELS[e.rel].dash || undefined} marker-end="url(#arrow-{e.rel})" />
          {/each}
          {#each g.nodes as n (n.id)}
            {@const to = href(n)}
            {#snippet body()}
              <g transform="translate({n.x} {n.y})" class="node {n.type}" data-id={n.id} data-type={n.type} data-rel={n.rel}>
                <title>{n.label}{n.sub ? ` · ${n.sub}` : ""} · {t(TYPES[n.type] ?? n.type)}</title>
                {#if n.type === "article"}
                  <rect x={-n.r} y={-n.r * 0.8} width={n.r * 2} height={n.r * 1.6} rx="3" />
                {:else if shape(n)}
                  <polygon points={shape(n)} />
                {:else}
                  <circle r={n.r} />
                  {#if n.type === "center"}<circle r={n.r + 5} class="ring" />{/if}
                {/if}
                <text y={n.r + 14} text-anchor="middle">{label(n)}</text>
                {#if n.sub && n.type !== "center"}<text y={n.r + 26} text-anchor="middle" class="sub">{n.sub.length > 16 ? n.sub.slice(0, 15) + "…" : n.sub}</text>{/if}
              </g>
            {/snippet}
            {#if to}<a href={to} aria-label="{n.label} ({t(TYPES[n.type] ?? n.type)})">{@render body()}</a>{:else}{@render body()}{/if}
          {/each}
        </svg>
        <section class="legend" data-testid="ego-legend">
          <h2>{t("Legend")}</h2>
          <p class="small muted">{t("Shape tells the kind of document, the line the relation. An arrow points the way the reference goes.")}</p>
          <ul class="plain">
            {#each usedRels(g) as r (r)}
              <li><svg width="40" height="10" aria-hidden="true"><line x1="1" y1="5" x2="39" y2="5" class="tone-{RELS[r].tone}" stroke-width={RELS[r].width} stroke-dasharray={RELS[r].dash || undefined} /></svg> {t(RELS[r].name)}</li>
            {/each}
          </ul>
        </section>
        <details open>
          <summary>{t("Table")} ({g.nodes.length - 1})</summary>
          <table data-testid="ego-table">
            <thead><tr><th>{t("Relation")}</th><th>{t("Kind")}</th><th>{t("Name")}</th><th class="num">{t("Count")}</th></tr></thead>
            <tbody>
              {#each [...g.nodes].filter((n) => n.type !== "center").sort((a, b) => REL_ORDER.indexOf(a.rel) - REL_ORDER.indexOf(b.rel) || b.weight - a.weight) as n (n.id)}
                <tr>
                  <td>{t(RELS[n.rel].name)}{n.ring === 2 ? ` (${t("depth")} 2)` : ""}</td>
                  <td>{t(TYPES[n.type] ?? n.type)}</td>
                  <td>{#if href(n)}<a href={href(n)}>{n.label}</a>{:else}{n.label}{/if} {#if n.sub}<span class="muted small">{n.sub}</span>{/if}</td>
                  <td class="num">{n.weight}</td>
                </tr>
              {/each}
            </tbody>
          </table>
        </details>
      </div>
    {/if}
  {/snippet}
</Async>

<style>
  .ego { max-width: 1100px; margin: 0 auto; padding: var(--sp-3) var(--sp-4) var(--sp-6); }
  .head h1 { margin: var(--sp-2) 0; font-size: var(--fs-lg); }
  .toolbar { display: flex; flex-wrap: wrap; gap: var(--sp-2) var(--sp-4); align-items: center; margin: var(--sp-2) 0; }
  svg[data-testid="ego-graph"] { display: block; width: 100%; max-height: 74vh; background: var(--bg); border: 1px solid var(--border); border-radius: var(--radius-lg); }
  :global(.tone-text) { stroke: var(--text); } :global(.tone-muted) { stroke: var(--muted); } :global(.tone-accent) { stroke: var(--accent); }
  :global(.tone-deleg) { stroke: var(--deleg); } :global(.tone-warn) { stroke: var(--warn); }
  :global(.fill-text) { fill: var(--text); } :global(.fill-muted) { fill: var(--muted); } :global(.fill-accent) { fill: var(--accent); }
  :global(.fill-deleg) { fill: var(--deleg); } :global(.fill-warn) { fill: var(--warn); }
  .guide { fill: none; stroke: var(--border); stroke-dasharray: 2 5; }
  .burden { fill: none; stroke: var(--warn); stroke-width: 1.6; stroke-dasharray: 10 6; }
  .burden-label { fill: var(--warn); font-size: 12px; paint-order: stroke; stroke: var(--bg); stroke-width: 4px; }
  .node circle, .node rect, .node polygon { fill: var(--surface); stroke: var(--text); stroke-width: 1.6; }
  .node.law circle, .node.law rect { stroke: var(--accent); }
  .node.article rect { fill: var(--slot); stroke: var(--accent); }
  .node.admrule polygon { stroke: var(--warn); }
  .node.ordinance polygon { stroke: var(--deleg); }
  .node.body polygon { stroke: var(--muted); }
  .node.more circle { stroke-dasharray: 3 3; stroke: var(--muted); }
  .node.center circle { fill: var(--accent); stroke: var(--accent); }
  .node.center circle.ring { fill: none; stroke: var(--accent); stroke-width: 1.4; }
  .node text { fill: var(--text); font-size: 12px; paint-order: stroke; stroke: var(--bg); stroke-width: 4px; stroke-linejoin: round; }
  .node text.sub { fill: var(--muted); font-size: 10.5px; }
  a:hover .node circle, a:hover .node rect, a:hover .node polygon, a:focus-visible .node circle, a:focus-visible .node rect, a:focus-visible .node polygon { stroke-width: 3; }
  .legend ul li { display: flex; gap: var(--sp-2); align-items: center; }
  details { margin-top: var(--sp-4); }
</style>
