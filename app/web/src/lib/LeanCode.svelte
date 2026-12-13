<script lang="ts">
  import { tokenize } from "./lean";

  let { code, terms, focus = null }: {
    code: string;
    terms?: ReadonlyMap<string, string>;
    /** Index of the line to point out. */
    focus?: number | null;
  } = $props();

  const parts = $derived.by(() => {
    if (focus === null) return [code];
    const lines = code.split("\n");
    return [lines.slice(0, focus).map((l) => l + "\n").join(""), lines[focus] ?? "", lines.slice(focus + 1).map((l) => "\n" + l).join("")];
  });
</script>

{#snippet tokens(part: string)}{#each tokenize(part, terms) as token, i (i)}<span class={token.kind}>{token.text}</span>{/each}{/snippet}

<pre><code>{#each parts as part, i (i)}{#if i === 1}<mark data-focus tabindex="-1">{@render tokens(part)}</mark>{:else}{@render tokens(part)}{/if}{/each}</code></pre>

<style>
  pre { margin: var(--sp-1) 0; padding: var(--sp-2); background: var(--surface); white-space: pre-wrap; overflow-wrap: anywhere; }
  .keyword { color: var(--syn-kw); }
  .comment { color: var(--syn-comment); }
  .string { color: var(--syn-str); }
  .number { color: var(--syn-num); }
  .term { color: var(--accent); }
  mark { background: var(--mark); color: var(--text); }
</style>
