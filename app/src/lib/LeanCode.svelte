<script lang="ts">
  import { tokenize } from "./lean";

  let { code, terms }: { code: string; terms?: ReadonlyMap<string, string> } = $props();
</script>

<pre><code>{#each tokenize(code, terms) as token, i (i)}<span class={token.kind}>{token.text}</span>{/each}</code></pre>

<style>
  pre { margin: var(--sp-1) 0; padding: var(--sp-2); background: var(--surface); white-space: pre-wrap; overflow-wrap: anywhere; }
  .keyword { color: var(--syn-kw); }
  .comment { color: var(--syn-comment); }
  .string { color: var(--syn-str); }
  .number { color: var(--syn-num); }
  .term { color: var(--accent); }
</style>
