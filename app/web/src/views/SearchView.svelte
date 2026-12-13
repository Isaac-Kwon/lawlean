<script lang="ts">
  import type { UnitNode } from "@lawlean/data/contract";
  import { parseCitation, pickUnit, UID_RE } from "@lawlean/data/search";
  import type { Source } from "@lawlean/data/source";
  import { fold } from "@lawlean/data/symbols";
  import { articleOf, lawOf, unitLabel } from "@lawlean/data/uid";
  import Async from "../lib/Async.svelte";
  import { t } from "../lib/i18n.svelte";
  import { lawHref, unitHref, wordHref } from "../lib/router.svelte";

  let { source, q }: { source: Source; q: string } = $props();
  const TOP = 50;
  const flatten = (u: UnitNode): UnitNode[] => [u, ...u.children.flatMap(flatten)];

  async function search(words: string) {
    const laws = (await source.listLaws()).items;
    let unit: string | null = null;
    const cited = UID_RE.test(words) ? null : parseCitation(words, laws);
    const wanted = cited?.candidates ?? (UID_RE.test(words) ? [words] : []);
    if (wanted.length) {
      const id = articleOf(wanted[0]!);
      if (id) {
        const article = await source.article(id);
        unit = article && pickUnit([...wanted, id], flatten(article.article));
      } else unit = laws.some((l) => l.law_uid === words) ? words : null;
    }
    return {
      unit,
      law: cited?.law ?? null,
      laws: laws.filter((l) => fold(l.title).includes(fold(words))).slice(0, TOP),
      terms: await source.findTerms(words, { limit: TOP }),
      titles: new Map(laws.map((l) => [l.law_uid, l.title])),
    };
  }

  /** Full text search needs the statute text, which only the daemon's catalog has. */
  const text = (words: string) => source.stats({
    sql: "SELECT uid, text FROM units WHERE contains(text, ?) ORDER BY uid", params: [words], limit: TOP,
  });
  const found = $derived(search(q.trim()));
</script>

<div class="page">
  <h1>{t("Search")}: {q}</h1>
  <Async promise={found}>
    {#snippet children(r)}
      {#if r.unit}
        <p data-testid="direct">→ <a href={r.unit.includes(".") ? unitHref(r.unit) : lawHref(r.unit)}>{r.titles.get(lawOf(r.unit))} {unitLabel(r.unit)}</a> <code class="muted">{r.unit}</code></p>
      {:else if r.law}
        <p class="muted">{t("No such unit in this law")}: <a href={lawHref(r.law.law_uid)}>{r.law.title}</a></p>
      {/if}
      <h2>{t("Laws")} <span class="muted">{r.laws.length}</span></h2>
      <ul class="plain">
        {#each r.laws as l (l.law_uid)}<li><a href={lawHref(l.law_uid)}>{l.title}</a> <span class="badge">{l.kind}</span></li>
        {:else}<li class="muted">{t("No results")}</li>{/each}
      </ul>
      <h2>{t("Defined terms")} <span class="muted">{r.terms.length}</span></h2>
      <p class="muted small">{t("Defined terms and their uses are found by rules.")}</p>
      <ul class="plain">
        {#each r.terms as term (term.term_id)}
          <li><a href={wordHref(term.term)}>{term.term}</a> <a class="small" href={unitHref(term.defined_in)}>{r.titles.get(term.law_uid)} {unitLabel(term.defined_in)}</a></li>
        {:else}<li class="muted">{t("No results")}</li>{/each}
      </ul>
    {/snippet}
  </Async>
  <h2>{t("Text matches")}</h2>
  {#if !source.canRun}
    <p class="muted">{t("Text search needs the statute text, which the published data does not carry. The desktop app has it.")}</p>
  {:else}
    {#await text(q.trim())}
      <p class="muted" role="status">{t("Loading…")}</p>
    {:then r}
      <ul class="plain" data-testid="text-matches">
        {#each r.rows as row (row[0])}<li><a href={unitHref(String(row[0]))}>{row[0]}</a> <span class="small">{String(row[1]).slice(0, 160)}</span></li>
        {:else}<li class="muted">{t("No results")}</li>{/each}
      </ul>
      {#if r.truncated}<p class="muted small">{t("Only the first rows are shown.")}</p>{/if}
    {:catch error}
      <p class="muted" role="alert">{error.message}</p>
    {/await}
  {/if}
</div>
