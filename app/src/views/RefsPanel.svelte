<script lang="ts">
  import type { Article, LawSummary, Ref } from "../data/contract";
  import { lawOf, unitLabel, within } from "../data/uid";
  import { t } from "../lib/i18n.svelte";
  import RefTarget from "../lib/RefTarget.svelte";
  import { lawHref, unitHref } from "../lib/router.svelte";

  let { article, laws, uid, onall }: { article: Article; laws: Map<string, LawSummary>; uid: string; onall: () => void } = $props();

  // A paragraph or item in the route narrows the lists to it, unless the whole article is asked for.
  const inside = $derived(uid !== article.article.uid);
  let whole = $state(false);
  const narrow = $derived(inside && !whole);
  const cites = $derived(narrow ? article.cites.filter((e) => within(e.src, uid)) : article.cites);
  const delegations = $derived(narrow ? article.delegations.filter((e) => within(e.src, uid)) : article.delegations);
  const citedBy = $derived(narrow ? article.citedBy.filter((e) => e.dst && within(e.dst, uid)) : article.citedBy);
  const here = $derived(article.law.law_uid);
  const title = (law: string) => laws.get(law)?.title ?? law;
  /** Articles of the delegated law that point back into this article. */
  const implementing = (e: Ref) =>
    article.citedBy.filter((c) => e.dst_law && lawOf(c.src) === e.dst_law);
</script>

<!-- A citing law outside the data set has no page to link to. -->
{#snippet source(uid: string, name: string)}
  {#if laws.has(lawOf(uid))}<a href={unitHref(uid)}>{name} {unitLabel(uid)}</a>{:else}<span>{name} {unitLabel(uid)}</span>{/if}
{/snippet}

{#if inside}
  <p class="small"><label><input type="checkbox" bind:checked={whole} /> {t("Whole article")}</label> <span class="muted">{unitLabel(uid)}</span></p>
{/if}

<h3>{t("Delegations")} <span class="muted">{delegations.length}</span></h3>
<ul class="plain" data-testid="delegations">
  {#each delegations as e, i (i)}
    <li>
      <span class="badge deleg">{e.to ?? e.kind}</span> <span class="muted">{unitLabel(e.src)}</span> →
      {#if e.dst || e.dst_law}
        <RefTarget edge={e} {here} {laws} />
      {:else if e.candidates?.length}
        {#each e.candidates as c (c)}{#if laws.has(c)}<a href={lawHref(c)}>{title(c)}</a>{:else}<span>{c}</span>{/if} {/each}
      {:else}
        <span class="muted">{e.surface || t("unresolved target")}</span>
      {/if}
      {#if implementing(e).length}
        <ul>
          {#each implementing(e) as c, j (j)}<li>{@render source(c.src, title(lawOf(c.src)))}</li>{/each}
        </ul>
      {/if}
    </li>
  {:else}
    <li class="muted">{t("None")}</li>
  {/each}
</ul>

<h3>{t("Cites")} <span class="muted">{cites.length}</span></h3>
<ul class="plain" data-testid="cites">
  {#each cites as e, i (i)}
    <li>
      <span class="badge" class:deleg={e.kind === "delegation"}>{e.kind}</span>
      <span class="muted">{unitLabel(e.src)}{e.surface ? ` “${e.surface}”` : ""}</span> → <RefTarget edge={e} {here} {laws} />
    </li>
  {:else}
    <li class="muted">{t("None")}</li>
  {/each}
</ul>

<h3>{t("Cited by")} <span class="muted">{citedBy.length}</span></h3>
<ul class="plain" data-testid="cited-by">
  {#each citedBy as e, i (i)}
    <li>
      <span class="badge">{e.kind}</span>
      {@render source(e.src, lawOf(e.src) === here ? "" : title(lawOf(e.src)))}
      <span class="muted">{e.surface ? `“${e.surface}” ` : ""}→ {unitLabel(e.dst ?? "")}</span>
    </li>
  {:else}
    <li class="muted">{t("None")}</li>
  {/each}
</ul>

{#if article.citedByOmitted}
  <p class="small">{t("Citing laws not loaded")}: {article.citedByOmitted} <button onclick={onall}>{t("Load")}</button></p>
{/if}
{#if article.citedByOutside}
  <p class="muted small">{t("Citations of this law from laws outside this data set")}: {article.citedByOutside}</p>
{/if}

<style>
  li { margin: var(--sp-1) 0; }
  li ul { margin: 0; }
</style>
