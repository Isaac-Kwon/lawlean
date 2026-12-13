# Lean (lean)

Lean generation, compilation and validation.

| 명령 | 요약 |
|---|---|
| [`backtranslate`](#lean-backtranslate) | Lean back to plain Korean by templates |
| [`check`](#lean-check) | Collect Lean drafts and compile them |
| [`civil-minor-table`](#lean-civil-minor-table) | Decision table of the Lean model of minors' acts and rescission (민법) |
| [`emit`](#lean-emit) | Two Lean versions of one symbol group from a sym document |
| [`gold-to-lean`](#lean-gold-to-lean) | Deterministic IR to Lean mapping (no model) |
| [`mutants`](#lean-mutants) | Mutate a sym document and check that Lean rejects the mutants |
| [`pipa-build`](#lean-pipa-build) | Build the PIPA formalisation from its hand-written IR |
| [`sym-lean-batch`](#lean-sym-lean-batch) | Accepted sym answers to Lean per law group, compiled |
| [`validate`](#lean-validate) | Run the Lean validation suite |

### `lean backtranslate` { #lean-backtranslate }

Lean back to plain Korean by templates

종류: 도구 (명령 하나 뒤의 스크립트); 자원 등급: `cpu`

**예시**

```bash
lawlean-cli lean backtranslate --lean <LEAN>
```

| 옵션 | 타입 | 기본값 | 필수 | 값 | 설명 |
|---|---|---|---|---|---|
| `--lean` (반복 가능) | `string` |  | 예 | 자유 입력 (text); `@파일` 가능 | Lean file or directory to read. |
| `--conversion` | `string` |  |  | 자유 입력 (path) | conversion.json of a pure.lean input |
| `--out` | `string` |  |  | 자유 입력 (path) | run directory (default: out/runs/<run_id>) |
| `--job` | `boolean` |  |  | 켜고 끄는 스위치 | Queue the command on the daemon instead of running it here. |

### `lean check` { #lean-check }

Collect Lean drafts and compile them

종류: 도구 (명령 하나 뒤의 스크립트); 자원 등급: `lean`

**예시**

```bash
lawlean-cli lean check --out <OUT> --lean-root <LEAN_ROOT> --law <LAW>
```

| 옵션 | 타입 | 기본값 | 필수 | 값 | 설명 |
|---|---|---|---|---|---|
| `--out` | `path` |  | 예 | 자유 입력 (path) | Directory the results are written to. For a pipeline script it is also where the inputs are read from. |
| `--lean-root` | `path` |  | 예 | `lean_dirs`에서 | Root directory of the Lean project. |
| `--law` (반복 가능) | `string` |  | 예 | `laws`에서; `@파일` 가능 | Law to work on, by uid or title; repeat for several. |
| `--job` | `boolean` |  |  | 켜고 끄는 스위치 | Queue the command on the daemon instead of running it here. |

### `lean civil-minor-table` { #lean-civil-minor-table }

Decision table of the Lean model of minors' acts and rescission (민법)

종류: 도구 (명령 하나 뒤의 스크립트); 자원 등급: `lean`

**예시**

```bash
lawlean-cli lean civil-minor-table
```

| 옵션 | 타입 | 기본값 | 필수 | 값 | 설명 |
|---|---|---|---|---|---|
| `--out` | `path` |  |  | 자유 입력 (path) | directory of run directories |
| `--corpus` | `path` |  |  | 자유 입력 (path) | pinned legalize-kr checkout (read only) |
| `--verbose -v` | `string` | `0` |  | 자유 입력 (text) | more output: -v per document, -vv per interpretation, -vvv everything (출력 늘리기) |
| `--no-tui` | `boolean` | `false` |  | 켜고 끄는 스위치 | no live dashboard, plain progress lines (실시간 화면 끄기) |
| `--quiet -q` | `boolean` | `false` |  | 켜고 끄는 스위치 | no progress bars or intermediate output (조용히) |
| `--job` | `boolean` |  |  | 켜고 끄는 스위치 | Queue the command on the daemon instead of running it here. |

### `lean emit` { #lean-emit }

Two Lean versions of one symbol group from a sym document

종류: 도구 (명령 하나 뒤의 스크립트); 자원 등급: `cpu`

**예시**

```bash
lawlean-cli lean emit --sym <SYM>
```

| 옵션 | 타입 | 기본값 | 필수 | 값 | 설명 |
|---|---|---|---|---|---|
| `--sym` (반복 가능) | `string` |  | 예 | `sym_runs`에서; `@파일` 가능 | sym document(s), one per symbol group |
| `--out` | `string` |  |  | 자유 입력 (path) | run directory (default: out/runs/<run_id>) |
| `--autofix` | `boolean` | `false` |  | 켜고 끄는 스위치 | Repair small Lean errors automatically and report each repair. |
| `--job` | `boolean` |  |  | 켜고 끄는 스위치 | Queue the command on the daemon instead of running it here. |

### `lean gold-to-lean` { #lean-gold-to-lean }

Deterministic IR to Lean mapping (no model)

종류: 도구 (명령 하나 뒤의 스크립트); 자원 등급: `cpu`

**예시**

```bash
lawlean-cli lean gold-to-lean
```

| 옵션 | 타입 | 기본값 | 필수 | 값 | 설명 |
|---|---|---|---|---|---|
| `--gold` | `string` | `gold/ir.jsonl` |  | 자유 입력 (path) | Gold answers file to compare with. |
| `--keys` | `string` |  |  | 자유 입력 (text) | 쉼표로 구분한 조문 키 (없으면 전부) |
| `--out` | `string` |  |  | 자유 입력 (path) | Directory the results are written to. For a pipeline script it is also where the inputs are read from. |
| `--ns` | `string` | `Lawlean.GoldMap` |  | 자유 입력 (text) | Lean namespace for the generated declarations. |
| `--stats` | `boolean` | `false` |  | 켜고 끄는 스위치 | Print statistics and write nothing. |
| `--raw` | `string` |  |  | 자유 입력 (path) | bench/04 output jsonl ({key, result}) instead of the gold |
| `--sym` | `string` |  |  | `sym_runs`에서 | symbolic IR file (sym/SPEC.md) instead of gold IR: shared, typed predicates |
| `--job` | `boolean` |  |  | 켜고 끄는 스위치 | Queue the command on the daemon instead of running it here. |

### `lean mutants` { #lean-mutants }

Mutate a sym document and check that Lean rejects the mutants

종류: 도구 (명령 하나 뒤의 스크립트); 자원 등급: `lean`

**예시**

```bash
lawlean-cli lean mutants --sym <SYM>
```

| 옵션 | 타입 | 기본값 | 필수 | 값 | 설명 |
|---|---|---|---|---|---|
| `--sym` (반복 가능) | `string` |  | 예 | `sym_runs`에서; `@파일` 가능 | Run or directory with the sym (symbolic IR) answers. |
| `--limit` | `integer` | `30` |  | 자유 입력 (number) | mutants per law |
| `--jobs -j` | `integer` | `4` |  | 자유 입력 (number) | Number of parallel processes. |
| `--out` | `string` |  |  | 자유 입력 (path) | run directory (default: out/runs/<run_id>) |
| `--autofix` | `boolean` | `false` |  | 켜고 끄는 스위치 | batch documents: emit with the mechanical repairs |
| `--job` | `boolean` |  |  | 켜고 끄는 스위치 | Queue the command on the daemon instead of running it here. |

### `lean pipa-build` { #lean-pipa-build }

Build the PIPA formalisation from its hand-written IR

종류: 도구 (명령 하나 뒤의 스크립트); 자원 등급: `cpu`

**예시**

```bash
lawlean-cli lean pipa-build
```

| 옵션 | 타입 | 기본값 | 필수 | 값 | 설명 |
|---|---|---|---|---|---|
| `--check` | `boolean` | `false` |  | 켜고 끄는 스위치 | do not write; fail if outputs are stale or coverage is incomplete |
| `--stats` | `boolean` | `false` |  | 켜고 끄는 스위치 | Print statistics and write nothing. |
| `--src` | `path` |  |  | 자유 입력 (path) | directory of .pipa files (default pipa/src) |
| `--dry` | `boolean` | `false` |  | 켜고 끄는 스위치 | validate only: write nothing, report errors and coverage |
| `--range` | `string` |  |  | 자유 입력 (text) | report unaccounted units of these articles only, e.g. A7-A14_2 |
| `--job` | `boolean` |  |  | 켜고 끄는 스위치 | Queue the command on the daemon instead of running it here. |

### `lean sym-lean-batch` { #lean-sym-lean-batch }

Accepted sym answers to Lean per law group, compiled

종류: 도구 (명령 하나 뒤의 스크립트); 자원 등급: `lean`

**예시**

```bash
lawlean-cli lean sym-lean-batch <CMD> --run <RUN>
```

| 옵션 | 타입 | 기본값 | 필수 | 값 | 설명 |
|---|---|---|---|---|---|
| `cmd` (위치 인자) | `string` |  | 예 | 다음 중 하나 `gen`, `compile`, `report`, `doc` | Which action to run; the choices list every action of this command. |
| `--law` | `string` |  |  | `laws`에서 | Law to work on, by uid or title; repeat for several. |
| `--run` | `path` |  | 예 | `runs`에서 | Run (or run directory) to read the input from. |
| `--sym` | `path` |  |  | `sym_runs`에서 | Run or directory with the sym (symbolic IR) answers. |
| `--out` | `path` |  |  | 자유 입력 (path) | Directory the results are written to. For a pipeline script it is also where the inputs are read from. |
| `--lean-dir` | `path` |  |  | `lean_dirs`에서 | Directory with the built Lean files. |
| `--jobs -j` | `integer` | `10` |  | 자유 입력 (number) | Number of parallel processes. |
| `--timeout` | `integer` | `1800` |  | 자유 입력 (number) | Seconds before a single step is given up. |
| `--sample` | `integer` | `0` |  | 자유 입력 (number) | Use a random sample of this size instead of everything. |
| `--seed` | `integer` | `1` |  | 자유 입력 (number) | Seed of the random sample, so a run can be repeated. |
| `--job` | `boolean` |  |  | 켜고 끄는 스위치 | Queue the command on the daemon instead of running it here. |

### `lean validate` { #lean-validate }

Run the Lean validation suite

종류: 도구 (명령 하나 뒤의 스크립트); 자원 등급: `lean`

**예시**

```bash
lawlean-cli lean validate
```

| 옵션 | 타입 | 기본값 | 필수 | 값 | 설명 |
|---|---|---|---|---|---|
| `--timeout` | `integer` | `600` |  | 자유 입력 (number) | seconds per Lean call |
| `--job` | `boolean` |  |  | 켜고 끄는 스위치 | Queue the command on the daemon instead of running it here. |
