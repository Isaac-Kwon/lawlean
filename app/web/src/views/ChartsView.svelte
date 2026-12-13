<!-- SPDX-License-Identifier: Apache-2.0 -->
<script lang="ts">
  import {
    FORCES, heatBin, heatBins, niceTicks, parseRules, parseStyle, parseTrend, styleValue, TREND_METRICS,
    type Force, type StyleMode, type TrendPoint,
  } from "@lawlean/data/charts";
  import type { Source } from "@lawlean/data/source";
  import Async from "../lib/Async.svelte";
  import { t } from "../lib/i18n.svelte";

  let { source }: { source: Source } = $props();

  interface Inputs {
    trend: string | null;
    style: string | null;
    rules: string | null;
  }
  async function load(src: Source): Promise<Inputs> {
    const [trend, style, rules] = await Promise.all([
      src.analysisText("pa/complexity/trend_by_year.tsv"), src.analysisText("pa/style/law_metrics.style.tsv"), src.analysisText("pa/style/rule_counts.tsv"),
    ]);
    return { trend, style, rules };
  }
  const data = $derived(load(source));

  // ---- trend
  let metric = $state(TREND_METRICS[0]!.column);
  let trendTable = $state(false);
  let hoverYear = $state<number | null>(null);
  const def = $derived(TREND_METRICS.find((m) => m.column === metric)!);
  const W = 720, H = 320, L = 56, R = 120, T = 16, B = 38;
  const FORCE_NAME: Record<Force, string> = { in_force: "In force", not_yet_in_force: "Not yet in force" };
  const fmt = (v: number, digits: number) => (digits ? v.toFixed(digits) : String(Math.round(v)));

  // ---- style heatmap
  let mode = $state<StyleMode>("share");
  let withNotYet = $state(false);
  let showAll = $state(false);
  let styleTable = $state(false);
  const CELL_W = 46, CELL_H = 18, LEFT = 210, TOP = 46;
</script>

<Async promise={data}>
  {#snippet children(inputs)}
    <div class="charts" data-testid="charts">
      <h1>{t("Charts")}</h1>
      <p class="muted small">{t("Every chart has its data table. Counts come from the exported analysis tables; they describe the text and are not findings.")}</p>

      <!-- ---- complexity by year ------------------------------------------------------------------------------ -->
      <section class="card" data-testid="chart-trend">
        <h2>{t("Complexity by promulgation year")}</h2>
        {#if !inputs.trend}
          <p class="state">{t("This data set has no complexity table.")}</p>
        {:else}
          {@const series = parseTrend(inputs.trend, metric)}
          {@const all = FORCES.flatMap((f) => series[f])}
          {@const years = [...new Set(all.map((p) => p.year))].sort((a, b) => a - b)}
          {@const ticks = niceTicks(Math.min(...all.map((p) => p.value)), Math.max(...all.map((p) => p.value)))}
          {@const y0 = ticks[0]!}
          {@const y1 = ticks.at(-1)!}
          {@const xs = (yr: number) => L + (years.length > 1 ? ((yr - years[0]!) / (years.at(-1)! - years[0]!)) * (W - L - R) : (W - L - R) / 2)}
          {@const ys = (v: number) => T + (1 - (v - y0) / (y1 - y0 || 1)) * (H - T - B)}
          <p class="toolbar">
            <label>{t("Measure")}
              <select bind:value={metric} data-testid="trend-metric">
                {#each TREND_METRICS as m (m.column)}<option value={m.column}>{t(m.label)}</option>{/each}
              </select>
            </label>
            <span class="seg" role="group" aria-label={t("View")}>
              <button type="button" aria-pressed={!trendTable} onclick={() => (trendTable = false)}>{t("Chart")}</button>
              <button type="button" aria-pressed={trendTable} onclick={() => (trendTable = true)} data-testid="trend-table-toggle">{t("Table")}</button>
            </span>
          </p>
          {#if !trendTable}
            <ul class="legend" data-testid="trend-legend">
              {#each FORCES as f, k (f)}
                {#if series[f].length}
                  <li><svg width="30" height="10" aria-hidden="true"><line x1="1" y1="5" x2="29" y2="5" class="ln s{k}" stroke-width="2" /></svg> {t(FORCE_NAME[f])}</li>
                {/if}
              {/each}
            </ul>
            <div class="plot">
              <svg viewBox={`0 0 ${W} ${H}`} role="img" aria-label={t(def.label)} data-testid="trend-svg" data-points={all.length}>
                {#each ticks as v (v)}
                  <line class="grid" x1={L} x2={W - R} y1={ys(v)} y2={ys(v)} />
                  <text class="axis" x={L - 8} y={ys(v) + 4} text-anchor="end">{fmt(v, def.digits)}</text>
                {/each}
                {#each years as yr (yr)}
                  {#if years.length <= 12 || yr % 5 === 0}
                    <text class="axis" x={xs(yr)} y={H - B + 18} text-anchor="middle">{yr}</text>
                  {/if}
                {/each}
                {#each FORCES as f, k (f)}
                  {#if series[f].length}
                    <polyline class="ln s{k}" data-force={f} stroke-width="2" fill="none" points={series[f].map((p) => `${xs(p.year)},${ys(p.value)}`).join(" ")} />
                    {#each series[f] as p (p.year)}
                      <circle class="pt s{k}" data-force={f} data-year={p.year} cx={xs(p.year)} cy={ys(p.value)} r={hoverYear === p.year ? 6 : 4} />
                    {/each}
                    {@const last = series[f].at(-1)!}
                    <text class="end" x={xs(last.year) + 10} y={ys(last.value) + 4}>{t(FORCE_NAME[f])}</text>
                  {/if}
                {/each}
                {#if hoverYear !== null}<line class="cross" x1={xs(hoverYear)} x2={xs(hoverYear)} y1={T} y2={H - B} />{/if}
                {#each years as yr (yr)}
                  <!-- svelte-ignore a11y_no_noninteractive_tabindex, a11y_no_noninteractive_element_interactions -->
                  <rect class="hit" data-year={yr} x={xs(yr) - (W - L - R) / (2 * Math.max(years.length - 1, 1))} y={T} width={(W - L - R) / Math.max(years.length - 1, 1)} height={H - T - B}
                    tabindex="0" role="img" aria-label={`${yr}: ${FORCES.filter((f) => series[f].some((p) => p.year === yr)).map((f) => `${t(FORCE_NAME[f])} ${fmt(series[f].find((p) => p.year === yr)!.value, def.digits)}`).join(", ")}`}
                    onpointerenter={() => (hoverYear = yr)} onpointerleave={() => (hoverYear = null)} onfocus={() => (hoverYear = yr)} onblur={() => (hoverYear = null)} />
                {/each}
              </svg>
              {#if hoverYear !== null}
                <div class="tip" role="tooltip" data-testid="trend-tip" style:left="{(xs(hoverYear) / W) * 100}%">
                  <strong>{hoverYear}</strong>
                  {#each FORCES as f (f)}
                    {@const p = series[f].find((q: TrendPoint) => q.year === hoverYear)}
                    {#if p}<div>{t(FORCE_NAME[f])}: {fmt(p.value, def.digits)} <span class="muted">({p.laws} {t("laws")})</span></div>{/if}
                  {/each}
                </div>
              {/if}
            </div>
            <p class="muted small">{t("Laws are placed by promulgation year. Laws that are not yet in force are a separate line; they stay few.")}</p>
          {:else}
            <table data-testid="trend-table">
              <thead><tr><th>{t("Year")}</th>{#each FORCES as f (f)}<th class="num">{t(FORCE_NAME[f])}</th><th class="num">{t("laws")}</th>{/each}</tr></thead>
              <tbody>
                {#each years as yr (yr)}
                  <tr>
                    <td>{yr}</td>
                    {#each FORCES as f (f)}
                      {@const p = series[f].find((q: TrendPoint) => q.year === yr)}
                      <td class="num">{p ? fmt(p.value, def.digits) : "–"}</td><td class="num">{p ? p.laws : "–"}</td>
                    {/each}
                  </tr>
                {/each}
              </tbody>
            </table>
          {/if}
        {/if}
      </section>

      <!-- ---- style rules by ministry ------------------------------------------------------------------------- -->
      <section class="card" data-testid="chart-style">
        <h2>{t("Style rules by ministry")}</h2>
        {#if !inputs.style}
          <p class="state">{t("This data set has no style-rule table.")}</p>
        {:else}
          {@const parsed = parseStyle(inputs.style, withNotYet)}
          {@const rows = showAll ? parsed.rows : parsed.rows.slice(0, 30)}
          {@const names = inputs.rules ? new Map(parseRules(inputs.rules).map((r) => [r.id, r.label])) : new Map<string, string>()}
          {@const cuts = heatBins(rows.flatMap((r) => parsed.rules.map((k) => styleValue(r, k, mode))))}
          <p class="toolbar">
            <label>{t("Value")}
              <select bind:value={mode} data-testid="style-mode">
                <option value="share">{t("Share of the ministry's laws with a hit")}</option>
                <option value="per_law">{t("Hits per law")}</option>
              </select>
            </label>
            <label><input type="checkbox" bind:checked={withNotYet} /> {t("Include laws not yet in force")}</label>
            <label><input type="checkbox" bind:checked={showAll} /> {t("All ministries")}</label>
            <span class="seg" role="group" aria-label={t("View")}>
              <button type="button" aria-pressed={!styleTable} onclick={() => (styleTable = false)}>{t("Chart")}</button>
              <button type="button" aria-pressed={styleTable} onclick={() => (styleTable = true)} data-testid="style-table-toggle">{t("Table")}</button>
            </span>
            <span class="muted small">{rows.length} / {parsed.rows.length} {t("ministries")}</span>
          </p>
          <p class="note">{t("Hits are review candidates for drafting practice, not errors. Most rules are practice that has not been checked against the guidance.")}</p>
          {#if !styleTable}
            <ul class="legend" data-testid="style-legend">
              <li><span class="swatch"></span> 0</li>
              {#each [1, 2, 3, 4] as b (b)}
                <li><span class="swatch mseq-{b}"></span> {b === 1 ? `≤ ${fmt(cuts[1]!, 2)}` : b === 4 ? `> ${fmt(cuts[3]!, 2)}` : `≤ ${fmt(cuts[b]!, 2)}`}</li>
              {/each}
            </ul>
            <div class="scroll">
              <svg viewBox={`0 0 ${LEFT + parsed.rules.length * CELL_W + 8} ${TOP + rows.length * CELL_H + 8}`} width={LEFT + parsed.rules.length * CELL_W + 8}
                data-testid="style-heatmap" data-rows={rows.length} role="group" aria-label={t("Style rules by ministry")}>
                {#each parsed.rules as k, c (k)}
                  <text class="axis" x={LEFT + c * CELL_W + CELL_W / 2} y={TOP - 10} text-anchor="middle"><title>{names.get(k) ?? k}</title>{k}</text>
                {/each}
                {#each rows as r, i (r.ministry)}
                  <text class="axis row" x={LEFT - 8} y={TOP + i * CELL_H + CELL_H * 0.7} text-anchor="end"><title>{r.ministry}</title>{r.ministry.length > 16 ? r.ministry.slice(0, 15) + "…" : r.ministry} · {r.laws}</text>
                  {#each parsed.rules as k, c (k)}
                    {@const v = styleValue(r, k, mode)}
                    {@const b = heatBin(cuts, v)}
                    <!-- svelte-ignore a11y_no_noninteractive_tabindex -->
                    <g class="hc" data-ministry={r.ministry} data-rule={k} data-bin={b} tabindex="0" role="img" aria-label={`${r.ministry} ${k}: ${fmt(v, 2)}`}>
                      <rect class="h{b}" x={LEFT + c * CELL_W + 1} y={TOP + i * CELL_H + 1} width={CELL_W - 2} height={CELL_H - 2} />
                      <text class="v{b}" x={LEFT + c * CELL_W + CELL_W / 2} y={TOP + i * CELL_H + CELL_H * 0.7} text-anchor="middle">{v > 0 ? fmt(v, 2) : ""}</text>
                      <title>{r.ministry} · {k} {names.get(k) ?? ""}: {fmt(v, 2)}</title>
                    </g>
                  {/each}
                {/each}
              </svg>
            </div>
          {:else}
            <div class="scroll">
              <table data-testid="style-table">
                <thead><tr><th>{t("Ministry")}</th><th class="num">{t("laws")}</th>{#each parsed.rules as k (k)}<th class="num" title={names.get(k) ?? k}>{k}</th>{/each}</tr></thead>
                <tbody>
                  {#each rows as r (r.ministry)}
                    <tr><td>{r.ministry}</td><td class="num">{r.laws}</td>{#each parsed.rules as k (k)}<td class="num">{fmt(styleValue(r, k, mode), 2)}</td>{/each}</tr>
                  {/each}
                </tbody>
              </table>
            </div>
          {/if}
          <details>
            <summary>{t("Rules")}</summary>
            <ul class="plain">{#each parsed.rules as k (k)}<li><code>{k}</code> {names.get(k) ?? ""}</li>{/each}</ul>
          </details>
        {/if}
      </section>

      <!-- ---- penalty scatter: held ---------------------------------------------------------------------------- -->
      <section class="card held" data-testid="chart-penalty">
        <h2>{t("Penalties: prison years and fine amount")}</h2>
        <p class="state" data-testid="penalty-held">{t("This chart waits on review. The ratio-derived and provisional penalty outputs are not released, so there is no scatter yet.")}</p>
      </section>
    </div>
  {/snippet}
</Async>

<style>
  .charts { max-width: 960px; margin: 0 auto; padding: var(--sp-3) var(--sp-4) var(--sp-6); }
  h1 { font-size: var(--fs-lg); margin: var(--sp-2) 0; }
  h2 { font-size: var(--fs-md, 1.05rem); margin: 0 0 var(--sp-2); }
  .card { margin-top: var(--sp-4); padding: var(--sp-3) var(--sp-4); }
  .toolbar { display: flex; flex-wrap: wrap; gap: var(--sp-2) var(--sp-4); align-items: center; margin: var(--sp-2) 0; }
  .legend { display: flex; flex-wrap: wrap; gap: var(--sp-3); list-style: none; padding: 0; margin: var(--sp-2) 0; align-items: center; }
  .legend li { display: flex; gap: var(--sp-1); align-items: center; }
  .plot { position: relative; }
  .plot svg { display: block; width: 100%; background: var(--bg); border: 1px solid var(--border); border-radius: var(--radius-lg); }
  .grid { stroke: var(--border); stroke-width: 1; }
  .axis { fill: var(--muted); font-size: 11px; }
  .end { fill: var(--text); font-size: 12px; }
  .ln.s0, .pt.s0 { stroke: var(--viz-1); } .ln.s1, .pt.s1 { stroke: var(--viz-2); }
  .ln.s1 { stroke-dasharray: 7 4; }
  .pt { stroke-width: 2px; } .pt.s0 { fill: var(--viz-1); stroke: var(--bg); } .pt.s1 { fill: var(--viz-2); stroke: var(--bg); }
  .cross { stroke: var(--muted); stroke-dasharray: 2 3; }
  .hit { fill: transparent; } .hit:focus-visible { outline: 2px solid var(--accent); }
  .tip { position: absolute; top: 8px; transform: translateX(12px); background: var(--bar); color: var(--bar-text); padding: var(--sp-1) var(--sp-2); border-radius: var(--radius); font-size: var(--fs-sm); pointer-events: none; white-space: nowrap; }
  .note { border-left: 3px solid var(--warn); padding: var(--sp-1) var(--sp-3); background: var(--surface); }
  .scroll { overflow: auto; max-height: 70vh; border: 1px solid var(--border); border-radius: var(--radius-lg); background: var(--bg); }
  .scroll svg { display: block; }
  .row { fill: var(--text); }
  .swatch { display: inline-block; width: 28px; height: 14px; border: 1px solid var(--muted); }
  .swatch.mseq-1 { background: var(--mseq-1); } .swatch.mseq-2 { background: var(--mseq-2); } .swatch.mseq-3 { background: var(--mseq-3); } .swatch.mseq-4 { background: var(--mseq-4); }
  .hc rect.h0 { fill: var(--surface); } .hc rect.h1 { fill: var(--mseq-1); } .hc rect.h2 { fill: var(--mseq-2); } .hc rect.h3 { fill: var(--mseq-3); } .hc rect.h4 { fill: var(--mseq-4); }
  .hc text { font-size: 10px; } .hc text.v0 { fill: var(--text); }
  .hc text.v1 { fill: var(--mseq-ink-1); } .hc text.v2 { fill: var(--mseq-ink-2); } .hc text.v3 { fill: var(--mseq-ink-3); } .hc text.v4 { fill: var(--mseq-ink-4); }
  .hc:focus-visible rect, .hc:hover rect { stroke: var(--text); stroke-width: 1.5; }
  .held { border-style: dashed; padding: var(--sp-4); }
</style>
