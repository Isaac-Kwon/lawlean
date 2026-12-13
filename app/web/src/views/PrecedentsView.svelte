<script lang="ts">
  import type { Origin, Step } from "@lawlean/data/provenance";
  import LeanCode from "../lib/LeanCode.svelte";
  import Prov from "../lib/Prov.svelte";
  import { i18n, t } from "../lib/i18n.svelte";
  import { precedentHref, unitHref } from "../lib/router.svelte";
  import data from "../precedents/data.json";

  let { id }: { id: string } = $props();

  const statute: Record<string, string> = data.statute;
  const current = $derived(data.cases.find((c) => c.id === id));
  const lang = $derived(i18n.lang);
  // The readings and their Lean are written in the repository, not by a pipeline run: only git says by what.
  const made = (data as { made?: { file: string; commits: string[]; model: string[] | null; model_source: string | null } }).made;
  const origin: Origin = made?.model ? { method: "model", detail: made.model.join(", ") } : { method: "unknown" };
  const chain = (url: string) => async (): Promise<Step[]> => [{
    id: "precedent", title: "Case file and readings", method: made?.model ? "model" : "unknown",
    name: null, runId: null, commit: made?.commits[0] ?? null,
    facts: [["decision text from", url], ["file", made?.file ?? null], ["model", made?.model ?? null],
      ["how the model is known", made?.model_source ?? null], ["prompt", null]],
  }];
</script>

<article>
  {#if current}
    <p><a href={precedentHref("")}>{t("All decisions")}</a></p>
    <h1>{current.court} {current.case_no}</h1>
    <p class="meta">
      {t("Decided")} {current.decided} · {current.law.name}, {t("version applied: before the amendment of")}
      {current.law.version_applied_before} ·
      <a href={current.source_url} target="_blank" rel="noreferrer">{t("Open on law.go.kr")}</a>
    </p>
    <p>{current.outcome[lang]}</p>

    <h2>{t("Quoted from the decision")}</h2>
    {#each current.quotes as quote (quote.text)}
      <figure>
        <figcaption>{quote.section}</figcaption>
        <blockquote lang="ko">{quote.text}</blockquote>
      </figure>
    {/each}

    <h2>{t("This project's reading")} <Prov {origin} title={current.case_no} trace={chain(current.source_url)} /></h2>
    <p class="meta">{t("Not the court's words. A review candidate, assumed by the theorems and never taken as an axiom.")}</p>
    <ul>
      {#each current.holdings as holding (holding.id)}
        <li><code>{holding.id}</code> {holding.reading[lang]}</li>
      {/each}
    </ul>
    <LeanCode code={current.lean} />

    <h2>{t("Related provisions in Lean")}</h2>
    <p class="meta">{t("The Lean follows a later text of the Act than the one the court applied.")}</p>
    {#each current.articles.filter((uid) => statute[uid]) as uid (uid)}
      <h3><a href={unitHref(uid.split(".").slice(0, 2).join("."))}>{uid}</a></h3>
      <LeanCode code={statute[uid]!} />
    {/each}
  {:else}
    <h1>{t("Court decisions")}</h1>
    <p class="meta">{t("A pilot of court decisions.")} <Prov {origin} title={t("Court decisions")} trace={chain("law.go.kr")} /></p>
    <ul>
      {#each data.cases as item (item.id)}
        <li><a href={precedentHref(item.id)}>{item.court} {item.case_no}</a> ({item.decided}) {item.outcome[lang]}</li>
      {/each}
    </ul>
  {/if}
</article>

<style>
  article { max-width: 60rem; padding: var(--sp-3); }
  .meta, figcaption { font-size: var(--fs-sm); }
  figure { margin: var(--sp-2) 0; }
  blockquote { margin: 0; padding: var(--sp-2); background: var(--surface); }
  li { margin: var(--sp-1) 0; }
</style>
