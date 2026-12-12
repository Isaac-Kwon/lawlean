<script lang="ts">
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
  import PrecedentsView from "./views/PrecedentsView.svelte";
  import WordsView from "./views/WordsView.svelte";

  const source = createSource();
  let theme: Theme = $state(savedTheme());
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
  {#if router.route.view === "law"}
    <LawView {source} law={router.route.law} />
  {:else if router.route.view === "unit"}
    <ArticleView {source} uid={router.route.uid} />
  {:else if router.route.view === "words"}
    <WordsView {source} word={router.route.word} />
  {:else if router.route.view === "stats"}
    <StatsView {source} />
  {:else if router.route.view === "precedents"}
    <PrecedentsView id={router.route.id} />
  {:else if router.route.view === "analysis"}
    <AnalysisView {source} arg={router.route.arg} />
  {:else if router.route.view === "jobs" && source.canRun}
    <JobsView control={source.run} />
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
