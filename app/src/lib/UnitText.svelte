<script lang="ts">
  import type { Ref, Slot, UnitNode } from "../data/contract";
  import { unitMark } from "../data/uid";
  import { t } from "./i18n.svelte";
  import { refHref } from "./refs";
  import { unitHref } from "./router.svelte";
  import { segments } from "./segments";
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
  .unit > :global(.unit) { margin-left: var(--sp-4); }
  p { margin: var(--sp-1) 0; white-space: pre-wrap; word-break: keep-all; overflow-wrap: anywhere; }
  .selected > p { background: var(--surface); box-shadow: inset 2px 0 0 var(--accent); padding-left: var(--sp-2); }
  .deleted > p { color: var(--muted); }
  .mark { margin-right: var(--sp-1); }
  .tag { margin-left: var(--sp-1); }
  .uid { margin-left: var(--sp-2); font: var(--fs-sm) var(--mono); color: var(--muted); user-select: all; }
  .ref { text-decoration: underline; }
  .ref.delegation { color: var(--deleg); text-decoration-style: dashed; }
  .slot { background: var(--slot); cursor: pointer; }
  .slot.active { background: var(--mark); box-shadow: 0 2px 0 var(--accent); }
</style>
