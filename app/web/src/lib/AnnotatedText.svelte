<script lang="ts">
  // The article text with the sentence role and the Lean counterpart written on its words. Lean counterparts
  // are named by the Korean term; the romanised identifier is secondary detail.
  import type { AlignVia, ArticleLean, LeanDecl, LeanVariant, Provenance, SymbolInfo, UnitNode } from "@lawlean/data/contract";
  import {
    BROWSER, recordOrigin, RULE, symbolOrigin, trace, traceInBrowser, UNKNOWN, type Subject,
  } from "@lawlean/data/provenance";
  import type { Source } from "@lawlean/data/source";
  import Prov from "./Prov.svelte";
  import {
    annotate, declaredAt, identOf, indexedSpots, isExact, usedAt,
    type Conversion, type LeanSpot, type Marks, type Match, type RoleKind, type Word,
  } from "@lawlean/data/annotate";
  import { unitMark } from "@lawlean/data/uid";
  import { t } from "./i18n.svelte";
  import { termMap, tokenize } from "./lean";
  import { refHref } from "./refs";
  import { unitHref, wordHref } from "./router.svelte";
  import { segments } from "@lawlean/data/segments";

  interface Props {
    source: Source;
    unit: UnitNode;
    marks: Marks;
    mode: "underline" | "labels";
    decls: LeanDecl[];
    conversion: Conversion;
    leanFiles: { file: string; lines: string[] }[];
    /** Lines per symbol from the Lean index; without it the lines are searched for in the code. */
    leanSymbols?: ArticleLean["symbols"];
    variant?: LeanVariant;
    selected: string;
    activeSlot?: string | null;
    onslot?: (slot: string) => void;
    onlean: (spot: LeanSpot) => void;
  }
  let { source, unit, marks, mode, decls, conversion, leanFiles, leanSymbols, variant = "pure", selected, activeSlot = null, onslot, onlean }: Props = $props();

  let prov = $state<Provenance | null>(null);
  $effect(() => {
    void source.provenance().then((p) => (prov = p), () => {});
  });

  /** What the data holds behind a role mark of a word of `uid`. */
  async function roleSubject(uid: string, w: Word, r: Word["roles"][number]): Promise<Subject> {
    if (r.role === "reference") {
      const text = marks.refs.filter((e) => e.src === uid && e.surface);
      const edge = text.find((e) => w.text.includes(e.surface) || e.surface.includes(w.text)) ?? text[0];
      if (edge) return { type: "ref", edge };
    }
    if (r.role === "term" && r.detail) {
      const term = (await source.findTerms(r.detail)).find((t) => t.term === r.detail);
      if (term) return { type: "term", term };
    }
    if (r.role === "deeming" || r.role === "period" || r.role === "open_texture") {
      const note = marks.notes.find((n) => n.unit === uid && (n.kind === r.role || (r.role === "deeming" && n.kind === "presumption")));
      if (note) return { type: "analysis", record: note };
    }
    return { type: "clause", unit: uid };
  }
  const roleTrace = (uid: string, w: Word, r: Word["roles"][number]) => async () =>
    traceInBrowser(source, await roleSubject(uid, w, r), [["word", w.text], ["placement", "from positions in the data, onto this word"]]);
  const matchTrace = (w: Word, s: Word["symbols"][number]) => () =>
    traceInBrowser(source, { type: "symbol", symbol: s.symbol, record: marks.record },
      [["word", w.text], ["match", matchName(s)],
        ...(s.match === "exported"
          ? [["position", "from the data: rules of the exporter (lawlean.export.align), no model"] as [string, unknown]]
          : [])]);

  const ROLE_NAMES: Record<RoleKind, string> = {
    reference: "reference", deontic: "deontic", condition: "condition", subject: "subject", object: "object",
    target: "target", act: "act", proviso: "proviso", term: "defined term", deeming: "deeming", period: "period",
    open_texture: "open texture",
  };
  const MODALITY: Record<string, string> = {
    may: "may", obligation: "must", prohibition: "must not", cannot: "cannot", negation: "not", "may+not": "may not",
    deeming: "deemed",
  };
  const VIA: Record<AlignVia, string> = {
    phrase: "exported: the analysis quotes these words", name: "exported: the word is the term",
    compound: "exported: these words spell the term", inflected: "exported: the term without its verb ending",
    parts: "exported: the term's pieces, in order", gloss: "exported: words of the term's explanation",
  };
  const MATCH: Record<Exclude<Match, "exported">, string> = {
    phrase: "exact: the analysis quotes these words", name: "guess: same spelling as the term",
    part: "guess: a word of this unit is part of the term", gloss: "guess: a word of this unit is in the term's explanation",
  };
  const matchName = (s: Word["symbols"][number]) => (s.match === "exported" ? VIA[s.via!] : MATCH[s.match]);
  const roleName = (r: { role: RoleKind; detail?: string }) =>
    r.role === "deontic" ? t(MODALITY[r.detail ?? ""] ?? "deontic") : t(ROLE_NAMES[r.role]);
  /** A symbol's Lean lines: from the index, else searched in the code (older data). */
  function spots(s: SymbolInfo): { declared: LeanSpot | null; used: LeanSpot[] } {
    if (leanSymbols) {
      const entry = leanSymbols[s.name];
      return entry ? indexedSpots(entry, variant, decls, leanFiles) : { declared: null, used: [] };
    }
    return { declared: declaredAt(s.name, conversion, leanFiles), used: usedAt(s.name, conversion, decls, s.phrase) };
  }
  /** Where a symbol's name leads: its declaration, else its first use. */
  const target = (s: SymbolInfo) => {
    const x = spots(s);
    return x.declared ?? x.used[0];
  };
  const koreanNames = $derived(termMap(conversion));
  /** A Lean line with the identifiers read back as their <<terms>>. */
  const readable = (code: string) => tokenize(code, koreanNames).map((x) => x.text).join("");

  const all = $derived.by(() => {
    const out = new Map<string, ReturnType<typeof annotate>>();
    const walk = (u: UnitNode) => {
      if (u.textStatus === "ok") out.set(u.uid, annotate(u.uid, u.text, marks));
      u.children.forEach(walk);
    };
    walk(unit);
    return out;
  });
  const firstKey = $derived([...all].flatMap(([uid, a]) => (a.words.length ? [`${uid}:0`] : []))[0]);

  // One card at a time: opened by hover or focus, kept by a click or Enter, closed by Escape.
  let open = $state<{ key: string; pinned: boolean; right: boolean; up: boolean; room: number } | null>(null);
  let current = $state<string | null>(null);
  let root: HTMLDivElement | undefined = $state();

  function show(key: string, el: HTMLElement, pinned = false) {
    if (open?.pinned && !pinned && open.key !== key) return;
    const box = root!.getBoundingClientRect();
    const right = el.getBoundingClientRect().left - box.left > box.width / 2;
    // Open on the side with more room, below the notice and header bars (the card must not slide under them), and
    // never taller than that room.
    const r = el.getBoundingClientRect();
    const top = el.closest("main")?.getBoundingClientRect().top ?? 0;
    const above = r.top - top, below = window.innerHeight - r.bottom;
    const up = r.top > window.innerHeight * 0.55 && above > below;
    open = { key, right, up, room: Math.max(120, (up ? above : below) - 8), pinned: pinned || (open?.key === key && open.pinned) };
  }
  const hide = (key: string) => {
    if (open?.key === key && !open.pinned) open = null;
  };
  function focusOut(e: FocusEvent, key: string) {
    if (!(e.currentTarget as HTMLElement).contains(e.relatedTarget as Node | null) && open?.key === key) open = null;
  }
  // The text is one tab stop; arrows move between words.
  function keys(e: KeyboardEvent, key: string, w: Word) {
    const self = e.currentTarget as HTMLElement;
    if (e.key === "Escape") {
      self.focus();
      open = null;
      return;
    }
    if (e.target !== self) return;
    const step = e.key === "ArrowRight" ? 1 : e.key === "ArrowLeft" ? -1 : 0;
    if (step) {
      const words = [...root!.querySelectorAll<HTMLElement>("[data-word]")];
      open = null;
      words[words.indexOf(self) + step]?.focus();
    } else if (e.key === "Enter" || e.key === " ") {
      show(key, self, true);
      pick(w);
    } else return;
    e.preventDefault();
  }
  function pick(w: Word) {
    const slot = w.norms[0]?.slot;
    if (slot) onslot?.(slot);
  }
  const declOf = (normId: string) => decls.find((d) => d.norm_id === normId);
  const toNorm = (normId: string) => {
    const d = declOf(normId);
    if (d) onlean({ file: d.file, line: d.startLine, text: "", decl: normId });
  };
  const description = (w: Word) => [
    w.text,
    ...w.roles.map(roleName),
    ...w.symbols.map((s) => `Lean ${s.symbol.name}${isExact(s.match) ? "" : ` (${t("guess")})`}`),
    ...(w.symbols.length ? [] : [t("no Lean symbol")]),
  ].join(", ");

  /** The text from `start` to `end`, cut at citation and norm-clause boundaries. */
  function pieces(uid: string, text: string, start: number, end: number) {
    let from = 0;
    const slots = (marks.record?.slots ?? []).filter((s) => s.unit === uid);
    return segments(text, marks.refs.filter((e) => e.src === uid), slots).flatMap((part) => {
      const at = from;
      from += part.text.length;
      if (at >= end || from <= start) return [];
      return [{ ...part, text: text.slice(Math.max(at, start), Math.min(from, end)) }];
    });
  }
</script>

{#snippet spot(s: LeanSpot, label: string)}
  <button class="spot" onclick={() => onlean(s)}>{label} <span class="muted">{s.file.split("/").pop()}:{s.line}</span></button>
  <code>{readable(s.text)}</code>
{/snippet}

{#snippet card(uid: string, w: Word, right: boolean, up: boolean, room: number)}
  <span class="card" class:right class:up style:max-height="min(60vh, {room}px)" role="dialog" aria-label={w.text}>
    <strong>{w.text}</strong>
    <span class="head">{t("Sentence role")}</span>
    {#each w.roles as r (r.role)}
      <span class="row"><span class="dot r-{r.role}"></span>{roleName(r)}
        {#if r.role === "term" && r.detail}<a href={wordHref(r.detail)}>{r.detail}</a>{/if}
        <Prov origin={prov ? RULE : UNKNOWN} title="{w.text}: {roleName(r)}" trace={roleTrace(uid, w, r)} />
      </span>
    {:else}<span class="row muted">{t("No role marked")}</span>{/each}
    <span class="head">{t("Lean counterpart")}</span>
    {#each w.symbols as s (s.symbol.name)}
      {@const lines = spots(s.symbol)}
      {@const ident = identOf(s.symbol.name, conversion)}
      <span class="sym" class:guess={!isExact(s.match)}>
        <span class="row"><strong class="term">{s.symbol.name}</strong> <span class="badge" class:warn={!isExact(s.match)}>{t(matchName(s))}</span></span>
        <span class="row">
          <Prov origin={symbolOrigin(s.symbol, marks.record, prov)} role="Symbol" title={s.symbol.name}
            trace={() => trace(source, { type: "symbol", symbol: s.symbol, record: marks.record })} />
          <Prov origin={s.match === "exported" ? RULE : BROWSER} role="Match" title="{w.text}: {s.symbol.name}" trace={matchTrace(w, s)} />
        </span>
        {#if s.symbol.gloss}<span>{s.symbol.gloss}</span>{/if}
        {#if ident}<span class="muted ident">{t("Identifier")}: {ident}</span>{/if}
        {#if s.uses?.length}<span class="muted ident">{t("Taken from here by")}: {s.uses.join(", ")}</span>{/if}
        {#if lines.declared}{@render spot(lines.declared, t("Declaration"))}{/if}
        {#each lines.used as u (u.file + u.line)}
          {@render spot(u, `${u.decl ?? ""} ${u.field ?? ""}`)}
        {/each}
      </span>
    {:else}<span class="row muted" data-testid="unmapped">{t("No Lean symbol is mapped to this word.")}</span>{/each}
    {#if w.fields.length}
      <span class="head">{t("Norm fields written from this word")}</span>
      <span class="row"><code>{w.fields.join(", ")}</code></span>
    {/if}
    {#if w.norms.length}
      <span class="head">{t("In the source clause of (exact, whole clause)")}</span>
      {#each w.norms as n (n.id)}
        {@const d = declOf(n.id)}
        <span class="row">
          {#if d}<button class="spot" onclick={() => toNorm(n.id)}>def {n.id} <span class="muted">{d.file.split("/").pop()}:{d.startLine}</span></button>
          {:else}<code>{n.id}</code>{/if}
          <span class="muted">{t(n.kind)}</span>
          <Prov origin={recordOrigin(marks.record)} title="{t('Norm')} {n.id}"
            trace={() => trace(source, { type: "sym", kind: "norm", record: marks.record!, item: n })} />
        </span>
      {/each}
    {/if}
  </span>
{/snippet}

{#snippet run(uid: string, text: string, start: number, end: number)}
  {#each pieces(uid, text, start, end) as p, j (j)}<span class:slot={p.slots.length} data-slot={p.slots.join(" ") || null}
    class:active={activeSlot !== null && p.slots.includes(activeSlot)}>{#if p.ref && refHref(p.ref)}<a
      class="ref {p.ref.kind}" href={refHref(p.ref)}>{p.text}</a>{:else}{p.text}{/if}</span>{/each}
{/snippet}

{#snippet body(uid: string, text: string)}
  {@const words = all.get(uid)!.words}
  {#each words as w, i (w.start)}
    {@const key = `${uid}:${i}`}
    {@const prev = words[i - 1]}
    {#if prev}{@render run(uid, text, prev.end, w.start)}{/if}
    <!-- svelte-ignore a11y_no_noninteractive_tabindex, a11y_no_noninteractive_element_interactions, a11y_click_events_have_key_events -->
    <span class="word" role="group" data-word tabindex={(current ?? firstKey) === key ? 0 : -1} aria-label={description(w)}
      onmouseenter={(e) => show(key, e.currentTarget)} onmouseleave={() => hide(key)}
      onfocusin={(e) => { current = key; show(key, e.currentTarget); }} onfocusout={(e) => focusOut(e, key)}
      onclick={(e) => { if (!(e.target as Element).closest(".card")) { show(key, e.currentTarget, true); pick(w); } }}
      onkeydown={(e) => keys(e, key, w)}
      >{#if mode === "labels"}
        <span class="over" aria-hidden="true">
          {#each w.roles.filter((r) => r.first) as r (r.role)}<span class="role r-{r.role}">{roleName(r)}</span>{/each}
        </span>
      {/if}<span class="text {w.roles[0] ? `marked r-${w.roles[0].role}` : ""}" class:lean={w.symbols.length}
        class:guess={w.symbols.length && !w.symbols.some((s) => isExact(s.match))}>{@render run(uid, text, w.start, w.end)}</span>{#if mode === "labels"}
        <span class="under">
          {#each w.starts as n (n.id)}
            <button tabindex="-1" class="norm" disabled={!declOf(n.id)} title={t("Norm whose source clause begins here")}
              onclick={(e) => { e.stopPropagation(); toNorm(n.id); }}>▸{n.id}</button>
          {/each}
          {#each w.symbols.filter((s) => s.first) as s (s.symbol.name)}
            {@const at = target(s.symbol)}
            <button tabindex="-1" class="name" class:guess={!isExact(s.match)} disabled={!at} title={t(matchName(s))}
              onclick={(e) => { e.stopPropagation(); if (at) onlean(at); }}>{s.symbol.name}{isExact(s.match) ? "" : "?"}</button>
          {/each}
          {#if !w.symbols.length}<span class="none" aria-hidden="true">·</span>{/if}
        </span>
      {/if}{#if open?.key === key}{@render card(uid, w, open.right, open.up, open.room)}{/if}</span>
  {/each}
{/snippet}

{#snippet node(u: UnitNode)}
  <div class="unit {u.kind}" class:selected={u.uid === selected} class:deleted={u.deleted} data-uid={u.uid}>
    <p>
      {#if u.kind !== "article"}<span class="mark">{unitMark(u.uid)}</span>{/if}
      {#if u.textStatus !== "ok" && !u.deleted}
        <span class="muted small">{t(u.textStatus === "differs" ? "text not shown: version differs" : "text not available")}</span>
      {/if}
      {#if all.has(u.uid)}{@render body(u.uid, u.text)}{/if}
      {#each u.tags as tag (tag)}<span class="tag-note muted small">{tag}</span>{/each}
      {#if u.deleted}<span class="badge warn">{t("deleted")}</span>{/if}
      <a class="uid" href={unitHref(u.uid)}>{u.uid}</a>
    </p>
    {#if all.get(u.uid)?.unlocated.length}
      <p class="unlocated small muted">
        {t("Lean terms from this unit, words not located")}:
        {#each all.get(u.uid)!.unlocated as s (s.name)}
          {@const at = target(s)}
          <button disabled={!at} title={s.gloss ?? s.what ?? ""} onclick={() => at && onlean(at)}>{s.name}</button>
        {/each}
      </p>
    {/if}
    {#each u.children as child (child.uid)}{@render node(child)}{/each}
  </div>
{/snippet}

<div class="annotated {mode}" bind:this={root} data-testid="annotated">
  <details class="legend small muted">
    <summary>{t("Legend")}</summary>
    <p class="legend-body">
      {#each Object.keys(ROLE_NAMES) as role (role)}<span><span class="dot r-{role}"></span><span class="r-{role}">{t(ROLE_NAMES[role as RoleKind])}</span></span> {/each}
      <br />
      {#if mode === "labels"}{t("Lean under the word: solid = placed by the data, dashed with ? = browser guess, ▸ = norm of the clause, · = no Lean symbol.")}
      {:else}{t("λ = Lean symbol placed by the data, λ? = guessed from spelling in the browser, no sign = no Lean symbol. Hover or focus a word.")}{/if}
      {t("Arrow keys move between words. Roles are rule-based candidates.")}
      {t("A word's card names the rule or guess behind each mark.")}
    </p>
  </details>
  {@render node(unit)}
</div>

<style>
  .unit { font-size: var(--fs-read); line-height: var(--lh-read); }
  .paragraph { margin-top: var(--sp-2); }
  .item, .subitem { margin-left: var(--hang); }
  p { margin: 2px 0; padding-left: var(--hang); word-break: keep-all; overflow-wrap: anywhere; }
  .article > p, p.legend-body, p.unlocated { padding-left: 0; }
  .underline .unit > p { line-height: 2.15; }
  .legend { border-bottom: 1px solid var(--border); padding-bottom: var(--sp-2); margin: var(--sp-1) 0 var(--sp-3); }
  .legend summary { cursor: pointer; }
  .legend span:not(.dot) { white-space: nowrap; margin-right: var(--sp-2); }
  .selected:not(.article) > p { background: var(--surface); box-shadow: inset 2px 0 0 var(--accent); }
  .deleted > p { color: var(--muted); }
  .mark { display: inline-block; width: var(--hang); margin-left: calc(-1 * var(--hang)); }
  .tag-note { margin-left: var(--sp-1); }
  /* The unit id floats over the end of its unit, so it never takes a line; shown on hover, focus and selection. */
  p { position: relative; }
  .uid { position: absolute; right: 0; bottom: -0.5em; padding: 0 var(--sp-1); font: 11px/1.4 var(--mono); color: var(--muted); background: var(--bg); user-select: all; opacity: 0; }
  p:hover > .uid, p:focus-within > .uid, .selected:not(.article) > p > .uid { opacity: 1; }
  .article > p > .uid { position: static; opacity: 1; padding: 0; }

  .word { position: relative; border-radius: 2px; cursor: pointer; }
  .labels .word { display: inline-flex; flex-direction: column; align-items: center; vertical-align: top; margin-bottom: var(--sp-2); }
  .over, .under { display: flex; gap: 2px; justify-content: center; min-height: 16px; max-width: 16em; font-size: 11px; line-height: 15px; white-space: nowrap; user-select: none; }
  .role { color: var(--r); font-weight: 600; }
  .marked { border-bottom: 2px var(--r-line, solid) var(--r); }
  .labels .marked { align-self: stretch; text-align: center; }
  .underline .lean::after { content: "λ"; font-size: 10px; vertical-align: super; line-height: 0; color: var(--accent); }
  .underline .lean.guess::after { content: "λ?"; color: var(--warn); }
  .slot.active { background: var(--mark); }

  .under button, .unlocated button { font-size: inherit; line-height: inherit; padding: 0 2px; color: var(--accent); }
  .under .name { overflow: hidden; text-overflow: ellipsis; }
  .under .name.guess { border-style: dashed; color: var(--warn); }
  .under .norm { border-color: transparent; color: var(--muted); }
  .none { color: var(--muted); }
  .unlocated { margin-left: var(--hang); }
  .unlocated button { font-size: var(--fs-sm); }

  .card {
    position: absolute; top: 100%; left: 0; z-index: 20; display: flex; flex-direction: column; gap: 2px;
    width: max-content; max-width: min(30em, 80vw); max-height: 60vh; overflow: auto; padding: var(--sp-2);
    background: var(--bg); color: var(--text); border: 1px solid var(--border); border-radius: var(--radius);
    box-shadow: 0 4px 16px rgb(0 0 0 / 0.25); text-align: left; font-size: var(--fs-sm); line-height: 1.5;
    white-space: normal; cursor: auto;
  }
  .card.right { left: auto; right: 0; }
  .card.up { top: auto; bottom: 100%; }
  .head { color: var(--muted); font-weight: 600; border-top: 1px solid var(--border); margin-top: var(--sp-1); }
  .row { display: flex; flex-wrap: wrap; gap: var(--sp-1); align-items: center; }
  .sym { display: flex; flex-direction: column; gap: 2px; border-left: 2px solid var(--accent); padding-left: var(--sp-1); }
  .sym.guess { border-left: 2px dashed var(--warn); }
  .term { font-size: var(--fs); }
  .ident { font-size: 11px; }
  .card .badge { white-space: normal; }
  .spot { align-self: flex-start; font-size: var(--fs-sm); text-align: left; }
  .card code { overflow-wrap: anywhere; }

  .dot { display: inline-block; width: 12px; border-bottom: 3px var(--r-line, solid) var(--r); vertical-align: middle; margin-right: 3px; }
  .r-reference { --r-tag: "참"; --r: var(--deleg); }
  .r-deontic { --r-tag: "의"; --r: var(--danger); --r-line: double; }
  .r-condition { --r-tag: "조"; --r: var(--warn); }
  .r-subject { --r-tag: "주"; --r: var(--accent); }
  .r-object { --r-tag: "목"; --r: var(--syn-comment); --r-line: dashed; }
  .r-target { --r-tag: "대"; --r: var(--syn-comment); --r-line: dotted; }
  .r-act { --r-tag: "행"; --r: var(--syn-kw); }
  .r-proviso { --r-tag: "단"; --r: var(--danger); --r-line: dashed; }
  .r-term { --r-tag: "용"; --r: var(--accent); --r-line: dotted; }
  .r-deeming { --r-tag: "간"; --r: var(--syn-str); --r-line: dashed; }
  .r-period { --r-tag: "기"; --r: var(--syn-str); }
  .r-open_texture { --r-tag: "개"; --r: var(--muted); --r-line: dotted; }
</style>
