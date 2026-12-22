<script lang="ts">
  import type { InterpEntry, InterpFile, InterpTrack } from "@lawlean/data/contract";
  import { formatBytes } from "@lawlean/data/interp";
  import type { Source } from "@lawlean/data/source";
  import { t } from "../lib/i18n.svelte";
  import "../lib/interpKo";
  import InterpFileView from "./InterpFile.svelte";

  // Stage entries of one law and track (or of a study stage), each with its files and a file viewer.
  let { source, track, entries, law = "" }: { source: Source; track: InterpTrack | "studies"; entries: (InterpEntry & { key?: string })[]; law?: string } = $props();

  /** The viewed file of each entry (key: run id and stage), and of a split file the viewed part. */
  let viewing = $state<Record<string, { file: InterpFile; part?: number } | undefined>>({});
  let partFilter = $state("");
  const PARTS = 100;
  const key = (e: InterpEntry) => `${e.run_id}|${e.stage}`;
  /** Identity of a file row: `viewing` is deep-reactive (its `file` is a proxy) and the manifest row is built on each render. */
  const same = (a: InterpFile | undefined, b: InterpFile) => !!a && a.path === b.path && a.sha256 === b.sha256;
  const withManifest = (e: InterpEntry): InterpFile[] =>
    e.manifest && !e.files.some((f) => f.path === "manifest.json")
      ? [...e.files, { path: "manifest.json", sha256: e.manifest.sha256, size: e.manifest.size, lines: 0 }]
      : e.files;
  const parts = (f: InterpFile) => {
    const q = partFilter.trim().toLowerCase();
    return (f.split?.parts ?? []).filter((p) => !q || (p.law ?? "").toLowerCase().includes(q));
  };
</script>

{#each entries as e (key(e))}
  {@const k = key(e)}
  {@const v = viewing[k]}
  <details class="entry" data-testid="interp-entry">
    <summary>
      <b>{e.stage}</b> <span class="muted small">{e.date.replace("T", " ")}</span>
      {#if e.key && e.key !== law}<span class="badge" data-testid="interp-key" title={t("Filed under this key")}>{e.key}</span>{/if}
      <span class="badge">{e.status}</span> <span class="badge">{e.producer}</span>
      <span class="muted small">{e.counts.files} {t("Files").toLowerCase()} · {formatBytes(e.counts.bytes)}</span>
    </summary>
    <dl>
      <div><dt>{t("Run")}</dt><dd><code>{e.run_id}</code></dd></div>
      <div><dt>{t("Producer")}</dt><dd>{e.producer}</dd></div>
      <div><dt>{t("Model")}</dt><dd>{e.model || "-"}</dd></div>
      <div><dt>{t("Placed by")}</dt><dd>{e.placed_by || "-"}</dd></div>
      <div><dt>{t("Lines")}</dt><dd>{e.counts.lines}</dd></div>
    </dl>
    {#if e.diff}
      <p class="muted small">{t("Changes from the previous entry")}: {e.diff.added} {t("added")}, {e.diff.removed} {t("removed")}, {e.diff.changed} {t("changed")}, {e.diff.unchanged} {t("unchanged")} · +{e.diff.lines_added} / -{e.diff.lines_removed} {t("Lines").toLowerCase()}</p>
    {/if}
    <table>
      <thead><tr><th>{t("Files")}</th><th class="num">{t("Lines")}</th><th class="num">{t("Size")}</th><th></th></tr></thead>
      <tbody>
        {#each withManifest(e) as f (f.path)}
          <tr>
            <td><code>{f.path}</code></td>
            <td class="num">{f.lines || ""}</td>
            <td class="num">{formatBytes(f.split?.whole_size ?? f.size)}</td>
            <td>
              {#if same(v?.file, f)}
                <button type="button" data-testid="interp-close" onclick={() => (viewing[k] = undefined)}>{t("Close")}</button>
              {:else}
                <button type="button" data-testid="interp-view" onclick={() => (viewing[k] = { file: f })}>{f.split ? t("Part") : t("View")}</button>
              {/if}
            </td>
          </tr>
        {/each}
      </tbody>
    </table>
    {#if v}
      {@const f = v.file}
      <h4><code>{f.path}</code></h4>
      {#if f.split}
        <p class="muted small">{t("This file is stored in parts, one per law.")} {f.split.parts.length}</p>
        <label class="small">{t("Filter parts by law")} <input type="search" bind:value={partFilter} /></label>
        <ul class="plain parts">
          {#each parts(f).slice(0, PARTS) as p (p.sha256)}
            <li><button type="button" class:on={v.part !== undefined && f.split.parts[v.part]?.sha256 === p.sha256} onclick={() => (viewing[k] = { file: f, part: f.split!.parts.indexOf(p) })}>{p.law ?? p.sha256.slice(0, 8)}</button>
              <span class="muted small">{p.lines} {t("Lines").toLowerCase()} · {formatBytes(p.size)}</span></li>
          {/each}
        </ul>
        {#if parts(f).length > PARTS}<p class="muted small">{t("Only the first rows are shown.")}</p>{/if}
        {#if v.part !== undefined}
          {@const p = f.split.parts[v.part]!}
          {#key p.sha256}<InterpFileView {source} {track} path={f.path} sha256={p.sha256} size={p.size} />{/key}
        {/if}
      {:else}
        {#key f.sha256 + f.path}<InterpFileView {source} {track} path={f.path} sha256={f.sha256} size={f.size} />{/key}
      {/if}
    {/if}
  </details>
{:else}
  <p class="muted">{t("None")}</p>
{/each}

<style>
  .entry { border: 1px solid var(--border); border-radius: var(--radius); margin: var(--sp-2) 0; padding: var(--sp-1) var(--sp-3); }
  .entry > summary { cursor: pointer; padding: var(--sp-1) 0; }
  dl { display: flex; flex-wrap: wrap; gap: var(--sp-1) var(--sp-6); margin: var(--sp-2) 0; }
  dt { color: var(--muted); font-size: var(--fs-sm); }
  dd { margin: 0; overflow-wrap: anywhere; }
  .num { text-align: right; font-variant-numeric: tabular-nums; }
  td code { overflow-wrap: anywhere; }
  .parts { display: flex; flex-wrap: wrap; gap: var(--sp-1) var(--sp-4); max-height: 10rem; overflow: auto; }
  .parts button.on { font-weight: 700; }
</style>
