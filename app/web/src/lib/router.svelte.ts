// SPDX-License-Identifier: Apache-2.0
// Hash routes, so the site needs no server rewrites under any base path.
export type Route =
  | { view: "home" }
  | { view: "law"; law: string }
  | { view: "unit"; uid: string }
  | { view: "words"; word: string }
  | { view: "jobs" }
  | { view: "search"; q: string }
  | { view: "conflict"; id: string }
  | { view: "pair"; a: string; b: string }
  | { view: "stats" }
  | { view: "precedents"; id: string }
  | { view: "analysis"; arg: string }
  | { view: "map" }
  | { view: "charts" }
  | { view: "structure"; tab: "matrix" | "flow" | "bodies" }
  | { view: "ego"; uid: string }
  | { view: "read"; uid: string }
  | { view: "duties"; law: string }
  | { view: "tax"; arg: string }
  | { view: "interp"; kind: "" | "study" | "law"; id: string };

export function parseRoute(hash: string): Route {
  const [head, ...rest] = hash.replace(/^#\/?/, "").split("/");
  let arg = rest.join("/");
  try {
    arg = decodeURIComponent(arg);
  } catch {
    // keep the raw text
  }
  if (head === "law" && arg) return { view: "law", law: arg };
  if (head === "u" && arg) return { view: "unit", uid: arg };
  if (head === "words") return { view: "words", word: arg };
  if (head === "jobs") return { view: "jobs" };
  if (head === "search") return { view: "search", q: arg };
  if (head === "conflict" && arg) return { view: "conflict", id: arg };
  if (head === "pair" && arg.includes("~")) return { view: "pair", a: arg.split("~")[0]!, b: arg.split("~")[1]! };
  if (head === "stats") return { view: "stats" };
  if (head === "precedents") return { view: "precedents", id: arg };
  if (head === "analysis") return { view: "analysis", arg };
  if (head === "map") return { view: "map" };
  if (head === "charts") return { view: "charts" };
  if (head === "structure") return { view: "structure", tab: arg === "flow" || arg === "bodies" ? arg : "matrix" };
  if (head === "ego" && arg) return { view: "ego", uid: arg };
  if (head === "read" && arg) return { view: "read", uid: arg };
  if (head === "duties" && arg) return { view: "duties", law: arg };
  if (head === "tax") return { view: "tax", arg };
  if (head === "interp") {
    const [kind, ...id] = arg.split("/");
    return kind === "study" || kind === "law" ? { view: "interp", kind, id: id.join("/") } : { view: "interp", kind: "", id: "" };
  }
  return { view: "home" };
}

export const lawHref = (law: string) => `#/law/${encodeURIComponent(law)}`;
export const unitHref = (uid: string) => (uid.includes(".") ? `#/u/${encodeURIComponent(uid)}` : lawHref(uid));
export const mapHref = () => "#/map";
export const structureHref = (tab: "matrix" | "flow" | "bodies" = "matrix") => `#/structure/${tab}`;
export const egoHref = (uid: string) => `#/ego/${encodeURIComponent(uid)}`;
export const readHref = (uid: string) => `#/read/${encodeURIComponent(uid)}`;
export const dutiesHref = (law: string) => `#/duties/${encodeURIComponent(law)}`;
export const taxHref = (arg = "") => (arg ? `#/tax/${arg.split("/").map(encodeURIComponent).join("/")}` : "#/tax");
export const interpHref = (kind: "" | "study" | "law" = "", id = "") => (kind ? `#/interp/${kind}/${encodeURIComponent(id)}` : "#/interp");
export const wordHref = (word: string) => `#/words/${encodeURIComponent(word)}`;

export const searchHref = (q: string) => `#/search/${encodeURIComponent(q)}`;
export const pairHref = (a: string, b: string) => `#/pair/${encodeURIComponent(a)}~${encodeURIComponent(b)}`;
export const conflictHref = (id: string) => `#/conflict/${encodeURIComponent(id)}`;

export const precedentHref = (id: string) => (id ? `#/precedents/${encodeURIComponent(id)}` : "#/precedents");

export const router = $state({ route: parseRoute(typeof location === "undefined" ? "" : location.hash) });
if (typeof window !== "undefined") window.addEventListener("hashchange", () => (router.route = parseRoute(location.hash)));
