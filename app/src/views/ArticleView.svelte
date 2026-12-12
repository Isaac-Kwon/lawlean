<script lang="ts">
  import { tick } from "svelte";
  import type { LeanVariant } from "../data/contract";
  import type { Source } from "../data/source";
  import { lawOf, unitLabel } from "../data/uid";
  import Async from "../lib/Async.svelte";
  import { t } from "../lib/i18n.svelte";
  import { lawHref, unitHref } from "../lib/router.svelte";
  import Tree from "../lib/Tree.svelte";
  import UnitText from "../lib/UnitText.svelte";
  import GrammarPanel from "./GrammarPanel.svelte";
  import TextNotice from "../lib/TextNotice.svelte";
  import LeanPanel from "./LeanPanel.svelte";
  import NormsPanel from "./NormsPanel.svelte";
  import NotesPanel from "./NotesPanel.svelte";
  import TermsPanel from "./TermsPanel.svelte";
  import RefsPanel from "./RefsPanel.svelte";

  let { source, uid }: { source: Source; uid: string } = $props();

  const law = $derived(lawOf(uid));
  // A much-cited law: citing laws are loaded only when asked for.
  let allCiting = $state("");
  const data = $derived(Promise.all([
    source.lawTree(law), source.article(uid, { allCiting: allCiting === uid }), source.listLaws(), source.norms(uid),
  ]));

  const TABS = [["refs", "References"], ["grammar", "Sentence"], ["norms", "Norms"], ["lean", "Lean"], ["terms", "Terms"], ["notes", "Notes"]] as const;
  let tab: (typeof TABS)[number][0] = $state("refs");
  let variant: LeanVariant = $state("pure");
  let showTerms = $state(false);
  let showTable = $state(false);
  // Slot ids are only unique within an article, so the choice is dropped when the route changes.
  let picked = $state<{ uid: string; slot: string } | null>(null);
  const activeSlot = $derived(picked?.uid === uid ? picked.slot : null);
  const pick = (slot: string) => (picked = { uid, slot });

  $effect(() => {
    const target = uid;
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
          <p class="muted small">
            <a href={lawHref(law)}>{tree.law.title}</a>
            {#each ["편", "장", "절", "관"] as level (level)}{#if top.path?.[level]} › {top.path[level]}{/if}{/each}
          </p>
          <h1>{unitLabel(top.uid)}{top.title ? ` (${top.title})` : ""}</h1>
          <p class="muted small"><code>{uid}</code> <button onclick={() => navigator.clipboard.writeText(uid)}>{t("Copy ID")}</button></p>
          <p class="toolbar">
            {#if article.prev}<a href={unitHref(article.prev)}>← {t("Previous article")} {unitLabel(article.prev)}</a>{/if}
            {#if article.next}<a href={unitHref(article.next)}>{t("Next article")} {unitLabel(article.next)} →</a>{/if}
          </p>
          <TextNotice status={article.textStatus} url={article.lawUrl} />
          <UnitText unit={top} cites={article.cites} slots={record?.slots} selected={uid} {activeSlot}
            onslot={(slot) => { pick(slot); if (tab === "refs") tab = "norms"; }} />
        </section>
        <aside>
          <div class="seg" role="group">
            {#each TABS as [id, name] (id)}
              <button aria-pressed={tab === id} onclick={() => (tab = id)}>{t(name)}</button>
            {/each}
          </div>
          {#if tab === "refs"}
            <RefsPanel {article} {laws} {uid} onall={() => (allCiting = uid)} />
          {:else if tab === "grammar"}
            <GrammarPanel {source} article={top} {record} {activeSlot} onslot={pick} />
          {:else if tab === "norms"}
            <NormsPanel {record} {activeSlot} onslot={pick} onlean={(slot) => { pick(slot); tab = "lean"; }} />
          {:else if tab === "terms"}
            <TermsPanel {source} scope={uid} laws={[law, ...(tree.law.parent_uid ? [tree.law.parent_uid] : [])]} />
          {:else if tab === "notes"}
            {#if source.canRun}
              <NotesPanel control={source.run} scope={uid} />
            {:else}
              <p class="muted">{t("Conflict candidates, legal notes and the other pipeline outputs are not in the published data. The desktop app reads them from local runs.")}</p>
            {/if}
          {:else}
            <LeanPanel {source} article={top.uid} norms={record?.norms ?? []} {activeSlot} onslot={pick}
              bind:variant bind:showTerms bind:showTable />
          {/if}
        </aside>
      </div>
    {/if}
  {/snippet}
</Async>
