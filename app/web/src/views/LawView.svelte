<script lang="ts">
  import type { Source } from "@lawlean/data/source";
  import Async from "../lib/Async.svelte";
  import { t } from "../lib/i18n.svelte";
  import { unitLabel } from "@lawlean/data/uid";
  import { dutiesHref, egoHref, lawHref, unitHref, wordHref } from "../lib/router.svelte";
  import TextNotice from "../lib/TextNotice.svelte";
  import Tree from "../lib/Tree.svelte";
  import LawOrigins from "./LawOrigins.svelte";
  import NotesPanel from "./NotesPanel.svelte";
  import PublishedRecords from "./PublishedRecords.svelte";
  import Relations from "./Relations.svelte";

  let { source, law }: { source: Source; law: string } = $props();
  const data = $derived(Promise.all([source.lawTree(law), source.listLaws()]));
  // The term index is large, so it is read only once the list is opened.
  let termsOf = $state("");
  // The interpretation outputs are a lazy chunk, loaded when the panel is first opened.
  let interpOf = $state("");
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
          <h1>{meta.title} <code class="muted small">{meta.law_uid}</code></h1>
          <TextNotice status={tree.textStatus} url={tree.lawUrl} />
          <p class="toolbar small"><a href={egoHref(meta.law_uid)} data-testid="ego-link">{t("Network")}</a> <a href="#/map">{t("Law map")}</a> <a href={dutiesHref(meta.law_uid)} data-testid="duties-link">{t("Duties by actor")}</a></p>
          <dl>
            <div><dt>{t("Kind")}</dt><dd>{meta.kind}{meta.status ? ` · ${meta.status}` : ""}</dd></div>
            {#if meta.promulgated}<div><dt>{t("Promulgated")}</dt><dd>{meta.promulgated}</dd></div>{/if}
            {#if meta.effective}<div><dt>{t("Effective")}</dt><dd>{meta.effective}</dd></div>{/if}
            {#if meta.issued}<div><dt>{t("Issued")}</dt><dd>{meta.issued}</dd></div>{/if}
            <div><dt>{t("Ministry")}</dt><dd>{meta.ministries.join(", ")}</dd></div>
            <div><dt>{t("Articles")}</dt><dd>{meta.n_articles}</dd></div>
          </dl>
          {#if related.length}
            <h3>{t("Parent and subordinate laws")}</h3>
            <ul class="plain">
              {#each related as l (l.law_uid)}<li><a href={lawHref(l.law_uid)}>{l.title}</a> <span class="badge">{l.kind}</span></li>{/each}
            </ul>
          {/if}
          <p class="muted">{t("Pick an article in the tree.")}</p>
          <details ontoggle={(e) => e.currentTarget.open && (termsOf = meta.law_uid)}>
            <summary>{t("Defined terms")}</summary>
            {#if termsOf === meta.law_uid}
              {#await source.findTerms("", { law: meta.law_uid }) then terms}
                <ul class="plain" data-testid="law-terms">
                  {#each terms as term (term.term_id)}
                    <li><a href={wordHref(term.term)}>{term.term}</a> <a class="small" href={unitHref(term.defined_in)}>{unitLabel(term.defined_in)}</a></li>
                  {:else}<li class="muted">{t("None")}</li>{/each}
                </ul>
              {/await}
            {/if}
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
          <LawOrigins {source} law={meta.law_uid} />
          <details ontoggle={(e) => e.currentTarget.open && (interpOf = meta.law_uid)} data-testid="interp-details">
            <summary>{t("Interpretation outputs")}</summary>
            {#if interpOf === meta.law_uid}
              {#await import("./InterpPanel.svelte") then m}<m.default {source} law={meta.law_uid} />{/await}
            {/if}
          </details>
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

<style>
  dl { display: flex; flex-wrap: wrap; gap: var(--sp-2) var(--sp-6); margin: var(--sp-3) 0; padding: var(--sp-3) 0; border-block: 1px solid var(--border); }
  dt { color: var(--muted); font-size: var(--fs-sm); }
  dd { margin: 0; }
</style>
