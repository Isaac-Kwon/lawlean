<script lang="ts">
  import type { LawSummary, WordUsages } from "@lawlean/data/contract";
  import type { Source } from "@lawlean/data/source";
  import { symbolOrigin, trace } from "@lawlean/data/provenance";
  import { lawOf, unitLabel } from "@lawlean/data/uid";
  import Prov from "../lib/Prov.svelte";
  import { t } from "../lib/i18n.svelte";
  import { unitHref } from "../lib/router.svelte";
  import UseLean from "./UseLean.svelte";

  interface Props {
    source: Source;
    symbol: WordUsages["symbols"][number];
    laws: Map<string, LawSummary>;
  }
  let { source, symbol, laws }: Props = $props();

  const title = (law: string) => laws.get(law)?.title ?? law;
  const articles = $derived(
    [...new Set(symbol.uses.map((u) => u.article))].map((article) => ({
      article,
      owners: [...new Set(symbol.uses.filter((u) => u.article === article).map((u) => u.owner))],
    })));
  const made = $derived.by(async () => {
    const [entry, prov, record] = await Promise.all([
      source.symbolEntry(symbol.group, symbol.name), source.provenance(), source.norms(symbol.src),
    ]);
    return entry && { entry, record, origin: symbolOrigin(entry, record, prov) };
  });
  // The definition text and the Lean identifier live with the articles, so they are read from the first use.
  const detail = $derived.by(async () => {
    const first = symbol.uses[0]?.article;
    if (!first) return { info: undefined, ident: undefined };
    const [norms, lean] = await Promise.all([source.norms(first), source.lean(first, "pure").catch(() => null)]);
    return {
      info: norms?.vocab.find((v) => v.name === symbol.name),
      ident: lean?.conversion.find((c) => c.term === `<<${symbol.name}>>`)?.ident,
    };
  });
</script>

<article data-testid="option">
  <h3>
    <code>{symbol.name}</code>/{symbol.arity} <span class="badge">{symbol.kind}</span>
    <span class="muted small">{title(symbol.group)} · <a href={unitHref(symbol.src)}>{unitLabel(symbol.src)}</a></span>
    {#await made then m}
      {#if m}<Prov origin={m.origin} title="{t('Symbol')} {symbol.name}"
        trace={() => trace(source, { type: "symbol", symbol: m.entry, record: m.record })} />{/if}
    {/await}
  </h3>
  {#await detail then d}
    {#if d.ident}<p>Lean <code>{d.ident}</code></p>{/if}
    {#if d.info?.def}<p><code>{d.info.def}</code></p>{/if}
    {#if d.info?.gloss}<p class="muted">{d.info.gloss}</p>{/if}
  {:catch error}
    <p class="error" role="alert">{error.message}</p>
  {/await}
  <h4>{t("Used in")} <span class="muted">{articles.length}</span></h4>
  <ul class="plain">
    {#each articles as use (use.article)}
      <li>
        <a href={unitHref(use.article)}>{title(lawOf(use.article))} {unitLabel(use.article)}</a>
        {#each use.owners as owner (owner)}<span class="badge">{owner}</span> {/each}
        <UseLean {source} article={use.article} owners={use.owners} />
      </li>
    {:else}
      <li class="muted">{t("None")}</li>
    {/each}
  </ul>
</article>

<style>
  article { border-top: 1px solid var(--border); padding: var(--sp-2) 0; }
  h3 { margin: var(--sp-1) 0; }
  p { margin: var(--sp-1) 0; }
  li { margin: var(--sp-1) 0; }
</style>
