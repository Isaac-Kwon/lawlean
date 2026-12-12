<script lang="ts">
  import { tick } from "svelte";
  import type { Source } from "../data/source";
  import { lawOf, unitLabel } from "../data/uid";
  import Async from "../lib/Async.svelte";
  import { t } from "../lib/i18n.svelte";
  import { lawHref, unitHref } from "../lib/router.svelte";
  import Tree from "../lib/Tree.svelte";
  import UnitText from "../lib/UnitText.svelte";
  import RefsPanel from "./RefsPanel.svelte";

  let { source, uid }: { source: Source; uid: string } = $props();

  const law = $derived(lawOf(uid));
  const data = $derived(Promise.all([source.lawTree(law), source.article(uid), source.listLaws()]));

  $effect(() => {
    const target = uid;
    void data.then(async () => {
      await tick();
      document.querySelector(`section [data-uid="${CSS.escape(target)}"]`)?.scrollIntoView({ block: "nearest" });
    }, () => {});
  });
</script>

<Async promise={data}>
  {#snippet children([tree, article, all])}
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
          <p class="toolbar">
            {#if article.prev}<a href={unitHref(article.prev)}>← {t("Previous article")} {unitLabel(article.prev)}</a>{/if}
            {#if article.next}<a href={unitHref(article.next)}>{t("Next article")} {unitLabel(article.next)} →</a>{/if}
          </p>
          <UnitText unit={top} cites={article.cites} selected={uid} />
        </section>
        <aside aria-label={t("References")}>
          <RefsPanel {article} {laws} />
        </aside>
      </div>
    {/if}
  {/snippet}
</Async>
