<script lang="ts">
  import type { Source } from "../data/source";
  import Async from "../lib/Async.svelte";
  import { t } from "../lib/i18n.svelte";
  import { lawHref } from "../lib/router.svelte";

  let { source }: { source: Source } = $props();
  let q = $state("");
  let kind = $state("");
  let hasSym = $state(false);
  const PAGE = 200;

  const list = $derived(source.listLaws({ q, kinds: kind ? [kind] : [], hasSym: hasSym || undefined, limit: PAGE }));
  const kinds = $derived(source.listLaws().then((p) => [...new Set(p.items.map((l) => l.kind))].sort()));
</script>

<div class="page">
  <h1>{t("Laws")}</h1>
  <div class="toolbar">
    <input type="search" bind:value={q} placeholder={t("Search law titles")} aria-label={t("Search law titles")} />
    {#await kinds then options}
      <select bind:value={kind} aria-label={t("Kind")}>
        <option value="">{t("All kinds")}</option>
        {#each options as k (k)}<option value={k}>{k}</option>{/each}
      </select>
    {/await}
    <label><input type="checkbox" bind:checked={hasSym} /> {t("Only laws with sym results")}</label>
  </div>
  <Async promise={list}>
    {#snippet children(page)}
      <p class="muted small" role="status">{t("Results")}: {page.total}</p>
      {#if page.items.length}
        <table>
          <thead><tr><th>{t("Title")}</th><th>{t("Kind")}</th><th>{t("Effective")}</th><th class="num">{t("Articles")}</th><th></th></tr></thead>
          <tbody>
            {#each page.items as law (law.law_uid)}
              <tr>
                <td><a href={lawHref(law.law_uid)}>{law.title}</a></td>
                <td>{law.kind}</td>
                <td>{law.effective ?? law.issued ?? ""}</td>
                <td class="num">{law.n_articles}</td>
                <td>{#if law.has_sym}<span class="badge">sym</span>{/if} {#if law.has_lean}<span class="badge">Lean</span>{/if}</td>
              </tr>
            {/each}
          </tbody>
        </table>
      {:else}
        <p>{t("No results")}</p>
      {/if}
    {/snippet}
  </Async>
  <Async promise={source.info()}>
    {#snippet children(info)}
      <p class="muted small">
        {t("Data")}: {info.schema} · {Object.entries(info.counts).map(([k, n]) => `${t(k)} ${n.toLocaleString()}`).join(" · ")} · {t("Statute text")}: {info.corpus_pins.map((p) => `${p.repo} @ ${p.tag}`).join(", ")}
      </p>
    {/snippet}
  </Async>
</div>
