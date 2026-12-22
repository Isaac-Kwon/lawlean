// SPDX-License-Identifier: Apache-2.0
// DataSource over an export tree served as static files (export.md).
import { gunzip } from "./gzip";
import {
  DataSourceError,
  type Article, type ArticleLean, type ArticleNorms, type DatasetInfo, type Division, type LawFilter,
  type LawSummary, type LawTree, type LeanVariant, type LoadProgress, type Page, type Ref, type StaticDataSource,
  type StatsQuery, type StatsResult, type DataReader, type InterpBlob, type InterpEntry, type InterpIndex, type InterpLaw, type InterpLawTrack, type InterpKeyedEntry,
  type InterpProvenance, type InterpReader, type InterpTrack, type LawFacts, type Lineage, type Provenance, type RuleRecord,
  type SymbolInfo, type SymbolSummary, type TermSummary, type TermUsages, type TextStatus, type Unit, type UnitKind,
  type WordUsages,
} from "./contract";
import { parseVersion, type DataCommit } from "./stamp";
import { parseSource, unitHash, type SourceLaw, type SourceUnit } from "./lawtext";
import { aliasesByTitle, keysFor, blobRel, isBatchPath, isLeanPath, lawsOf, parseIndex, parseProvenance, parseStages, repoUrl } from "./interp";
import { parseJsonl, parseTsv } from "./parse";
import type { ClauseRecord, LawRecord, Quoted } from "./records";
import { fold, usesName } from "./symbols";
import { articleTree, lawTree } from "./tree";
import { articleOf, compareUid, lawGoKr, lawOf, slicePoints, unitLabel, within } from "./uid";

/** Shown wherever Lean is wanted and the Lean site of a split data set cannot be read (export.md §1). */
export const LEAN_MISSING = "The Lean files are not available: the Lean site did not answer.";
const LEAN_PATH = /^laws\/[^/]+\/lean\//;

/** Citing laws loaded without asking; a much-cited law has thousands. */
export const CITING_LAWS = 40;

interface UnitRecord {
  uid: string;
  hash: string;
  deleted?: boolean;
}

type RefRecord = Omit<Ref, "surface">;

interface Content {
  status: TextStatus;
  units: Unit[];
  byUid: Map<string, Unit>;
  divisions: Division[];
}

export interface Source {
  corpus: string;
  file: string;
}

const KINDS: Record<string, UnitKind> = { A: "article", P: "paragraph", I: "item", S: "subitem" };

interface ExportJson extends DatasetInfo {
  exporter?: { commit?: string };
  indexes: Record<"laws" | "terms" | "term_uses" | "symbols" | "symbol_uses" | "edges_summary", string[]>;
  /** "gzip" in a packed tree (gzip.ts); absent when the files are stored as they are. */
  encoding?: string;
  /** Set when the Lean files are in their own tree; the URL is resolved against the data URL. */
  lean?: { url: string };
  /** Path of provenance.json; absent in data sets without provenance. */
  provenance?: string;
}

type FileKey =
  | "units" | "refs_out" | "sym" | "vocab"
  | "lean_pure" | "lean_human" | "lean_conversion" | "lean_index";

/** Absent or empty when the export has nothing of that kind (export.md §1). */
type ExtraKey = "clauses" | "notes" | "findings" | "lineage" | "rules";

interface Meta {
  law_uid: string;
  sym_group: string | null;
  source: Source;
  files: Record<FileKey, string[]> & Partial<Record<ExtraKey, string[]>>;
  counts?: Record<string, number>;
  mst?: number | null;
  lean_check?: { status: string; errors: number };
}

interface LeanIndex {
  /** term -> lines of its declaration and uses; absent in older data. */
  symbols?: ArticleLean["symbols"];
  decls: ({ name: string; article: string; norm_id?: string; fixes?: Record<string, number> } & Record<LeanVariant, { file: string; start: number; end: number }>)[];
}

interface Conversion {
  entries: { term: string; ident: string }[];
}

export type Fetch = (url: string) => Promise<Response>;

/** "index/term_uses/L1.002.tsv" belongs to stem "L1". */
const hasStem = (path: string, stem: string) => path.split("/").pop()!.split(".")[0] === stem;
const orNull = (s: string) => (s === "" ? null : s);

/** Everything that reads an export tree. StaticSource and DaemonSource add the parts that differ. */
export abstract class ExportReader implements Omit<DataReader, "stats">, InterpReader {
  abstract readonly kind: "static" | "daemon";
  readonly baseUrl: string;
  private readonly cache = new Map<string, Promise<unknown>>();
  private readonly fetchFn: Fetch;

  constructor(baseUrl: string, fetchFn: Fetch = (url) => fetch(url)) {
    this.baseUrl = baseUrl.endsWith("/") ? baseUrl : baseUrl + "/";
    this.fetchFn = fetchFn;
  }

  // ---- files ----------------------------------------------------------------------------------------------

  private cached<T>(key: string, load: () => Promise<T>): Promise<T> {
    let hit = this.cache.get(key) as Promise<T> | undefined;
    if (!hit) {
      hit = load();
      this.cache.set(key, hit);
      hit.catch(() => this.cache.delete(key));
    }
    return hit;
  }

  /** A file of the export tree, decompressed where the tree is packed. */
  private treeFile(path: string): Promise<string> {
    return this.cached("file:" + path, async () => {
      const { encoding, lean } = await this.exportJson();
      if (lean && LEAN_PATH.test(path)) return this.leanFile(path, lean.url);
      return encoding === "gzip" ? this.text(path + ".gz", this.baseUrl, true) : this.text(path);
    });
  }

  private leanBase(url: string): string {
    return new URL(url.endsWith("/") ? url : url + "/", this.baseUrl).href;
  }

  /** A file of the Lean tree, stored as that tree's own export.json says. */
  private async leanFile(path: string, url: string): Promise<string> {
    try {
      const base = this.leanBase(url);
      const exp = await this.cached("lean-export", async () =>
        JSON.parse(await this.text("export.json", base)) as { encoding?: string });
      if (exp.encoding && exp.encoding !== "gzip") throw new Error(`unsupported encoding ${exp.encoding}`);
      return await (exp.encoding === "gzip" ? this.text(path + ".gz", base, true) : this.text(path, base));
    } catch {
      throw new DataSourceError("network", LEAN_MISSING);
    }
  }

  /** A file as it is stored: export.json, version.json, statute sources, and what `treeFile` asks for. */
  private text(path: string, base = this.baseUrl, packed = false): Promise<string> {
    return this.cached("text:" + base + path, async () => {
      if (/^[/\\]|\.\.|:|\\/.test(path)) throw new DataSourceError("bad_data", `unsafe path: ${path}`);
      let res: Response;
      try {
        res = await this.fetchFn(base + path.split("/").map(encodeURIComponent).join("/"));
      } catch (e) {
        throw new DataSourceError("network", `${path}: ${(e as Error).message}`);
      }
      if (res.status === 404) throw new DataSourceError("not_found", `${path}: not found`);
      if (!res.ok) throw new DataSourceError("network", `${path}: HTTP ${res.status}`);
      if (!packed) return res.text();
      try {
        return new TextDecoder().decode(await gunzip(new Uint8Array(await res.arrayBuffer())));
      } catch (e) {
        throw new DataSourceError("bad_data", `${path}: ${(e as Error).message}`);
      }
    });
  }

  /**
   * A file of the analyses tree (export.md §9), `rel` relative to `analyses/`; null when the data set has no such
   * file. Plain, or packed (`.gz`) in a packed tree; the other form is tried when the first is not there.
   */
  analysisText(rel: string): Promise<string | null> {
    return this.cached("analysis:" + rel, async () => {
      const plain = "analyses/" + rel;
      const order: [string, boolean][] = (await this.packed()) ? [[plain + ".gz", true], [plain, false]] : [[plain, false], [plain + ".gz", true]];
      for (const [path, gz] of order) {
        try {
          return await this.text(path, this.baseUrl, gz);
        } catch (e) {
          if (!(e instanceof DataSourceError && e.code === "not_found")) throw e;
        }
      }
      return null;
    });
  }

  // ---- interpretation outputs (interp-export.md) ---------------------------------------------------------------

  /**
   * A file of `interp/` of the data site (`rel` relative to it); null when the data set has no such file. The tree is
   * packed (`.gz`, same names) exactly when export.json says so, so there is one request per file.
   */
  private interpText(rel: string): Promise<string | null> {
    return this.cached("interp:" + rel, async () => {
      const packed = await this.packed();
      try {
        return await this.text("interp/" + rel + (packed ? ".gz" : ""), this.baseUrl, packed);
      } catch (e) {
        if (e instanceof DataSourceError && e.code === "not_found") return null;
        throw e;
      }
    });
  }

  private async interpJson(rel: string): Promise<unknown | null> {
    const text = await this.interpText(rel);
    if (text === null) return null;
    try {
      return JSON.parse(text);
    } catch {
      throw new DataSourceError("bad_data", `interp/${rel}: not JSON`);
    }
  }

  interpIndex(): Promise<InterpIndex | null> {
    return this.cached("interp-index", async () => parseIndex(await this.interpJson("index.json")));
  }

  async interpProvenance(): Promise<InterpProvenance | null> {
    return parseProvenance(await this.interpJson("provenance.json"));
  }

  async interpLaws(): Promise<InterpLaw[]> {
    const index = await this.interpIndex();
    return index ? lawsOf(index) : [];
  }

  private async stagesAt(rel: string): Promise<InterpEntry[]> {
    return parseStages(await this.interpJson(rel))?.entries ?? [];
  }

  async interpAliases(): Promise<Record<string, string>> {
    const index = await this.interpIndex();
    if (!index) return {};
    if (index.aliases) return index.aliases;
    try {
      return aliasesByTitle((await this.listLaws()).items);
    } catch {
      return {};
    }
  }

  async interpLawTracks(uid: string): Promise<InterpLawTrack[]> {
    const index = await this.interpIndex();
    if (!index) return [];
    const keys = keysFor(uid, await this.interpAliases());
    const present = lawsOf(index).filter((l) => keys.includes(l.law));
    const tracks = new Map<string, InterpKeyedEntry[]>();
    await Promise.all(present.flatMap((l) => l.tracks.map(async (x) => {
      const entries = (await this.interpStages(l.law, x.track)).map((e) => ({ ...e, key: l.law }));
      tracks.set(x.track, [...(tracks.get(x.track) ?? []), ...entries]);
    })));
    const rank = (t: string) => (index.tracks.includes(t) ? index.tracks.indexOf(t) : index.tracks.length);
    return [...tracks]
      .map(([track, entries]) => ({ track, entries: entries.sort((a, b) => (a.date < b.date ? -1 : a.date > b.date ? 1 : keys.indexOf(a.key) - keys.indexOf(b.key))) }))
      .filter((t) => t.entries.length)
      .sort((a, b) => rank(a.track) - rank(b.track) || (a.track < b.track ? -1 : 1));
  }

  async interpStages(law: string, track: InterpTrack): Promise<InterpEntry[]> {
    if (!(await this.interpIndex()) || !/^[A-Za-z0-9_]+$/.test(law) || !/^[a-z0-9_-]+$/.test(track)) return [];
    return this.stagesAt(`laws/${law}/${track}/stages.json`);
  }

  async interpStudies(): Promise<string[]> {
    return (await this.interpIndex())?.studies ?? [];
  }

  async interpStudy(stage: string): Promise<InterpEntry[]> {
    if (!(await this.interpIndex()) || !/^[A-Za-z0-9_-]+$/.test(stage)) return [];
    return this.stagesAt(`studies/${stage}/stages.json`);
  }

  /** URL of the Lean tree: the data set's own `lean` entry, else the interp index's. */
  private async interpLeanUrl(): Promise<string | null> {
    return (await this.exportJson()).lean?.url ?? (await this.interpIndex())?.lean_split?.url ?? null;
  }

  async interpBlob(track: InterpTrack | "studies", file: { path: string; sha256: string }): Promise<InterpBlob> {
    if (!/^[0-9a-f]{64}$/.test(file.sha256) || !/^[a-z0-9_-]+$/.test(track)) return { kind: "missing", message: "not a stored file" };
    if (isBatchPath(file.path)) return { kind: "repo_only", url: repoUrl(track, file.sha256, file.path) };
    const rel = "interp/" + blobRel(track, file.sha256);
    try {
      if (isLeanPath(file.path)) {
        const url = await this.interpLeanUrl();
        if (!url) return { kind: "missing", message: LEAN_MISSING };
        const text = await this.leanFile(rel, url);
        return { kind: "text", text, size: text.length };
      }
      const text = await this.interpText(blobRel(track, file.sha256));
      return text === null ? { kind: "missing", message: "not found" } : { kind: "text", text, size: text.length };
    } catch (e) {
      return { kind: "missing", message: (e as Error).message };
    }
  }

  private json<T>(path: string): Promise<T> {
    return this.cached("json:" + path, async () => {
      // export.json says how the other files are stored, so it is itself always plain.
      const text = await (path === "export.json" ? this.text(path) : this.treeFile(path));
      try {
        return JSON.parse(text) as T;
      } catch {
        throw new DataSourceError("bad_data", `${path}: not JSON`);
      }
    });
  }

  private jsonl<T>(paths: string[]): Promise<T[]> {
    return this.cached("jsonl:" + paths.join("|"), async () =>
      (await Promise.all(paths.map(async (p) => parseJsonl<T>(await this.treeFile(p), p)))).flat());
  }

  private tsv(paths: string[]): Promise<Record<string, string>[]> {
    return this.cached("tsv:" + paths.join("|"), async () =>
      (await Promise.all(paths.map(async (p) => parseTsv(await this.treeFile(p), p)))).flat());
  }

  private exportJson(): Promise<ExportJson> {
    return this.cached("export", async () => {
      const exp = await this.json<ExportJson>("export.json");
      if (exp.schema !== "lawlean.export/v2") throw new DataSourceError("unsupported", `unsupported data schema ${exp.schema}`);
      if (exp.encoding && exp.encoding !== "gzip") {
        throw new DataSourceError("unsupported", `unsupported data encoding ${exp.encoding}`);
      }
      return exp;
    });
  }

  protected async packed(): Promise<boolean> {
    return (await this.exportJson()).encoding === "gzip";
  }

  /** The lawlean commit that wrote the export tree. */
  async exporterCommit(): Promise<string | null> {
    return (await this.exportJson()).exporter?.commit ?? null;
  }

  /**
   * version.json beside the data, read at run time so that published data names itself without a new viewer
   * build; null when there is none. The desktop app's data is the daemon's own, which has no such file.
   */
  async dataVersion(): Promise<DataCommit | null> {
    if (this.kind === "daemon") return null;
    try {
      return parseVersion(await this.text("version.json"));
    } catch (e) {
      if (e instanceof DataSourceError) return null;
      throw e;
    }
  }

  /** version.json of the tree that holds the Lean files: the data's own unless the data set is split. */
  async leanVersion(): Promise<DataCommit | null> {
    if (this.kind === "daemon") return null;
    try {
      const { lean } = await this.exportJson();
      return parseVersion(await this.text("version.json", lean ? this.leanBase(lean.url) : this.baseUrl));
    } catch (e) {
      if (e instanceof DataSourceError) return null;
      throw e;
    }
  }

  /** Whether the Lean files are in a tree of their own. */
  async leanApart(): Promise<boolean> {
    return !!(await this.exportJson()).lean;
  }

  private async meta(law: string): Promise<Meta | null> {
    if (!/^[LROJ][0-9A-Za-z_]+(@\d+)?$/.test(law)) return null;
    try {
      return await this.json<Meta>(`laws/${law}/meta.json`);
    } catch (e) {
      if (e instanceof DataSourceError && e.code === "not_found") return null;
      throw e;
    }
  }

  // ---- dataset --------------------------------------------------------------------------------------------

  async info(): Promise<DatasetInfo> {
    const { schema, corpus_pins, source_runs, counts } = await this.exportJson();
    return { schema, corpus_pins, source_runs, counts };
  }

  private laws(): Promise<Map<string, LawSummary>> {
    return this.cached("laws", async () => {
      const rows = await this.tsv((await this.exportJson()).indexes.laws);
      return new Map(rows.map((r) => [r.law_uid!, {
        law_uid: r.law_uid!, law_id: r.law_id!, mst: r.mst ? Number(r.mst) : null, title: r.title!, kind: r.kind!,
        ministries: r.ministries ? r.ministries.split(";") : [], status: orNull(r.status!),
        promulgated: orNull(r.promulgated!), effective: orNull(r.effective!), issued: orNull(r.issued!),
        parent_uid: orNull(r.parent_uid!), n_articles: Number(r.n_articles), has_sym: r.has_sym === "1",
        has_lean: r.has_lean === "1",
      }]));
    });
  }

  async listLaws(filter: LawFilter = {}): Promise<Page<LawSummary>> {
    const q = filter.q ? fold(filter.q) : "";
    const all = [...(await this.laws()).values()].filter((l) =>
      (!q || fold(l.title).includes(q)) &&
      (!filter.kinds?.length || filter.kinds.includes(l.kind)) &&
      (!filter.ministry || l.ministries.includes(filter.ministry)) &&
      (filter.hasSym === undefined || l.has_sym === filter.hasSym));
    const offset = filter.offset ?? 0;
    return { items: all.slice(offset, filter.limit === undefined ? undefined : offset + filter.limit), total: all.length };
  }

  // ---- statute text ---------------------------------------------------------------------------------------

  /** Where the corpus files of a law are: [base URL, path below it]. */
  protected abstract sourceLocation(source: Source, pins: DatasetInfo["corpus_pins"]): [string, string];

  private async readSource(law: string, source: Source): Promise<SourceLaw | null> {
    const [base, path] = this.sourceLocation(source, (await this.exportJson()).corpus_pins);
    try {
      return parseSource(await this.text(path, base), law);
    } catch (e) {
      if (e instanceof DataSourceError && (e.code === "network" || e.code === "not_found")) return null;
      throw e;
    }
  }

  /** The units of a law with their text, where the source file has the analysed version of it. */
  private content(law: string): Promise<Content | null> {
    return this.cached("content:" + law, async () => {
      const [meta, summary] = await Promise.all([this.meta(law), this.laws().then((m) => m.get(law))]);
      if (!meta || !summary) return null;
      const [records, src] = await Promise.all([this.jsonl<UnitRecord>(meta.files.units), this.readSource(law, meta.source)]);
      const status: TextStatus = !src ? "unavailable"
        : src.promulgated === (summary.promulgated ?? summary.issued) && src.effective === summary.effective ? "ok"
        : "differs";
      const units = await Promise.all(records.map(async (r): Promise<Unit> => {
        const found = status === "ok" ? (src!.units.get(r.uid) ?? []) : [];
        let same: SourceUnit | undefined;
        for (const c of found) {
          if ((await unitHash(c.kind, c.title, c.text)) === r.hash) {
            same = c;
            break;
          }
        }
        const parent = r.uid.slice(0, r.uid.lastIndexOf("."));
        const kind = KINDS[r.uid.slice(parent.length + 1)[0]!]!;
        return {
          uid: r.uid, parent, kind, label_ko: `${summary.title} ${unitLabel(r.uid)}`, deleted: r.deleted === true,
          title: same?.title ?? "", text: same?.text ?? "", tags: same?.tags ?? [],
          path: kind === "article" ? (same ?? found[0])?.path ?? {} : null,
          textStatus: status === "ok" && !same ? "differs" : status,
        };
      }));
      return { status, units, byUid: new Map(units.map((u) => [u.uid, u])), divisions: status === "ok" ? src!.divisions : [] };
    });
  }

  /** `surface` of each edge, cut from the text of its src unit. */
  private withSurface(records: RefRecord[], content: Content | null): Ref[] {
    return records.map((e) => {
      const text = content?.byUid.get(e.src)?.text;
      return { ...e, surface: text && e.span ? slicePoints(text, e.span) : "" };
    });
  }

  // ---- law tree and article -------------------------------------------------------------------------------

  async lawTree(law: string): Promise<LawTree | null> {
    const [summary, content] = await Promise.all([this.laws().then((m) => m.get(law)), this.content(law)]);
    if (!content || !summary) return null;
    return {
      ...lawTree(summary, content.divisions, content.units), textStatus: content.status, lawUrl: lawGoKr(summary),
    };
  }

  /** Edges that point into `id`, from this law and the citing laws of the data set. */
  private async citing(law: string, id: string, all: boolean) {
    const laws = await this.laws();
    const counts = await this.tsv((await this.exportJson()).indexes.edges_summary);
    let outside = 0;
    const others: string[] = [];
    for (const r of counts) {
      if (r.dst_law !== law || r.src_law === law) continue;
      if (!laws.has(r.src_law!)) outside += Number(r.count);
      else if (!others.includes(r.src_law!)) others.push(r.src_law!);
    }
    const omitted = !all && others.length > CITING_LAWS ? others.length : 0;
    const lists = await Promise.all([law, ...(omitted ? [] : others)].map(async (l) => {
      const meta = await this.meta(l);
      return meta ? this.jsonl<RefRecord>(meta.files.refs_out) : [];
    }));
    const edges = lists.flat().filter((e) => e.dst && within(e.dst, id));
    edges.sort((a, b) => compareUid(a.src, b.src));
    return { edges, omitted, outside };
  }

  async article(uid: string, options: { allCiting?: boolean } = {}): Promise<Article | null> {
    const id = articleOf(uid);
    if (!id) return null;
    const law = lawOf(id);
    // A law the index does not list has no files: do not request them (a 404 per probe, e.g. from the tax view reading texts).
    const summary = (await this.laws()).get(law);
    if (!summary) return null;
    const [meta, content] = await Promise.all([this.meta(law), this.content(law)]);
    if (!meta || !content) return null;
    const article = articleTree(content.units, id);
    if (!article) return null;
    const [out, inn] = await Promise.all([
      this.jsonl<RefRecord>(meta.files.refs_out), this.citing(law, id, options.allCiting === true),
    ]);
    const cites = this.withSurface(out.filter((e) => within(e.src, id)), content);
    const inside = content.units.filter((u) => within(u.uid, id));
    const ids = content.units.filter((u) => u.kind === "article").map((u) => u.uid).sort(compareUid);
    const i = ids.indexOf(id);
    return {
      law: summary, article, cites,
      // The text of other laws is not loaded for their surfaces.
      citedBy: this.withSurface(inn.edges, content),
      delegations: cites.filter((e) => e.kind === "delegation"),
      citedByOmitted: inn.omitted, citedByOutside: inn.outside,
      textStatus: content.status !== "ok" ? content.status : inside.some((u) => u.textStatus !== "ok") ? "differs" : "ok",
      lawUrl: lawGoKr(summary),
      prev: ids[i - 1] ?? null,
      next: ids[i + 1] ?? null,
    };
  }

  // ---- norms ----------------------------------------------------------------------------------------------

  async norms(article: string): Promise<ArticleNorms | null> {
    const id = articleOf(article);
    const meta = id ? await this.meta(lawOf(id)) : null;
    if (!meta?.files.sym.length) return null;
    const [records, vocab] = await Promise.all([
      this.jsonl<Omit<ArticleNorms, "vocab">>(meta.files.sym), this.jsonl<Omit<SymbolInfo, "group">>(meta.files.vocab),
    ]);
    const record = records.find((r) => r.article === id);
    if (!record) return null;
    const used = JSON.stringify([record.norms, record.sanctions, record.deemings]);
    const group = meta.sym_group ?? meta.law_uid;
    return { ...record, vocab: vocab.filter((v) => usesName(used, v.name)).map((v) => ({ ...v, group })) };
  }

  // ---- Lean -----------------------------------------------------------------------------------------------

  async lean(article: string, variant: LeanVariant): Promise<ArticleLean | null> {
    const id = articleOf(article);
    const meta = id ? await this.meta(lawOf(id)) : null;
    const indexPath = meta?.files.lean_index[0];
    if (!id || !meta || !indexPath) return null;
    const index = await this.json<LeanIndex>(indexPath);
    const mine = index.decls.filter((d) => d.article === id);
    if (!mine.length) return null;
    const decls = await Promise.all(mine.map(async (d) => {
      const { file, start, end } = d[variant];
      const lines = (await this.treeFile(file)).split("\n");
      return {
        name: d.name, article: d.article, norm_id: d.norm_id, fixes: d.fixes, file, startLine: start, endLine: end,
        code: lines.slice(start - 1, end).join("\n"),
      };
    }));
    // Source order, which reads better than the index's name order.
    decls.sort((a, b) => (a.file === b.file ? a.startLine - b.startLine : a.file < b.file ? -1 : 1));
    const conversions = await Promise.all(meta.files.lean_conversion.map((p) => this.json<Conversion>(p)));
    return {
      article: id, variant, decls, conversion: conversions.flatMap((c) => c.entries),
      ...(index.symbols ? { symbols: index.symbols } : {}),
    };
  }

  /** The Lean files of the article's symbol group, for the lines where symbols are declared. */
  async leanFiles(article: string, variant: LeanVariant): Promise<{ file: string; lines: string[] }[]> {
    const id = articleOf(article);
    const paths = id ? (await this.meta(lawOf(id)))?.files[`lean_${variant}`] ?? [] : [];
    return Promise.all(paths.map(async (file) => ({ file, lines: (await this.treeFile(file)).split("\n") })));
  }

  // ---- clauses, notes, findings ---------------------------------------------------------------------------

  /** meta.counts: how far the analysis of a law got. */
  async lawCounts(law: string): Promise<Record<string, number>> {
    return (await this.meta(law))?.counts ?? {};
  }

  /** null when the export has no clause split for the law. */
  async clauses(article: string): Promise<ClauseRecord[] | null> {
    const id = articleOf(article);
    const paths = id ? (await this.meta(lawOf(id)))?.files.clauses : undefined;
    if (!id || !paths?.length) return null;
    return (await this.jsonl<ClauseRecord>(paths)).filter((c) => within(c.uid, id));
  }

  /** Notes and review candidates of a law, with the words at their spans. */
  async records(law: string): Promise<{ notes: Quoted[]; findings: Quoted[] }> {
    const meta = await this.meta(law);
    const read = (key: ExtraKey) => (meta?.files[key]?.length ? this.jsonl<LawRecord>(meta.files[key]!) : Promise.resolve([]));
    const [notes, findings] = await Promise.all([read("notes"), read("findings")]);
    const content = [...notes, ...findings].some((r) => r.span) ? await this.content(law) : null;
    const quote = (r: LawRecord): Quoted => {
      const unit = content?.byUid.get(r.unit);
      return { ...r, quote: r.span && unit?.textStatus === "ok" ? slicePoints(unit.text, r.span) : "" };
    };
    return { notes: notes.map(quote), findings: findings.map(quote) };
  }

  async relations(law: string): Promise<{ cites: Relation[]; citedBy: Relation[] }> {
    const [rows, laws] = await Promise.all([
      this.exportJson().then((e) => this.tsv(e.indexes.edges_summary)), this.laws(),
    ]);
    const side = (mine: "src_law" | "dst_law", other: "src_law" | "dst_law") => {
      const out = new Map<string, Relation>();
      for (const r of rows) {
        const id = r[other];
        if (r[mine] !== law || !id || id === law) continue;
        const entry = out.get(id) ?? { law: id, title: laws.get(id)?.title ?? null, total: 0, kinds: {} };
        entry.total += Number(r.count);
        entry.kinds[r.kind!] = (entry.kinds[r.kind!] ?? 0) + Number(r.count);
        out.set(id, entry);
      }
      return [...out.values()].sort((a, b) => b.total - a.total || (a.law < b.law ? -1 : 1));
    };
    return { cites: side("src_law", "dst_law"), citedBy: side("dst_law", "src_law") };
  }

  // ---- provenance (export.md §8) --------------------------------------------------------------------------

  async provenance(): Promise<Provenance | null> {
    const path = (await this.exportJson()).provenance;
    if (!path) return null;
    const doc = await this.json<Provenance>(path);
    return doc.schema === "lawlean.provenance/v1" ? doc : null;
  }

  async lineage(article: string): Promise<Lineage | null> {
    const id = articleOf(article);
    const paths = id ? (await this.meta(lawOf(id)))?.files.lineage : undefined;
    if (!id || !paths?.length) return null;
    return (await this.jsonl<Lineage>(paths)).find((l) => l.article === id) ?? null;
  }

  async ruleRecords(article: string): Promise<RuleRecord[] | null> {
    const id = articleOf(article);
    const paths = id ? (await this.meta(lawOf(id)))?.files.rules : undefined;
    if (!id || !paths?.length) return null;
    return (await this.jsonl<RuleRecord>(paths)).filter((r) => within(r.unit, id));
  }

  async lawFacts(law: string): Promise<LawFacts | null> {
    const meta = await this.meta(law);
    if (!meta) return null;
    return { mst: meta.mst ?? null, source: meta.source, sym_group: meta.sym_group, lean_check: meta.lean_check ?? null };
  }

  async symbolEntry(group: string, name: string): Promise<SymbolInfo | null> {
    const paths = (await this.meta(group))?.files.vocab;
    if (!paths?.length) return null;
    const hit = (await this.jsonl<Omit<SymbolInfo, "group">>(paths)).find((v) => v.name === name);
    return hit ? { ...hit, group } : null;
  }

  /** Everything the data set says about one law, for the count of parts by origin. */
  async lawParts(law: string) {
    const meta = await this.meta(law);
    const read = <T,>(paths: string[] | undefined) => (paths?.length ? this.jsonl<T>(paths) : Promise.resolve([] as T[]));
    const [refs, sym, vocab, clauses, notes, findings, rules, lean] = await Promise.all([
      read<RefRecord>(meta?.files.refs_out), read<Omit<ArticleNorms, "vocab">>(meta?.files.sym),
      read<Omit<SymbolInfo, "group">>(meta?.files.vocab), read<ClauseRecord>(meta?.files.clauses),
      read<LawRecord>(meta?.files.notes), read<LawRecord>(meta?.files.findings), read<RuleRecord>(meta?.files.rules),
      meta?.files.lean_index[0] ? this.json<LeanIndex>(meta.files.lean_index[0]).catch(noDecls) : Promise.resolve({ decls: [] }),
    ]);
    // Lean files belong to the symbol group; only the declarations of this law's articles are its own.
    return { refs, sym, vocab, clauses, notes, findings, rules, decls: lean.decls.filter((d) => lawOf(d.article) === law) };
  }

  // ---- terms and symbols ----------------------------------------------------------------------------------

  private async terms(): Promise<TermSummary[]> {
    const rows = await this.tsv((await this.exportJson()).indexes.terms);
    return rows.map((r) => ({
      term_id: `${r.law_uid}#${r.term}`, term: r.term!, law_uid: r.law_uid!, defined_in: r.defined_in!,
      form: r.form as TermSummary["form"], scope: r.scope!, n_uses: Number(r.n_uses),
    }));
  }

  async findTerms(query: string, options: { law?: string; limit?: number } = {}): Promise<TermSummary[]> {
    const q = fold(query);
    return (await this.terms())
      .filter((t) => (!q || fold(t.term).includes(q)) && (!options.law || t.law_uid === options.law))
      .slice(0, options.limit);
  }

  /**
   * For each unit inside `scope`: the terms of the given laws that it uses. Only their use lists are read; the
   * term index is several MB with all laws.
   */
  async unitTerms(scope: string, laws: string[]): Promise<Map<string, string[]>> {
    const out = new Map<string, string[]>();
    const add = (unit: string, term: string) => {
      if (!within(unit, scope)) return;
      const list = out.get(unit) ?? [];
      if (!list.includes(term)) out.set(unit, [...list, term]);
    };
    const exp = await this.exportJson();
    for (const law of laws) {
      const rows = await this.tsv(exp.indexes.term_uses.filter((p) => hasStem(p, law)));
      for (const r of rows) add(r.src!, r.term!);
    }
    return out;
  }

  private async unitText(uid: string): Promise<string | null> {
    const unit = (await this.content(lawOf(uid)))?.byUid.get(uid);
    return unit?.textStatus === "ok" ? unit.text : null;
  }

  async termUsages(termId: string): Promise<TermUsages | null> {
    const term = (await this.terms()).find((t) => t.term_id === termId);
    if (!term) return null;
    const paths = (await this.exportJson()).indexes.term_uses.filter((p) => hasStem(p, term.law_uid));
    const [rows, laws, definitionText] = await Promise.all([this.tsv(paths), this.laws(), this.unitText(term.defined_in)]);
    return {
      term, definitionText,
      uses: rows.filter((r) => r.term === term.term)
        .map((r) => ({ src: r.src!, lawTitle: laws.get(lawOf(r.src!))?.title ?? lawOf(r.src!) })),
    };
  }

  private async symbols(): Promise<SymbolSummary[]> {
    const rows = await this.tsv((await this.exportJson()).indexes.symbols);
    return rows.map((r) => ({
      group: r.group!, name: r.name!, kind: r.kind as SymbolSummary["kind"], arity: Number(r.arity), src: r.src!,
      n_articles: Number(r.n_articles),
    }));
  }

  async frequentSymbols(limit: number): Promise<SymbolSummary[]> {
    return [...(await this.symbols())].sort((a, b) => b.n_articles - a.n_articles).slice(0, limit);
  }

  async wordUsages(word: string): Promise<WordUsages> {
    const q = fold(word);
    if (!q) return { word, terms: [], symbols: [] };
    const exp = await this.exportJson();
    const matched = (await this.symbols()).filter((s) => fold(s.name).includes(q));
    const symbols = await Promise.all(matched.map(async (s) => {
      const rows = await this.tsv(exp.indexes.symbol_uses.filter((p) => hasStem(p, s.group)));
      return { ...s, uses: rows.filter((r) => r.name === s.name).map((r) => ({ article: r.article!, owner: r.owner! })) };
    }));
    return { word, terms: await this.findTerms(word), symbols };
  }

  /** Drops cached files, for when the data behind the base URL changed. */
  protected clearCache(): void {
    this.cache.clear();
  }
}

/** A document that a law cites or is cited by, with edge counts per kind (index/edges_summary.tsv). */
function noDecls(e: unknown): LeanIndex {
  if (e instanceof DataSourceError && e.message === LEAN_MISSING) return { decls: [] } as unknown as LeanIndex;
  throw e;
}

export interface Relation {
  law: string;
  title: string | null;
  total: number;
  kinds: Record<string, number>;
}

/** The public forks of the corpora, where the web viewer reads statute text. */
export const RAW = "https://raw.githubusercontent.com/";

export class StaticSource extends ExportReader implements StaticDataSource {
  readonly kind = "static";
  readonly canRun = false;
  private engine: Promise<typeof import("./duckdb")> | null = null;

  protected sourceLocation(source: Source, pins: DatasetInfo["corpus_pins"]): [string, string] {
    const pin = pins.find((p) => p.name === source.corpus);
    if (!pin || !/^[A-Za-z0-9-]+\/[A-Za-z0-9._-]+$/.test(pin.repo) || !/^lawlean-pin-\d{8}$/.test(pin.tag)) {
      throw new DataSourceError("bad_data", `export.json has no usable text source for ${source.corpus}`);
    }
    return [`${RAW}${pin.repo}/${pin.tag}/`, source.file];
  }

  async stats(query: StatsQuery, onProgress?: (p: LoadProgress) => void): Promise<StatsResult> {
    // The query engine and its data are large, so they are loaded only when statistics are asked for.
    // In the desktop build the daemon answers queries and the engine is left out.
    if (typeof __NO_WASM__ === "boolean" && __NO_WASM__) throw new DataSourceError("unsupported", "statistics come from the daemon in this build");
    if (typeof Worker === "undefined") throw new DataSourceError("unsupported", "statistics need a browser with workers");
    this.engine ??= import("./duckdb");
    const [engine, packed] = await Promise.all([this.engine, this.packed()]);
    return engine.runQuery(this.baseUrl, query, onProgress, packed);
  }
}
