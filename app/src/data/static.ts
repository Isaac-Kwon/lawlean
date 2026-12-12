// DataSource over an export tree served as static files (export.md).
import {
  DataSourceError,
  type Article, type ArticleLean, type ArticleNorms, type DatasetInfo, type Division, type LawFilter,
  type LawSummary, type LawTree, type LeanVariant, type LoadProgress, type Page, type Ref, type StaticDataSource,
  type StatsQuery, type StatsResult, type DataReader,
  type SymbolInfo, type SymbolSummary, type TermSummary, type TermUsages, type Unit, type WordUsages,
} from "./contract";
import { parseJsonl, parseTsv } from "./parse";
import { fold, usesName } from "./symbols";
import { articleTree, lawTree } from "./tree";
import { articleOf, compareUid, lawOf, within } from "./uid";

interface ExportJson extends DatasetInfo {
  indexes: Record<"laws" | "terms" | "term_uses" | "symbols" | "symbol_uses" | "edges_summary", string[]>;
}

type FileKey =
  | "units" | "refs_out" | "refs_in" | "sym" | "vocab"
  | "lean_pure" | "lean_human" | "lean_conversion" | "lean_index";

interface Meta {
  law_uid: string;
  sym_group: string | null;
  divisions: Division[];
  files: Record<FileKey, string[]>;
}

interface LeanIndex {
  decls: ({ name: string; article: string; norm_id?: string } & Record<LeanVariant, { file: string; start: number; end: number }>)[];
}

interface Conversion {
  entries: { term: string; ident: string }[];
}

export type Fetch = (url: string) => Promise<Response>;

/** "index/term_uses/L1.002.tsv" belongs to stem "L1". */
const hasStem = (path: string, stem: string) => path.split("/").pop()!.split(".")[0] === stem;
const orNull = (s: string) => (s === "" ? null : s);

/** Everything that reads an export tree. StaticSource and DaemonSource add the parts that differ. */
export abstract class ExportReader implements Omit<DataReader, "stats"> {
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

  private text(path: string): Promise<string> {
    return this.cached("text:" + path, async () => {
      if (/^[/\\]|\.\.|:|\\/.test(path)) throw new DataSourceError("bad_data", `unsafe path: ${path}`);
      let res: Response;
      try {
        res = await this.fetchFn(this.baseUrl + path.split("/").map(encodeURIComponent).join("/"));
      } catch (e) {
        throw new DataSourceError("network", `${path}: ${(e as Error).message}`);
      }
      if (res.status === 404) throw new DataSourceError("not_found", `${path}: not found`);
      if (!res.ok) throw new DataSourceError("network", `${path}: HTTP ${res.status}`);
      return res.text();
    });
  }

  private json<T>(path: string): Promise<T> {
    return this.cached("json:" + path, async () => {
      const text = await this.text(path);
      try {
        return JSON.parse(text) as T;
      } catch {
        throw new DataSourceError("bad_data", `${path}: not JSON`);
      }
    });
  }

  private jsonl<T>(paths: string[]): Promise<T[]> {
    return this.cached("jsonl:" + paths.join("|"), async () =>
      (await Promise.all(paths.map(async (p) => parseJsonl<T>(await this.text(p), p)))).flat());
  }

  private tsv(paths: string[]): Promise<Record<string, string>[]> {
    return this.cached("tsv:" + paths.join("|"), async () =>
      (await Promise.all(paths.map(async (p) => parseTsv(await this.text(p), p)))).flat());
  }

  private exportJson(): Promise<ExportJson> {
    return this.cached("export", async () => {
      const exp = await this.json<ExportJson>("export.json");
      if (exp.schema !== "lawlean.export/v1") throw new DataSourceError("unsupported", `unsupported data schema ${exp.schema}`);
      return exp;
    });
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

  // ---- law tree and article -------------------------------------------------------------------------------

  async lawTree(law: string): Promise<LawTree | null> {
    const [meta, summary] = await Promise.all([this.meta(law), this.laws().then((m) => m.get(law))]);
    if (!meta || !summary) return null;
    return lawTree(summary, meta.divisions, await this.jsonl<Unit>(meta.files.units));
  }

  async article(uid: string): Promise<Article | null> {
    const id = articleOf(uid);
    if (!id) return null;
    const law = lawOf(id);
    const [meta, summary] = await Promise.all([this.meta(law), this.laws().then((m) => m.get(law))]);
    if (!meta || !summary) return null;
    const [units, out, inn] = await Promise.all([
      this.jsonl<Unit>(meta.files.units), this.jsonl<Ref>(meta.files.refs_out), this.jsonl<Ref>(meta.files.refs_in),
    ]);
    const article = articleTree(units, id);
    if (!article) return null;
    const cites = out.filter((e) => within(e.src, id));
    const ids = units.filter((u) => u.kind === "article").map((u) => u.uid).sort(compareUid);
    const i = ids.indexOf(id);
    return {
      law: summary, article, cites,
      citedBy: inn.filter((e) => e.dst && within(e.dst, id)),
      delegations: cites.filter((e) => e.kind === "delegation"),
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
      const lines = (await this.text(file)).split("\n");
      return {
        name: d.name, article: d.article, norm_id: d.norm_id, file, startLine: start, endLine: end,
        code: lines.slice(start - 1, end).join("\n"),
      };
    }));
    // Source order, which reads better than the index's name order.
    decls.sort((a, b) => (a.file === b.file ? a.startLine - b.startLine : a.file < b.file ? -1 : 1));
    const conversions = await Promise.all(meta.files.lean_conversion.map((p) => this.json<Conversion>(p)));
    return { article: id, variant, decls, conversion: conversions.flatMap((c) => c.entries) };
  }

  // ---- terms and symbols ----------------------------------------------------------------------------------

  private async terms(): Promise<TermSummary[]> {
    const rows = await this.tsv((await this.exportJson()).indexes.terms);
    return rows.map((r) => ({
      term_id: r.term_id!, term: r.term!, law_uid: r.law_uid!, defined_in: r.defined_in!,
      form: r.form as TermSummary["form"], scope: r.scope!, n_uses: Number(r.n_uses),
    }));
  }

  async findTerms(query: string, options: { law?: string; limit?: number } = {}): Promise<TermSummary[]> {
    const q = fold(query);
    return (await this.terms())
      .filter((t) => (!q || fold(t.term).includes(q)) && (!options.law || t.law_uid === options.law))
      .slice(0, options.limit);
  }

  private async unitText(uid: string): Promise<string | null> {
    const meta = await this.meta(lawOf(uid));
    if (!meta) return null;
    return (await this.jsonl<Unit>(meta.files.units)).find((u) => u.uid === uid)?.text ?? null;
  }

  async termUsages(termId: string): Promise<TermUsages | null> {
    const term = (await this.terms()).find((t) => t.term_id === termId);
    if (!term) return null;
    const paths = (await this.exportJson()).indexes.term_uses.filter((p) => hasStem(p, term.law_uid));
    const [rows, laws, definitionText] = await Promise.all([this.tsv(paths), this.laws(), this.unitText(term.defined_in)]);
    return {
      term, definitionText,
      uses: rows.filter((r) => r.term_id === termId)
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

export class StaticSource extends ExportReader implements StaticDataSource {
  readonly kind = "static";
  readonly canRun = false;
  private engine: Promise<typeof import("./duckdb")> | null = null;

  async stats(query: StatsQuery, onProgress?: (p: LoadProgress) => void): Promise<StatsResult> {
    // The query engine and its data are large, so they are loaded only when statistics are asked for.
    // In the desktop build the daemon answers queries and the engine is left out.
    if (typeof __NO_WASM__ === "boolean" && __NO_WASM__) throw new DataSourceError("unsupported", "statistics come from the daemon in this build");
    if (typeof Worker === "undefined") throw new DataSourceError("unsupported", "statistics need a browser with workers");
    this.engine ??= import("./duckdb");
    return (await this.engine).runQuery(this.baseUrl, query, onProgress);
  }
}
