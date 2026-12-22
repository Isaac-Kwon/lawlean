<!-- SPDX-License-Identifier: Apache-2.0 -->
<script lang="ts">
  import {
    byStage, chainMarkdown, impactIndex, impactOf, inputsOf, koreanOf, loadTaxView, quantityOf, rateText, snippet, tableOf, TAX_NOTICE, textUnits, unitTexts, won, wonKo,
    type TaxQuantity, type TaxView, type UnitText,
  } from "@lawlean/data/tax";
  import type { Source } from "@lawlean/data/source";
  import { lawOf, unitLabel } from "@lawlean/data/uid";
  import { loadTitles } from "@lawlean/data/reader";
  import Async from "../lib/Async.svelte";
  import { i18n, t } from "../lib/i18n.svelte";
  import "../lib/taxKo";
  import { taxHref, unitHref } from "../lib/router.svelte";
  import ImpactPanel from "./ImpactPanel.svelte";

  let { source, arg }: { source: Source; arg: string } = $props();
  // The export carries no statute text: operation text, delegation context and headings are read from the corpus by unit uid.
  const data = $derived(
    Promise.all([loadTaxView(source), loadTitles(source)]).then(async ([v, titles]) => {
      const texts = v ? await unitTexts(source, textUnits(v)) : new Map<string, UnitText>();
      return [v, titles, texts] as [TaxView | null, Map<string, string>, Map<string, UnitText>];
    }),
  );
  const articleArg = $derived(arg.startsWith("impact/") ? arg.slice("impact/".length) : "");
  const label = (uid: string, titles: Map<string, string>) => `${titles.get(lawOf(uid)) ?? lawOf(uid)} ${unitLabel(uid)}`;
  const STAGE: Record<string, string> = {
    income: "Income by kind", aggregate: "Aggregation", base: "Tax base", rate: "Rate", tax: "Tax amounts", adjust: "Credits, reductions, surcharges",
    prepaid: "Already paid", final: "Amount payable", local: "Local income tax",
  };
  const ROLE: Record<string, string> = { defines: "defines", computes: "computes", uses: "uses", delegates: "delegates", overlay: "overlay", table: "rate table" };

  function pick(v: TaxView): TaxQuantity | undefined {
    return arg && !articleArg ? quantityOf(v, arg) : undefined;
  }
  function download(name: string, body: string) {
    const url = URL.createObjectURL(new Blob([body], { type: "text/markdown;charset=utf-8" }));
    const a = document.createElement("a");
    a.href = url;
    a.download = name;
    a.click();
    setTimeout(() => URL.revokeObjectURL(url), 1000);
  }
</script>

<Async promise={data}>
  {#snippet children([v, titles, texts]: [TaxView | null, Map<string, string>, Map<string, UnitText>])}
    <div class="page tax" data-testid="tax-view">
      <h1>{t("How the chain is computed")}</h1>
      <p class="notice small" data-testid="tax-notice">{t(TAX_NOTICE)}</p>
      {#if !v}
        <p class="state" data-testid="tax-missing">{t("No tax chain in this data set.")}</p>
      {:else}
        {@const q = pick(v)}
        <p class="small muted" data-testid="tax-meta">
          {v.counts.quantities} {t("quantities")} · {v.counts.operations} {t("operations")} · {v.counts.delegations} {t("delegations")} · {v.counts.tables_parsed} {t("rate tables")}
          {#if v.counts.tables_unparsed}({v.counts.tables_unparsed} {t("tables not parsed")}){/if}
          {#if v.meta.rule_table_sha256}· {t("rule table")} <code>{v.meta.rule_table_sha256.slice(0, 12)}</code>{/if}
        </p>
        <p class="toolbar small">
          <a href={taxHref()} class:current={!arg}>{t("Chain")}</a>
          <a href={taxHref(`impact/${impactIndex(v)[0]?.article ?? ""}`)} class:current={!!articleArg} data-testid="tax-drafter-link">{t("Drafter: impact of an article")}</a>
          <button type="button" data-testid="tax-export-md" onclick={() => download("tax-chain.md", chainMarkdown(v, (u) => label(u, titles)))}>{t("Export Markdown")}</button>
        </p>

        {#if articleArg}
          {@const imp = impactOf(v, articleArg)}
          {@const idx = impactIndex(v)}
          <section data-testid="tax-impact">
            <h2>{t("If this article changes")}</h2>
            <p class="small"><label>{t("Article")}
              <select value={imp?.article ?? ""} data-testid="tax-impact-select" onchange={(e) => (location.hash = taxHref(`impact/${e.currentTarget.value}`))}>
                {#each idx as i (i.article)}<option value={i.article}>{label(i.article, titles)} ({i.downstream})</option>{/each}
              </select></label>
              <a href={unitHref(articleArg)}>{t("Open the article")}</a></p>
            {#if !imp}
              <p class="state">{t("This article holds no item of the chain.")}</p>
            {:else}
              <h3>{t("Quantities it touches")} ({imp.direct.length})</h3>
              <ul class="small" data-testid="tax-impact-direct">
                {#each imp.direct as d (d.node)}
                  <li><a href={taxHref(d.node)}>{d.korean}</a> <span class="muted">{d.roles.map((r) => t(ROLE[r] ?? r)).join(", ")}</span></li>
                {/each}
              </ul>
              <h3>{t("Quantities computed from them")} ({imp.downstream.length})</h3>
              <ul class="small" data-testid="tax-impact-down">
                {#each imp.downstream as d (d.node)}
                  <li><a href={taxHref(d.node)}>{d.korean}</a> <span class="muted">{t("step")} {d.depth}</span></li>
                {/each}
                {#if !imp.downstream.length}<li class="muted">{t("None recorded")}</li>{/if}
              </ul>
              <p class="muted small">{t("Candidates found by the operation edges; whether an amount really changes depends on the wording of the amendment.")}</p>
            {/if}
            <ImpactPanel {source} article={imp?.article ?? articleArg} />
          </section>
        {:else}
          <div class="cols">
            <nav class="spine" aria-label={t("Chain")} data-testid="tax-spine">
              {#each byStage(v) as g (g.stage)}
                <h2>{t(STAGE[g.stage] ?? g.stage)}</h2>
                <ul class="small">
                  {#each g.items as it (it.id)}
                    <li><a href={taxHref(it.id)} class:current={q?.id === it.id} data-q={it.id}>{it.korean}</a>
                      {#if !it.computed_by.length}<span class="muted" title={t("No operation found in the text")}>·</span>{/if}</li>
                  {/each}
                </ul>
              {/each}
            </nav>
            <section class="detail" data-testid="tax-detail">
              {#if !q}
                <p class="state">{t("Choose a quantity on the left to see how the text computes it.")}</p>
              {:else}
                <h2>{q.korean} <span class="badge">{q.law}</span>{#if q.status === "not_yet_effective"} <span class="badge warn">{t("Later text")}</span>{/if}</h2>
                <h3>{t("Defined or headed at")} ({q.defined_total})</h3>
                <p class="small" data-testid="tax-defined">
                  {#each q.defined_at as h (h.uid)}<a href={unitHref(h.uid)}>{label(h.uid, titles)}</a>{" "}{/each}
                  {#if q.defined_total > q.defined_at.length}<span class="muted">+{q.defined_total - q.defined_at.length}</span>{/if}
                </p>
                <h3>{t("Computed from")}</h3>
                {#if !q.computed_by.length}
                  <p class="muted small" data-testid="tax-nocompute">{t("No operation found in the text")}</p>
                {:else}
                  <p class="small" data-testid="tax-inputs">{#each inputsOf(q) as n (n)}<a class="chip" href={taxHref(n)}>{koreanOf(v, n)}</a>{" "}{/each}</p>
                  <ul class="small" data-testid="tax-ops">
                    {#each q.computed_by as o (o.id)}
                      <li><a href={unitHref(o.unit)}>{label(o.unit, titles)}</a>
                        <span class="muted">{o.operations.join(", ")}{o.confidence ? ` · ${o.confidence}` : ""}</span>
                        {#if o.cross_status}<span class="badge warn">{t("Mixes versions")}</span>{/if}
                        {#if (o.text ?? texts.get(o.unit)?.text)}<div class="quote" data-testid="tax-op-text">{snippet(o.text ?? texts.get(o.unit)?.text ?? "")}</div>{/if}</li>
                    {/each}
                  </ul>
                {/if}
                {#if q.delegated.length}
                  <h3>{t("Amounts delegated to a lower rule")}</h3>
                  <ul class="small" data-testid="tax-delegated">
                    {#each q.delegated as d (d.id)}
                      <li><b>{d.phrase}</b> <a href={unitHref(d.unit)}>{label(d.unit, titles)}</a>
                        {#if d.to_units.length}→ {#each d.to_units as u (u)}<a href={unitHref(u)}>{label(u, titles)}</a>{" "}{/each}
                          {#if d.to_count > d.to_units.length}<span class="muted">+{d.to_count - d.to_units.length}</span>{/if}
                        {:else}<span class="muted">→ {t("not resolved")}</span>{/if}
                        {#if (d.context ?? texts.get(d.unit)?.text)}<div class="quote" data-testid="tax-deleg-text">{snippet(d.context ?? texts.get(d.unit)?.text ?? "")}</div>{/if}</li>
                    {/each}
                  </ul>
                {/if}
                {#each q.tables as tid (tid)}
                  {@const tb = tableOf(v, tid)}
                  {#if tb}
                    <h3>{t("Rate table")}: {tb.heading ?? texts.get(tb.unit)?.title ?? ""} <a href={unitHref(tb.unit)}>{label(tb.unit, titles)}</a></h3>
                    <table class="small" data-testid="tax-table">
                      <thead><tr><th>{t("From (excl.)")}</th><th>{t("Up to (incl.)")}</th><th>{t("Fixed amount")}</th><th>{t("Rate on the excess")}</th></tr></thead>
                      <tbody>
                        {#each tb.rows as r, i (i)}
                          <tr>
                            <td class="num">{r.lower == null ? "-" : i18n.lang === "ko" ? wonKo(r.lower) : won(r.lower)}</td>
                            <td class="num">{r.upper == null ? "-" : i18n.lang === "ko" ? wonKo(r.upper) : won(r.upper)}</td>
                            <td class="num">{r.base == null ? "-" : won(r.base)}</td>
                            <td class="num">{rateText(r.rate_num, r.rate_den)}</td>
                          </tr>
                        {/each}
                      </tbody>
                    </table>
                    <p class="muted small">{t("Amounts are whole won and rates exact fractions, read from the statute table.")}</p>
                  {/if}
                {/each}
                {#if q.overlays.length}
                  <h3>{t("Companion-law items acting on it")} ({q.overlays.length})</h3>
                  <ul class="small" data-testid="tax-overlays">
                    {#each q.overlays.slice(0, 8) as o (o.id)}
                      <li><a href={unitHref(o.unit)}>{label(o.unit, titles)}</a> {o.heading ?? texts.get(o.unit)?.title ?? ""} <span class="muted">{o.overlay}</span></li>
                    {/each}
                    {#if q.overlays.length > 8}<li class="muted">+{q.overlays.length - 8}</li>{/if}
                  </ul>
                {/if}
                <p class="small"><a href={taxHref(`impact/${q.defined_at[0]?.uid.split(".").slice(0, 2).join(".") ?? ""}`)}>{t("Drafter: impact of an article")}</a></p>
              {/if}
            </section>
          </div>
        {/if}
      {/if}
    </div>
  {/snippet}
</Async>

<style>
  .notice { border: 1px solid var(--border, currentColor); padding: var(--sp-2) var(--sp-3); }
  .cols { display: grid; grid-template-columns: minmax(12rem, 18rem) 1fr; gap: var(--sp-5, 1.5rem); }
  .spine h2 { font-size: 0.95rem; margin: var(--sp-3) 0 var(--sp-1); }
  .spine ul { margin: 0; padding-left: var(--sp-4, 1rem); }
  .detail h3 { font-size: 1rem; margin: var(--sp-4) 0 var(--sp-2); }
  .toolbar { display: flex; flex-wrap: wrap; gap: var(--sp-3); align-items: center; }
  a.current { font-weight: 600; text-decoration: underline; }
  .badge { border: 1px solid var(--border, currentColor); padding: 0 var(--sp-2); font-size: 0.8rem; }
  .chip { border: 1px solid var(--border, currentColor); padding: 0 var(--sp-2); }
  .quote { color: var(--muted, inherit); margin: var(--sp-1) 0 var(--sp-3); white-space: pre-wrap; }
  table { border-collapse: collapse; }
  th, td { text-align: left; padding: var(--sp-1) var(--sp-3); border-bottom: 1px solid var(--border, currentColor); }
  td.num { text-align: right; font-variant-numeric: tabular-nums; }
  @media (max-width: 40rem) { .cols { grid-template-columns: 1fr; } }
</style>
