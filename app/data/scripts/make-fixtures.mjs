// SPDX-License-Identifier: Apache-2.0
// Writes fixtures/export, a small tree in export format v2 (lawlean docs/contracts/export.md), and
// fixtures/source, the corpus files it points at. Statute text is excerpted from the public corpus and lives only
// in fixtures/source; sym and Lean content is illustrative.
import { createHash } from "node:crypto";
import { mkdirSync, rmSync, writeFileSync } from "node:fs";
import { dirname, join } from "node:path";
import { fileURLToPath } from "node:url";

const root = join(dirname(fileURLToPath(import.meta.url)), "..", "fixtures", "export");
const COMMIT = "430ea6e88c58155121b8e0ea48b900a0a425aac3";
const sourceRoot = join(root, "..", "source", "legalize-kr");
const ACT = "L011357";
const DEC = "L011468";

const sorted = (v) =>
  Array.isArray(v) ? v.map(sorted)
  : v && typeof v === "object" ? Object.fromEntries(Object.keys(v).sort().map((k) => [k, sorted(v[k])]))
  : v;
const put = (path, text) => { mkdirSync(dirname(join(root, path)), { recursive: true }); writeFileSync(join(root, path), text); };
const json = (path, v) => put(path, JSON.stringify(sorted(v), null, 1) + "\n");
const jsonl = (path, rows) => put(path, rows.map((r) => JSON.stringify(sorted(r)) + "\n").join(""));
const tsv = (path, header, rows) => put(path, [header.split(" "), ...rows].map((r) => r.join("\t") + "\n").join(""));

const runs = [
  { stage: "01_enumerate", run_id: "20261212-101500-01_enumerate-3fa9" },
  { stage: "02_build_graph", run_id: "20261212-103000-02_build_graph-0c1e" },
  { stage: "13_sym_run", run_id: "20261212-110000-13_sym_run-b204" },
];
const SYM_RUN = runs[2].run_id;

// ---- units -------------------------------------------------------------------------------------------------
function unit(title, uid, kind, text, extra = {}) {
  const segs = uid.split(".");
  const ko = segs.slice(1).map((s) => {
    const [n, b] = s.slice(1).split("_");
    const sub = b ? "의" + b : "";
    if (s[0] === "A") return "제" + n + "조" + sub;
    if (s[0] === "P") return "제" + n + "항";
    if (s[0] === "I") return "제" + n + "호" + sub;
    return "가나다라마바사"[n - 1] + "목";
  }).join("");
  return {
    uid, kind, title: "", text,
    tags: [], path: null, ...extra,
  };
}
const actTitle = "개인정보 보호법";
const decTitle = "개인정보 보호법 시행령";
const general = { 장: "제1장 총칙" };
const handling = { 장: "제3장 개인정보의 처리", 절: "제1절 개인정보의 수집, 이용, 제공 등" };
const manage = { 장: "제3장 개인정보의 처리", 절: "제2절 개인정보의 처리 제한" };
const A = (uid, title, path, text = "") => unit(actTitle, uid, "article", text, { title, path });
const P = (uid, text, tags = []) => unit(actTitle, uid, "paragraph", text, { tags });
const I = (uid, text) => unit(actTitle, uid, "item", text);
const S = (uid, text) => unit(actTitle, uid, "subitem", text);

const actUnits = [
  A(`${ACT}.A2`, "정의", general, "이 법에서 사용하는 용어의 뜻은 다음과 같다."),
  I(`${ACT}.A2.I1`, "\"개인정보\"란 살아 있는 개인에 관한 정보로서 다음 각 목의 어느 하나에 해당하는 정보를 말한다."),
  S(`${ACT}.A2.I1.S1`, "성명, 주민등록번호 및 영상 등을 통하여 개인을 알아볼 수 있는 정보"),
  I(`${ACT}.A2.I2`, "\"처리\"란 개인정보의 수집, 생성, 연계, 연동, 기록, 저장, 보유, 가공, 편집, 검색, 출력, 정정(訂正), 복구, 이용, 제공, 공개, 파기(破棄), 그 밖에 이와 유사한 행위를 말한다."),
  I(`${ACT}.A2.I3`, "\"정보주체\"란 처리되는 정보에 의하여 알아볼 수 있는 사람으로서 그 정보의 주체가 되는 사람을 말한다."),
  I(`${ACT}.A2.I5`, "\"개인정보처리자\"란 업무를 목적으로 개인정보파일을 운용하기 위하여 스스로 또는 다른 사람을 통하여 개인정보를 처리하는 공공기관, 법인, 단체 및 개인 등을 말한다."),
  A(`${ACT}.A15`, "개인정보의 수집ㆍ이용", handling),
  P(`${ACT}.A15.P1`, "개인정보처리자는 다음 각 호의 어느 하나에 해당하는 경우에는 개인정보를 수집할 수 있으며 그 수집 목적의 범위에서 이용할 수 있다.", ["<개정 2023.3.14>"]),
  I(`${ACT}.A15.P1.I1`, "정보주체의 동의를 받은 경우"),
  I(`${ACT}.A15.P1.I2`, "법률에 특별한 규정이 있거나 법령상 의무를 준수하기 위하여 불가피한 경우"),
  P(`${ACT}.A15.P2`, "개인정보처리자는 제1항제1호에 따른 동의를 받을 때에는 다음 각 호의 사항을 정보주체에게 알려야 한다."),
  I(`${ACT}.A15.P2.I1`, "개인정보의 수집ㆍ이용 목적"),
  P(`${ACT}.A15.P3`, "개인정보처리자는 당초 수집 목적과 합리적으로 관련된 범위에서 정보주체에게 불이익이 발생하는지 여부 등을 고려하여 대통령령으로 정하는 바에 따라 정보주체의 동의 없이 개인정보를 이용할 수 있다.", ["<신설 2020.2.4>"]),
  A(`${ACT}.A22`, "동의를 받는 방법", manage),
  P(`${ACT}.A22.P1`, "개인정보처리자는 이 법에 따른 개인정보의 처리에 대하여 정보주체의 동의를 받을 때에는 각각의 동의 사항을 구분하여 정보주체가 이를 명확하게 인지할 수 있도록 알리고 동의를 받아야 한다."),
  I(`${ACT}.A22.P1.I1`, "제15조제1항제1호에 따라 동의를 받는 경우"),
];
const decUnits = [
  unit(decTitle, `${DEC}.A17`, "article", "", { title: "동의를 받는 방법", path: { 장: "제3장 개인정보의 처리" } }),
  unit(decTitle, `${DEC}.A17.P1`, "paragraph", "개인정보처리자는 법 제22조에 따라 개인정보의 처리에 대하여 정보주체의 동의를 받을 때에는 다음 각 호의 조건을 모두 충족해야 한다.", { tags: ["<신설 2023.9.12>"] }),
  unit(decTitle, `${DEC}.A17.P1.I1`, "item", "정보주체가 자유로운 의사에 따라 동의 여부를 결정할 수 있을 것"),
];

// ---- corpus files ------------------------------------------------------------------------------------------
const MOK = "가나다라마바사아자차카타파하";
function markdown(title, units, meta) {
  const out = ["---", `제목: ${title}`, ...(meta.promulgated ? [`공포일자: ${meta.promulgated}`] : []),
    ...(meta.effective ? [`시행일자: ${meta.effective}`] : []), "---", "", `# ${title}`];
  let shown = {};
  for (const u of units) {
    const [n, b] = u.uid.split(".").pop().slice(1).split("_");
    const num = n + (b ? "의" + b : "");
    const body = [u.text, ...u.tags].filter(Boolean).join(" ");
    out.push("");
    if (u.kind === "article") {
      for (const [level, heading] of Object.entries(u.path).sort((a, b) => "편장절관".indexOf(a[0]) - "편장절관".indexOf(b[0]))) {
        if (shown[level] !== heading) out.push(`## ${heading}`, "");
      }
      shown = u.path;
      out.push(`##### 제${n}조${b ? "의" + b : ""} (${u.title})`);
      if (body) out.push("", body);
    } else if (u.kind === "paragraph") out.push(`**${"①②③④⑤⑥⑦⑧⑨"[n - 1]}** ${body}`);
    else if (u.kind === "item") out.push(`  ${num}\\. ${body}`);
    else out.push(`    ${MOK[n - 1]}\\. ${body}`);
  }
  return out.join("\n") + "\n";
}
const hash = (u) => createHash("sha256").update(u.kind === "article" ? `${u.title}\n${u.text}` : u.text).digest("hex").slice(0, 16);

// ---- references --------------------------------------------------------------------------------------------
const ref = (src, dst, surface, extra = {}) => ({ src, dst, kind: "ref", surface, via: "internal", ambiguous: false, law_name: null, range_end: false, ...extra });
const edges = [
  ref(`${ACT}.A15.P2`, `${ACT}.A15.P1.I1`, "제1항제1호"),
  { candidates: null, dst_law: DEC, kind: "delegation", src: `${ACT}.A15.P3`, surface: "대통령령으로 정하", to: "대통령령", via: "delegation" },
  ref(`${ACT}.A22.P1.I1`, `${ACT}.A15.P1.I1`, "제15조제1항제1호"),
  ref(`${DEC}.A17.P1`, `${ACT}.A22`, "법 제22조", { via: "parent_law" }),
];
const key = (uid) => uid.split(".").map((s, i) => (i ? "APISHY".indexOf(s[0]) * 1e6 + Number(s.slice(1).split("_")[0]) * 100 + Number(s.split("_")[1] ?? 0) : 0));
const cmp = (a, b) => { const x = key(a), y = key(b); if (a.split(".")[0] !== b.split(".")[0]) return a < b ? -1 : 1; for (let i = 0; i < Math.min(x.length, y.length); i++) if (x[i] !== y[i]) return x[i] - y[i]; return x.length - y.length; };
const bySrc = (a, b) => cmp(a.src, b.src);
const docOf = (u) => u.split(".")[0];
const dstDoc = (e) => (e.dst ? docOf(e.dst) : e.dst_law);

// ---- sym ---------------------------------------------------------------------------------------------------
const cp = (s) => [...s].length;
const spanOf = (uid, phrase) => {
  const text = actUnits.find((u) => u.uid === uid).text;
  const i = text.indexOf(phrase);
  if (i < 0) throw new Error(`phrase not in ${uid}: ${phrase}`);
  const start = cp(text.slice(0, i));
  return [start, start + cp(phrase)];
};
const p1 = actUnits.find((u) => u.uid === `${ACT}.A15.P1`).text;
const rec = (article, extra) => ({ article, ok: true, run_id: SYM_RUN, model: "example", method: "model", slots: [], norms: [], sanctions: [], deemings: [], skipped: [], ...extra });
const actSym = [
  rec(`${ACT}.A15`, {
    slots: [
      { slot: "N1", unit: `${ACT}.A15.P1`, hint: "permission|power", span: [0, cp(p1)] },
      { slot: "N2", unit: `${ACT}.A15.P2`, hint: "obligation", span: spanOf(`${ACT}.A15.P2`, "동의를 받을 때에는 다음 각 호의 사항을 정보주체에게 알려야 한다") },
      { slot: "N3", unit: `${ACT}.A15.P3`, span: null },
    ],
    norms: [
      { id: "A15.P1.N1", src: `${ACT}.A15.P1`, slot: "N1", kind: "permission", vars: ["x", "i"], subject: "개인정보처리자(x)", cond: "∃ y. 정보주체(y,i) ∧ 동의(y,x)", act: "∃ e. 수집(e) ∧ 행위자(e,x) ∧ 대상(e,i)", obj: "개인정보", tgt: "개인정보" },
      { id: "A15.P2.N2", src: `${ACT}.A15.P2`, slot: "N2", kind: "obligation", vars: ["x", "y"], subject: "개인정보처리자(x)", cond: "동의(y,x)", act: "∃ e. 알림(e) ∧ 행위자(e,x) ∧ 상대방(e,y)", obj: "수집ㆍ이용 목적" },
    ],
    skipped: [{ slot: "N3", reason: "delegated to the enforcement decree" }],
  }),
  rec(`${ACT}.A22`, {
    slots: [{ slot: "N1", unit: `${ACT}.A22.P1`, hint: "obligation", span: spanOf(`${ACT}.A22.P1`, "명확하게 인지할 수 있도록 알리고 동의를 받아야 한다") }],
    norms: [{ id: "A22.P1.N1", src: `${ACT}.A22.P1`, slot: "N1", kind: "obligation", vars: ["x", "y"], subject: "개인정보처리자(x)", cond: "동의(y,x)", act: "∃ e. 알림(e) ∧ 행위자(e,x) ∧ 상대방(e,y)" }],
  }),
];
const prim = (name, arity, src, extra = {}) => ({ name, kind: "prim", arity, src, origin: "model", ...extra });
const actVocab = [
  prim("개인정보처리자", 1, `${ACT}.A2.I5`, { gloss: "personal information controller", phrase: "개인정보처리자" }),
  prim("동의", 2, `${ACT}.A15.P1.I1`, { gloss: "consent of the data subject" }),
  prim("수집", 1, `${ACT}.A2.I2`),
  prim("알림", 1, `${ACT}.A15.P2`),
  prim("정보주체", 2, `${ACT}.A2.I3`),
].sort((a, b) => (a.name < b.name ? -1 : 1));

// ---- clauses, notes, findings --------------------------------------------------------------------------------
const clauseRecord = (uid, n, phrase, predicate, roles, modality) => ({
  uid, n, span: spanOf(uid, phrase), kind: n ? "main" : "connective", modality, proviso: false, predicate: spanOf(uid, predicate),
  // `trim` cuts a particle that was needed to find the right occurrence.
  roles: roles.map(([role, words, trim = 0]) => {
    const [start, end] = spanOf(uid, words);
    return { role, span: [start, end - trim], head: start };
  }),
});
const actClauses = [
  clauseRecord(`${ACT}.A15.P1`, 0, "개인정보처리자는 다음 각 호의 어느 하나에 해당하는 경우에는 개인정보를 수집할 수 있으며", "수집",
    [["subject", "개인정보처리자"], ["object", "개인정보를", 1], ["target", "경우"]], "may"),
  clauseRecord(`${ACT}.A15.P1`, 1, "그 수집 목적의 범위에서 이용할 수 있다.", "이용", [], "may"),
  clauseRecord(`${ACT}.A15.P2`, 0, "개인정보처리자는 제1항제1호에 따른 동의를 받을 때에는 다음 각 호의 사항을 정보주체에게 알려야 한다.", "알려",
    [["subject", "개인정보처리자"], ["object", "동의"], ["object", "다음 각 호의 사항"], ["target", "정보주체"]], "obligation"),
];
const actNotes = [
  { kind: "deeming", unit: `${ACT}.A15.P1.I1`, span: spanOf(`${ACT}.A15.P1.I1`, "동의를 받은 경우") },
  { kind: "open_texture", unit: `${ACT}.A15.P3`, category: "evaluative", span: spanOf(`${ACT}.A15.P3`, "합리적으로 관련된") },
  { kind: "period", unit: `${ACT}.A22.P1`, amount: 10, period_unit: "day", span: spanOf(`${ACT}.A22.P1`, "동의를 받을 때") },
  { kind: "transitional", unit: ACT, article: "2", buchik_index: 1, applies_old: false },
];
const actFindings = [
  { kind: "conflict", unit: `${ACT}.A22.P1`, refs: [`${DEC}.A17.P1`], conflict: "term_definition", bucket: "needs_interpretation", llm_verdict: "not_reviewed" },
  { kind: "unsanctioned_duty", unit: `${ACT}.A15.P2` },
];

// ---- provenance (export.md §8) -------------------------------------------------------------------------------
const activity = (method, name, extra = {}) => ({ method, name, run_id: SYM_RUN, code_commit: null, ...extra });
const provenance = {
  schema: "lawlean.provenance/v1",
  activities: {
    corpus: activity("source", "legalize-kr", { run_id: null, code_commit: COMMIT }),
    parse: activity("rule", "statute parser"), graph: activity("rule", "reference parser"),
    clauses: activity("rule", "clause split"), slots: activity("rule", "clause slots"),
    sym_model: activity("model", "symbolic IR request", { model: ["example"], prompt_hash: null }),
    lean: activity("rule", "Lean generator"), rules: activity("rule", "rule-based extraction"),
    export: activity("rule", "exporter", { run_id: null }),
  },
  chains: {
    ref: ["corpus", "parse", "graph", "api_refs", "export"], delegation: ["corpus", "parse", "graph", "rules", "export"],
    term: ["corpus", "parse", "graph", "export"], clause: ["corpus", "parse", "clauses", "export"],
    sym: ["corpus", "parse", "slots", "sym_model", "sym_check", "gate", "rules", "export"],
    lean: ["corpus", "parse", "slots", "sym_model", "sym_check", "lean", "lean_compile", "export"],
    rule: ["corpus", "parse", "rules", "export"],
  },
};
const actLineage = [{ article: `${ACT}.A15`, accepted_by: "recheck", batch: "example_batch", model: "example", gate: null }];
const actRules = [{ type: "sanction", rule: "sanction/1", unit: `${ACT}.A15.P2`, status: "found" }];

// ---- Lean --------------------------------------------------------------------------------------------------
const conversion = [["<<개인정보처리자>>", "Controller"], ["<<동의>>", "Consented"], ["<<수집>>", "Collects"], ["<<알림>>", "Notifies"], ["<<정보주체>>", "DataSubject"]];
const decls = [
  { name: "Example.L011357.A15_P1_N1", article: `${ACT}.A15`, norm_id: "A15.P1.N1", human: "/-- 개인정보 보호법 · L011357.A15.P1 -/\ndef A15_P1_N1 (x y : Entity) : Prop :=\n  Controller x ∧ DataSubject y ∧ Consented y x → May (Collects x)", pure: "def A15_P1_N1 (x y : Entity) : Prop :=\n  Controller x ∧ DataSubject y ∧ Consented y x → May (Collects x)" },
  { name: "Example.L011357.A15_P2_N2", article: `${ACT}.A15`, norm_id: "A15.P2.N2", human: "/-- 개인정보 보호법 · L011357.A15.P2 -/\ndef A15_P2_N2 (x y : Entity) : Prop :=\n  Controller x ∧ Consented y x → Must (Notifies x y)", pure: "def A15_P2_N2 (x y : Entity) : Prop :=\n  Controller x ∧ Consented y x → Must (Notifies x y)" },
  { name: "Example.L011357.A22_P1_N1", article: `${ACT}.A22`, norm_id: "A22.P1.N1", human: "/-- 개인정보 보호법 · L011357.A22.P1 -/\ndef A22_P1_N1 (x y : Entity) : Prop :=\n  Controller x ∧ Consented y x → Must (Notifies x y)", pure: "def A22_P1_N1 (x y : Entity) : Prop :=\n  Controller x ∧ Consented y x → Must (Notifies x y)" },
];
const leanFiles = {};
const index = decls.map((d) => ({ name: d.name, article: d.article, norm_id: d.norm_id }));
index[0].fixes = { example_repair: 1 };
for (const variant of ["human", "pure"]) {
  const file = `laws/${ACT}/lean/${variant}.lean`;
  const lines = [`-- 개인정보 보호법 (법령ID 011357, MST 289415), legalize-kr 430ea6e8`, "namespace Example.L011357",
    "opaque Entity : Type", "opaque Controller : Entity → Prop", "opaque DataSubject : Entity → Prop",
    "opaque Consented : Entity → Entity → Prop", "opaque Collects : Entity → Prop", "opaque Notifies : Entity → Entity → Prop",
    "def May (p : Prop) : Prop := p", "def Must (p : Prop) : Prop := p"];
  decls.forEach((d, i) => {
    const body = d[variant].split("\n");
    index[i][variant] = { file, start: lines.length + 1, end: lines.length + body.length };
    lines.push(...body);
  });
  lines.push("end Example.L011357");
  leanFiles[file] = lines.join("\n") + "\n";
}

// ---- write -------------------------------------------------------------------------------------------------
rmSync(root, { recursive: true, force: true });
rmSync(join(root, "..", "source"), { recursive: true, force: true });
const exportIndexes = {
  edges_summary: ["index/edges_summary.tsv"], laws: ["index/laws.tsv"], symbols: ["index/symbols.tsv"],
  symbol_uses: [`index/symbol_uses/${ACT}.tsv`], terms: ["index/terms.tsv"], term_uses: [`index/term_uses/${ACT}.tsv`],
};
json("provenance.json", provenance);
json("export.json", {
  schema: "lawlean.export/v2", provenance: "provenance.json",
  corpus_pins: [{ name: "legalize-kr", commit: COMMIT, repo: "Isaac-Kwon/legalize-kr", tag: "lawlean-pin-20261209" }], source_runs: runs,
  exporter: { commit: "0".repeat(40) }, max_file_bytes: 5000000, indexes: exportIndexes,
  counts: { laws: 2, units: actUnits.length + decUnits.length },
});

const sources = { [ACT]: "kr/개인정보보호법/법률.md", [DEC]: "kr/개인정보보호법/시행령.md" };
function law(uid, units, meta, symRecs, vocab, extra = {}) {
  const dir = `laws/${uid}`;
  const file = join(sourceRoot, sources[uid]);
  mkdirSync(dirname(file), { recursive: true });
  writeFileSync(file, markdown(meta.title, units, meta));
  const texts = new Map(units.map((u) => [u.uid, u.text]));
  const cite = ({ surface, law_name, ...e }) => {
    const at = texts.get(e.src).indexOf(surface);
    if (at < 0) throw new Error(`surface not in ${e.src}: ${surface}`);
    const start = cp(texts.get(e.src).slice(0, at));
    return { ...e, span: [start, start + cp(surface)] };
  };
  const records = units.map((u) => ({ uid: u.uid, hash: hash(u) }));
  units.sort((a, b) => cmp(a.uid, b.uid));
  // The decree's units are split in two shards to exercise shard reading.
  const unitFiles = uid === DEC ? [`${dir}/units.001.jsonl`, `${dir}/units.002.jsonl`] : [`${dir}/units.jsonl`];
  if (uid === DEC) { jsonl(unitFiles[0], records.slice(0, 2)); jsonl(unitFiles[1], records.slice(2)); }
  else jsonl(unitFiles[0], records);
  jsonl(`${dir}/refs_out.jsonl`, edges.filter((e) => docOf(e.src) === uid).sort(bySrc).map(cite));
  const has = symRecs.length > 0;
  if (has) { jsonl(`${dir}/sym.jsonl`, symRecs); jsonl(`${dir}/vocab.jsonl`, vocab); }
  const lean = (f) => (has ? [`laws/${ACT}/lean/${f}`] : []);
  for (const [name, rows] of Object.entries(extra)) jsonl(`${dir}/${name}.jsonl`, rows);
  const extraFiles = Object.fromEntries(Object.keys(extra).map((name) => [name, [`${dir}/${name}.jsonl`]]));
  const progress = has ? { sym_planned: 3, sym_ok: 2, sym_failed: 1, sym_stale: 0, lean_decls: decls.length } : {};
  json(`${dir}/meta.json`, {
    schema: "lawlean.law/v2", law_uid: uid, law_id: uid.slice(1), issued: null, status: "시행",
    ministries: ["개인정보보호위원회"], sym_group: has ? ACT : null, source_runs: has ? runs : runs.slice(0, 2),
    source: { corpus: "legalize-kr", file: sources[uid] }, ...meta,
    files: {
      units: unitFiles, refs_out: [`${dir}/refs_out.jsonl`],
      sym: has ? [`${dir}/sym.jsonl`] : [], vocab: has ? [`${dir}/vocab.jsonl`] : [],
      lean_pure: lean("pure.lean"), lean_human: lean("human.lean"), lean_conversion: lean("conversion.json"), lean_index: lean("index.json"),
      ...extraFiles,
    },
    counts: { articles: units.filter((u) => u.kind === "article").length, sym_articles: symRecs.length, units: units.length, ...progress,
      ...Object.fromEntries(Object.entries(extra).map(([name, rows]) => [name, rows.length])) },
  });
}
const actMeta = { title: actTitle, kind: "법률", mst: 289415, parent_uid: null, promulgated: "2026-09-08", effective: "2027-03-09" };
const decMeta = { title: decTitle, kind: "대통령령", mst: null, parent_uid: ACT, promulgated: null, effective: null };
law(ACT, actUnits, actMeta, actSym, actVocab, { clauses: actClauses, notes: actNotes, findings: actFindings, lineage: actLineage, rules: actRules });
law(DEC, decUnits, decMeta, [], []);
for (const [file, text] of Object.entries(leanFiles)) put(file, text);
json(`laws/${ACT}/lean/conversion.json`, { schema: "lawlean.conversion/v1", entries: conversion.map(([term, ident]) => ({ term, ident })) });
json(`laws/${ACT}/lean/index.json`, { schema: "lawlean.lean_index/v1", decls: index });

// ---- indexes -----------------------------------------------------------------------------------------------
const lawRow = (uid, m, n, has) => [uid, uid.slice(1), m.mst ?? "", m.title, m.kind, "개인정보보호위원회", "시행", m.promulgated ?? "", m.effective ?? "", "", m.parent_uid ?? "", n, has, has];
tsv("index/laws.tsv", "law_uid law_id mst title kind ministries status promulgated effective issued parent_uid n_articles has_sym has_lean",
  [lawRow(ACT, actMeta, 3, 1), lawRow(DEC, decMeta, 1, 0)]);
const uses = { "개인정보": [`${ACT}.A2.I2`, `${ACT}.A15.P1`], "정보주체": [`${ACT}.A15.P1.I1`, `${ACT}.A15.P2`, `${ACT}.A22.P1`, `${DEC}.A17.P1`], "개인정보처리자": [`${ACT}.A15.P1`, `${ACT}.A15.P2`, `${ACT}.A15.P3`, `${ACT}.A22.P1`, `${DEC}.A17.P1`], "처리": [`${ACT}.A2.I5`, `${ACT}.A22.P1`] };
const defs = { "개인정보": `${ACT}.A2.I1`, "정보주체": `${ACT}.A2.I3`, "개인정보처리자": `${ACT}.A2.I5`, "처리": `${ACT}.A2.I2` };
const termNames = Object.keys(uses).sort();
tsv("index/terms.tsv", "term law_uid defined_in form scope n_uses", termNames.map((t) => [t, ACT, defs[t], "main", "law", uses[t].length]));
tsv(`index/term_uses/${ACT}.tsv`, "term src", termNames.flatMap((t) => [...uses[t]].sort(cmp).map((s) => [t, s])));
const owners = actSym.flatMap((r) => r.norms.map((n) => ({ article: r.article, id: n.id, text: [n.subject, n.cond, n.act].join(" ") })));
const symUses = actVocab.flatMap((v) => owners.filter((o) => o.text.includes(v.name + "(")).map((o) => [v.name, o.article, o.id]));
tsv("index/symbols.tsv", "group name kind arity src n_articles", actVocab.map((v) => [ACT, v.name, v.kind, v.arity, v.src, new Set(symUses.filter((u) => u[0] === v.name).map((u) => u[1])).size]));
tsv(`index/symbol_uses/${ACT}.tsv`, "name article owner", symUses);
const pairs = new Map();
for (const e of edges) { const k = [docOf(e.src), dstDoc(e), e.kind].join("\t"); pairs.set(k, (pairs.get(k) ?? 0) + 1); }
tsv("index/edges_summary.tsv", "src_law dst_law kind count", [...pairs.keys()].sort().map((k) => [...k.split("\t"), pairs.get(k)]));
const clause = (uid, n, phrase, subject, object, target, verb, modality) => {
  const [start, end] = spanOf(uid, phrase);
  return [uid, n, start, end, subject, object, target, verb, modality];
};
writeFileSync(join(root, "..", "clauses.json"), JSON.stringify([
  clause(`${ACT}.A15.P1`, 0, "개인정보처리자는 다음 각 호의 어느 하나에 해당하는 경우에는 개인정보를 수집할 수 있으며", "개인정보처리자", "개인정보", "경우", "수집하다", "may"),
  clause(`${ACT}.A15.P1`, 1, "그 수집 목적의 범위에서 이용할 수 있다.", null, null, null, "이용하다", "may"),
  clause(`${ACT}.A15.P2`, 0, "개인정보처리자는 제1항제1호에 따른 동의를 받을 때에는 다음 각 호의 사항을 정보주체에게 알려야 한다.", "개인정보처리자", "동의; 다음 각 호의 사항", "정보주체", "알리다", "obligation"),
], null, 1) + "\n");
console.log("fixtures written to", root);
