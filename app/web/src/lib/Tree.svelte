<script lang="ts">
  import type { TreeNode, UnitNode } from "@lawlean/data/contract";
  import { unitMark } from "@lawlean/data/uid";
  import { unitHref } from "./router.svelte";
  import Tree from "./Tree.svelte";

  interface Props {
    nodes: TreeNode[];
    /** The open article, whose 항/호/목 are listed under it. */
    open?: UnitNode | null;
    selected?: string;
  }
  let { nodes, open = null, selected = "" }: Props = $props();

  /** Keeps the current entry visible in the scrolling tree. */
  const reveal = (node: HTMLElement, current: boolean) => {
    if (current) node.scrollIntoView({ block: "nearest" });
  };
</script>

{#snippet units(list: UnitNode[])}
  <ul>
    {#each list as u (u.uid)}
      <li>
        <a href={unitHref(u.uid)} aria-current={u.uid === selected ? "true" : undefined}>
          {unitMark(u.uid)} <span class="muted">{u.text.slice(0, 18)}</span>
        </a>
        {#if u.children.length}{@render units(u.children)}{/if}
      </li>
    {/each}
  </ul>
{/snippet}

<ul>
  {#each nodes as node (node.uid ?? node.label + node.name)}
    <li>
      {#if node.level === "article"}
        <a href={unitHref(node.uid!)} class:deleted={node.deleted} aria-current={node.uid === selected ? "true" : undefined}
          use:reveal={node.uid === selected}>
          {node.label} <span class="muted">{node.name}</span>
        </a>
        {#if open && open.uid === node.uid}{@render units(open.children)}{/if}
      {:else}
        <details open>
          <summary>{node.label} {node.name}</summary>
          <Tree nodes={node.children} {open} {selected} />
        </details>
      {/if}
    </li>
  {/each}
</ul>

<style>
  ul { list-style: none; margin: 0; padding-left: 0; }
  li ul { padding-left: var(--sp-3); }
  summary { cursor: pointer; font-weight: 700; padding: var(--sp-2) 0 var(--sp-1); word-break: keep-all; line-height: 1.4; }
  summary::marker { color: var(--muted); }
  a {
    display: block; color: var(--text); white-space: nowrap; overflow: hidden; text-overflow: ellipsis;
    padding: 1px var(--sp-2); border-left: 2px solid transparent;
  }
  a:hover { text-decoration: none; background: var(--bg); }
  a[aria-current="true"] { background: var(--slot); border-left-color: var(--accent); font-weight: 600; }
  a[aria-current="true"] span { color: var(--text); }
  .deleted { text-decoration: line-through; color: var(--muted); }
</style>
