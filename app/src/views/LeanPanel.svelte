<script lang="ts">
  import { tick } from "svelte";
  import type { LeanSpot } from "../data/annotate";
  import type { LeanVariant, Norm } from "../data/contract";
  import type { Source } from "../data/source";
  import Async from "../lib/Async.svelte";
  import { t } from "../lib/i18n.svelte";
  import { termMap } from "../lib/lean";
  import LeanCode from "../lib/LeanCode.svelte";

  interface Props {
    source: Source;
    article: string;
    norms: Norm[];
    activeSlot: string | null;
    onslot: (slot: string) => void;
    variant: LeanVariant;
    showTerms: boolean;
    showTable: boolean;
    /** A line a word of the text led to. */
    focus?: LeanSpot | null;
  }
  let {
    source, article, norms, activeSlot, onslot,
    variant = $bindable(), showTerms = $bindable(), showTable = $bindable(), focus = null,
  }: Props = $props();

  const data = $derived(source.lean(article, variant));
  $effect(() => {
    if (!focus) return;
    void data.then(async () => {
      await tick();
      const line = document.querySelector<HTMLElement>("[data-focus]");
      line?.scrollIntoView({ block: "center" });
      line?.focus({ preventScroll: true });
    }, () => {});
  });
  /** Index of the focused line within a declaration, or null. */
  const inside = (d: { file: string; startLine: number; endLine: number }) =>
    focus && focus.file === d.file && focus.line >= d.startLine && focus.line <= d.endLine ? focus.line - d.startLine : null;
  const slotOf = (normId: string | undefined) => norms.find((n) => n.id === normId)?.slot;
</script>

<div class="toolbar">
  <div class="seg" role="group" aria-label={t("Variant")}>
    {#each ["pure", "human"] as const as v (v)}
      <button aria-pressed={variant === v} onclick={() => (variant = v)}>{t(v)}</button>
    {/each}
  </div>
  <label><input type="checkbox" bind:checked={showTerms} /> {t("Show <<term>> names")}</label>
  <label><input type="checkbox" bind:checked={showTable} /> {t("Conversion table")}</label>
</div>

<Async promise={data}>
  {#snippet children(lean)}
    {#if !lean}
      <p class="muted">{t("No Lean for this article.")}</p>
    {:else}
      {#if showTable}
        <table data-testid="conversion">
          <thead><tr><th>{t("Term")}</th><th>{t("Identifier")}</th></tr></thead>
          <tbody>
            {#each lean.conversion as c (c.term)}<tr><td><code>{c.term}</code></td><td><code>{c.ident}</code></td></tr>{/each}
          </tbody>
        </table>
      {/if}
      {#if focus && focus.text && !lean.decls.some((d) => inside(d) !== null)}
        <section class="active" data-testid="lean-spot">
          <LeanCode code={focus.text} terms={showTerms ? termMap(lean.conversion) : undefined} focus={0} />
          <p class="muted small">{focus.file}:{focus.line}</p>
        </section>
      {/if}
      {#each lean.decls as d (d.name)}
        {@const slot = slotOf(d.norm_id)}
        <section class:active={slot !== undefined && slot === activeSlot} data-testid="decl">
          <h4>
            {#if slot}<button aria-pressed={slot === activeSlot} onclick={() => onslot(slot)}>{slot}</button>{/if}
            <code>{d.name}</code>
          </h4>
          <LeanCode code={d.code} terms={showTerms ? termMap(lean.conversion) : undefined} focus={inside(d)} />
          <p class="muted small">{d.file}:{d.startLine}-{d.endLine}</p>
        </section>
      {/each}
    {/if}
  {/snippet}
</Async>

<style>
  section { border-left: 2px solid var(--border); padding-left: var(--sp-2); margin: var(--sp-2) 0; }
  section.active { border-left-color: var(--accent); }
  h4 { display: flex; flex-wrap: wrap; gap: var(--sp-2); align-items: center; margin: var(--sp-1) 0; overflow-wrap: anywhere; }
  p { margin: 0; }
</style>
