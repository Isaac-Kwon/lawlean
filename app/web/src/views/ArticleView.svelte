<script lang="ts">
  import { tick } from "svelte";
  import type { LeanSpot, Marks } from "@lawlean/data/annotate";
  import type { ArticleLean, LeanDecl, LeanVariant } from "@lawlean/data/contract";
  import type { Source } from "@lawlean/data/source";
  import { articleOf, lawOf, unitLabel } from "@lawlean/data/uid";
  import Async from "../lib/Async.svelte";
  import { t } from "../lib/i18n.svelte";
  import { egoHref, lawHref, readHref, unitHref } from "../lib/router.svelte";
  import Tree from "../lib/Tree.svelte";
  import UnitText from "../lib/UnitText.svelte";
  import AnnotatedText from "../lib/AnnotatedText.svelte";
  import GrammarPanel from "./GrammarPanel.svelte";
  import TextNotice from "../lib/TextNotice.svelte";
  import LeanPanel from "./LeanPanel.svelte";
  import NormsPanel from "./NormsPanel.svelte";
  import NotesPanel from "./NotesPanel.svelte";
  import PublishedRecords from "./PublishedRecords.svelte";
  import TermsPanel from "./TermsPanel.svelte";
  import OriginLegend from "../lib/OriginLegend.svelte";
  import RefsPanel from "./RefsPanel.svelte";

  let { source, uid, initialTab = "refs" }: { source: Source; uid: string; initialTab?: string } = $props();

  const law = $derived(lawOf(uid));
  // A much-cited law: citing laws are loaded only when asked for.
  let allCiting = $state("");
  const data = $derived(Promise.all([
    source.lawTree(law), source.article(uid, { allCiting: allCiting === uid }), source.listLaws(), source.norms(uid),
  ]));

  const TABS = [["refs", "References"], ["grammar", "Sentence"], ["norms", "Norms"], ["lean", "Lean"], ["terms", "Terms"], ["notes", "Notes"]] as const;
  let tab: (typeof TABS)[number][0] = $state(TABS.find(([id]) => id === initialTab)?.[0] ?? "refs");
  let variant: LeanVariant = $state("pure");
  let showTerms = $state(false);
  let showTable = $state(false);
  // Slot ids are only unique within an article, so the choice is dropped when the route changes.
  let picked = $state<{ uid: string; slot: string } | null>(null);
  const activeSlot = $derived(picked?.uid === uid ? picked.slot : null);
  const pick = (slot: string) => (picked = { uid, slot });

  const MODES = [["plain", "Plain"], ["underline", "Underline"], ["labels", "Labels on words"]] as const;
  type Mode = (typeof MODES)[number][0];
  const MODE_KEY = "lawlean-viewer:text-marks";
  const saved = (): Mode => {
    try {
      return MODES.find(([m]) => m === localStorage.getItem(MODE_KEY))?.[0] ?? "underline";
    } catch {
      return "underline"; // storage may be blocked
    }
  };
  let mode: Mode = $state(saved());
  function setMode(m: Mode) {
    mode = m;
    try {
      localStorage.setItem(MODE_KEY, m);
    } catch {
      // storage may be blocked
    }
  }
  /** The Lean line a word led to; dropped with the article. */
  let focus = $state<(LeanSpot & { uid: string }) | null>(null);
  function toLean(spot: LeanSpot) {
    focus = { ...spot, uid };
    tab = "lean";
    showTerms = true; // Korean terms rather than the romanised identifiers
  }

  interface Loaded {
    marks: Omit<Marks, "refs" | "record">;
    decls: LeanDecl[];
    conversion: { term: string; ident: string }[];
    leanFiles: { file: string; lines: string[] }[];
    leanSymbols: ArticleLean["symbols"];
    variant: LeanVariant;
    /** False when the export has no clause split for this law. */
    hasClauses: boolean;
  }
  async function load(article: string, leanVariant: LeanVariant): Promise<Loaded> {
    const own = lawOf(article);
    const parent = (await source.lawTree(own))?.law.parent_uid;
    const [clauses, terms, records, lean, leanFiles] = await Promise.all([
      source.clauses(article), source.unitTerms(article, parent ? [own, parent] : [own]), source.records(own),
      source.lean(article, leanVariant).catch(() => null),
      source.leanFiles(article, leanVariant).catch(() => []),
    ]);
    return {
      marks: { clauses: clauses ?? [], terms, notes: records.notes }, hasClauses: clauses !== null,
      decls: lean?.decls ?? [], conversion: lean?.conversion ?? [], leanFiles, leanSymbols: lean?.symbols,
      variant: leanVariant,
    };
  }
  const extra = $derived(mode === "plain" ? null : load(uid, variant));

  $effect(() => {
    const target = uid;
    if (target === articleOf(target)) return;
    void data.then(async () => {
      await tick();
      document.querySelector(`section [data-uid="${CSS.escape(target)}"]`)?.scrollIntoView({ block: "nearest" });
    }, () => {});
  });
</script>

<Async promise={data}>
  {#snippet children([tree, article, all, record])}
    {#if !tree || !article}
      <p class="page">{t("Not found")}: <code>{uid}</code></p>
    {:else}
      {@const laws = new Map(all.items.map((l) => [l.law_uid, l]))}
      {@const top = article.article}
      <div class="columns">
        <nav aria-label={t("Structure")}>
          <p><a href={lawHref(law)}>{tree.law.title}</a></p>
          <Tree nodes={tree.root.children} open={top} selected={uid} />
        </nav>
        <section>
          <p class="crumbs muted small">
            <a href={lawHref(law)}>{tree.law.title}</a>
            {#each ["편", "장", "절", "관"] as level (level)}{#if top.path?.[level]} › {top.path[level]}{/if}{/each}
          </p>
          <h1>{unitLabel(top.uid)}{top.title ? ` (${top.title})` : ""}</h1>
          <p class="toolbar small">
            {#if article.prev}<a href={unitHref(article.prev)}>← {t("Previous article")} {unitLabel(article.prev)}</a>{/if}
            {#if article.next}<a href={unitHref(article.next)}>{t("Next article")} {unitLabel(article.next)} →</a>{/if}
            <a href={egoHref(top.uid)} data-testid="ego-link">{t("Network")}</a>
            <a href={readHref(top.uid)} data-testid="read-link">{t("Reading view")}</a>
            <span class="id muted"><code>{uid}</code> <button onclick={() => navigator.clipboard.writeText(uid)}>{t("Copy ID")}</button></span>
          </p>
          <TextNotice status={article.textStatus} url={article.lawUrl} />
          <div class="seg" role="group" aria-label={t("Marks on the text")}>
            {#each MODES as [id, name] (id)}
              <button aria-pressed={mode === id} onclick={() => setMode(id)}>{t(name)}</button>
            {/each}
          </div>
          {#snippet plain()}
            <UnitText unit={top} cites={article.cites} slots={record?.slots} selected={uid} {activeSlot}
              onslot={(slot) => { pick(slot); if (tab === "refs") tab = "norms"; }} />
          {/snippet}
          {#if !extra}
            {@render plain()}
          {:else}
            {#await extra}
              <p class="muted small" role="status">{t("Loading marks…")}</p>
              {@render plain()}
            {:then x}
              {#if !x.hasClauses}<p class="muted small">{t("No sentence roles for this law: the data has no clause split.")}</p>{/if}
              {#if !record}<p class="muted small">{t("No model analysis for this article, so no Lean counterparts.")}</p>{/if}
              <AnnotatedText {source} unit={top} marks={{ ...x.marks, refs: article.cites, record }}
                mode={mode === "labels" ? "labels" : "underline"} decls={x.decls} conversion={x.conversion}
                leanFiles={x.leanFiles} leanSymbols={x.leanSymbols} variant={x.variant} selected={uid} {activeSlot} onslot={pick} onlean={toLean} />
            {:catch error}
              <p class="muted small" role="alert">{t("Marks are not available.")} {error.message}</p>
              {@render plain()}
            {/await}
          {/if}
        </section>
        <aside>
          <div class="tabs" role="group">
            {#each TABS as [id, name] (id)}
              <button aria-pressed={tab === id} onclick={() => (tab = id)}>{t(name)}</button>
            {/each}
          </div>
          <OriginLegend />
          {#if tab === "refs"}
            <RefsPanel {source} {article} {laws} {uid} onall={() => (allCiting = uid)} />
          {:else if tab === "grammar"}
            <GrammarPanel {source} article={top} {record} {activeSlot} onslot={pick} />
          {:else if tab === "norms"}
            <NormsPanel {source} article={top.uid} {record} {activeSlot} onslot={pick} onlean={(slot) => { pick(slot); tab = "lean"; }} />
          {:else if tab === "terms"}
            <TermsPanel {source} scope={uid} laws={[law, ...(tree.law.parent_uid ? [tree.law.parent_uid] : [])]} />
          {:else if tab === "notes"}
            <PublishedRecords {source} scope={uid} open />
            {#if source.canRun}
              <h3>{t("Local runs")}</h3>
              <NotesPanel control={source.run} scope={uid} />
            {/if}
          {:else}
            <LeanPanel {source} article={top.uid} {record} {activeSlot} onslot={pick}
              bind:variant bind:showTerms bind:showTable focus={focus?.uid === uid ? focus : null} />
          {/if}
        </aside>
      </div>
    {/if}
  {/snippet}
</Async>

<style>
  .crumbs { margin: 0; }
  .toolbar { gap: var(--sp-4); border-bottom: 1px solid var(--border); padding-bottom: var(--sp-2); }
  .id { margin-left: auto; display: flex; gap: var(--sp-2); align-items: center; }
</style>
