<!-- SPDX-License-Identifier: Apache-2.0 -->
<script lang="ts">
  import type { LawMap, MapKind } from "@lawlean/data/lawmap";
  import type { Source } from "@lawlean/data/source";
  import {
    bodyRefs, bodyStar, delegationFlows, flowsFromLawTable, LEVELS, matrixBin, matrixPairs, ministryMatrix, parseBodies, sankey, shortMinistry, topCells,
    type BodyRow, type Level,
  } from "@lawlean/data/structure";
  import Async from "../lib/Async.svelte";
  import { t } from "../lib/i18n.svelte";
  import { loadLawMap } from "../lib/lawmapCache";
  import { egoHref, lawHref, structureHref } from "../lib/router.svelte";

  let { source, tab }: { source: Source; tab: "matrix" | "flow" | "bodies" } = $props();

  interface Inputs {
    map: LawMap | null;
    bodies: BodyRow[] | null;
    levels: string | null;
    precision: string;
    titles: Map<string, string>;
  }
  async function load(src: Source): Promise<Inputs> {
    const [map, bt, et, levels, manifest] = await Promise.all([loadLawMap(src), src.analysisText("pa/bodies/bodies.tsv"), src.analysisText("pa/bodies/body_edges.tsv"), src.analysisText("map/delegation_levels.by_law.tsv"), src.analysisText("manifest.json")]);
    let precision = "";
    try {
      precision = JSON.parse(manifest ?? "{}").families?.bodies?.precision_label?.text ?? "";
    } catch {
      // no label
    }
    const all = await src.listLaws();
    return { map, levels, precision, bodies: bt && et ? parseBodies(bt, et) : null, titles: new Map(all.items.map((l) => [l.law_uid, l.title])) };
  }
  const data = $derived(load(source));

  // ---- matrix
  let withDeleg = $state(false);
  let picked = $state<[number, number] | null>(null);
  const kinds = $derived<MapKind[]>(withDeleg ? ["ref", "deleg"] : ["ref"]);
  const short = (s: string, n: number) => (s.length > n ? s.slice(0, Math.max(n - 1, 1)) + "…" : s);
  const cellSize = (n: number) => (n <= 24 ? 30 : n <= 50 ? 18 : 12);

  // ---- flow
  let domain = $state<string>("");
  const LEVEL_NAME: Record<Level, string> = { statute: "Statute (법률)", decree: "Decree (대통령령)", rule: "Ministerial rule (부령)", admrule: "Administrative rule (행정규칙)", ordinance: "Ordinance (조례)" };

  // ---- bodies
  let query = $state("");
  let withGeneric = $state(false);
  let chosen = $state<string | null>(null);
  const bodyRows = (rows: BodyRow[]) =>
    rows.filter((b) => (withGeneric || !b.generic) && (!query || b.name.includes(query) || b.creatorTitle.includes(query)))
      .sort((a, b) => bodyRefs(b) - bodyRefs(a) || (a.name < b.name ? -1 : 1));
  const trim = (s: string, n = 14) => (s.length > n ? s.slice(0, n - 1) + "…" : s);
</script>

<Async promise={data}>
  {#snippet children(inputs)}
    <div class="structure" data-testid="structure">
      <h1>{t("Structure overview")}</h1>
      <p class="seg tabs" role="group" aria-label={t("Structure views")}>
        <a href={structureHref("matrix")} aria-current={tab === "matrix" ? "page" : undefined} data-testid="tab-matrix">{t("Ministry matrix")}</a>
        <a href={structureHref("flow")} aria-current={tab === "flow" ? "page" : undefined} data-testid="tab-flow">{t("Delegation flow")}</a>
        <a href={structureHref("bodies")} aria-current={tab === "bodies" ? "page" : undefined} data-testid="tab-bodies">{t("Bodies")}</a>
      </p>

      {#if tab === "matrix"}
        {#if !inputs.map}
          <p class="state">{t("This data set has no law map, so there is no matrix to draw.")}</p>
        {:else}
          {@const map = inputs.map}
          {@const m = ministryMatrix(map, kinds)}
          {@const n = m.groups.length}
          {@const cs = cellSize(n)}
          {@const left = 96}
          {@const top = 84}
          {@const strip = 14}
          <p class="muted small">{t("Rows cite, columns are cited. Each cell counts the pairs of laws between two ministries; ministries are ordered by domain.")}</p>
          <p class="toolbar">
            <label><input type="checkbox" bind:checked={withDeleg} /> {t("Count delegations too")}</label>
            <span class="muted small">{n} {t("ministries")}</span>
          </p>
          <div class="scroll">
            <svg data-testid="matrix" data-groups={n} data-cells={m.cells.size} width={left + n * cs + 10} height={top + n * cs + 10} role="group" aria-label={t("Ministry matrix")}>
              {#each m.groups as g, i (g.domain + g.name)}
                <text class="lbl" x={left - strip - 4} y={top + i * cs + cs * 0.5 + Math.min(11, cs - 1) * 0.35} text-anchor="end" font-size={Math.min(11, cs - 1)} data-axis="row"><title>{g.name}</title>{shortMinistry(g.name)}</text>
                <text class="lbl" transform={`translate(${left + i * cs + cs * 0.5 + Math.min(11, cs - 1) * 0.35},${top - strip - 4}) rotate(${cs < 20 ? -90 : -60})`} font-size={Math.min(11, cs - 1)} data-axis="col"><title>{g.name}</title>{shortMinistry(g.name)}</text>
              {/each}
              {#each map.domains as d, di (d.id)}
                {@const idx = m.groups.map((g, i) => (g.domain === d.id ? i : -1)).filter((i) => i >= 0)}
                {#if idx.length}
                  {@const a = idx[0]! * cs}
                  {@const len = idx.length * cs}
                  <line class="sep" x1={left - strip} x2={left + n * cs} y1={top + a} y2={top + a} />
                  <line class="sep" y1={top - strip} y2={top + n * cs} x1={left + a} x2={left + a} />
                  <rect class="strip s{di % 2}" data-domain={d.id} x={left - strip} y={top + a} width={strip} height={len}><title>{d.ko}</title></rect>
                  <rect class="strip s{di % 2}" x={left + a} y={top - strip} width={len} height={strip}><title>{d.ko}</title></rect>
                  {#if len >= 48}
                    <text class="dlbl" transform={`translate(${left - strip / 2 + 3.5},${top + a + len / 2}) rotate(-90)`} text-anchor="middle">{short(d.ko, Math.floor(len / 11))}</text>
                  {/if}
                {/if}
              {/each}
              <rect class="frame" x={left} y={top} width={n * cs} height={n * cs} />
              {#each [...m.cells.entries()] as [k, c] (k)}
                {@const i = Math.floor(k / n)}
                {@const j = k % n}
                <rect class="cell b{matrixBin(m, c.pairs)}" class:on={picked && picked[0] === i && picked[1] === j} x={left + j * cs + 1} y={top + i * cs + 1}
                  width={cs - 2} height={cs - 2} role="button" tabindex="0" data-i={i} data-j={j} data-pairs={c.pairs} data-bin={matrixBin(m, c.pairs)}
                  aria-label={`${m.groups[i]!.name} → ${m.groups[j]!.name}: ${c.pairs}`}
                  onclick={() => (picked = [i, j])} onkeydown={(e) => (e.key === "Enter" || e.key === " ") && (picked = [i, j])}>
                  <title>{m.groups[i]!.name} → {m.groups[j]!.name}: {c.pairs}</title>
                </rect>
              {/each}
            </svg>
          </div>
          <ul class="legend" data-testid="matrix-legend">
            {#each m.bins as lo, b (b)}
              <li><svg width="14" height="14" aria-hidden="true"><rect class="cell b{b}" x="1" y="1" width="12" height="12" /></svg> ≥ {lo}</li>
            {/each}
            <li class="muted small">{map.domains.map((d) => d.ko).join(" · ")}</li>
          </ul>
          <details open={n > 24}>
            <summary>{t("Heaviest ministry pairs")}</summary>
            <ol class="top" data-testid="matrix-top">
              {#each topCells(m) as c (c.i * n + c.j)}
                <li><button type="button" class="link" data-i={c.i} data-j={c.j} onclick={() => (picked = [c.i, c.j])}>{m.groups[c.i]!.name} → {m.groups[c.j]!.name}</button> <span class="muted small">{c.pairs}</span></li>
              {/each}
            </ol>
          </details>
          {#if picked}
            {@const pairs = matrixPairs(map, m, picked[0], picked[1], kinds)}
            <section class="card" data-testid="matrix-pairs">
              <h2 data-testid="pairs-title">{m.groups[picked[0]]!.name} → {m.groups[picked[1]]!.name} <span class="muted small">({pairs.length})</span></h2>
              <table>
                <thead><tr><th>{t("Citing law")}</th><th>{t("Cited law")}</th><th>{t("Kind")}</th><th>{t("Weight")}</th></tr></thead>
                <tbody>
                  {#each pairs.slice(0, 200) as e (e.src + e.dst + e.kind)}
                    <tr>
                      <td><a href={lawHref(e.src)}>{map.byUid.get(e.src)?.title ?? e.src}</a> <a class="muted small" href={egoHref(e.src)}>{t("Network")}</a></td>
                      <td><a href={lawHref(e.dst)}>{map.byUid.get(e.dst)?.title ?? e.dst}</a></td>
                      <td>{e.kind}</td>
                      <td>{e.weight}</td>
                    </tr>
                  {/each}
                </tbody>
              </table>
              {#if pairs.length > 200}<p class="muted small">{t("Showing the first 200 pairs.")}</p>{/if}
            </section>
          {:else}
            <p class="muted small" data-testid="matrix-hint">{t("Click a cell to list the law pairs behind it.")}</p>
          {/if}
        {/if}

      {:else if tab === "flow"}
        {#if !inputs.map}
          <p class="state">{t("This data set has no law map, so there is no delegation flow to draw.")}</p>
        {:else}
          {@const map = inputs.map}
          {@const lv0 = inputs.levels ? flowsFromLawTable(map, inputs.levels, domain || null) : null}
          {@const flows = lv0 ? lv0.flows : delegationFlows(map, domain || null)}
          {@const drawn = flows.filter((f) => f.from !== f.to)}
          {@const lv = LEVELS.filter((l) => drawn.some((f) => f.from === l || f.to === l))}
          {@const H = 260}
          {@const sk = sankey(lv.map((l) => ({ id: l, column: LEVELS.indexOf(l) })), drawn.map((f) => ({ from: f.from, to: f.to, value: f.value })), H)}
          {@const W = 900}
          {@const colX = (c: number) => 20 + c * 170}
          <p class="muted small">{t("Delegations from statute to decree, ministerial rule, administrative rule and ordinance. Each unit is a delegation clause.")}</p>
          <p class="toolbar">
            <label>{t("Domain")}
              <select bind:value={domain} data-testid="flow-domain">
                <option value="">{t("All domains")}</option>
                {#each map.domains as d (d.id)}<option value={d.id}>{d.ko}</option>{/each}
              </select>
            </label>
          </p>
          {#if !drawn.length}
            <p class="state" data-testid="flow-empty">{t("No delegation between levels in this selection.")}</p>
          {:else}
            <svg data-testid="sankey" data-links={sk.links.length} viewBox={`0 0 ${W} ${H + 50}`} class="sankey" data-source={lv0 ? "levels" : "edges"} role="img" aria-label={t("Delegation flow")}>
              {#each sk.links as l (l.from + l.to)}
                {@const x0 = colX(LEVELS.indexOf(l.from as Level)) + 14}
                {@const x1 = colX(LEVELS.indexOf(l.to as Level))}
                {@const mid = (x0 + x1) / 2}
                <path class="band" data-from={l.from} data-to={l.to} data-value={l.value}
                  d={`M${x0},${l.y0 + l.h / 2} C${mid},${l.y0 + l.h / 2} ${mid},${l.y1 + l.h / 2} ${x1},${l.y1 + l.h / 2}`}
                  stroke-width={Math.max(l.h, 1.5)}><title>{t(LEVEL_NAME[l.from as Level])} → {t(LEVEL_NAME[l.to as Level])}: {l.value}</title></path>
              {/each}
              {#each sk.nodes as nd (nd.id)}
                <rect class="nd" data-level={nd.id} data-value={nd.value} x={colX(nd.column)} y={nd.y} width="14" height={Math.max(nd.h, 2)} />
                <text class="lbl" x={colX(nd.column)} y={Math.max(nd.y - 6, 12)}>{t(LEVEL_NAME[nd.id as Level])} · {nd.value}</text>
              {/each}
              {#if !lv0}<text class="lbl muted" x="20" y={H + 36}>{t("Administrative rules and ordinances are not in the exported delegation counts yet.")}</text>{/if}
            </svg>
          {/if}
          <table data-testid="flow-table">
            <thead><tr><th>{t("Delegating level")}</th><th>{t("Receiving level")}</th><th>{t("Law pairs")}</th><th>{t("Delegation clauses")}</th></tr></thead>
            <tbody>
              {#each flows as f (f.from + f.to)}
                <tr><td>{t(LEVEL_NAME[f.from])}</td><td>{t(LEVEL_NAME[f.to])}</td><td>{f.pairs}</td><td>{f.value}</td></tr>
              {/each}
            </tbody>
          </table>
          <details>
            <summary>{t("Delegations by target level, per domain")}</summary>
            <table data-testid="domain-table">
              <thead><tr><th>{t("Domain")}</th>{#each LEVELS as l (l)}<th class="num">{t(LEVEL_NAME[l])}</th>{/each}</tr></thead>
              <tbody>
                {#each map.domains as d (d.id)}
                  {@const fl = inputs.levels ? flowsFromLawTable(map, inputs.levels, d.id).flows : delegationFlows(map, d.id)}
                  <tr data-domain={d.id}><td>{d.ko}</td>{#each LEVELS as l (l)}<td class="num">{fl.filter((f) => f.to === l).reduce((a, f) => a + f.value, 0)}</td>{/each}</tr>
                {/each}
              </tbody>
            </table>
          </details>
        {/if}

      {:else}
        {#if !inputs.bodies}
          <p class="state" data-testid="bodies-missing">{t("This data set has no registry of bodies.")}</p>
        {:else}
          {@const rows = bodyRows(inputs.bodies)}
          {@const pick = inputs.bodies.find((b) => b.id === chosen) ?? rows[0] ?? null}
          <p class="note" data-testid="bodies-note">
            {t("Registry of bodies named by 설치 and 둔다 patterns.")}
            {inputs.precision || t("No precision result is given for this registry.")}
            {t("Mostly generic names such as 위원회 are picked up wrongly. Rows are review candidates, not facts.")}
          </p>
          <p class="toolbar">
            <label>{t("Search")} <input type="search" bind:value={query} data-testid="bodies-query" /></label>
            <label><input type="checkbox" bind:checked={withGeneric} /> {t("Include generic names")}</label>
            <span class="muted small">{rows.length} / {inputs.bodies.length}</span>
          </p>
          <div class="bodies">
            <table data-testid="bodies-table">
              <thead><tr><th>{t("Body")}</th><th>{t("Created by")}</th><th>{t("Named in laws")}</th></tr></thead>
              <tbody>
                {#each rows.slice(0, 300) as b (b.id)}
                  <tr class:on={pick?.id === b.id} data-body={b.id}>
                    <td><button type="button" class="link" onclick={() => (chosen = b.id)}>{b.name}</button>{#if b.generic} <span class="muted small">({t("generic")})</span>{/if}</td>
                    <td>{b.creatorTitle}</td>
                    <td>{b.refs.size} ({bodyRefs(b)})</td>
                  </tr>
                {/each}
              </tbody>
            </table>
            {#if pick}
              {@const star = bodyStar(pick, (l) => inputs.titles.get(l) ?? inputs.map?.byUid.get(l)?.title ?? l)}
              <svg data-testid="body-graph" data-body={pick.id} data-nodes={star.nodes.length} viewBox="-330 -250 660 500" role="img" aria-label={pick.name}>
                {#each star.nodes.filter((x) => x.role !== "body") as nd (nd.id)}
                  <line class="spoke {nd.role}" x1="0" y1="0" x2={nd.x} y2={nd.y} stroke-width={nd.role === "referrer" ? Math.min(1 + nd.count, 5) : 2} />
                {/each}
                {#each star.nodes as nd (nd.id)}
                  {#if nd.uid}
                    <a href={egoHref(nd.uid)}>
                      <g class="node {nd.role}" data-id={nd.id} data-role={nd.role}>
                        <circle cx={nd.x} cy={nd.y} r={nd.r} />
                        <text x={nd.x} y={nd.y + nd.r + 13} text-anchor="middle">{trim(nd.label)}{nd.role === "referrer" && nd.count > 1 ? ` ×${nd.count}` : ""}</text>
                      </g>
                    </a>
                  {:else}
                    <g class="node {nd.role}" data-id={nd.id} data-role={nd.role}>
                      <circle cx={nd.x} cy={nd.y} r={nd.r} />
                      <text x={nd.x} y={nd.y + nd.r + 13} text-anchor="middle">{trim(nd.label, 12)}</text>
                    </g>
                  {/if}
                {/each}
              </svg>
            {/if}
          </div>
        {/if}
      {/if}
    </div>
  {/snippet}
</Async>

<style>
  .structure { max-width: 1100px; margin: 0 auto; padding: var(--sp-3) var(--sp-4) var(--sp-6); }
  h1 { font-size: var(--fs-lg); margin: var(--sp-2) 0; }
  .tabs a { padding: var(--sp-1) var(--sp-3); border: 1px solid var(--border); margin-left: -1px; text-decoration: none; color: var(--text); }
  .tabs a[aria-current="page"] { background: var(--accent); color: var(--bg); border-color: var(--accent); }
  .toolbar { display: flex; flex-wrap: wrap; gap: var(--sp-2) var(--sp-4); align-items: center; margin: var(--sp-2) 0; }
  .scroll { overflow: auto; max-height: 76vh; border: 1px solid var(--border); border-radius: var(--radius-lg); background: var(--bg); }
  .lbl { fill: var(--text); }
  .sep { stroke: var(--border); stroke-width: 1; }
  .strip { stroke: var(--border); } .strip.s0 { fill: var(--surface); } .strip.s1 { fill: var(--slot); }
  .dlbl { fill: var(--muted); font-size: 10px; }
  .frame { fill: none; stroke: var(--border); }
  .cell { stroke: var(--bg); stroke-width: 0.5; cursor: pointer; }
  .cell.on { stroke: var(--text); stroke-width: 2; }
  .cell:focus-visible { outline: 2px solid var(--accent); }
  .cell.b0 { fill: var(--map-0); } .cell.b1 { fill: var(--map-1); } .cell.b2 { fill: var(--map-2); }
  .cell.b3 { fill: var(--map-3); } .cell.b4 { fill: var(--map-4); }
  .legend { display: flex; flex-wrap: wrap; gap: var(--sp-3); list-style: none; padding: 0; margin: var(--sp-2) 0; align-items: center; }
  .legend li { display: flex; gap: var(--sp-1); align-items: center; }
  .card { margin-top: var(--sp-3); }
  .sankey { display: block; width: 100%; max-width: 760px; background: var(--bg); border: 1px solid var(--border); border-radius: var(--radius-lg); }
  .band { fill: none; stroke: var(--map-basis); stroke-opacity: 0.7; }
  .nd { fill: var(--map-1); }
  .note { border-left: 3px solid var(--warn); padding: var(--sp-1) var(--sp-3); color: var(--text); background: var(--surface); }
  .bodies { display: grid; grid-template-columns: minmax(280px, 1fr) minmax(320px, 1.2fr); gap: var(--sp-4); align-items: start; }
  .bodies > table { display: block; max-height: 70vh; overflow: auto; }
  tr.on td { background: var(--slot); }
  button.link { background: none; border: 0; padding: 0; color: var(--accent); cursor: pointer; text-decoration: underline; font: inherit; }
  svg[data-testid="body-graph"] { width: 100%; background: var(--bg); border: 1px solid var(--border); border-radius: var(--radius-lg); position: sticky; top: var(--sp-2); }
  .spoke { stroke: var(--muted); } .spoke.creator { stroke: var(--accent); }
  .node circle { fill: var(--surface); stroke: var(--text); stroke-width: 1.6; }
  .node.body circle { fill: var(--accent); stroke: var(--accent); }
  .node.creator circle { stroke: var(--accent); }
  .node.more circle { stroke-dasharray: 3 3; stroke: var(--muted); }
  .node text { fill: var(--text); font-size: 12px; paint-order: stroke; stroke: var(--bg); stroke-width: 4px; stroke-linejoin: round; }
  @media (max-width: 800px) { .bodies { grid-template-columns: 1fr; } }
</style>
