<script lang="ts">
  // The origin badge of one item. The words carry the meaning; the border style only repeats it.
  import type { Origin, Step } from "@lawlean/data/provenance";
  import { t } from "./i18n.svelte";
  import { originLabel } from "./origin";
  import { showLineage } from "./trace.svelte";

  interface Props {
    origin: Origin;
    /** What the badge belongs to, for the dialog title and screen readers. */
    title: string;
    trace?: () => Promise<Step[]>;
    /** Says which side of an item this is, e.g. "Code" for generated Lean. */
    role?: string;
  }
  let { origin, title, trace, role }: Props = $props();
  const label = $derived((role ? `${t(role)}: ` : "") + originLabel(origin));
</script>

{#if trace}
  <button type="button" class="prov {origin.method}" data-testid="prov" title={t("Show how this was made")}
    aria-label="{title}: {label}. {t('Show how this was made')}"
    onclick={(e) => { e.stopPropagation(); showLineage(title, trace); }}>{label}</button>
{:else}
  <span class="prov {origin.method}" data-testid="prov">{label}</span>
{/if}
