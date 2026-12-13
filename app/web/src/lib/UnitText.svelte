<script lang="ts">
  import type { Ref, Slot, UnitNode } from "@lawlean/data/contract";
  import { unitMark } from "@lawlean/data/uid";
  import { t } from "./i18n.svelte";
  import { refHref } from "./refs";
  import { unitHref } from "./router.svelte";
  import { segments } from "@lawlean/data/segments";
  import UnitText from "./UnitText.svelte";

  interface Props {
    unit: UnitNode;
    cites: Ref[];
    slots?: Slot[];
    /** Unit named by the route. */
    selected: string;
    /** Slot whose source clause is emphasised. */
    activeSlot?: string | null;
    onslot?: (slot: string) => void;
  }
  let { unit, cites, slots = [], selected, activeSlot = null, onslot }: Props = $props();

  const parts = $derived(segments(unit.text, cites.filter((e) => e.src === unit.uid), slots.filter((s) => s.unit === unit.uid)));
</script>

<div class="unit {unit.kind}" class:selected={unit.uid === selected} class:deleted={unit.deleted} data-uid={unit.uid}>
  <p>
    {#if unit.kind !== "article"}<span class="mark">{unitMark(unit.uid)}</span>{/if}
    {#if unit.textStatus !== "ok" && !unit.deleted}
      <span class="muted small">{t(unit.textStatus === "differs" ? "text not shown: version differs" : "text not available")}</span>
    {/if}
    {#each parts as part, i (i)}
      {#if part.ref && refHref(part.ref)}
        <a class="ref {part.ref.kind}" class:slot={part.slots.length} class:active={activeSlot !== null && part.slots.includes(activeSlot)}
          href={refHref(part.ref)}>{part.text}</a>
      {:else if part.slots.length}
        <!-- svelte-ignore a11y_click_events_have_key_events, a11y_no_static_element_interactions -->
        <span class="slot" class:active={activeSlot !== null && part.slots.includes(activeSlot)} data-slot={part.slots.join(" ")}
          onclick={() => onslot?.(part.slots[0]!)}>{part.text}</span>
      {:else}{part.text}{/if}
    {/each}
    {#each unit.tags as tag (tag)}<span class="tag muted small">{tag}</span>{/each}
    {#if unit.deleted}<span class="badge warn">{t("deleted")}</span>{/if}
    <a class="uid" href={unitHref(unit.uid)}>{unit.uid}</a>
  </p>
  {#each unit.children as child (child.uid)}
    <UnitText unit={child} {cites} {slots} {selected} {activeSlot} {onslot} />
  {/each}
</div>

<style>
  .unit { font-size: var(--fs-read); line-height: var(--lh-read); }
  .paragraph { margin-top: var(--sp-2); }
  .item, .subitem { margin-left: var(--hang); }
  p { margin: 2px 0; padding-left: var(--hang); white-space: pre-wrap; word-break: keep-all; overflow-wrap: anywhere; }
  .article > p { padding-left: 0; }
  .selected:not(.article) > p { background: var(--surface); box-shadow: inset 2px 0 0 var(--accent); }
  .deleted > p { color: var(--muted); }
  .mark { display: inline-block; width: var(--hang); margin-left: calc(-1 * var(--hang)); }
  .tag { margin-left: var(--sp-1); }
    /* The unit id floats over the end of its unit, so it never takes a line; shown on hover, focus and selection. */
  p { position: relative; }
  .uid { position: absolute; right: 0; bottom: -0.5em; padding: 0 var(--sp-1); font: 11px/1.4 var(--mono); color: var(--muted); background: var(--bg); user-select: all; opacity: 0; }
  p:hover > .uid, p:focus-within > .uid, .selected:not(.article) > p > .uid { opacity: 1; }
  .article > p > .uid { position: static; opacity: 1; padding: 0; }
  .ref { text-decoration: underline; }
  .ref.delegation { color: var(--deleg); text-decoration-style: dashed; }
  .slot { background: var(--slot); cursor: pointer; }
  .slot.active { background: var(--mark); box-shadow: 0 2px 0 var(--accent); }
</style>
