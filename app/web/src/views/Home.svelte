<script lang="ts">
  import type { LawSummary } from "@lawlean/data/contract";
  import type { Source } from "@lawlean/data/source";
  import Async from "../lib/Async.svelte";
  import { t } from "../lib/i18n.svelte";
  import { lawHref } from "../lib/router.svelte";

  let { source }: { source: Source } = $props();
  let q = $state("");
  let kind = $state("");
  let hasSym = $state(false);
  let order = $state<"title" | "effective">("title");
  const PAGE = 100;
  let shown = $state(PAGE);
  const korean = new Intl.Collator("ko");
  const date = (l: LawSummary) => l.effective ?? l.issued ?? "";

  const list = $derived(source.listLaws({ q, kinds: kind ? [kind] : [], hasSym: hasSym || undefined }).then((p) => ({
    total: p.total,
    items: [...p.items].sort((a, b) => (order === "effective" ? date(b).localeCompare(date(a)) : 0) || korean.compare(a.title, b.title)),
  })));
  const kinds = $derived(source.listLaws().then((p) => [...new Set(p.items.map((l) => l.kind))].sort()));
  /** A changed filter starts from the first rows again. */
  const restart = () => (shown = PAGE);
</script>

<div class="page">
  <h1>{t("Laws")}</h1>
  <p class="small"><a href="#/interp" data-testid="interp-link">{t("Interpretation outputs")}</a></p>
  <div class="toolbar filters">
    <input type="search" bind:value={q} oninput={restart} placeholder={t("Search law titles")} aria-label={t("Search law titles")} />
    {#await kinds then options}
      <select bind:value={kind} onchange={restart} aria-label={t("Kind")}>
        <option value="">{t("All kinds")}</option>
        {#each options as k (k)}<option value={k}>{k}</option>{/each}
      </select>
    {/await}
    <select bind:value={order} onchange={restart} aria-label={t("Order")}>
      <option value="title">{t("By title")}</option>
      <option value="effective">{t("Newest effective date")}</option>
    </select>
    <label><input type="checkbox" bind:checked={hasSym} onchange={restart} /> {t("Only laws with sym results")}</label>
  </div>
  <Async promise={list}>
    {#snippet children(page)}
      <p class="muted small" role="status">{t("Results")}: {page.total.toLocaleString()}</p>
      {#if page.items.length}
        <table class="laws">
          <thead><tr><th>{t("Title")}</th><th class="wide">{t("Kind")}</th><th class="wide">{t("Effective")}</th><th class="num wide">{t("Articles")}</th><th class="wide"><span class="sr-only">{t("Analysis")}</span></th></tr></thead>
          <tbody>
            {#each page.items.slice(0, shown) as law (law.law_uid)}
              <tr>
                <td class="title">
                  <a href={lawHref(law.law_uid)}>{law.title}</a>
                  <span class="narrow muted small">{law.kind} · {date(law)} · {t("Articles")} {law.n_articles}</span>
                </td>
                <td class="wide nowrap">{law.kind}</td>
                <td class="wide nowrap muted">{date(law)}</td>
                <td class="num wide">{law.n_articles}</td>
                <td class="wide nowrap">{#if law.has_sym}<span class="badge">sym</span>{/if} {#if law.has_lean}<span class="badge">Lean</span>{/if}</td>
              </tr>
            {/each}
          </tbody>
        </table>
        {#if page.items.length > shown}
          <p class="more"><button type="button" onclick={() => (shown += PAGE)}>{t("Show more")}</button> <span class="muted small">{shown.toLocaleString()} / {page.items.length.toLocaleString()}</span></p>
        {/if}
      {:else}
        <p class="state">{t("No results")}</p>
      {/if}
    {/snippet}
  </Async>
  <Async promise={source.info()}>
    {#snippet children(info)}
      <p class="muted small data">
        {t("Data")}: {info.schema} · {Object.entries(info.counts).map(([k, n]) => `${t(k)} ${n.toLocaleString()}`).join(" · ")} · {t("Statute text")}: {info.corpus_pins.map((p) => `${p.repo} @ ${p.tag}`).join(", ")}
      </p>
    {/snippet}
  </Async>
</div>

<style>
  .filters input[type="search"] { flex: 1; min-width: 14rem; }
  .title { font-size: var(--fs-read); word-break: keep-all; overflow-wrap: anywhere; width: 100%; }
  .narrow { display: none; }
  .more { display: flex; gap: var(--sp-3); align-items: center; }
  .data { margin-top: var(--sp-6); overflow-wrap: anywhere; }
  @media (max-width: 640px) {
    .wide { display: none; }
    .narrow { display: block; }
  }
</style>
