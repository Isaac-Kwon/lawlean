<script lang="ts">
  import type { ArticleNorms, LoadProgress, UnitNode } from "@lawlean/data/contract";
  import { candidates, clauseQuery, movements, noClauseTable, pieces, toClauses, wordAt } from "@lawlean/data/grammar";
  import { toClauses as fromRecords } from "@lawlean/data/records";
  import type { Source } from "@lawlean/data/source";
  import { RULE, trace, UNKNOWN } from "@lawlean/data/provenance";
  import { unitLabel } from "@lawlean/data/uid";
  import Prov from "../lib/Prov.svelte";
  import { t } from "../lib/i18n.svelte";
  import LoadBar from "../lib/LoadBar.svelte";

  interface Props {
    source: Source;
    article: UnitNode;
    record: ArticleNorms | null;
    activeSlot: string | null;
    onslot: (slot: string) => void;
  }
  let { source, article, record, activeSlot, onslot }: Props = $props();

  let progress: LoadProgress | null = $state(null);
  const flatten = (u: UnitNode): UnitNode[] => [u, ...u.children.flatMap(flatten)];
  // The published clause split if the law has one, else the `clauses` query table.
  async function load(unit: UnitNode) {
    const published = await source.clauses(unit.uid);
    if (published) return fromRecords(published, flatten(unit));
    try {
      return toClauses(await source.stats(clauseQuery(unit.uid), (p) => (progress = p)));
    } catch (e) {
      if (noClauseTable(e)) return null;
      console.warn(e); // the reader gets a plain sentence, not the database's message
      throw e;
    }
  }
  const data = $derived(load(article));
  const split = $derived(source.provenance().then((p) => (p ? RULE : UNKNOWN)));
  const FIELD = { subject: "subject", cond: "condition", act: "act", exempt: "exemption", alt: "alternative", obj: "object", tgt: "target" };
</script>

<p class="muted small">{t("Grammatical analysis from particles. Candidates, not legal roles.")}</p>
{#await data}
  <LoadBar {progress} />
{:then clauses}
  {#if clauses === null}
    <p class="muted">{t("This law has no clause split in the data, so its sentences are not analysed.")}</p>
  {:else}
  {#each flatten(article).filter((u) => u.textStatus === "ok" && clauses.some((c) => c.uid === u.uid)) as unit (unit.uid)}
    <h3>{unitLabel(unit.uid)}</h3>
    {#each clauses.filter((c) => c.uid === unit.uid) as clause (clause.clause)}
      {@const found = candidates(unit.text, clause)}
      {@const moved = movements(unit.text, clause, record)}
      <article data-testid="clause">
        <p class="sentence">
          {#each pieces(unit.text, clause, found) as piece, i (i)}
            {#if piece.role}<span class="role {piece.role}">{piece.text}<sup>{t(piece.role)}</sup></span>{:else}{piece.text}{/if}
          {/each}
        </p>
        <p class="small">
          {#each found as c (c.role + c.start)}<span class="badge">{c.text} + {c.particle || "?"} → {t(c.role)}</span> {/each}
          {#if clause.verb}<span class="badge">{t("verb")}: {clause.verb}</span>{/if}
          {#if clause.modality}<span class="badge">{t("modality")}: {clause.modality}</span>{/if}
          {#await split then o}
            <Prov origin={o} title="{t('Clause')} {unitLabel(clause.uid)} {clause.clause}"
              trace={() => trace(source, { type: "clause", unit: clause.uid, clause: clause.clause })} />
          {/await}
        </p>
        {#if moved.length}
          <table class="moves">
            <thead><tr><th>{t("In the sentence")}</th><th>{t("Norm field")}</th></tr></thead>
            <tbody>
              {#each moved as m (m.normId + m.field + m.word)}
                <tr class:active={activeSlot === m.slot}>
                  <td>
                    {#if m.at === null}<span class="muted">{m.word} ({t("not written in this unit")})</span>
                    {:else}{m.word} <span class="muted small">← {wordAt(unit.text, m.at)}</span>{/if}
                  </td>
                  <td><button aria-pressed={activeSlot === m.slot} onclick={() => onslot(m.slot)}>{m.slot}</button> {t(FIELD[m.field])}</td>
                </tr>
              {/each}
            </tbody>
          </table>
        {/if}
      </article>
    {/each}
  {:else}
    <p class="muted">{t("No clause data for this article.")}</p>
  {/each}
  {/if}
{:catch}
  <p class="muted" role="alert">{t("Clause data is not available here.")}</p>
{/await}

<style>
  article { border-left: 2px solid var(--border); padding-left: var(--sp-2); margin: var(--sp-2) 0; }
  .sentence { word-break: keep-all; overflow-wrap: anywhere; line-height: 2.2; margin: 0; }
  .role { border-bottom: 2px solid var(--accent); }
  .role.object { border-bottom-style: dashed; border-color: var(--deleg); }
  .role.target { border-bottom-style: dotted; border-color: var(--warn); }
  sup { color: var(--muted); margin-left: 1px; }
  tr.active td { background: var(--mark); }
</style>
