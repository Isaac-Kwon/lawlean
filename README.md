# Lawlean — formalizing Korean statutes in Lean 4 / 한국 법령 → Lean 4 형식화

<!-- dataset not uploaded yet; re-enable when published: [![DOI](https://zenodo.org/badge/DOI/10.5281/zenodo.25047670.svg)](https://doi.org/10.5281/zenodo.25047670) -->

Lawlean turns the Korean statute corpus ([legalize-kr](https://github.com/legalize-kr/legalize-kr): statutes, administrative rules, local ordinances, precedents, and the full amendment history) into a reference graph, rule-based analyses, LLM-produced intermediate representations, and Lean 4 code.

- Method and conventions: **[INSTRUCTIONS.md](INSTRUCTIONS.md)**
- Base LLM instruction: `prompts/system_base.md`. Prompts stay in Korean because the model reads Korean statute text.
- Website (English / 한국어): https://isaack.dev/lawlean/ (landing), [/analysis/](https://isaack.dev/lawlean/analysis/), docs at [/docs/](https://isaack.dev/lawlean/docs/). Source: `website/`. Builds on GitHub Pages (`.github/workflows/docs.yml`) and on Vercel (`vercel.json`; set `SITE_URL` to the production URL, otherwise the Vercel production domain is used). 웹사이트는 GitHub Pages 와 Vercel 양쪽에서 같은 소스로 빌드됩니다.

## Run everything (unattended) / 전부 한 번에

```bash
git clone https://github.com/Isaac-Kwon/lawlean && cd lawlean
pip install -r requirements.txt tqdm
export OLLAMA_HOST=http://<tailscale-ip>:11434 LAWLEAN_MODEL=qwen4:latest WORKERS=4
tmux new -s lawlean 'scripts/run_all.sh data out'     # or: nohup scripts/run_all.sh data out >/dev/null 2>&1 &
```

- **Order:** clone sources → 19 rule-based stages (01–03g, 06 collect, 07 dashboards) → LLM batch (04) → conflict report.
- **Resuming:** run the same command again. Finished rule stages are stamped in `out/.done/`, and LLM results already in the jsonl are skipped.
- **Logs and progress:** logs go to `out/logs/run_all_*.log`, LLM progress to `out/llm/<task>/_progress.json`. Options are in the header of `scripts/run_all.sh` (`SKIP_LLM`, `SHARD`, `REDO`, `UPDATE`).
- **Resources:** about 30 GB of disk (sources 7 GB + outputs 17 GB+) and 16 GB+ RAM. The rule stages take a few hours; the LLM stages take days to weeks depending on the server.
- 끊겨도 같은 명령으로 이어서 실행된다.

## Step by step / 단계별

```bash
pip install -r requirements.txt
git clone --depth 1 https://github.com/legalize-kr/legalize-kr data/legalize-kr

python scripts/01_enumerate.py   --repo data/legalize-kr --out out      # enumerate laws and units (~1 min)
python scripts/02_build_graph.py --out out                              # reference / defined-term graph (~1 min)
python scripts/03_analyses.py    --out out                              # consistency analyses → out/analysis/summary.md

export OLLAMA_HOST=http://<tailscale-host>:11434  LAWLEAN_MODEL=qwen4:latest
python scripts/04_llm_batch.py --out out --ping
python scripts/04_llm_batch.py --out out --task ir --law 개인정보보호법 --dry-run   # inspect prompts
python scripts/04_llm_batch.py --out out --task classify --law 개인정보보호법 --workers 4
python scripts/04_llm_batch.py --out out --task ir --law L011357 --articles A2,A15
python scripts/04_llm_batch.py --out out --task lean --law L011357
python scripts/05_lean_check.py --out out --lean-root lean --law L011357      # needs Lean

python tests/test_refs.py
```

### Law-specific problems / 법령이라서 생기는 문제 (INSTRUCTIONS §12)

```bash
python scripts/03d_legal_checks.py --out out --repo data/legalize-kr        # 준용, 간주/추정, 경과규정, 기간, 위헌 표시, 위임 근거
python scripts/03e_temporal.py drift    --out out --history-git data/legalize-kr.git   # references broken by later amendments
python scripts/03e_temporal.py snapshot --out out --history-git data/legalize-kr.git --at 2015-07-01
python scripts/03e_temporal.py diff     --out out --history-git data/legalize-kr.git --at 2011-03-29 --at2 2023-03-14 --law "개인정보 보호법"
python scripts/03f_unit_cycles.py --out out          # cycles at article / unit / definition level (조문 단위 순환)
python scripts/03g_implicit_terms.py --out out       # undefined terms → definitions in other laws (친족 → 민법 제777조), candidates only
python scripts/06_conflicts.py collect --out out     # candidates + rule resolution (superior > explicit > specialis > posterior)
python scripts/04_llm_batch.py --out out --task conflict
python scripts/06_conflicts.py report  --out out     # out/conflicts/report.md, conflicts.json
python scripts/01c_ccourt.py import --out out --file decisions.csv   # Constitutional Court decisions / 헌재 결정례
```

### Defect checks and concept closure / 결함 검사와 개념 연쇄 (after 13_sym_run)

```bash
python3 scripts/17_check.py all --run out/sym_run/<name> --out out -j 8   # 33 defect classes, Python + Lean cross-check → <run>/check/summary.md
python3 scripts/18_closure.py 개인정보처리자 --run out/sym_run/<name> --out out --depth 2   # everything linked to one item
```

Catalogue, Lean side and how to read the findings: [docs/lean/checks](website/docs/docs/lean/checks.en.md) (한국어: checks.ko.md).

## LLM speed and accuracy / LLM 속도·정확도

`scripts/bench_llm.py` measures, for each setting of concurrent requests × thinking:

- **Throughput.**
- **Automatic accuracy signals:** schema errors, language mixing, invented IDs, agreement with the rule-based reference graph, and agreement across settings.
- **Human gold labels:** see [gold/README.md](gold/README.md).

`server/` has scripts to tune Ollama or switch to vLLM (OpenAI-compatible, `LAWLEAN_BACKEND=openai`). See [server/README.md](server/README.md).

## Verbosity and progress / 출력 수준·진행 막대

All scripts accept:

| Flag | Output |
|---|---|
| `-q` | quiet |
| (default) | progress bars with elapsed time, ETA and rate |
| `-v` | one line per document |
| `-vv` | one line per interpretation (reference resolved, LLM result) |
| `-vvv` | full prompts and JSON |

You can also set `LAWLEAN_VERBOSE=0..4`. Large files show progress as bytes read out of file size.

## Visualization / 시각화

```bash
python scripts/07_visualize.py ego --out out --unit L011357.A15 --depth 1 --html out/viz/pipa15.html   # network around one article
python scripts/07_visualize.py laws --out out --top 150 --html out/viz/laws.html                       # law citation network
python scripts/07_visualize.py dashboard --out out --html out/viz/dashboard.html                       # analysis summary charts
```
The networks load vis-network from a CDN. Pass `--vis-js path/to/vis-network.min.js` to inline it for offline use.

## Layout / 구성
```
lawlean/   parse.py (markdown parser) ids.py (ID scheme) refs.py (reference/definition extraction) graph.py (SCC)
           store.py (LLM input packets) ollama.py (HTTP client: Ollama or OpenAI-compatible, stdlib only)
           corpora.py history.py precedent_refs.py (extension corpora, git version chain, precedent citations)
           legal.py (law-specific structures) evalmetrics.py (accuracy metrics) log.py (verbosity, progress)
scripts/   01–07 stages, run_all.sh, run_llm_all.sh, bench_llm.py
prompts/   system_base.md + task_*.md + schemas/*.json (structured output)
lean/      Lawlean/Core.lean (core types), Lawlean/Legal.lean (time, conflicts, 준용, 간주/추정 …), Examples/
server/    LLM server tuning (Ollama, vLLM on DGX Spark)
gold/      human-labelled answers for accuracy evaluation
sample_out/  stage 1–2 output on six files + full-corpus summary
```

Lean files build with `lake build` in `lean/` on Lean v4.36.0 (all 18 jobs, checked 2026-12-09); there is no CI yet, so re-run it after changes.

<!-- dataset not uploaded yet; re-enable when published:
## Citation / 인용

Dataset: Minjae Kwon, *Lawlean Dataset: Korean Legislation Formalized in Lean 4, with Citation-Graph Analyses*, Zenodo, [doi:10.5281/zenodo.25047670](https://doi.org/10.5281/zenodo.25047670). See [`CITATION.cff`](CITATION.cff) (GitHub's "Cite this repository" uses it). The code repository will get its own DOI later.
데이터셋 인용은 위 DOI 를 써 주세요. 코드 저장소 DOI 는 별도로 발급될 예정입니다.
-->
