<script lang="ts">
  import type { Source } from "@lawlean/data/source";
  import Async from "../lib/Async.svelte";
  import { t } from "../lib/i18n.svelte";
  import OriginLegend from "../lib/OriginLegend.svelte";
  import { wordHref } from "../lib/router.svelte";
  import SymbolOption from "./SymbolOption.svelte";
  import TermItem from "./TermItem.svelte";

  let { source, word }: { source: Source; word: string } = $props();
  const TOP = 40;
  let input = $derived(word);

  const laws = $derived(source.listLaws().then((p) => new Map(p.items.map((l) => [l.law_uid, l]))));
  const usage = $derived(word ? Promise.all([source.wordUsages(word), laws]) : null);
  const frequent = $derived(word ? null : Promise.all([
    laws,
    source.findTerms("").then((all) => [...all].sort((a, b) => b.n_uses - a.n_uses).slice(0, TOP)),
    source.frequentSymbols(TOP),
  ]));

  function search(e: SubmitEvent) {
    e.preventDefault();
    location.hash = wordHref(input.trim());
  }
</script>

<div class="page">
  <h1>{t("Words")}{word ? `: ${word}` : ""}</h1>
  <OriginLegend />
  <form class="toolbar" role="search" onsubmit={search}>
    <input type="search" bind:value={input} placeholder={t("Search a word")} aria-label={t("Search a word")} />
    <button type="submit">{t("Search")}</button>
  </form>

  {#if usage}
    <Async promise={usage}>
      {#snippet children([found, byId])}
        {#if !found.symbols.length && !found.terms.length}<p>{t("No results")}</p>{/if}
        {#if found.symbols.length}
          <h2>{t("Lean options")} <span class="muted">{found.symbols.length}</span></h2>
          {#each found.symbols as symbol (symbol.group + " " + symbol.name)}
            <SymbolOption {source} {symbol} laws={byId} />
          {/each}
        {/if}
        {#if found.terms.length}
          <h2>{t("Defined terms")} <span class="muted">{found.terms.length}</span></h2>
          {#each found.terms as term (term.term_id)}<TermItem {source} {term} laws={byId} />{/each}
        {/if}
      {/snippet}
    </Async>
  {:else if frequent}
    <Async promise={frequent}>
      {#snippet children([byId, terms, symbols])}
        {#if symbols.length}
          <h2>{t("Frequent symbols")}</h2>
          <p class="muted small">{t("Symbols come from model analyses or a word list. Open a word to see which.")}</p>
          <table>
            <thead><tr><th>{t("Word")}</th><th class="num">{t("Articles")}</th></tr></thead>
            <tbody>
              {#each symbols as s (s.group + " " + s.name)}
                <tr><td><a href={wordHref(s.name)}>{s.name}</a></td><td class="num">{s.n_articles}</td></tr>
              {/each}
            </tbody>
          </table>
        {/if}
        <h2>{t("Frequent defined terms")}</h2>
        <p class="muted small">{t("Defined terms and their uses are found by rules.")}</p>
        <table>
          <thead><tr><th>{t("Word")}</th><th>{t("Laws")}</th><th class="num">{t("Uses")}</th></tr></thead>
          <tbody>
            {#each terms as term (term.term_id)}
              <tr>
                <td><a href={wordHref(term.term)}>{term.term}</a></td>
                <td>{byId.get(term.law_uid)?.title ?? term.law_uid}</td>
                <td class="num">{term.n_uses}</td>
              </tr>
            {/each}
          </tbody>
        </table>
      {/snippet}
    </Async>
  {/if}
</div>
