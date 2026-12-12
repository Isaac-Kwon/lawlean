<script lang="ts">
  import type { Article, LawSummary, Ref } from "../data/contract";
  import { lawOf, unitLabel } from "../data/uid";
  import { t } from "../lib/i18n.svelte";
  import RefTarget from "../lib/RefTarget.svelte";
  import { lawHref, unitHref } from "../lib/router.svelte";

  let { article, laws }: { article: Article; laws: Map<string, LawSummary> } = $props();
  const here = $derived(article.law.law_uid);
  const title = (law: string) => laws.get(law)?.title ?? law;
  /** Articles of the delegated law that point back into this article. */
  const implementing = (e: Ref) =>
    article.citedBy.filter((c) => e.dst_law && lawOf(c.src) === e.dst_law);
</script>

<h3>{t("Delegations")} <span class="muted">{article.delegations.length}</span></h3>
<ul class="plain" data-testid="delegations">
  {#each article.delegations as e, i (i)}
    <li>
      <span class="badge deleg">{e.to ?? e.kind}</span> <span class="muted">{unitLabel(e.src)}</span> →
      {#if e.dst || e.dst_law}
        <RefTarget edge={e} {here} {laws} />
      {:else if e.candidates?.length}
        {#each e.candidates as c (c)}<a href={lawHref(c)}>{title(c)}</a> {/each}
      {:else}
        <span class="muted">{e.surface}</span>
      {/if}
      {#if implementing(e).length}
        <ul>
          {#each implementing(e) as c, j (j)}<li><a href={unitHref(c.src)}>{title(lawOf(c.src))} {unitLabel(c.src)}</a></li>{/each}
        </ul>
      {/if}
    </li>
  {:else}
    <li class="muted">{t("None")}</li>
  {/each}
</ul>

<h3>{t("Cites")} <span class="muted">{article.cites.length}</span></h3>
<ul class="plain" data-testid="cites">
  {#each article.cites as e, i (i)}
    <li>
      <span class="badge" class:deleg={e.kind === "delegation"}>{e.kind}</span>
      <span class="muted">{unitLabel(e.src)} “{e.surface}”</span> → <RefTarget edge={e} {here} {laws} />
    </li>
  {:else}
    <li class="muted">{t("None")}</li>
  {/each}
</ul>

<h3>{t("Cited by")} <span class="muted">{article.citedBy.length}</span></h3>
<ul class="plain" data-testid="cited-by">
  {#each article.citedBy as e, i (i)}
    <li>
      <span class="badge">{e.kind}</span>
      <a href={unitHref(e.src)}>{lawOf(e.src) === here ? "" : title(lawOf(e.src)) + " "}{unitLabel(e.src)}</a>
      <span class="muted">“{e.surface}” → {unitLabel(e.dst ?? "")}</span>
    </li>
  {:else}
    <li class="muted">{t("None")}</li>
  {/each}
</ul>

<style>
  li { margin: var(--sp-1) 0; }
  li ul { margin: 0; }
</style>
