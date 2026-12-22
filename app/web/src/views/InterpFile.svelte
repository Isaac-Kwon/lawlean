<script lang="ts">
  import type { InterpBlob, InterpTrack } from "@lawlean/data/contract";
  import { capText, formatBytes, repoUrl, textKind } from "@lawlean/data/interp";
  import type { Source } from "@lawlean/data/source";
  import Async from "../lib/Async.svelte";
  import { t } from "../lib/i18n.svelte";
  import LeanCode from "../lib/LeanCode.svelte";
  import "../lib/interpKo";

  // One stored file of an interpretation output: Lean through LeanCode, anything else as monospace text.
  let { source, track, path, sha256, size }: {
    source: Source;
    track: InterpTrack | "studies";
    /** Path in the run; it decides Lean (`.lean`) and the batch files the site does not carry. */
    path: string;
    sha256: string;
    size: number;
  } = $props();

  let all = $state(false);
  const blob: Promise<InterpBlob> = $derived(source.interpBlob(track, { path, sha256 }));
  const repo = $derived(repoUrl(track, sha256, path));
</script>

<div class="file" data-testid="interp-file">
  <Async promise={blob}>
    {#snippet children(b)}
      {#if b.kind === "repo_only"}
        <p class="muted small" data-testid="interp-repo-only">{t("Only in the repository: the site does not carry raw message batches.")} <a href={b.url} target="_blank" rel="noopener noreferrer">{t("Open in repository")}</a></p>
      {:else if b.kind === "missing"}
        <p class="state error" role="alert">{t(b.message)} <a href={repo} target="_blank" rel="noopener noreferrer">{t("Open in repository")}</a></p>
      {:else}
        {@const c = capText(b.text, all ? Infinity : undefined)}
        <p class="muted small">{formatBytes(size)}
          {#if c.truncated} · {t("Showing the first part of the file.")} <button type="button" onclick={() => (all = true)}>{t("Show all")}</button>{/if}
          · <a href={repo} target="_blank" rel="noopener noreferrer">{t("Open in repository")}</a></p>
        {#if textKind(path) === "lean"}
          <LeanCode code={c.shown} />
        {:else}
          <pre><code>{c.shown}</code></pre>
        {/if}
      {/if}
    {/snippet}
  </Async>
</div>

<style>
  .file { margin: var(--sp-1) 0 var(--sp-3); }
  pre { margin: var(--sp-1) 0; padding: var(--sp-2); background: var(--surface); white-space: pre-wrap; overflow-wrap: anywhere; max-height: 70vh; overflow: auto; }
</style>
