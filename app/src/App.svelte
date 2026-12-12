<script lang="ts">
  import { untrack } from "svelte";
  import { DataSourceError } from "./data/contract";
  import { createSource } from "./data/source";
  import { i18n, setLang, t } from "./lib/i18n.svelte";
  import { router } from "./lib/router.svelte";
  import { applyTheme, savedTheme, THEMES, type Theme } from "./lib/theme";
  import AnalysisView from "./views/AnalysisView.svelte";
  import ArticleView from "./views/ArticleView.svelte";
  import Home from "./views/Home.svelte";
  import JobsView from "./views/JobsView.svelte";
  import StatsView from "./views/StatsView.svelte";
  import LawView from "./views/LawView.svelte";
  import NoData from "./views/NoData.svelte";
  import PrecedentsView from "./views/PrecedentsView.svelte";
  import WordsView from "./views/WordsView.svelte";

  const source = createSource();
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

<header>
  <a class="brand" href="#/">Lawlean</a>
  <nav>
    <a href="#/" aria-current={router.route.view === "home" ? "page" : undefined}>{t("Laws")}</a>
    <a href="#/words" aria-current={router.route.view === "words" ? "page" : undefined}>{t("Words")}</a>
    <a href="#/stats" aria-current={router.route.view === "stats" ? "page" : undefined}>{t("Statistics")}</a>
    <a href="#/analysis" aria-current={router.route.view === "analysis" ? "page" : undefined}>{t("Analysis")}</a>
    <a href="#/precedents" aria-current={router.route.view === "precedents" ? "page" : undefined}>{t("Decisions")}</a>
    {#if source.canRun}<a href="#/jobs" aria-current={router.route.view === "jobs" ? "page" : undefined}>{t("Jobs")}</a>{/if}
  </nav>
  <span class="spacer"></span>
  <label>
    <span>{t("Theme")}</span>
    <select bind:value={theme} onchange={() => applyTheme(theme)}>
      {#each THEMES as name (name)}<option value={name}>{t(name)}</option>{/each}
    </select>
  </label>
  <label>
    <span>{t("Language")}</span>
    <select value={i18n.lang} onchange={(e) => setLang(e.currentTarget.value as "en" | "ko")}>
      <option value="en">English</option>
      <option value="ko">한국어</option>
    </select>
  </label>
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
  {:else if router.route.view === "words"}
    <WordsView {source} word={router.route.word} />
  {:else if router.route.view === "stats"}
    <StatsView {source} />
  {:else if router.route.view === "analysis"}
    <AnalysisView {source} arg={router.route.arg} />
  {:else}
    <Home {source} />
  {/if}
</main>

<style>
  header {
    display: flex; flex-wrap: wrap; align-items: center; gap: var(--sp-3);
    padding: var(--sp-1) var(--sp-3); background: var(--bar); color: var(--bar-text);
  }
  header a { color: var(--bar-text); }
  header a[aria-current="page"] { text-decoration: underline; }
  .brand { font-weight: 700; }
  .spacer { flex: 1; }
  label { display: flex; align-items: center; gap: var(--sp-1); font-size: var(--fs-sm); }
  main { flex: 1; min-height: 0; overflow: auto; }
</style>
