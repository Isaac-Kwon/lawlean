<script lang="ts">
  import type { Source } from "../data/source";
  import Async from "../lib/Async.svelte";
  import { t } from "../lib/i18n.svelte";
  import { lawHref } from "../lib/router.svelte";
  import TextNotice from "../lib/TextNotice.svelte";
  import Tree from "../lib/Tree.svelte";

  let { source, law }: { source: Source; law: string } = $props();
  const data = $derived(Promise.all([source.lawTree(law), source.listLaws()]));
</script>

<Async promise={data}>
  {#snippet children([tree, all])}
    {#if !tree}
      <p class="page">{t("Not found")}: <code>{law}</code></p>
    {:else}
      {@const meta = tree.law}
      {@const related = all.items.filter((l) => l.parent_uid === meta.law_uid || l.law_uid === meta.parent_uid)}
      <div class="columns two">
        <nav aria-label={t("Structure")}><Tree nodes={tree.root.children} /></nav>
        <section>
          <h1>{meta.title} <code class="muted">{meta.law_uid}</code></h1>
          <TextNotice status={tree.textStatus} url={tree.lawUrl} />
          <table>
            <tbody>
              <tr><th>{t("Kind")}</th><td>{meta.kind}{meta.status ? ` · ${meta.status}` : ""}</td></tr>
              {#if meta.promulgated}<tr><th>{t("Promulgated")}</th><td>{meta.promulgated}</td></tr>{/if}
              {#if meta.effective}<tr><th>{t("Effective")}</th><td>{meta.effective}</td></tr>{/if}
              {#if meta.issued}<tr><th>{t("Issued")}</th><td>{meta.issued}</td></tr>{/if}
              <tr><th>{t("Ministry")}</th><td>{meta.ministries.join(", ")}</td></tr>
              <tr><th>{t("Articles")}</th><td>{meta.n_articles}</td></tr>
            </tbody>
          </table>
          {#if related.length}
            <h3>{t("Parent and subordinate laws")}</h3>
            <ul class="plain">
              {#each related as l (l.law_uid)}<li><a href={lawHref(l.law_uid)}>{l.title}</a> <span class="badge">{l.kind}</span></li>{/each}
            </ul>
          {/if}
          <p class="muted">{t("Pick an article in the tree.")}</p>
        </section>
      </div>
    {/if}
  {/snippet}
</Async>
