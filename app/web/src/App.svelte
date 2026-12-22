<script lang="ts">
  import { untrack } from "svelte";
  import { DataSourceError } from "@lawlean/data/contract";
  import { createSource } from "@lawlean/data/source";
  import { i18n, setLang, t } from "./lib/i18n.svelte";
  import "./lib/interpKo";
  import DataVersion from "./lib/DataVersion.svelte";
  import LineageDialog from "./lib/LineageDialog.svelte";
  import { router, searchHref } from "./lib/router.svelte";
  import { applyTheme, savedTheme, THEMES, type Theme } from "./lib/theme";
  import AnalysisView from "./views/AnalysisView.svelte";
  import ArticleView from "./views/ArticleView.svelte";
  import ConflictView from "./views/ConflictView.svelte";
  import PairView from "./views/PairView.svelte";
  import SearchView from "./views/SearchView.svelte";
  import Home from "./views/Home.svelte";
  import JobsView from "./views/JobsView.svelte";
  import StatsView from "./views/StatsView.svelte";
  import LawView from "./views/LawView.svelte";
  import NoData from "./views/NoData.svelte";
  import PrecedentsView from "./views/PrecedentsView.svelte";
  import WordsView from "./views/WordsView.svelte";

  const source = createSource();
  // Line drawings: a globe and code brackets.
  const SITE_ICON = "M12 3a9 9 0 1 0 0 18a9 9 0 0 0 0-18ZM3 12h18M12 3c-5 5-5 13 0 18M12 3c5 5 5 13 0 18";
  const SOURCE_ICON = "M8 7l-5 5 5 5M16 7l5 5-5 5M14 4l-4 16";
  let query = $state("");
  let box: HTMLInputElement;
  function search(e: SubmitEvent) {
    e.preventDefault();
    if (query.trim()) location.hash = searchHref(query.trim());
  }
  /** "/" goes to the search box, unless the user is typing somewhere. */
  function slash(e: KeyboardEvent) {
    if (e.key !== "/" || (e.target instanceof Element && e.target.closest("input, textarea, select"))) return;
    e.preventDefault();
    box.focus();
    box.select();
  }
  let theme: Theme = $state(savedTheme());

  // Whether there is an export tree to read. Asked again on navigation until there is one, so data that appears
  // later is picked up. Other failures are left to the views, which show them.
  let hasData: boolean | null = $state(null);
  async function checkData(): Promise<void> {
    try {
      await source.info();
      hasData = true;
    } catch (e) {
      hasData = !(e instanceof DataSourceError && e.code === "not_found");
    }
  }
  $effect(() => {
    void router.route;
    if (untrack(() => hasData) !== true) void checkData();
  });
</script>

<svelte:window onkeydown={slash} />

<!-- On every page and above the header; it cannot be dismissed. The sign and the words carry it, not the colour. -->
<div class="disclaimer" role="note" data-testid="disclaimer">
  <span class="sign" aria-hidden="true">!</span>
  <p>{t("This analysis is not complete. It contains many inaccuracies. This material does not replace legal interpretation.")}</p>
  {#if hasData}<DataVersion {source} />{/if}
</div>

<header>
  {#if source.canRun}
    <!-- The desktop window has no browser buttons. -->
    <button type="button" aria-label={t("Back")} onclick={() => history.back()}>←</button>
    <button type="button" aria-label={t("Forward")} onclick={() => history.forward()}>→</button>
  {/if}
  <a class="brand" href="#/"><img src={`${import.meta.env.BASE_URL}lawlean-mark-dark.svg`} alt="" width="24" height="24" />Lawlean</a>
  <nav>
    <a href="#/" aria-current={router.route.view === "home" ? "page" : undefined}>{t("Laws")}</a>
    <a href="#/words" aria-current={router.route.view === "words" ? "page" : undefined}>{t("Words")}</a>
    <a href="#/map" aria-current={router.route.view === "map" ? "page" : undefined}>{t("Map")}</a>
    <a href="#/structure/matrix" aria-current={router.route.view === "structure" ? "page" : undefined}>{t("Structure overview")}</a>
    <a href="#/charts" aria-current={router.route.view === "charts" ? "page" : undefined}>{t("Charts")}</a>
    <a href="#/tax" aria-current={router.route.view === "tax" ? "page" : undefined}>{t("Tax chain")}</a>
    <a href="#/precedents" aria-current={router.route.view === "precedents" ? "page" : undefined}>{t("Decisions")}</a>
    {#if source.canRun}<a href="#/jobs" aria-current={router.route.view === "jobs" ? "page" : undefined}>{t("Jobs")}</a>{/if}
  </nav>
  <form role="search" onsubmit={search}>
    <input type="search" bind:this={box} bind:value={query} aria-label={t("Search")} placeholder={t("Title, citation or ID ( / )")} />
  </form>
  <label>
    <span class="sr-only">{t("Theme")}</span>
    <select bind:value={theme} onchange={() => applyTheme(theme)}>
      {#each THEMES as name (name)}<option value={name}>{t(name)}</option>{/each}
    </select>
  </label>
  <label>
    <span class="sr-only">{t("Language")}</span>
    <select value={i18n.lang} onchange={(e) => setLang(e.currentTarget.value as "en" | "ko")}>
      <option value="en">English</option>
      <option value="ko">한국어</option>
    </select>
  </label>
  <!-- In the desktop app the shell opens these in the default browser (its window-open handler). -->
  <span class="external">
    {#each [["https://lawlean.isaack.dev", "Project site", SITE_ICON], ["https://github.com/Isaac-Kwon/lawlean", "Source code on GitHub", SOURCE_ICON]] as const as [href, name, path] (href)}
      <a {href} target="_blank" rel="noopener noreferrer" aria-label={t(name)} title={t(name)}>
        <svg viewBox="0 0 24 24" width="18" height="18" aria-hidden="true"><path d={path} /></svg>
      </a>
    {/each}
  </span>
</header>

<main>
  {#if router.route.view === "precedents"}
    <PrecedentsView id={router.route.id} />
  {:else if router.route.view === "jobs" && source.canRun}
    <JobsView control={source.run} />
  {:else if hasData === null}
    <p class="muted page" role="status">{t("Loading…")}</p>
  {:else if !hasData}
    <NoData desktop={source.canRun} onretry={checkData} />
  {:else if router.route.view === "law"}
    <LawView {source} law={router.route.law} />
  {:else if router.route.view === "unit"}
    <ArticleView {source} uid={router.route.uid} />
  {:else if router.route.view === "search"}
    <SearchView {source} q={router.route.q} />
  {:else if router.route.view === "conflict"}
    <ConflictView {source} id={router.route.id} />
  {:else if router.route.view === "pair"}
    <PairView {source} a={router.route.a} b={router.route.b} />
  {:else if router.route.view === "words"}
    <WordsView {source} word={router.route.word} />
  {:else if router.route.view === "stats"}
    <StatsView {source} />
  {:else if router.route.view === "map"}
    {#await import("./views/MapView.svelte") then m}<m.default {source} />{/await}
  {:else if router.route.view === "charts"}
    {#await import("./views/ChartsView.svelte") then m}<m.default {source} />{/await}
  {:else if router.route.view === "structure"}
    {#await import("./views/StructureView.svelte") then m}<m.default {source} tab={router.route.tab} />{/await}
  {:else if router.route.view === "read"}
    {#await import("./views/ReadView.svelte") then m}<m.default {source} uid={router.route.uid} />{/await}
  {:else if router.route.view === "tax"}
    {#await import("./views/TaxView.svelte") then m}<m.default {source} arg={router.route.arg} />{/await}
  {:else if router.route.view === "duties"}
    {#await import("./views/DutiesView.svelte") then m}<m.default {source} law={router.route.law} />{/await}
  {:else if router.route.view === "ego"}
    {#await import("./views/EgoView.svelte") then m}<m.default {source} uid={router.route.uid} />{/await}
  {:else if router.route.view === "interp"}
    {#await import("./views/InterpView.svelte") then m}<m.default {source} kind={router.route.kind} id={router.route.id} />{/await}
  {:else if router.route.view === "analysis"}
    <AnalysisView {source} arg={router.route.arg} />
  {:else}
    <Home {source} />
  {/if}
</main>
<LineageDialog />

<style>
  .disclaimer {
    flex: none; display: flex; flex-wrap: wrap; justify-content: center; align-items: center; gap: var(--sp-1) var(--sp-2);
    padding: 6px var(--sp-3);
    background: var(--mark); color: var(--text); border-bottom: 2px solid var(--warn); font-weight: 700;
    text-align: center; word-break: keep-all; overflow-wrap: anywhere;
  }
  .disclaimer p { margin: 0; line-height: 1.45; flex: 0 1 auto; max-width: calc(100% - 2.5em); }
  .sign {
    flex: none; display: grid; place-items: center; width: 1.4em; height: 1.4em; line-height: 1;
    border: 2px solid var(--text); border-radius: var(--radius);
  }
  header {
    display: flex; flex-wrap: wrap; align-items: center; gap: var(--sp-1) var(--sp-4);
    padding: 0 var(--sp-4); min-height: 44px; background: var(--bar); color: var(--bar-text);
  }
  header a { color: var(--bar-text); }
  header button, header select, header input {
    background: transparent; color: var(--bar-text); border-color: color-mix(in srgb, var(--bar-text) 35%, transparent);
  }
  header input::placeholder { color: color-mix(in srgb, var(--bar-text) 75%, transparent); }
  header :focus-visible { outline-color: var(--bar-text); }
  option { background: var(--bg); color: var(--text); }
  .brand { display: inline-flex; align-items: center; gap: var(--sp-2); font-weight: 700; font-size: var(--fs-lg); }
  .brand img { display: block; height: 1.5em; width: auto; }
  nav { display: flex; align-self: stretch; overflow-x: auto; }
  nav a { display: flex; align-items: center; padding: 0 var(--sp-3); border-bottom: 2px solid transparent; white-space: nowrap; min-height: 36px; }
  nav a:hover { text-decoration: none; border-bottom-color: color-mix(in srgb, var(--bar-text) 40%, transparent); }
  nav a[aria-current="page"] { border-bottom-color: var(--bar-text); font-weight: 600; }
  form { flex: 1; display: flex; justify-content: flex-end; min-width: 12rem; }
  form input { width: min(100%, 26rem); }
  select { font-size: var(--fs-sm); }
  .external { display: flex; gap: var(--sp-1); }
  .external a { display: grid; place-items: center; width: 32px; height: 32px; border-radius: var(--radius); }
  .external a:hover { background: color-mix(in srgb, var(--bar-text) 15%, transparent); }
  .external svg { fill: none; stroke: currentColor; stroke-width: 1.8; stroke-linecap: round; stroke-linejoin: round; }
  main { position: relative; flex: 1; min-height: 0; overflow: auto; }
  @media (max-width: 640px) {
    header { padding: var(--sp-1) var(--sp-3); }
    nav { order: 2; width: 100%; }
    nav a { padding: 0 var(--sp-2); }
    form { order: 1; flex: 1 1 0; min-width: 6rem; }
    .external { order: 1; align-items: center; }
    form input { width: 100%; }
    label:first-of-type { margin-left: auto; }
  }
</style>
