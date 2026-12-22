<!-- SPDX-License-Identifier: Apache-2.0 -->
<script lang="ts">
  import type { UnitNode } from "@lawlean/data/contract";
  import {
    applySubstitutions, changedPieces, delegationChain, loadReading, loadTitles, merged, termPieces, whyText,
    type BundleTarget, type ChainStep, type MutatisItem, type ReadBundle, type TermUse,
  } from "@lawlean/data/reader";
  import type { Source } from "@lawlean/data/source";
  import { articleOf, lawOf, unitLabel, unitMark } from "@lawlean/data/uid";
  import { COURT_KINDS, loadUnitStatus, sourceNote, type UnitStatus } from "@lawlean/data/unitstatus";
  import Async from "../lib/Async.svelte";
  import { t } from "../lib/i18n.svelte";
  import "../lib/readerKo";
  import { dutiesHref, egoHref, lawHref, unitHref, readHref } from "../lib/router.svelte";
  import ImpactPanel from "./ImpactPanel.svelte";

  let { source, uid }: { source: Source; uid: string } = $props();
  const art = $derived(articleOf(uid) ?? uid);

  const flat = (n: UnitNode): UnitNode[] => [n, ...n.children.flatMap(flat)];
  const find = (root: UnitNode, id: string): UnitNode | null => flat(root).find((x) => x.uid === id) ?? null;

  const data = $derived(Promise.all([source.article(art), source.listLaws(), loadReading(source, art).then(async (rd) => ({ rd, st: await loadUnitStatus(source, art, merged(rd).decisions) })), loadTitles(source)]).then((r) => {
    known.laws = new Set(r[1].items.map((l) => l.law_uid));
    return r;
  }));

  // Target texts and term definitions are read from the corpus on demand and kept per article.
  const texts = new Map<string, Promise<UnitNode | null>>();
  const known: { laws: Set<string> | null } = { laws: null };
  function textOf(id: string): Promise<UnitNode | null> {
    let hit = texts.get(id);
    if (!hit && known.laws && !known.laws.has(lawOf(id))) return Promise.resolve(null); // not in this data set: no request
    if (!hit) {
      hit = source.article(id).then((a) => (a ? find(a.article, id) : null), () => null);
      texts.set(id, hit);
    }
    return hit;
  }
  let defs = $state<Record<string, string>>({});
  async function loadDef(tu: TermUse) {
    const key = tu.defined_in;
    if (defs[key] !== undefined) return;
    defs[key] = "";
    const n = await textOf(key);
    defs[key] = n && n.textStatus === "ok" ? n.text : t("Text of the target is not in this data set");
  }
  let showOriginal = $state<Record<string, boolean>>({});

  const levelName = (l: ChainStep["level"]) =>
    ({ upper: "Rests on", statute: "This article", decree: "Decree level", rule: "Rule level", admrule: "Administrative rule", ordinance: "Ordinance", unresolved: "Not resolved" })[l];
  function chainHref(s: ChainStep): string | null {
    if (s.level === "admrule" || s.level === "ordinance") return null;
    if (s.id.includes(".")) return unitHref(s.id);
    return s.id.startsWith("L") ? lawHref(s.id) : null;
  }
  const nameOf = (id: string, titles: Map<string, string>) =>
    id.includes(".") ? `${titles.get(lawOf(id)) ?? lawOf(id)} ${unitLabel(id)}` : titles.get(id) ?? id;
  const termsOf = (b: ReadBundle, unit: string): TermUse[] => (b.terms?.used ?? []).filter((x) => !x.units || x.units.includes(unit));
  const reading = (b: ReadBundle, node: UnitNode): string | undefined => b.reading_ko ?? (node as UnitNode & { reading_ko?: string }).reading_ko;
</script>

<Async promise={data}>
  {#snippet children([article, laws, rs, titles])}
    {@const rd = rs.rd}
    {@const status = rs.st}
    {#if !article}
      <p class="page" data-testid="read-missing">{t("Not found")}: <code>{uid}</code></p>
    {:else}
      {@const b = merged(rd)}
      {@const top = article.article}
      {@const lawTitle = laws.items.find((l) => l.law_uid === lawOf(art))?.title ?? lawOf(art)}
      {@const units = flat(top)}
      {@const chain = delegationChain(b, art)}
      <div class="reader" data-testid="read-view">
        <section>
          <p class="crumbs muted small"><a href={lawHref(lawOf(art))}>{lawTitle}</a></p>
          <h1>{unitLabel(top.uid)}{top.title ? ` (${top.title})` : ""}</h1>
          <p class="toolbar small">
            <span class="badge" class:warn={b.later_text} data-testid="read-force">{b.later_text ? t("Later text") : b.in_force ? t("In force") : "—"}</span>
            <a href={unitHref(art)}>{t("Open article")}</a>
            <a href={egoHref(art)}>{t("Network")}</a>
            <a href={dutiesHref(lawOf(art))}>{t("Duties by actor")}</a>
            <span class="muted">{t("Review aid, not legal advice")}</span>
          </p>
          {#if rd.missing}<p class="muted small" data-testid="read-nodata">{t("No reader data for this law in this data set.")}</p>{/if}
          {#if b.truncated?.length}<p class="muted small">{t("Cut for size")}: {b.truncated.join(", ")}</p>{/if}

          <div class="units" data-testid="read-text">
            {#each units as u (u.uid)}
              {@const pieces = termPieces(u.text, termsOf(b, u.uid).map((x) => x.term))}
              {@const uterms = termsOf(b, u.uid)}
              <div class="unit {u.kind}" class:deleted={u.deleted} data-uid={u.uid}>
                <p>
                  {#if u.kind !== "article"}<span class="mark">{unitMark(u.uid)}</span>{/if}
                  {#if u.textStatus !== "ok" && !u.deleted}<span class="muted small">{t("text not available")}</span>{/if}
                  {#each pieces as p, i (i)}
                    {#if p.term !== undefined}
                      {@const tu = uterms[p.term]!}
                      <span class="term" class:uncertain={tu.uncertain} tabindex="0" role="button" data-term={tu.term}
                        onmouseenter={() => loadDef(tu)} onfocus={() => loadDef(tu)}>{p.text}<span class="tip" role="tooltip">
                          <b>{tu.term}</b> <a href={unitHref(tu.defined_in)}>{t("Defined in")} {unitLabel(tu.defined_in)}</a>
                          {#if tu.uncertain}<em>({whyText(tu.why)})</em>{/if}<br />{defs[tu.defined_in] || "…"}</span></span>
                    {:else}{p.text}{/if}
                  {/each}
                </p>
                {#each (b.mutatis ?? []).filter((m) => m.unit === u.uid) as m (m.unit + (m.targets?.[0]?.uid ?? ""))}
                  {@render expansion(m)}
                {/each}
                {@render statusRows(status.units.get(u.uid), u.kind === "article", status.available)}
                {#if reading(b, u)}
                  <div class="lean-reading" data-testid="lean-reading"><b>{t("Lean reading")}</b> {reading(b, u)}</div>
                {/if}
              </div>
            {/each}
          </div>

          {#each (b.mutatis ?? []).filter((m) => !units.some((u) => u.uid === m.unit)) as m (m.unit + (m.targets?.[0]?.uid ?? ""))}
            <div class="unit"><p class="muted small">{unitLabel(m.unit)}: {t("text not available")}</p>{@render expansion(m)}</div>
          {/each}

          {#snippet statusRows(us: UnitStatus | undefined, isArticle: boolean, available: boolean)}
            {#if us?.court.length || us?.flag || isArticle}
              <div class="unit-status small" data-testid="unit-status">
                {#each us?.court ?? [] as c, i (i)}
                  <p data-testid="court-row"><span class="badge">{t(COURT_KINDS[c.kind] ?? c.kind)}</span>
                    {c.case_no ?? t("case number not recorded")} · {c.decided ?? t("date not recorded")}
                    {#if c.deadline}· {t("Quoted deadline")} {c.deadline}{/if}
                    {#if c.legislative_action}· {t("Legislative action")}: {c.legislative_action}{/if}
                    <span class="muted">({t(sourceNote(c.source))})</span></p>
                {/each}
                {#if isArticle && !us?.court.length}<p class="muted" data-testid="court-none">{t("Court status: not recorded in this data set")}{available ? "" : ` (${t("no status file for this law")})`}</p>{/if}
                {#if us?.flag}
                  <p data-testid="flag-row"><span class="badge" class:warn={!us.flag.in_force}>{us.flag.in_force ? t("In force") : t("Not in force at the reference date")}</span>
                    {us.flag.effective ?? ""} {#if us.flag.basis === "clause"}<span class="badge">{t("clause-level")}</span>{/if}
                    <span class="muted">({t(sourceNote(us.flag.basis))}{us.flag.clause ? `: ${us.flag.clause}` : ""})</span></p>
                {/if}
              </div>
            {/if}
          {/snippet}

          {#snippet expansion(m: MutatisItem)}
            {@const key = m.unit}
            <details class="expansion" open data-testid="mutatis">
              <summary>{t("Applies by 준용")} · {unitLabel(m.unit)}
                {#if m.uncertain || m.status !== "decided"}<span class="badge warn">?</span>{/if}
                {#if m.why}<span class="muted small">{whyText(m.why)}</span>{/if}</summary>
              {#if m.substitutions?.length}
                <p class="small">{t("Rule-based substitution")}:
                  {#each m.substitutions as s (s.from + s.to)}<code>{s.from} → {s.to}</code> {/each}
                  <button type="button" onclick={() => (showOriginal[key] = !showOriginal[key])}>{showOriginal[key] ? t("Show substituted") : t("Show original")}</button></p>
              {/if}
              {#each m.targets ?? [] as tg (tg.uid)}
                {@render target(tg, m, !!showOriginal[key])}
              {/each}
              {#if m.targets_omitted}<p class="muted small">+{m.targets_omitted}</p>{/if}
            </details>
          {/snippet}
          {#snippet target(tg: BundleTarget, m: MutatisItem, original: boolean)}
            <div class="target" data-uid={tg.uid}>
              <p class="small"><a href={readHref(tg.uid)}>{nameOf(tg.uid, titles)}</a>
                {#if tg.later_text}<span class="badge warn">{t("Later text")}</span>{/if}</p>
              {#await textOf(tg.uid) then n}
                {#if n && n.textStatus === "ok"}
                  {@const ps = original ? [{ text: n.text }] : applySubstitutions(n.text, m.substitutions)}
                  <p class="target-text" data-substituted={changedPieces(ps)}>
                    {#each ps as p, i (i)}{#if "sub" in p && p.sub}<mark class="sub" title={`${p.sub.from} → ${p.sub.to} (${t("Rule-based substitution")})`}>{p.text}</mark>{:else}{p.text}{/if}{/each}
                  </p>
                {:else}
                  <p class="muted small">{t("Text of the target is not in this data set")}</p>
                {/if}
              {/await}
            </div>
          {/snippet}

          {#if (b.terms?.used ?? []).length}
            <h2>{t("Defined terms in this article")}</h2>
            <ul class="small" data-testid="read-terms">
              {#each b.terms?.used ?? [] as tu (tu.term + tu.defined_in)}
                <li><b>{tu.term}</b> <a href={unitHref(tu.defined_in)}>{t("Defined in")} {nameOf(tu.defined_in, titles)}</a>
                  {#if tu.uncertain}<span class="badge warn">?</span> <span class="muted">{whyText(tu.why)}</span>{/if}</li>
              {/each}
            </ul>
          {/if}
        </section>

        <aside>
          <section data-testid="read-chain">
            <h2>{t("Delegation chain")}</h2>
            {#if chain.length <= 1}<p class="muted small">{t("Nothing recorded for this article.")}</p>{/if}
            <ol class="chain small">
              {#each chain as s, i (i)}
                {@const h = chainHref(s)}
                <li data-level={s.level}><span class="muted">{t(levelName(s.level))}</span>
                  {#if h}<a href={h}>{nameOf(s.id, titles)}</a>{:else}{nameOf(s.id, titles)}{/if}
                  {#if s.note}<span class="muted">{s.note}</span>{/if}
                  {#if s.uncertain}<span class="badge warn">?</span>{/if}</li>
              {/each}
            </ol>
          </section>

          <section data-testid="read-effective">
            <h2>{t("Supplementary provisions and dates")}</h2>
            {#if b.effective}
              <p class="small">{t("Promulgated")} {b.effective.promulgated ?? "—"} · {t("Effective")} {b.effective.effective ?? "—"}
                {#if b.effective.status}· {b.effective.status}{/if}</p>
              {#if b.later_text}<p class="small"><span class="badge warn">{t("Later text")}</span> {t("Not in force at the reference date")}</p>{/if}
              {#if b.effective.mentions?.length}
                <h3>{t("Mentions in 부칙 (keyword match, uncertain)")}</h3>
                <ul class="small">
                  {#each b.effective.mentions as mn, i (i)}
                    <li>{mn.label ?? "부칙"} {mn.promulgation ?? ""}{mn.transitional?.applies_old ? ` · ${t("Applies the old rule")}` : ""}</li>
                  {/each}
                </ul>
              {/if}
            {:else}<p class="muted small">{t("Nothing recorded for this article.")}</p>{/if}
          </section>

          {#if b.decisions?.length}
            <section data-testid="read-decisions">
              <h2>{t("Decisions")}</h2>
              <ul class="small">
                {#each b.decisions as d, i (i)}
                  <li>{d.kind} {d.decided ?? ""} {d.case_no ?? ""} <span class="muted">{d.part ?? ""}{d.legislative_action ? ` · ${d.legislative_action}` : ""}</span></li>
                {/each}
              </ul>
            </section>
          {/if}

          <ImpactPanel {source} article={art} />
        </aside>
      </div>
    {/if}
  {/snippet}
</Async>

<style>
  .reader { display: grid; grid-template-columns: minmax(0, 3fr) minmax(18rem, 2fr); gap: var(--sp-5); padding: var(--sp-4); }
  @media (max-width: 800px) { .reader { grid-template-columns: 1fr; } }
  .reader .unit { margin: var(--sp-2) 0; }
  .reader .unit.paragraph { margin-left: var(--sp-3); }
  .reader .unit.item { margin-left: var(--sp-5); }
  .reader .unit.subitem { margin-left: var(--sp-6, 2.5rem); }
  .term { border-bottom: 1px dotted var(--accent, currentColor); position: relative; cursor: help; }
  .term.uncertain { border-bottom-style: dashed; }
  .tip { display: none; position: absolute; left: 0; top: 100%; z-index: 5; min-width: 16rem; max-width: 26rem; padding: var(--sp-2) var(--sp-3);
    background: var(--surface, Canvas); color: var(--text, CanvasText); border: 1px solid var(--border, currentColor); font-size: 0.85rem; }
  .term:hover .tip, .term:focus .tip, .term:focus-within .tip { display: block; }
  .expansion { margin: var(--sp-2) 0 var(--sp-2) var(--sp-4); padding-left: var(--sp-3); border-left: 3px solid var(--border, currentColor); }
  .target-text { margin: 0 0 var(--sp-2); }
  mark.sub { background: transparent; color: inherit; text-decoration: underline wavy; text-underline-offset: 3px; font-weight: 600; }
  .badge { border: 1px solid var(--border, currentColor); padding: 0 var(--sp-2); font-size: 0.8rem; }
  .badge.warn { font-weight: 600; }
  .unit-status { margin: var(--sp-1) 0 var(--sp-1) var(--sp-4); }
  .unit-status p { margin: 0 0 var(--sp-1); }
  .lean-reading { margin: var(--sp-1) 0 var(--sp-1) var(--sp-4); font-size: 0.9rem; }
  .chain { margin: 0; padding-left: var(--sp-4); }
  .chain li { margin: var(--sp-1) 0; }
  h2 { font-size: 1rem; margin: var(--sp-4) 0 var(--sp-2); }
  h3 { font-size: 0.9rem; margin: var(--sp-3) 0 var(--sp-1); }
</style>
