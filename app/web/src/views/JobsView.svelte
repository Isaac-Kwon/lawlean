<script lang="ts">
  import type { Job, JobRequest, Preset, RunControl, RunEvent, RunSummary, StageInfo } from "@lawlean/data/contract";
  import { defaults, scopeOf } from "@lawlean/data/jobs";
  import { t } from "../lib/i18n.svelte";

  let { control }: { control: RunControl } = $props();

  let stages: StageInfo[] = $state([]);
  let jobs: Job[] = $state([]);
  let runs: RunSummary[] = $state([]);
  let presets: Preset[] = $state([]);
  let error = $state("");

  let stageId = $state("");
  let presetName = $state("");
  let params = $state("{}");
  let laws = $state("");
  let articles = $state("");
  let newPreset = $state("");
  /** Input artifacts taken from a chosen run instead of the adopted one, and the run a partial rerun completes. */
  let inputs: Record<string, string> = $state({});
  let baseRun = $state("");
  /** A request waiting for the user to confirm, for stages that call a model. */
  let asking: JobRequest | null = $state(null);
  let logJob = $state("");
  let logs: Record<string, string[]> = $state({});

  const stage = $derived(stages.find((s) => s.id === stageId));
  const report = (e: unknown) => (error = e instanceof Error ? e.message : String(e));

  async function reload(): Promise<void> {
    try {
      [jobs, runs] = await Promise.all([control.jobs({ limit: 100 }), control.runs({ limit: 100 })]);
    } catch (e) {
      report(e);
    }
  }

  function onEvent(e: RunEvent): void {
    if (e.type === "job") {
      const i = jobs.findIndex((j) => j.job_id === e.job.job_id);
      if (i < 0) jobs.unshift(e.job);
      else jobs[i] = e.job;
    } else if (e.type === "progress") {
      const job = jobs.find((j) => j.job_id === e.job_id);
      if (job) job.progress = e.progress;
    } else if (e.type === "log") {
      logs[e.job_id] = [...(logs[e.job_id] ?? []).slice(-499), e.line];
    } else if (e.type === "run") {
      const i = runs.findIndex((r) => r.run_id === e.run.run_id);
      if (i < 0) runs.unshift(e.run);
      else runs[i] = e.run;
    } else void reload();
  }

  $effect(() => {
    const stop = control.subscribe(onEvent);
    void Promise.all([control.stages(), control.presets()]).then(([s, p]) => {
      stages = s;
      presets = p;
      stageId ||= s[0]?.id ?? "";
      params = defaults(s.find((x) => x.id === stageId));
    }, report);
    void reload();
    return stop;
  });

  function pickStage(): void {
    presetName = "";
    params = defaults(stage);
    inputs = {};
    baseRun = "";
    asking = null;
  }

  function pickPreset(): void {
    const p = presets.find((x) => x.name === presetName);
    if (p) params = JSON.stringify(p.params, null, 1);
  }

  function request(): JobRequest {
    const parsed = JSON.parse(params || "{}") as Record<string, unknown>;
    const chosen = Object.fromEntries(Object.entries(inputs).filter(([, v]) => v));
    return {
      stage: stageId, params: parsed, scope: scopeOf(laws, articles), preset: presetName || undefined,
      ...(Object.keys(chosen).length ? { inputs: chosen } : {}), ...(baseRun ? { base_run: baseRun } : {}),
    };
  }

  // Lines arrive as events only while the page is open; the rest is in the run's log file.
  let stored: Record<string, string> = $state({});
  async function showLog(job: Job): Promise<void> {
    logJob = logJob === job.job_id ? "" : job.job_id;
    if (!logJob || logs[job.job_id]?.length) return;
    if (!job.run_id) {                      // a waiting job has no run, so no log yet
      stored[job.job_id] = "";
      return;
    }
    try {
      stored[job.job_id] = (await control.runFile(job.run_id, "logs/stage.log")).text;
    } catch {
      stored[job.job_id] = "";
    }
  }

  async function submit(confirmed: JobRequest | null): Promise<void> {
    error = "";
    try {
      const req = confirmed ?? request();
      if (!confirmed && stage?.resource_class === "llm") {
        asking = req;
        return;
      }
      asking = null;
      onEvent({ type: "job", job: await control.submit(req) });
    } catch (e) {
      report(e);
    }
  }

  async function act(fn: () => Promise<unknown>): Promise<void> {
    error = "";
    try {
      await fn();
      await reload();
    } catch (e) {
      report(e);
    }
  }

  async function savePreset(): Promise<void> {
    error = "";
    try {
      await control.savePreset({ name: newPreset, stage: stageId, params: JSON.parse(params || "{}") });
      presets = await control.presets();
      presetName = newPreset;
      newPreset = "";
    } catch (e) {
      report(e);
    }
  }

  async function removePreset(): Promise<void> {
    await act(async () => {
      await control.deletePreset(presetName);
      presets = await control.presets();
      presetName = "";
    });
  }

  const resumable = (job: Job) =>
    ["interrupted", "waiting_external", "failed"].includes(job.status) && !!stages.find((s) => s.id === job.stage)?.resumable;
  const pausable = (job: Job) => job.status === "running" && !!stages.find((s) => s.id === job.stage)?.resumable;
  const cancellable = (job: Job) => ["waiting", "queued", "running", "waiting_external"].includes(job.status);
</script>

<div class="page">
  <h1>{t("Jobs")}</h1>
  {#if error}<p class="error" role="alert">{error}</p>{/if}

  <h2>{t("Start a job")}</h2>
  <div class="toolbar">
    <label>{t("Stage")}
      <select bind:value={stageId} onchange={pickStage}>
        {#each stages as s (s.id)}<option value={s.id}>{s.id}{s.status === "legacy" ? " (legacy)" : ""}</option>{/each}
      </select>
    </label>
    <label>{t("Preset")}
      <select bind:value={presetName} onchange={pickPreset}>
        <option value="">{t("None")}</option>
        {#each presets.filter((p) => p.stage === stageId) as p (p.name)}<option value={p.name}>{p.name}</option>{/each}
      </select>
    </label>
    {#if presetName}<button type="button" onclick={removePreset}>{t("Delete preset")}</button>{/if}
  </div>
  {#if stage}
    <p class="muted small">{stage.title} · {stage.resource_class} · {stage.description ?? ""}</p>
  {/if}
  <div class="form">
    <label>{t("Parameters (JSON)")}<textarea rows="5" bind:value={params} spellcheck="false"></textarea></label>
    <label>{t("Laws (ids, empty for all)")}<input bind:value={laws} placeholder="L011357 L000167" /></label>
    <label>{t("Articles (ids)")}<input bind:value={articles} placeholder="L011357.A15" /></label>
    {#each stage?.inputs ?? [] as input (input.artifact)}
      <label>{t("Input")}: {input.artifact}
        <select bind:value={() => inputs[input.artifact] ?? "", (v) => (inputs[input.artifact] = v)}>
          <option value="">{t("current")}</option>
          {#each runs.filter((r) => r.stage === input.from_stage && r.status === "succeeded") as r (r.run_id)}<option>{r.run_id}</option>{/each}
        </select>
      </label>
    {/each}
    <label>{t("Complete an earlier run (partial rerun, needs laws or articles)")}
      <select bind:value={baseRun}>
        <option value="">{t("None")}</option>
        {#each runs.filter((r) => r.stage === stageId) as r (r.run_id)}<option>{r.run_id}</option>{/each}
      </select>
    </label>
  </div>
  <div class="toolbar submitbar">
    <button type="button" onclick={() => submit(null)} disabled={!stageId}>{t("Submit")}</button>
    <input bind:value={newPreset} placeholder={t("Preset name")} aria-label={t("Preset name")} />
    <button type="button" onclick={savePreset} disabled={!newPreset}>{t("Save preset")}</button>
  </div>
  {#if asking}
    <div class="confirm" role="alertdialog" aria-label={t("Confirm model job")}>
      <p><strong>{t("This stage calls a model and may cost money.")}</strong></p>
      <p>{asking.stage} · {t("Scope")}: {asking.scope ? [...(asking.scope.laws ?? []), ...(asking.scope.articles ?? [])].join(", ") : t("all")}
        · {t("Model")}: {String(asking.params?.model ?? t("stage default"))}</p>
      <button type="button" onclick={() => submit(asking)}>{t("Send")}</button>
      <button type="button" onclick={() => (asking = null)}>{t("Cancel")}</button>
    </div>
  {/if}

  <h2>{t("Jobs")}</h2>
  <table data-testid="jobs">
    <thead><tr><th>{t("Stage")}</th><th>{t("Status")}</th><th>{t("Progress")}</th><th>{t("Run")}</th><th></th></tr></thead>
    <tbody>
      {#each jobs as job (job.job_id)}
        <tr>
          <td>{job.stage}</td>
          <td><span class="badge" class:warn={job.status === "failed" || job.status === "interrupted"}>{job.status}</span>
            {#if job.status === "waiting" && job.waiting_for?.length}<div class="small muted">{t("waits for")} {job.waiting_for.join(", ")}</div>{/if}
            {#if job.error}<div class="small error">{job.error}</div>{/if}</td>
          <td>
            {#if job.progress}
              <progress value={job.progress.total ? job.progress.done : undefined} max={job.progress.total ?? undefined}></progress>
              <span class="small muted">{job.progress.done}/{job.progress.total ?? "?"} {job.progress.unit ?? ""}{job.progress.failed ? ` · ${t("failed")} ${job.progress.failed}` : ""}</span>
            {/if}
          </td>
          <td>{#if job.run_id}<code>{job.run_id}</code>{:else}<span class="muted">–</span>{/if}</td>
          <td>
            {#if cancellable(job)}<button onclick={() => act(() => control.cancel(job.job_id))}>{t("Cancel")}</button>{/if}
            {#if pausable(job)}<button onclick={() => act(() => control.pause(job.job_id))}>{t("Pause")}</button>{/if}
            {#if resumable(job)}<button onclick={() => act(() => control.resume(job.job_id))}>{t("Resume")}</button>{/if}
            <button aria-pressed={logJob === job.job_id} onclick={() => showLog(job)}>{t("Log")}</button>
          </td>
        </tr>
      {:else}
        <tr><td colspan="5" class="muted">{t("None")}</td></tr>
      {/each}
    </tbody>
  </table>
  {#if logJob}<pre class="log" data-testid="log">{logs[logJob]?.join("\n") ?? stored[logJob] ?? ""}</pre>{/if}

  <h2>{t("Runs")}</h2>
  <table data-testid="runs">
    <thead><tr><th>{t("Run")}</th><th>{t("Stage")}</th><th>{t("Status")}</th><th>{t("Model")}</th><th></th></tr></thead>
    <tbody>
      {#each runs as run (run.run_id)}
        <tr>
          <td><a href={`#/analysis/run/${run.run_id}`}><code>{run.run_id}</code></a></td>
          <td>{run.stage}</td>
          <td>{run.status}</td>
          <td>{run.model ?? ""}</td>
          <td>
            {#if run.current}<span class="badge">{t("current")}</span>
            {:else if run.status === "succeeded"}<button onclick={() => act(() => control.adopt(run.stage, run.run_id))}>{t("Adopt")}</button>{/if}
          </td>
        </tr>
      {:else}
        <tr><td colspan="5" class="muted">{t("None")}</td></tr>
      {/each}
    </tbody>
  </table>
</div>

<style>
  /* Stays in view while the form scrolls: the Submit row is never hidden under a panel or below the fold. */
  .submitbar { position: sticky; bottom: 0; z-index: 1; background: var(--bg); padding: var(--sp-1) 0; border-top: 1px solid var(--border); }
  .form { display: grid; gap: var(--sp-2); }
  .form label { display: grid; gap: 2px; font-size: var(--fs-sm); color: var(--muted); }
  textarea { font: var(--fs-sm) var(--mono); color: var(--text); background: var(--bg); border: 1px solid var(--border); border-radius: var(--radius); }
  .confirm { border: 1px solid var(--warn); border-radius: var(--radius); padding: var(--sp-2) var(--sp-3); margin: var(--sp-2) 0; }
  .log { max-height: 240px; overflow: auto; background: var(--surface); padding: var(--sp-2); }
  progress { vertical-align: middle; margin-right: var(--sp-2); }
</style>
