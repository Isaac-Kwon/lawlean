<!-- SPDX-License-Identifier: Apache-2.0 -->
<script lang="ts">
  import { onMount, untrack } from "svelte";
  import {
    binLabel, buildEdges, controlPoint, findingCount, fitView, hitEdge, KIND_INDEX, labelMode, layoutMap, lawKinds, pickEdges,
    searchLaws, visibleOf, type LawMap, type MapCell, type MapFilter,
  } from "@lawlean/data/lawmap";
  import { binMetric, binOf, binRange, foldMetric, formatMetric, METRICS, topLaws, type MetricDef } from "@lawlean/data/metrics";
  import type { Source } from "@lawlean/data/source";
  import { t } from "../lib/i18n.svelte";
  import { loadLawMap } from "../lib/lawmapCache";
  import { loadMetric } from "../lib/metricCache";
  import { mapUi } from "../lib/mapState.svelte";
  import { egoHref, lawHref } from "../lib/router.svelte";

  let { source }: { source: Source } = $props();

  // ---- data ---------------------------------------------------------------------------------------------------
  let map = $state.raw<LawMap | null>(null);
  let missing = $state(false);
  let error = $state("");
  onMount(() => {
    loadLawMap(source).then(
      (m) => (m ? (map = m) : (missing = true)),
      (e: Error) => (error = e.message),
    );
  });

  // ---- colour by metric (PV1) -----------------------------------------------------------------------------------
  let metricValues = $state.raw<Map<string, number> | null>(null);
  let metricState = $state<"none" | "loading" | "ready" | "missing">("none");
  const metricDef = $derived<MetricDef | null>(METRICS.find((m) => m.id === mapUi.metric) ?? null);
  $effect(() => {
    const def = metricDef;
    metricValues = null;
    if (!def) { metricState = "none"; return; }
    metricState = "loading";
    let live = true;
    loadMetric(source, def).then((v) => { if (live) { metricValues = v; metricState = v ? "ready" : "missing"; } }, () => { if (live) metricState = "missing"; });
    return () => { live = false; };
  });
  const binning = $derived(metricValues ? binMetric(metricValues, mapUi.scale) : null);
  /** Class of a law box: the step of its value on the scale, or none. */
  function metricClass(c: MapCell): string {
    if (binning && metricValues && c.type === "fold") {
      const f = foldMetric(c.members ?? [], metricValues, binning);
      return f.bin === null ? "mnone" : `m${mapUi.scale}-${f.bin}`;
    }
    if (!binning || !metricValues || c.type !== "law") return "";
    const v = metricValues.get(c.uid!);
    return v === undefined ? "mnone" : `m${mapUi.scale}-${binOf(binning, v)}`;
  }
  const metricNote = (uid: string) => (metricDef && metricValues?.has(uid) ? ` · ${t(metricDef.label)}: ${formatMetric(metricValues.get(uid)!, metricDef.digits)}` : metricDef && metricState === "ready" ? ` · ${t("no value")}` : "");

  // ---- layout -------------------------------------------------------------------------------------------------
  let vw = $state(1000);
  let vh = $state(600);
  const filter: MapFilter = $derived({ kinds: mapUi.kinds ? new Set(mapUi.kinds) : null, finding: mapUi.finding });
  const layout = $derived(map ? layoutMap(map, {
    width: Math.max(vw, 640), height: Math.max(vh, 360), minArea: 900, expanded: new Set(mapUi.expanded),
    visible: visibleOf(filter), source: mapUi.finding || null,
  }) : null);
  const set = $derived(map && layout ? buildEdges(map, layout) : null);
  const picked = $derived(map && set && layout ? pickEdges(map, set, layout, mapUi.sel) : new Uint32Array());
  const metricRows = $derived.by(() => {
    if (!metricValues || !layout) return [];
    const uids = new Set(layout.cellOf.keys());
    return topLaws(metricValues, 12, uids);
  });
  const withoutValue = $derived(metricValues && layout ? [...layout.cellOf.keys()].filter((u) => !metricValues!.has(u)).length : 0);
  const shownLaws = $derived(layout ? layout.cellOf.size : 0);
  const neighbours = $derived.by(() => {
    const ids = new Set<string>();
    if (!map || !set || !layout || mapUi.sel?.type !== "law") return ids;
    for (const k of picked) {
      const e = map.edges[set.index[k]!]!;
      ids.add(layout.cellOf.get(e.src)!);
      ids.add(layout.cellOf.get(e.dst)!);
    }
    return ids;
  });
  const kinds = $derived(map ? lawKinds(map) : []);
  const titleOf = (uid: string) => map?.byUid.get(uid)?.title ?? uid;
  const sources = $derived(map ? Object.entries(map.findingSources) : []);

  // ---- view: pan and zoom move the boxes by one CSS transform; the arcs are redrawn once the motion stops -----------
  let viewport: HTMLDivElement;
  let world: HTMLDivElement;
  let canvas: HTMLCanvasElement;
  let overlay: HTMLCanvasElement;
  let k = 1, tx = 0, ty = 0;
  let drawn = { k: 1, tx: 0, ty: 0 };
  let kShown = $state(1);
  let idle: ReturnType<typeof setTimeout> | undefined;
  let themeTick = $state(0);
  let drawCount = $state(0);
  let drawMs = $state(0);
  const K_MIN = 0.6, K_MAX = 60;

  function apply(): void {
    world.style.transform = `translate(${tx}px, ${ty}px) scale(${k})`;
    const r = k / drawn.k;
    canvas.style.transform = `translate(${tx - drawn.tx * r}px, ${ty - drawn.ty * r}px) scale(${r})`;
    overlay.getContext("2d")?.clearRect(0, 0, overlay.width, overlay.height);
    clearTimeout(idle);
    idle = setTimeout(settle, 120);
  }
  function settle(): void {
    draw();
    kShown = k;
    mapUi.view = { k, tx, ty };
  }
  function zoomAt(px: number, py: number, f: number): void {
    const nk = Math.min(Math.max(k * f, K_MIN), K_MAX);
    f = nk / k;
    tx = px - (px - tx) * f;
    ty = py - (py - ty) * f;
    k = nk;
    apply();
  }
  function zoomTo(r: { x: number; y: number; w: number; h: number }): void {
    const v = fitView(r, vw, vh, 48);
    k = Math.min(Math.max(v.k, K_MIN), 14);
    const c = { x: r.x + r.w / 2, y: r.y + r.h / 2 };
    tx = vw / 2 - c.x * k;
    ty = vh / 2 - c.y * k;
    apply();
  }
  function fit(): void {
    k = 1;
    tx = ty = 0;
    apply();
  }

  const css = (name: string) => getComputedStyle(document.documentElement).getPropertyValue(name).trim();

  function draw(): void {
    if (!canvas || !set || !map) return;
    const began = performance.now();
    const ctx = canvas.getContext("2d")!;
    const dpr = devicePixelRatio || 1;
    ctx.setTransform(1, 0, 0, 1, 0, 0);
    ctx.clearRect(0, 0, canvas.width, canvas.height);
    drawn = { k, tx, ty };
    canvas.style.transform = "";
    drawCount++;
    if (!mapUi.arcs || !picked.length) return;
    const ramp = [0, 1, 2, 3, 4].map((i) => css(`--map-${i}`));
    const colours = [...ramp, css("--map-basis"), css("--deleg")];
    const bucket = (e: number) => (set!.kind[e] === KIND_INDEX.basis ? 5 : set!.kind[e] === KIND_INDEX.deleg ? 6 : Math.min(set!.bin[e]!, 4));
    const buckets: number[][] = [[], [], [], [], [], [], []];
    const x0 = -tx / k, y0 = -ty / k, x1 = (vw - tx) / k, y1 = (vh - ty) / k;
    for (const e of picked) {
      const [cx, cy] = controlPoint(set.x1[e]!, set.y1[e]!, set.x2[e]!, set.y2[e]!);
      if (Math.max(set.x1[e]!, set.x2[e]!, cx) < x0 || Math.min(set.x1[e]!, set.x2[e]!, cx) > x1) continue;
      if (Math.max(set.y1[e]!, set.y2[e]!, cy) < y0 || Math.min(set.y1[e]!, set.y2[e]!, cy) > y1) continue;
      buckets[bucket(e)]!.push(e);
    }
    const selected = mapUi.sel !== null;
    const alpha = selected ? 0.8 : Math.min(0.5, Math.max(0.02, 0.9 * Math.pow(300 / Math.max(300, picked.length), 0.6)));
    ctx.setTransform(dpr * k, 0, 0, dpr * k, dpr * tx, dpr * ty);
    ctx.lineCap = "round";
    const arrows = picked.length <= 1500;
    buckets.forEach((list, b) => {
      if (!list.length) return;
      ctx.beginPath();
      for (const e of list) {
        const [cx, cy] = controlPoint(set.x1[e]!, set.y1[e]!, set.x2[e]!, set.y2[e]!);
        ctx.moveTo(set.x1[e]!, set.y1[e]!);
        ctx.quadraticCurveTo(cx, cy, set.x2[e]!, set.y2[e]!);
      }
      ctx.globalAlpha = alpha;
      ctx.strokeStyle = colours[b]!;
      ctx.lineWidth = (b === 5 ? 2 : selected ? 1.4 : 0.9) / k;
      ctx.setLineDash(b === 6 ? [6 / k, 4 / k] : []);
      ctx.stroke();
      if (!arrows) return;
      ctx.globalAlpha = Math.min(1, alpha + 0.3);
      ctx.fillStyle = colours[b]!;
      ctx.setLineDash([]);
      ctx.beginPath();
      for (const e of list) {
        const px = set.x1[e]!, py = set.y1[e]!, qx = set.x2[e]!, qy = set.y2[e]!;
        const [cx, cy] = controlPoint(px, py, qx, qy);
        const u = 0.9, v = 1 - u;
        const ax = v * v * px + 2 * u * v * cx + u * u * qx, ay = v * v * py + 2 * u * v * cy + u * u * qy;
        const dx = 2 * v * (cx - px) + 2 * u * (qx - cx), dy = 2 * v * (cy - py) + 2 * u * (qy - cy);
        const n = Math.hypot(dx, dy) || 1, ux = dx / n, uy = dy / n, s = 7 / k;
        ctx.moveTo(ax + ux * s, ay + uy * s);
        ctx.lineTo(ax - ux * s * 0.6 - uy * s * 0.6, ay - uy * s * 0.6 + ux * s * 0.6);
        ctx.lineTo(ax - ux * s * 0.6 + uy * s * 0.6, ay - uy * s * 0.6 - ux * s * 0.6);
        ctx.closePath();
      }
      ctx.fill();
    });
    ctx.globalAlpha = 1;
    drawMs = Math.round(performance.now() - began);
  }

  function drawHover(e: number): void {
    const ctx = overlay.getContext("2d")!;
    ctx.setTransform(1, 0, 0, 1, 0, 0);
    ctx.clearRect(0, 0, overlay.width, overlay.height);
    if (e < 0 || !set) return;
    const dpr = devicePixelRatio || 1;
    ctx.setTransform(dpr * k, 0, 0, dpr * k, dpr * tx, dpr * ty);
    const [cx, cy] = controlPoint(set.x1[e]!, set.y1[e]!, set.x2[e]!, set.y2[e]!);
    ctx.beginPath();
    ctx.moveTo(set.x1[e]!, set.y1[e]!);
    ctx.quadraticCurveTo(cx, cy, set.x2[e]!, set.y2[e]!);
    ctx.strokeStyle = css("--accent");
    ctx.lineWidth = 3 / k;
    ctx.stroke();
  }

  // Redraw when what is drawn changes (selection, filters, folds, theme, size).
  $effect(() => {
    void picked; void themeTick; void mapUi.arcs; void vw; void vh;
    if (canvas) untrack(settle);
  });
  $effect(() => {
    if (!canvas) return;
    const dpr = devicePixelRatio || 1;
    canvas.width = overlay.width = Math.round(vw * dpr);
    canvas.height = overlay.height = Math.round(vh * dpr);
    untrack(settle);
  });

  onMount(() => {
    if (mapUi.view) ({ k, tx, ty } = mapUi.view);
    const ro = new ResizeObserver(() => {
      vw = viewport.clientWidth;
      vh = viewport.clientHeight;
    });
    ro.observe(viewport);
    vw = viewport.clientWidth;
    vh = viewport.clientHeight;
    const bump = () => themeTick++;
    const mo = new MutationObserver(bump);
    mo.observe(document.documentElement, { attributes: true, attributeFilter: ["data-theme"] });
    const mq = matchMedia("(prefers-color-scheme: dark)");
    mq.addEventListener("change", bump);
    viewport.addEventListener("wheel", wheel, { passive: false });
    apply();
    return () => {
      ro.disconnect();
      mo.disconnect();
      mq.removeEventListener("change", bump);
      clearTimeout(idle);
    };
  });

  // ---- pointer ------------------------------------------------------------------------------------------------
  let down: { x: number; y: number; tx: number; ty: number; id: number } | null = null;
  let moved = false;
  let frame = 0;
  let tip = $state<{ x: number; y: number; text: string } | null>(null);

  function wheel(e: WheelEvent): void {
    e.preventDefault();
    const r = viewport.getBoundingClientRect();
    zoomAt(e.clientX - r.left, e.clientY - r.top, Math.exp(-e.deltaY * 0.0016));
  }
  function pdown(e: PointerEvent): void {
    if (e.button !== 0) return;
    down = { x: e.clientX, y: e.clientY, tx, ty, id: e.pointerId };
    moved = false;
  }
  function pmove(e: PointerEvent): void {
    if (down) {
      const dx = e.clientX - down.x, dy = e.clientY - down.y;
      if (!moved && Math.hypot(dx, dy) > 4) {
        moved = true;
        viewport.setPointerCapture(down.id);
        tip = null;
      }
      if (moved) {
        tx = down.tx + dx;
        ty = down.ty + dy;
        cancelAnimationFrame(frame);
        frame = requestAnimationFrame(apply);
      }
      return;
    }
    const { clientX, clientY, target } = e;
    cancelAnimationFrame(frame);
    frame = requestAnimationFrame(() => hover(clientX, clientY, target));
  }
  function pup(): void {
    down = null;
  }
  function hover(cx: number, cy: number, target: EventTarget | null): void {
    if (!map || !set || !layout) return;
    const r = viewport.getBoundingClientRect();
    const wx = (cx - r.left - tx) / k, wy = (cy - r.top - ty) / k;
    const e = mapUi.arcs ? hitEdge(set, picked, wx, wy, 5 / k) : -1;
    drawHover(e);
    if (e >= 0) {
      const edge = map.edges[set.index[e]!]!;
      const arrow = `${titleOf(edge.src)} → ${titleOf(edge.dst)}`;
      tip = { x: cx - r.left, y: cy - r.top, text: `${arrow} · ${t(KIND_NAMES[edge.kind])} ×${edge.weight}` };
      return;
    }
    const cell = cellOf(target);
    tip = cell ? { x: cx - r.left, y: cy - r.top, text: describe(cell) } : null;
  }
  const cellOf = (target: EventTarget | null): MapCell | null => {
    const id = (target as HTMLElement | null)?.closest?.("[data-cell]")?.getAttribute("data-cell");
    return id && layout ? (layout.byId.get(id) ?? null) : null;
  };
  /** How much of a box's label is shown at the current zoom (see labelMode); the review-candidate count counts to its length. */
  function labelOf(c: MapCell): { mode: "full" | "short" | "none" } {
    const text = c.label + (mapUi.emphasise && c.findings > 0 ? ` · ${c.findings}` : "");
    return { mode: labelMode({ type: c.type, w: c.w, h: c.h, label: text }, kShown) };
  }
  function describe(c: MapCell): string {
    if (c.type === "fold") {
      const f = binning && metricValues ? foldMetric(c.members ?? [], metricValues, binning) : null;
      const m = f && metricDef ? ` · ${c.count} ${t("laws")}, ${f.without} ${t("without value")} · ${t("median bin")} ${f.bin === null ? "–" : f.bin + 1}/5` : "";
      return `${c.label} ${t("laws, click to open")}${m}`;
    }
    if (c.type === "law") {
      const n = map!.byUid.get(c.uid!)!;
      const f = findingCount(n, mapUi.finding || null);
      return `${n.title} · ${n.kind} · ${t("cited by")} ${n.in_degree}${f ? ` · ${f} ${t("review candidates")}` : ""}${metricNote(c.uid!)}`;
    }
    return `${c.label} · ${c.count} ${t("laws")}${c.findings ? ` · ${c.findings} ${t("review candidates")}` : ""}`;
  }
  function click(e: MouseEvent): void {
    if (moved) {
      moved = false;
      return;
    }
    const c = cellOf(e.target);
    if (!c) {
      mapUi.sel = null;
      return;
    }
    if (c.type === "fold") {
      mapUi.expanded = [...mapUi.expanded, c.id];
      zoomTo(c);
    } else if (c.type === "law") {
      if (mapUi.sel?.type === "law" && mapUi.sel.uid === c.uid) location.hash = lawHref(c.uid!);
      else mapUi.sel = { type: "law", uid: c.uid! };
    } else {
      mapUi.sel = mapUi.sel?.type === "cluster" && mapUi.sel.id === c.id ? null : { type: "cluster", id: c.id };
    }
  }
  function key(e: KeyboardEvent): void {
    const step = 60;
    if (e.key === "+" || e.key === "=") zoomAt(vw / 2, vh / 2, 1.4);
    else if (e.key === "-") zoomAt(vw / 2, vh / 2, 1 / 1.4);
    else if (e.key === "0") fit();
    else if (e.key === "Escape") mapUi.sel = null;
    else if (e.key === "ArrowLeft") { tx += step; apply(); }
    else if (e.key === "ArrowRight") { tx -= step; apply(); }
    else if (e.key === "ArrowUp") { ty += step; apply(); }
    else if (e.key === "ArrowDown") { ty -= step; apply(); }
    else return;
    e.preventDefault();
  }

  // ---- controls -----------------------------------------------------------------------------------------------
  const KIND_NAMES = { ref: "Reference", basis: "Basis", deleg: "Delegation" } as const;
  let query = $state(mapUi.q);
  const results = $derived(map && query.trim() ? searchLaws(map, query, 8) : []);
  function focusLaw(uid: string): void {
    if (!map || !layout) return;
    if (!layout.cellOf.has(uid)) {
      mapUi.kinds = null;
      mapUi.finding = null;
    }
    let cell = layout!.byId.get(layout!.cellOf.get(uid) ?? "");
    if (cell?.type === "fold") {
      mapUi.expanded = [...mapUi.expanded, cell.id];
      cell = layout!.byId.get(layout!.cellOf.get(uid) ?? "");
    }
    mapUi.sel = { type: "law", uid };
    mapUi.mode = "map";
    query = "";
    mapUi.q = "";
    if (cell) zoomTo(cell);
  }
  function toggleKind(kind: string, on: boolean): void {
    const now = new Set(mapUi.kinds ?? kinds.map(([n]) => n));
    if (on) now.add(kind);
    else now.delete(kind);
    mapUi.kinds = now.size === kinds.length ? null : [...now];
  }
  const sel = $derived(mapUi.sel);
  const selLaw = $derived(sel?.type === "law" && map ? (map.byUid.get(sel.uid) ?? null) : null);
  const selCell = $derived(sel?.type === "cluster" && layout ? (layout.byId.get(sel.id) ?? null) : null);
  let rows = $state(100);
  const lawRows = $derived(map && layout ? map.nodes.filter((n) => layout.cellOf.has(n.uid)).sort((a, b) => b.in_degree - a.in_degree || (a.uid < b.uid ? -1 : 1)) : []);
  const edgeRows = $derived(map && set ? [...picked].map((i) => ({ i, e: map!.edges[set.index[i]!]! })).sort((a, b) => b.e.weight - a.e.weight).slice(0, rows) : []);
  const bins = $derived(map ? map.bins.map((_, i) => ({ i, label: binLabel(map!.bins, i), n: map!.binCounts[i] ?? 0 })) : []);
</script>

<div class="map" data-testid="map">
  <div class="toolbar">
    <h1>{t("Law map")}</h1>
    {#if map}
      <div class="seg" role="group" aria-label={t("View")}>
        <button type="button" aria-pressed={mapUi.mode === "map"} onclick={() => (mapUi.mode = "map")}>{t("Map")}</button>
        <button type="button" aria-pressed={mapUi.mode === "table"} onclick={() => (mapUi.mode = "table")}>{t("Table")}</button>
      </div>
      <div class="finder">
        <input type="search" bind:value={query} oninput={() => (mapUi.q = query)} aria-label={t("Search laws on the map")} placeholder={t("Search laws on the map")} />
        {#if results.length}
          <ul class="results" role="listbox" aria-label={t("Search results")}>
            {#each results as n (n.uid)}
              <li><button type="button" role="option" aria-selected="false" onclick={() => focusLaw(n.uid)}>{n.title} <span class="muted small">{n.kind}</span></button></li>
            {/each}
          </ul>
        {/if}
      </div>
      <details class="filters">
        <summary>{t("Filters")}</summary>
        <fieldset>
          <legend>{t("Law kinds")}</legend>
          {#each kinds.slice(0, 8) as [kind, n] (kind)}
            <label><input type="checkbox" checked={!mapUi.kinds || mapUi.kinds.includes(kind)} onchange={(e) => toggleKind(kind, e.currentTarget.checked)} /> {kind} <span class="muted small">{n}</span></label>
          {/each}
        </fieldset>
        <label>{t("Review candidates from")}
          <select value={mapUi.finding ?? "-"} onchange={(e) => (mapUi.finding = e.currentTarget.value === "-" ? null : e.currentTarget.value)}>
            <option value="-">{t("All laws")}</option>
            <option value="">{t("Any source")}</option>
            {#each sources as [name, s] (name)}<option value={name}>{s.what}</option>{/each}
          </select>
        </label>
      </details>
      <label>{t("Colour by")}
        <select bind:value={mapUi.metric} data-testid="metric-select">
          <option value={null}>{t("No metric")}</option>
          {#each METRICS as m (m.id)}<option value={m.id}>{t(m.label)}</option>{/each}
        </select>
      </label>
      {#if mapUi.metric}
        <span class="seg" role="group" aria-label={t("Scale")}>
          <button type="button" aria-pressed={mapUi.scale === "seq"} onclick={() => (mapUi.scale = "seq")}>{t("Sequential")}</button>
          <button type="button" aria-pressed={mapUi.scale === "div"} onclick={() => (mapUi.scale = "div")}>{t("Diverging")}</button>
        </span>
      {/if}
      <label><input type="checkbox" bind:checked={mapUi.emphasise} /> {t("Emphasise review candidates")}</label>
      <label><input type="checkbox" bind:checked={mapUi.arcs} /> {t("Arcs")}</label>
      {#if mapUi.expanded.length}<button type="button" onclick={() => (mapUi.expanded = [])}>{t("Fold all")}</button>{/if}
      <span class="muted small" data-testid="map-count">{shownLaws} {t("laws")} · {picked.length} {t("arcs")}</span>
    {/if}
  </div>

  {#if error}
    <p class="state error" role="alert">{error}</p>
  {:else if missing}
    <p class="state" data-testid="map-missing">{t("This data set has no law map.")}</p>
  {:else if !map}
    <p class="muted page" role="status">{t("Loading…")}</p>
  {/if}

  <div class="body" hidden={!map || mapUi.mode !== "map"}>
    <!-- svelte-ignore a11y_no_noninteractive_element_interactions, a11y_no_noninteractive_tabindex -->
    <div
      class="viewport" bind:this={viewport} role="application" tabindex="0" aria-label={t("Law map")}
      data-testid="map-viewport" data-edges={picked.length} data-draws={drawCount} data-draw-ms={drawMs} data-zoom={kShown.toFixed(2)}
      onpointerdown={pdown} onpointermove={pmove} onpointerup={pup} onpointercancel={pup} onpointerleave={() => { tip = null; drawHover(-1); }}
      onclick={click} onkeydown={key}
    >
      <div class="world" bind:this={world} style:width="{Math.max(vw, 640)}px" style:height="{Math.max(vh, 360)}px">
        {#if layout}
          {#each layout.cells as c (c.id)}
            <div
              class="cell {c.type} {metricClass(c)}" data-cell={c.id} data-type={c.type} data-count={c.count}
              class:selected={(sel?.type === "law" && sel.uid === c.uid) || (sel?.type === "cluster" && sel.id === c.id)}
              class:near={neighbours.has(c.id)}
              class:find={mapUi.emphasise && c.findings > 0 && (c.type === "law" || c.type === "fold")}
              class:pending={c.type === "law" && map?.byUid.get(c.uid!)?.pending}
              style:left="{c.x}px" style:top="{c.y}px" style:width="{c.w}px" style:height="{c.h}px"
            >
              {#if labelOf(c).mode !== "none"}
                <span class="lab">{labelOf(c).mode === "short" ? c.label.replace(/^\+/, "") : c.label}{#if labelOf(c).mode === "full" && mapUi.emphasise && c.findings > 0}<b> · {c.findings}</b>{/if}</span>
              {/if}
            </div>
          {/each}
        {/if}
      </div>
      <canvas bind:this={canvas} class="arcs" aria-hidden="true"></canvas>
      <canvas bind:this={overlay} class="arcs" aria-hidden="true"></canvas>
      {#if tip}<div class="tip" role="tooltip" style:left="{tip.x + 12}px" style:top="{tip.y + 14}px" data-testid="map-tip">{tip.text}</div>{/if}
      <div class="zoom">
        <button type="button" aria-label={t("Zoom in")} onclick={(e) => { e.stopPropagation(); zoomAt(vw / 2, vh / 2, 1.5); }}>+</button>
        <button type="button" aria-label={t("Zoom out")} onclick={(e) => { e.stopPropagation(); zoomAt(vw / 2, vh / 2, 1 / 1.5); }}>−</button>
        <button type="button" aria-label={t("Fit")} onclick={(e) => { e.stopPropagation(); fit(); }}>⤢</button>
      </div>
    </div>
    <aside aria-label={t("Legend and selection")}>
      {#if selLaw}
        <section data-testid="map-selection">
          <h2>{selLaw.title}</h2>
          <p class="muted small">{selLaw.kind} · {selLaw.domain} / {selLaw.group}{selLaw.effective ? ` · ${selLaw.effective}` : ""}{selLaw.pending ? ` · ${t("not yet in force")}` : ""}</p>
          <p>{t("Cited by")} {selLaw.in_degree} {t("laws")} · {picked.length} {t("arcs")}</p>
          {#each Object.entries(selLaw.findings) as [name, f] (name)}<p class="small">{map?.findingSources[name]?.what ?? name}: {f.total}</p>{/each}
          <p class="toolbar">
            <a href={lawHref(selLaw.uid)}>{t("Open law")}</a>
            <a href={egoHref(selLaw.uid)} data-testid="map-ego">{t("Network around this law")}</a>
            <button type="button" onclick={() => (mapUi.sel = null)}>{t("Clear selection")}</button>
          </p>
        </section>
      {:else if selCell}
        <section data-testid="map-selection">
          <h2>{selCell.label}</h2>
          <p class="muted small">{selCell.type === "domain" ? t("Domain") : t("Group")} · {selCell.count} {t("laws")}</p>
          <p>{picked.length} {t("arcs into and out of this cluster")}</p>
          <p class="toolbar"><button type="button" onclick={() => (mapUi.sel = null)}>{t("Clear selection")}</button></p>
        </section>
      {/if}
      {#if metricDef}
        <section data-testid="metric-legend" data-metric={metricDef.id} data-scale={mapUi.scale}>
          <h2>{t(metricDef.label)}</h2>
          {#if metricState === "loading"}
            <p class="muted small" role="status">{t("Loading…")}</p>
          {:else if metricState === "missing"}
            <p class="state" data-testid="metric-missing">{t("This data set has no table for this metric.")}</p>
          {:else if binning}
            <p class="small muted">{mapUi.scale === "seq" ? t("Five bins with about as many laws each, listed from the lowest value to the highest.") : `${t("Two bins below and two above the middle bin; the median is")} ${formatMetric(binning.median, metricDef.digits)}.`}</p>
            <ul class="plain">
              {#each [0, 1, 2, 3, 4] as i (i)}
                {#if binning.counts[i]}
                  <li data-bin={i}><span class="swatch m{mapUi.scale}-{i}"></span> {binRange(binning, i, metricDef.digits)} <span class="muted small">({binning.counts[i]})</span></li>
                {/if}
              {/each}
              <li><span class="swatch"></span> {t("no value")} <span class="muted small">({withoutValue})</span></li>
            </ul>
            <h3>{t("Highest values")}</h3>
            <ol class="rank" data-testid="metric-rank">
              {#each metricRows as [uid, v] (uid)}
                <li><button type="button" class="link" onclick={() => focusLaw(uid)}>{titleOf(uid)}</button> <span class="muted small">{formatMetric(v, metricDef.digits)}</span></li>
              {/each}
            </ol>
          {/if}
        </section>
      {/if}
      <section data-testid="map-legend">
        <h2>{t("Legend")}</h2>
        <p class="small muted">{t("An arc runs from the law that refers to the law referred to; the arrow and the bend to the right of its direction show which way.")}</p>
        <p class="small"><strong>{t("Reference: colour by how many laws cite the law referred to")}</strong></p>
        <ul class="plain">
          {#each bins as b (b.i)}
            <li><svg width="34" height="10" aria-hidden="true"><line x1="1" y1="5" x2="33" y2="5" class="sw{Math.min(b.i, 4)}" stroke-width="2" /></svg> {b.label} {t("laws")} <span class="muted small">({b.n})</span></li>
          {/each}
          <li><svg width="34" height="10" aria-hidden="true"><line x1="1" y1="5" x2="33" y2="5" class="swbasis" stroke-width="3.5" /></svg> {t("Basis: a subordinate law rests on its parent")}</li>
          <li><svg width="34" height="10" aria-hidden="true"><line x1="1" y1="5" x2="33" y2="5" class="swdeleg" stroke-width="2" stroke-dasharray="6 4" /></svg> {t("Delegation to a subordinate law")}</li>
          <li><span class="swatch fold">+N</span> {t("Laws too small for a box; click to open")}</li>
          <li><span class="swatch find"></span> {t("Review candidates (when emphasised)")}</li>
          <li><span class="swatch pending"></span> {t("Not yet in force")}</li>
        </ul>
        <p class="small muted">{t("Boxes: domain, group, law; size follows the number of articles. Click a law to keep its arcs, click it again to open it. Click an empty part of a box to keep the arcs into and out of that cluster.")}</p>
      </section>
    </aside>
  </div>

  {#if map && mapUi.mode === "table"}
    <div class="tables" data-testid="map-table">
      <h2>{t("Laws")} <span class="muted small">{lawRows.length}</span></h2>
      <table>
        <thead><tr><th>{t("Law")}</th><th>{t("Kind")}</th><th>{t("Domain")}</th><th>{t("Group")}</th><th class="num">{t("Cited by")}</th><th class="num">{t("Bin")}</th><th class="num">{t("Review candidates")}</th></tr></thead>
        <tbody>
          {#each lawRows.slice(0, rows) as n (n.uid)}
            <tr class:picked={sel?.type === "law" && sel.uid === n.uid}>
              <td><a href={lawHref(n.uid)}>{n.title}</a> <button type="button" class="link" onclick={() => focusLaw(n.uid)}>{t("Show on map")}</button></td>
              <td>{n.kind}</td><td>{n.domain}</td><td>{n.group}</td>
              <td class="num">{n.in_degree}</td><td class="num">{binLabel(map.bins, n.in_bin)}</td><td class="num">{findingCount(n, mapUi.finding || null)}</td>
            </tr>
          {/each}
        </tbody>
      </table>
      <h2>{t("Arcs")} <span class="muted small">{picked.length}</span></h2>
      <table>
        <thead><tr><th>{t("From")}</th><th>{t("To")}</th><th>{t("Kind")}</th><th class="num">{t("Count")}</th></tr></thead>
        <tbody>
          {#each edgeRows as { i, e } (i)}
            <tr><td><a href={lawHref(e.src)}>{titleOf(e.src)}</a></td><td><a href={lawHref(e.dst)}>{titleOf(e.dst)}</a></td><td>{t(KIND_NAMES[e.kind])}</td><td class="num">{e.weight}</td></tr>
          {/each}
        </tbody>
      </table>
      {#if rows < Math.max(lawRows.length, picked.length)}<p><button type="button" onclick={() => (rows += 200)}>{t("Show more")}</button></p>{/if}
    </div>
  {/if}
</div>

<style>
  .map { display: flex; flex-direction: column; height: 100%; min-height: 0; padding: 0 var(--sp-3) var(--sp-3); }
  .toolbar { display: flex; flex-wrap: wrap; gap: var(--sp-2) var(--sp-3); align-items: center; margin: var(--sp-2) 0; }
  .toolbar h1 { margin: 0 var(--sp-3) 0 0; font-size: var(--fs-lg); }
  .body { flex: 1; min-height: 0; display: grid; grid-template-columns: minmax(0, 1fr) 300px; gap: var(--sp-3); }
  .body[hidden] { display: none; }
  .viewport {
    position: relative; overflow: hidden; border: 1px solid var(--border); border-radius: var(--radius-lg);
    background: var(--bg); touch-action: none; cursor: grab; min-height: 320px;
  }
  .viewport:active { cursor: grabbing; }
  .world, canvas.arcs { position: absolute; left: 0; top: 0; transform-origin: 0 0; }
  canvas.arcs { pointer-events: none; width: 100%; height: 100%; }
  .cell { position: absolute; box-sizing: border-box; overflow: hidden; border: 1px solid var(--border); font-size: 11px; line-height: 1.25; }
  .cell.domain { background: var(--surface); border-color: var(--muted); }
  .cell.group { background: var(--bg); border-color: var(--border); }
  .cell.law { background: var(--surface); border-color: var(--muted); cursor: pointer; }
  .cell.law:hover, .cell.fold:hover { background: var(--slot); }
  .cell.fold { background: var(--bg); border-style: dashed; border-color: var(--muted); cursor: zoom-in; }
  .cell.find { background: var(--mark); border: 2px solid var(--warn); }
  .cell.pending { border-style: dotted; }
  .cell.near { outline: 2px solid var(--accent); outline-offset: -2px; }
  .cell.selected { outline: 3px solid var(--accent); outline-offset: -3px; z-index: 2; }
  .lab { display: block; padding: 1px 3px; color: var(--text); overflow: hidden; text-overflow: ellipsis; white-space: nowrap; pointer-events: none; }
  .cell.domain > .lab { font-weight: 700; }
  .cell.law > .lab { white-space: normal; word-break: keep-all; display: -webkit-box; -webkit-line-clamp: 3; line-clamp: 3; -webkit-box-orient: vertical; }
  .lab b { color: var(--warn); font-weight: 700; }
  .tip {
    position: absolute; z-index: 5; max-width: 26rem; pointer-events: none; background: var(--bar); color: var(--bar-text);
    padding: 3px var(--sp-2); border-radius: var(--radius); font-size: var(--fs-sm); box-shadow: 0 1px 4px #0006;
  }
  .zoom { position: absolute; right: var(--sp-2); bottom: var(--sp-2); display: flex; flex-direction: column; gap: 2px; z-index: 4; }
  .zoom button { width: 30px; padding: 0; }
  aside { overflow: auto; min-height: 0; }
  aside h2 { font-size: var(--fs); margin: var(--sp-2) 0; }
  aside section { border-bottom: 1px solid var(--border); padding-bottom: var(--sp-2); margin-bottom: var(--sp-2); }
  aside li { display: flex; gap: var(--sp-2); align-items: center; padding: 2px 0; }
  aside svg { flex: none; }
  .sw0 { stroke: var(--map-0); } .sw1 { stroke: var(--map-1); } .sw2 { stroke: var(--map-2); } .sw3 { stroke: var(--map-3); } .sw4 { stroke: var(--map-4); }
  .swbasis { stroke: var(--map-basis); } .swdeleg { stroke: var(--deleg); }
  .rank { margin: 0; padding-left: var(--sp-4); } .rank li { margin: 2px 0; }
  .cell.law.mseq-0, .cell.fold.mseq-0, .swatch.mseq-0 { background: var(--mseq-0); } .cell.law.mseq-0 .lab { color: var(--mseq-ink-0); } .cell.fold.mseq-0 .lab { color: var(--mseq-ink-0); }
  .cell.law.mdiv-0, .cell.fold.mdiv-0, .swatch.mdiv-0 { background: var(--mdiv-0); } .cell.law.mdiv-0 .lab { color: var(--mdiv-ink-0); } .cell.fold.mdiv-0 .lab { color: var(--mdiv-ink-0); }
  .cell.law.mseq-1, .cell.fold.mseq-1, .swatch.mseq-1 { background: var(--mseq-1); } .cell.law.mseq-1 .lab { color: var(--mseq-ink-1); } .cell.fold.mseq-1 .lab { color: var(--mseq-ink-1); }
  .cell.law.mdiv-1, .cell.fold.mdiv-1, .swatch.mdiv-1 { background: var(--mdiv-1); } .cell.law.mdiv-1 .lab { color: var(--mdiv-ink-1); } .cell.fold.mdiv-1 .lab { color: var(--mdiv-ink-1); }
  .cell.law.mseq-2, .cell.fold.mseq-2, .swatch.mseq-2 { background: var(--mseq-2); } .cell.law.mseq-2 .lab { color: var(--mseq-ink-2); } .cell.fold.mseq-2 .lab { color: var(--mseq-ink-2); }
  .cell.law.mdiv-2, .cell.fold.mdiv-2, .swatch.mdiv-2 { background: var(--mdiv-2); } .cell.law.mdiv-2 .lab { color: var(--mdiv-ink-2); } .cell.fold.mdiv-2 .lab { color: var(--mdiv-ink-2); }
  .cell.law.mseq-3, .cell.fold.mseq-3, .swatch.mseq-3 { background: var(--mseq-3); } .cell.law.mseq-3 .lab { color: var(--mseq-ink-3); } .cell.fold.mseq-3 .lab { color: var(--mseq-ink-3); }
  .cell.law.mdiv-3, .cell.fold.mdiv-3, .swatch.mdiv-3 { background: var(--mdiv-3); } .cell.law.mdiv-3 .lab { color: var(--mdiv-ink-3); } .cell.fold.mdiv-3 .lab { color: var(--mdiv-ink-3); }
  .cell.law.mseq-4, .cell.fold.mseq-4, .swatch.mseq-4 { background: var(--mseq-4); } .cell.law.mseq-4 .lab { color: var(--mseq-ink-4); } .cell.fold.mseq-4 .lab { color: var(--mseq-ink-4); }
  .cell.law.mdiv-4, .cell.fold.mdiv-4, .swatch.mdiv-4 { background: var(--mdiv-4); } .cell.law.mdiv-4 .lab { color: var(--mdiv-ink-4); } .cell.fold.mdiv-4 .lab { color: var(--mdiv-ink-4); }
  .swatch { display: inline-block; width: 34px; height: 14px; border: 1px solid var(--muted); flex: none; text-align: center; font-size: 10px; line-height: 12px; }
  .swatch.fold { border-style: dashed; }
  .swatch.find { background: var(--mark); border: 2px solid var(--warn); }
  .swatch.pending { border-style: dotted; }
  .finder { position: relative; }
  .results { position: absolute; z-index: 6; list-style: none; margin: 2px 0 0; padding: 0; background: var(--bg); border: 1px solid var(--border); border-radius: var(--radius); min-width: 16rem; }
  .results button { display: block; width: 100%; text-align: left; border: 0; border-radius: 0; background: none; }
  .filters { position: relative; }
  .filters > fieldset, .filters > label { display: block; margin: var(--sp-1) 0; }
  .filters[open] { padding: 0 var(--sp-2); border: 1px solid var(--border); border-radius: var(--radius); background: var(--bg); }
  fieldset { border: 0; padding: 0; margin: 0; }
  fieldset label { display: inline-block; margin-right: var(--sp-3); }
  .tables { overflow: auto; flex: 1; min-height: 0; }
  tr.picked td { background: var(--slot); }
  button.link { border: 0; background: none; color: var(--accent); min-height: 0; padding: 0 var(--sp-1); text-decoration: underline; }
  @media (max-width: 860px) { .body { grid-template-columns: minmax(0, 1fr); grid-template-rows: minmax(320px, 1fr) auto; } }
</style>
