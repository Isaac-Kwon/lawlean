<script lang="ts">
  import type { LawSummary, Ref } from "@lawlean/data/contract";
  import { lawOf, unitLabel } from "@lawlean/data/uid";
  import { t } from "./i18n.svelte";
  import { refHref } from "./refs";

  let { edge, here, laws }: { edge: Ref; here: string; laws: Map<string, LawSummary> } = $props();
  const law = $derived(edge.dst ? lawOf(edge.dst) : (edge.dst_law ?? null));
  const label = $derived.by(() => {
    const title = law && law !== here ? (laws.get(law)?.title ?? edge.law_name ?? law) : "";
    const unit = edge.dst ? unitLabel(edge.dst) : "";
    return [title, unit].filter(Boolean).join(" ") || edge.law_name || edge.to || edge.surface || t("unresolved target");
  });
  const href = $derived(refHref(edge));
</script>

{#if href && law && laws.has(law)}<a {href}>{label}</a>{:else}<span>{label}</span>{/if}
{#if edge.ambiguous}<span class="badge warn">{t("ambiguous")}</span>{/if}
{#if edge.dst_missing}<span class="badge warn" title={edge.dst_missing}>{t("missing target")}</span>{/if}
