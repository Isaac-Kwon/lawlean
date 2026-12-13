<script lang="ts">
  import type { TermSummary } from "@lawlean/data/contract";
  import type { Source } from "@lawlean/data/source";
  import { RULE, trace, UNKNOWN } from "@lawlean/data/provenance";
  import { unitLabel, within } from "@lawlean/data/uid";
  import Prov from "../lib/Prov.svelte";
  import Async from "../lib/Async.svelte";
  import { t } from "../lib/i18n.svelte";
  import { unitHref, wordHref } from "../lib/router.svelte";

  let { source, scope, laws }: { source: Source; scope: string; laws: string[] } = $props();

  /** Terms defined in `scope`, and the terms of its own and parent law that are used there. */
  async function load(at: string, from: string[]) {
    const terms = (await Promise.all(from.map((law) => source.findTerms("", { law })))).flat();
    const used: TermSummary[] = [];
    for (const term of terms) {
      const usage = await source.termUsages(term.term_id);
      if (usage?.uses.some((u) => within(u.src, at))) used.push(term);
    }
    return { defined: terms.filter((x) => within(x.defined_in, at)), used };
  }
  const data = $derived(load(scope, laws));
  const found = $derived(source.provenance().then((p) => (p ? RULE : UNKNOWN)));
</script>

<Async promise={data}>
  {#snippet children(r)}
    {#each [["terms-defined", "Terms defined here", r.defined], ["terms-used", "Defined terms used here", r.used]] as const as [id, heading, list] (id)}
      <h3>{t(heading)} <span class="muted">{list.length}</span></h3>
      <ul class="plain" data-testid={id}>
        {#each list as term (term.term_id)}
          <li><a href={wordHref(term.term)}>{term.term}</a> <a class="small" href={unitHref(term.defined_in)}>{unitLabel(term.defined_in)}</a> <span class="badge">{term.form}</span>
            {#await found then o}<Prov origin={o} title="{t('Defined term')} {term.term}" trace={() => trace(source, { type: "term", term })} />{/await}
          </li>
        {:else}<li class="muted">{t("None")}</li>{/each}
      </ul>
    {/each}
  {/snippet}
</Async>
