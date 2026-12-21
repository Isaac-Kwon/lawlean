<!-- SPDX-License-Identifier: Apache-2.0 -->
<script lang="ts">
  import {
    deadlineText, formText, loadObligations, loadTitles, obligationPrecision, sanctionText, sheetCsv, sheetMarkdown, whyText,
    type ObligationSheet, type PrecisionNote,
  } from "@lawlean/data/reader";
  import type { Source } from "@lawlean/data/source";
  import { unitLabel } from "@lawlean/data/uid";
  import Async from "../lib/Async.svelte";
  import { t } from "../lib/i18n.svelte";
  import "../lib/readerKo";
  import { lawHref, unitHref } from "../lib/router.svelte";

  let { source, law }: { source: Source; law: string } = $props();
  const data = $derived(Promise.all([loadObligations(source, law), loadTitles(source), source.analysisText("manifest.json")]));
  let actor = $state("");
  let onlyUncertain = $state(false);

  /** Counts recorded when the stage was adopted; shown only when the manifest has no precision of its own. */
  const ADOPTED: PrecisionNote = { text: "", counts: { correct: 21, partly: 7, wrong: 2, judged: 30 } };

  function download(name: string, mime: string, body: string) {
    const url = URL.createObjectURL(new Blob([body], { type: mime }));
    const a = document.createElement("a");
    a.href = url;
    a.download = name;
    a.click();
    setTimeout(() => URL.revokeObjectURL(url), 1000);
  }
  const chosen = () => actor || null;
</script>

<Async promise={data}>
  {#snippet children([sheet, titles, manifest]: [ObligationSheet | null, Map<string, string>, string | null])}
    {@const prec = obligationPrecision(manifest) ?? ADOPTED}
    {@const precText = prec.counts ? `${t("Agent-judged precision")}: ${prec.counts.correct} ${t("correct")}, ${prec.counts.partly} ${t("partly")}, ${prec.counts.wrong} ${t("wrong")} / ${prec.counts.judged} ${t("judged")}` : prec.text}
    <div class="page duties" data-testid="duties-view">
      {#if !sheet}
        <h1>{t("Obligation sheet")}</h1>
        <p class="state" data-testid="duties-missing">{t("No obligation sheet for this law in this data set.")} <a href={lawHref(law)}><code>{law}</code></a></p>
      {:else}
        <p class="crumbs muted small"><a href={lawHref(law)}>{sheet.title ?? law}</a></p>
        <h1>{t("Obligation sheet")}: {sheet.title ?? law}</h1>
        <p class="notice small" data-testid="duties-notice"><b>{t("Review aid, not legal advice")}.</b>
          <span data-testid="duties-precision">{precText}</span>
          {#if sheet.later_text}<span class="badge warn">{t("Later text")}</span>{/if}</p>
        <p class="toolbar small">
          <label>{t("Actor")}
            <select bind:value={actor} data-testid="duties-actor">
              <option value="">{t("All actors")}</option>
              {#each sheet.actors ?? [] as a (a.actor + a.class)}<option value={a.actor}>{a.actor} ({a.n})</option>{/each}
            </select></label>
          <label><input type="checkbox" bind:checked={onlyUncertain} /> {t("Only uncertain rows")}</label>
          <button type="button" data-testid="export-md" onclick={() => download(`${law}-duties.md`, "text/markdown;charset=utf-8", sheetMarkdown(sheet, { titles, actor: chosen(), precision: precText }))}>{t("Export Markdown")}</button>
          <button type="button" data-testid="export-csv" onclick={() => download(`${law}-duties.csv`, "text/csv;charset=utf-8", sheetCsv(sheet, { titles, actor: chosen() }))}>{t("Export CSV")}</button>
          <button type="button" onclick={() => navigator.clipboard.writeText(sheetMarkdown(sheet, { titles, actor: chosen(), precision: precText }))}>{t("Copy Markdown")}</button>
        </p>
        {#each (sheet.actors ?? []).filter((a) => !actor || a.actor === actor) as a (a.actor + a.class)}
          <section data-testid="duties-actor-block">
            <h2>{a.actor} <span class="muted small">{a.class} · {a.n}{a.n_uncertain ? ` · ${a.n_uncertain} ?` : ""}</span></h2>
            <table class="small">
              <thead><tr><th>{t("Unit")}</th><th>{t("Filing")}</th><th>{t("To")}</th><th>{t("Deadline")}</th><th>{t("Form")}</th><th>{t("Sanction for breach")}</th></tr></thead>
              <tbody>
                {#each a.items.filter((i) => !onlyUncertain || i.uncertain) as it (it.unit)}
                  <tr class:uncertain={it.uncertain} data-uid={it.unit}>
                    <td><a href={unitHref(it.unit)}>{unitLabel(it.unit)}</a>{#if it.uncertain} <span class="badge warn" title={whyText(it.why)}>?</span>{/if}
                      {#if it.uncertain}<div class="muted">{whyText(it.why)}</div>{/if}</td>
                    <td>{(it.filings ?? []).map((f) => f.noun).join(", ")}</td>
                    <td>{(it.to ?? []).join(", ")}</td>
                    <td>{(it.deadline ?? []).map(deadlineText).join(", ")}</td>
                    <td>{(it.forms ?? []).slice(0, 3).map((f) => formText(f)).join(", ")}</td>
                    <td>{(it.sanctions ?? []).slice(0, 2).map((s) => `${sanctionText(s)} [${unitLabel(s.unit)}]`).join("; ")}</td>
                  </tr>
                {/each}
              </tbody>
            </table>
          </section>
        {/each}
      {/if}
    </div>
  {/snippet}
</Async>

<style>
  table { border-collapse: collapse; width: 100%; }
  th, td { text-align: left; vertical-align: top; padding: var(--sp-1) var(--sp-2); border-bottom: 1px solid var(--border, currentColor); }
  tr.uncertain td:first-child { border-left: 3px dashed var(--border, currentColor); }
  .notice { border: 1px solid var(--border, currentColor); padding: var(--sp-2) var(--sp-3); }
  .badge { border: 1px solid var(--border, currentColor); padding: 0 var(--sp-2); font-size: 0.8rem; }
  h2 { font-size: 1rem; margin: var(--sp-4) 0 var(--sp-2); }
  .toolbar { display: flex; flex-wrap: wrap; gap: var(--sp-3); align-items: center; }
</style>
