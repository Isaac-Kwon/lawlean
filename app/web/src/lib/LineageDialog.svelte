<script lang="ts">
  import type { Step } from "@lawlean/data/provenance";
  import { t } from "./i18n.svelte";
  import { router } from "./router.svelte";
  import { lineage } from "./trace.svelte";

  let dialog: HTMLDialogElement | undefined = $state();
  $effect(() => {
    if (lineage.open && dialog && !dialog.open) dialog.showModal();
  });
  // A navigation closes it: the item it describes is gone.
  $effect(() => {
    void router.route;
    dialog?.close();
  });

  const METHODS: Record<string, string> = {
    source: "source", rule: "Rules", model: "Model", api: "law.go.kr API", unknown: "Origin unknown",
    browser: "Computed in browser",
  };
  const text = (v: unknown): string =>
    typeof v === "string" ? t(v) : Array.isArray(v) && !v.length ? t("none") : typeof v === "boolean" ? t(v ? "yes" : "no")
    : typeof v === "object" ? JSON.stringify(v, null, 1) : String(v);
  const empty = (v: unknown) => v === null || v === undefined || v === "";
  const recorded = (s: Step) => s.method !== null;
</script>

<dialog bind:this={dialog} aria-labelledby="lineage-title" onclose={() => (lineage.open = null)} data-testid="lineage">
  {#if lineage.open}
    <header>
      <h2 id="lineage-title">{t("How this was made")}: {lineage.open.title}</h2>
      <button type="button" onclick={() => dialog?.close()}>{t("Close")}</button>
    </header>
    {#await lineage.open.load}
      <p class="muted" role="status">{t("Loading…")}</p>
    {:then list}
      <ol>
        {#each list as s (s.id)}
          <li data-step={s.id}>
            <h3>{t(s.title)} <span class="badge">{s.method ? t(METHODS[s.method] ?? s.method) : t("not recorded")}</span></h3>
            {#if s.name}<p class="small">{s.name}</p>{/if}
            <dl>
              {#if recorded(s) && s.id !== "browser" && s.id !== "corpus"}
                <dt>{t("run")}</dt><dd class:none={!s.runId}>{s.runId ?? (s.id === "export" || s.id === "slots" || s.id === "lean" ? t("part of the export") : t("not recorded"))}</dd>
              {/if}
              {#if recorded(s) && s.id !== "browser"}
                <dt>{t(s.id === "corpus" ? "pinned commit" : "code commit")}</dt><dd class:none={!s.commit}>{s.commit ?? t("not recorded")}</dd>
              {/if}
              {#each s.facts as [k, v], i (i)}
                <dt>{t(k)}</dt>
                {#if empty(v)}<dd class="none">{t("not recorded")}</dd>
                {:else if typeof v === "object" && !(Array.isArray(v) && !v.length)}<dd><pre>{text(v)}</pre></dd>
                {:else}<dd>{text(v)}</dd>{/if}
              {/each}
            </dl>
          </li>
        {/each}
      </ol>
    {:catch error}
      <p class="error" role="alert">{error.message}</p>
    {/await}
  {/if}
</dialog>

<style>
  dialog {
    width: min(46em, 94vw); max-height: 85vh; padding: var(--sp-3); overflow: auto; background: var(--bg); color: var(--text);
    border: 1px solid var(--border); border-radius: var(--radius);
  }
  dialog::backdrop { background: rgb(0 0 0 / 0.4); }
  header { display: flex; gap: var(--sp-3); align-items: start; justify-content: space-between; }
  h2 { margin: 0; font-size: var(--fs-lg); overflow-wrap: anywhere; }
  h3 { margin: var(--sp-2) 0 var(--sp-1); font-size: var(--fs); }
  p { margin: 0; }
  dl { display: grid; grid-template-columns: minmax(6em, max-content) minmax(0, 1fr); gap: 0 var(--sp-3); margin: 0; font-size: var(--fs-sm); }
  dt { color: var(--muted); }
  dd { margin: 0; overflow-wrap: anywhere; }
  dd.none { color: var(--muted); font-style: italic; }
  pre { margin: 0; white-space: pre-wrap; font-size: var(--fs-sm); }
</style>
