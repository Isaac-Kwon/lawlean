// SPDX-License-Identifier: Apache-2.0
// Builds the law tree and article subtrees from flat unit records.
import type { Division, LawSummary, LawTree, TreeNode, Unit, UnitNode } from "./contract";
import { compareUid, shortLabel, within } from "./uid";

export const LEVELS = ["편", "장", "절", "관"] as const;

export function articleTree(units: Unit[], article: string): UnitNode | null {
  const nodes = new Map<string, UnitNode>();
  for (const u of units.filter((u) => within(u.uid, article)).sort((a, b) => compareUid(a.uid, b.uid))) {
    const node: UnitNode = { ...u, children: [] };
    nodes.set(u.uid, node);
    nodes.get(u.parent)?.children.push(node);
  }
  return nodes.get(article) ?? null;
}

/** Division headings come from each article's `path`; levels are ordered 편, 장, 절, 관. */
export function lawTree(law: LawSummary, divisions: Division[], units: Unit[]): Pick<LawTree, "law" | "divisions" | "root"> {
  const root: TreeNode = { level: "law", label: "", name: law.title, uid: law.law_uid, children: [] };
  const byKey = new Map<string, TreeNode>();
  const articles = units.filter((u) => u.kind === "article").sort((a, b) => compareUid(a.uid, b.uid));
  for (const a of articles) {
    let parent = root;
    let key = "";
    for (const level of LEVELS) {
      const heading = a.path?.[level];
      if (!heading) continue;
      key += `${level}=${heading};`;
      let node = byKey.get(key);
      if (!node) {
        const space = heading.indexOf(" ");
        node = {
          level,
          label: space < 0 ? heading : heading.slice(0, space),
          name: space < 0 ? "" : heading.slice(space + 1),
          children: [],
        };
        byKey.set(key, node);
        parent.children.push(node);
      }
      parent = node;
    }
    parent.children.push({
      level: "article",
      label: shortLabel(a.label_ko, law.title),
      name: a.title,
      uid: a.uid,
      deleted: a.deleted,
      children: [],
    });
  }
  return { law, divisions, root };
}
