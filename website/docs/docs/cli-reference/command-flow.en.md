---
hide:
  - toc
---

# Command flow

What goes into a command, what comes out, what has to run first and what you can run next. Pick a command: the commands that must run before it stand on the left, the ones it enables on the right, and each link names the artifact that passes between them. The data is generated from the stage registry and the CLI schema (`command-flow.json`): 111 commands, 135 links. To get somewhere, pick "Plan a goal": a command or an output artifact. The page lists the commands to run, in a valid order, as shell lines and as a job list for the daemon; where an artifact can be made by several commands, you choose. Commands whose inputs or outputs the code does not declare are listed at the end of the page.

{{ cli-flow }}

<noscript>The command flow needs JavaScript. The reference pages list the same commands and options.</noscript>

## What the code does not declare

These are gaps in the declarations, not edges the diagram could draw. A link appears only when the stage registry or an option of the CLI schema names the artifact or the producing stage.

- Tools write their files to `tool/` in the run directory and declare no artifact of their own (70 commands): `collection.lawgo-api`, `graph.compare-graphs`, `graph.lawmap-domain-table`, `graph.visualize-dashboard`, `graph.visualize-ego`, `graph.visualize-laws`, `analysis.adr-measure`, `analysis.base-vocab-build`, `analysis.clauses`, `analysis.extract-rules`, `analysis.foundation-measure`, `analysis.gosi-link`, `analysis.law-dates`, `analysis.prefilter`, `analysis.q5-compare`, `analysis.q5-corpus`, `analysis.quantities`, `analysis.reader-bundle`, `analysis.reader-impact`, `analysis.reader-lint`, `analysis.reader-obligations`, `analysis.reader-similar`, `analysis.survey-abbrev`, `analysis.survey-bodies`, `analysis.survey-boilerplate`, `analysis.survey-complexity`, `analysis.survey-delegation-scope`, `analysis.survey-legal-checks`, `analysis.survey-network`, `analysis.survey-penalty`, `analysis.survey-procedure-periods`, `analysis.survey-style`, `analysis.sym-analyze`, `analysis.verbs`, `llm.batch-fetch-all`, `llm.batch-list`, `llm.batch-plan`, `llm.bench-diag`, `llm.bench-llm`, `llm.decider`, `llm.ladder`, `llm.sym-trial`, `quality.check-pins`, `quality.grounding`, `quality.linkcheck`, `quality.spdx`, `quality.verify-refs`, `lean.backtranslate`, `lean.check`, `lean.civil-minor-table`, `lean.emit`, `lean.gold-to-lean`, `lean.mutants`, `lean.pipa-build`, `lean.sym-lean-batch`, `lean.validate`, `export.analyses`, `export.data`, `export.precedent`, `export.release`, `export.split`, `ml.baselines`, `ml.build`, `ml.eval`, `ml.gate`, `ml.goldv2`, `ml.groups`, `ml.leaderboard`, `ml.score`, `ml.triage`.
- Tools with no option that selects an earlier run, so no declared input (37 commands): `graph.lawmap-domain-table`, `graph.visualize-dashboard`, `graph.visualize-ego`, `graph.visualize-laws`, `analysis.adr-measure`, `analysis.base-vocab-build`, `analysis.clauses`, `analysis.foundation-measure`, `analysis.gosi-link`, `analysis.law-dates`, `analysis.prefilter`, `analysis.q5-corpus`, `analysis.sym-analyze`, `analysis.verbs`, `llm.batch-fetch-all`, `llm.batch-list`, `llm.batch-plan`, `llm.bench-diag`, `llm.bench-llm`, `llm.ladder`, `llm.sym-trial`, `quality.check-pins`, `quality.grounding`, `quality.linkcheck`, `quality.spdx`, `lean.backtranslate`, `lean.check`, `lean.civil-minor-table`, `lean.pipa-build`, `lean.validate`, `export.analyses`, `export.data`, `export.precedent`, `export.release`, `export.split`, `ml.goldv2`, `ml.leaderboard`.
- Options that accept any run, without naming the artifact or the stage (13 commands): `analysis.extract-rules` (`--gate`), `analysis.foundation-measure` (`--run`), `analysis.law-dates` (`--run`), `analysis.sym-analyze` (`--run`), `llm.batch-map` (`--from-run`), `llm.decider` (`--lean-run`), `quality.grounding` (`--run`), `lean.sym-lean-batch` (`--run`), `export.analyses` (`--run`), `export.data` (`--run`), `ml.build` (`--run`), `ml.gate` (`--run`), `ml.triage` (`--run`).
- Inputs whose artifact no registered stage outputs: none.
