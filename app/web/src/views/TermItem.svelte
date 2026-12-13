<script lang="ts">
  import type { LawSummary, TermSummary } from "@lawlean/data/contract";
  import type { Source } from "@lawlean/data/source";
  import { RULE, trace, UNKNOWN } from "@lawlean/data/provenance";
  import { lawOf, unitLabel } from "@lawlean/data/uid";
  import Prov from "../lib/Prov.svelte";
  import Async from "../lib/Async.svelte";
  import { t } from "../lib/i18n.svelte";
  import { unitHref } from "../lib/router.svelte";

  let { source, term, laws }: { source: Source; term: TermSummary; laws: Map<string, LawSummary> } = $props();
  let open = $state(false);
  const title = (law: string) => laws.get(law)?.title ?? law;
  const found = $derived(source.provenance().then((p) => (p ? RULE : UNKNOWN)));
</script>

<article data-testid="term">
  <h3>
    {term.term}
    <span class="muted small">
      {title(term.law_uid)} · {t("Defined in")} <a href={unitHref(term.defined_in)}>{unitLabel(term.defined_in)}</a>
      · {t("Uses")} {term.n_uses}
    </span>
    {#await found then o}<Prov origin={o} title="{t('Defined term')} {term.term}" trace={() => trace(source, { type: "term", term })} />{/await}
  </h3>
  <button aria-expanded={open} onclick={() => (open = !open)}>{t("Used in")}</button>
  {#if open}
    <Async promise={source.termUsages(term.term_id)}>
      {#snippet children(usage)}
        {#if usage?.definitionText}<blockquote>{usage.definitionText}</blockquote>
        {:else}<p class="muted small">{t("text not available")}</p>{/if}
        <ul class="plain">
          {#each usage?.uses ?? [] as use (use.src)}
            <li><a href={unitHref(use.src)}>{use.lawTitle || title(lawOf(use.src))} {unitLabel(use.src)}</a></li>
          {/each}
        </ul>
      {/snippet}
    </Async>
  {/if}
</article>

<style>
  article { border-top: 1px solid var(--border); padding: var(--sp-2) 0; }
  h3 { margin: var(--sp-1) 0; }
  blockquote { margin: var(--sp-2) 0; padding-left: var(--sp-3); border-left: 2px solid var(--border); }
</style>
