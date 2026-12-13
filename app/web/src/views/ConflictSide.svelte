<script lang="ts">
  import type { Source } from "@lawlean/data/source";
  import { articleOf, lawOf, unitLabel } from "@lawlean/data/uid";
  import Async from "../lib/Async.svelte";
  import { t } from "../lib/i18n.svelte";
  import LeanCode from "../lib/LeanCode.svelte";
  import { unitHref } from "../lib/router.svelte";
  import TextNotice from "../lib/TextNotice.svelte";
  import UnitText from "../lib/UnitText.svelte";
  import { recordOrigin, trace } from "@lawlean/data/provenance";
  import Prov from "../lib/Prov.svelte";

  let { source, uid, law }: { source: Source; uid: string; law: string } = $props();

  const data = $derived.by(() => {
    const id = articleOf(uid);
    if (!id) return Promise.resolve(null);
    return Promise.all([source.article(id), source.norms(id), source.lean(id, "human").catch((e: Error) => e)]);
  });
</script>

<h2>{law || lawOf(uid)} <a href={unitHref(uid)}>{unitLabel(uid)}</a></h2>
<Async promise={data}>
  {#snippet children(found)}
    {@const article = found?.[0]}
    {#if !article}
      <p class="muted">{t("This unit is not in the data set.")} <code>{uid}</code></p>
    {:else}
      {@const record = found![1]}
      {@const lean = found![2] instanceof Error ? null : found![2]}
      {@const missing = found![2] instanceof Error ? found![2].message : ""}
      <TextNotice status={article.textStatus} url={article.lawUrl} />
      <UnitText unit={article.article} cites={article.cites} selected={uid} />
      <h3>{t("Norms")}</h3>
      <ul class="plain">
        {#each record?.norms ?? [] as n (n.id)}<li><span class="badge">{n.slot}</span> <span class="badge">{n.kind}</span> <code>{n.act ?? n.cond ?? ""}</code>
          <Prov origin={recordOrigin(record)} title="{t('Norm')} {n.id}" trace={() => trace(source, { type: "sym", kind: "norm", record: record!, item: n })} /></li>
        {:else}<li class="muted">{t("No analysis for this article.")}</li>{/each}
      </ul>
      <h3>Lean</h3>
      {#each lean?.decls ?? [] as d (d.name)}
        <LeanCode code={d.code} />
        <Prov origin={recordOrigin(record)} role="Content" title={d.name}
          trace={() => trace(source, { type: "lean", decl: d, variant: "human", record: record ?? null })} />
      {:else}<p class="muted">{missing ? t(missing) : t("No Lean for this article.")}</p>{/each}
    {/if}
  {/snippet}
</Async>
