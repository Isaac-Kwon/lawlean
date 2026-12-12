<script lang="ts">
  import type { Source } from "../data/source";
  import Async from "../lib/Async.svelte";
  import { t } from "../lib/i18n.svelte";
  import { unitLabel } from "../data/uid";
  import { lawHref, unitHref, wordHref } from "../lib/router.svelte";
  import TextNotice from "../lib/TextNotice.svelte";
  import Tree from "../lib/Tree.svelte";
  import NotesPanel from "./NotesPanel.svelte";
  import PublishedRecords from "./PublishedRecords.svelte";
  import Relations from "./Relations.svelte";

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
          <details>
            <summary>{t("Defined terms")}</summary>
            {#await source.findTerms("", { law: meta.law_uid }) then terms}
              <ul class="plain" data-testid="law-terms">
                {#each terms as term (term.term_id)}
                  <li><a href={wordHref(term.term)}>{term.term}</a> <a class="small" href={unitHref(term.defined_in)}>{unitLabel(term.defined_in)}</a></li>
                {:else}<li class="muted">{t("None")}</li>{/each}
              </ul>
            {/await}
          </details>
          <Relations {source} law={meta.law_uid} title={meta.title} />
          <h3>{t("Analysis progress")}</h3>
          {#await source.lawCounts(meta.law_uid) then c}
            <ul class="plain" data-testid="progress">
              {#if c.sym_planned !== undefined}
                <li>{t("Model analysis")}: {c.sym_ok ?? 0}/{c.sym_planned} {t("articles done")}, {t("failed")} {c.sym_failed ?? 0}, {t("stale")} {c.sym_stale ?? 0}</li>
              {:else}
                <li class="muted">{t("No model analysis for this law yet.")}</li>
              {/if}
              {#if c.lean_decls !== undefined}<li>{t("Lean declarations")}: {c.lean_decls} <span class="muted small">{t("Not compiled by the export.")}</span></li>{/if}
              {#each [["clauses", "Clauses"], ["notes", "Notes"], ["findings", "Review candidates"]] as const as [key, name] (key)}
                {#if c[key] !== undefined}<li>{t(name)}: {c[key]}</li>{/if}
              {/each}
            </ul>
          {/await}
          <h3>{t("Notes and review candidates")}</h3>
          <PublishedRecords {source} scope={meta.law_uid} />
          {#if source.canRun}
            <h3>{t("Local runs")}</h3>
            <NotesPanel control={source.run} scope={meta.law_uid} />
          {/if}
        </section>
      </div>
    {/if}
  {/snippet}
</Async>
