---
hide:
  - toc
---

# 명령 흐름

명령에 무엇이 들어가고 무엇이 나오는지, 먼저 실행해야 하는 명령은 무엇이고 그다음에 실행할 수 있는 명령은 무엇인지 보여 줍니다. 명령을 고르면 먼저 실행해야 하는 명령이 왼쪽에, 그 명령이 가능하게 하는 명령이 오른쪽에 놓이고, 각 연결선에는 둘 사이를 오가는 산출물 이름이 적힙니다. 데이터는 단계 레지스트리와 CLI 스키마(`command-flow.json`)에서 생성합니다. 명령 184개, 연결 248개입니다. 목표에 이르려면 "목표 계획"에서 명령이나 출력 산출물을 고르세요. 실행할 명령을 올바른 순서로 셸 명령줄과 데몬용 작업 목록으로 보여 주며, 산출물을 만드는 명령이 여럿이면 직접 고릅니다. 명령줄에서는 `lawlean-cli flow plan <목표>`가 같은 계획을 만들고, `--submit`을 주면 데몬에 계획 하나로 보냅니다. 코드가 입력이나 출력을 선언하지 않은 명령은 페이지 끝에 모아 둡니다.

{{ cli-flow }}

<noscript>명령 흐름에는 JavaScript가 필요합니다. 레퍼런스 쪽은 같은 명령과 옵션을 표로 보여 줍니다.</noscript>

## 코드가 선언하지 않은 것

선언이 빠진 곳이며, 다이어그램이 그릴 수 있는 연결선이 아닙니다. 단계 레지스트리나 CLI 스키마의 옵션이 산출물이나 만드는 단계를 이름으로 밝힌 경우에만 연결선이 생깁니다.

- 도구는 파일을 실행 디렉터리의 `tool/`에 쓰고 자기만의 산출물을 선언하지 않습니다 (명령 81개): `collection.lawgo-api`, `graph.compare-graphs`, `graph.lawmap-domain-table`, `graph.visualize-dashboard`, `graph.visualize-ego`, `graph.visualize-laws`, `analysis.adr-measure`, `analysis.base-vocab-build`, `analysis.clauses`, `analysis.extract-rules`, `analysis.foundation-measure`, `analysis.gosi-link`, `analysis.law-dates`, `analysis.numeric-ranges`, `analysis.numeric-ranges-sample`, `analysis.prefilter`, `analysis.q5-compare`, `analysis.q5-corpus`, `analysis.quantities`, `analysis.quantity-anchor`, `analysis.reader-bundle`, `analysis.reader-impact`, `analysis.reader-lint`, `analysis.reader-obligations`, `analysis.reader-similar`, `analysis.structure-baseline`, `analysis.survey-abbrev`, `analysis.survey-bodies`, `analysis.survey-boilerplate`, `analysis.survey-complexity`, `analysis.survey-delegation-scope`, `analysis.survey-legal-checks`, `analysis.survey-network`, `analysis.survey-penalty`, `analysis.survey-procedure-periods`, `analysis.survey-style`, `analysis.sym-analyze`, `analysis.tax-chain`, `analysis.tax-ops`, `analysis.translation-status`, `analysis.verbs`, `llm.batch-fetch-all`, `llm.batch-list`, `llm.batch-plan`, `llm.bench-diag`, `llm.bench-llm`, `llm.decider`, `llm.ladder`, `llm.sym-trial`, `quality.check-pins`, `quality.grounding`, `quality.linkcheck`, `quality.spdx`, `quality.transdefects-check`, `quality.transdefects-sample`, `quality.unit-headings`, `quality.verify-refs`, `lean.backtranslate`, `lean.check`, `lean.civil-minor-table`, `lean.emit`, `lean.gold-to-lean`, `lean.mutants`, `lean.pipa-build`, `lean.sym-lean-batch`, `lean.to-korean`, `lean.validate`, `export.analyses`, `export.data`, `export.precedent`, `export.release`, `export.split`, `ml.baselines`, `ml.build`, `ml.eval`, `ml.gate`, `ml.goldv2`, `ml.groups`, `ml.leaderboard`, `ml.score`, `ml.triage`.
- 앞선 실행을 고르는 옵션이 없어 선언된 입력이 없는 도구 (명령 43개): `graph.lawmap-domain-table`, `graph.visualize-dashboard`, `graph.visualize-ego`, `graph.visualize-laws`, `analysis.adr-measure`, `analysis.base-vocab-build`, `analysis.clauses`, `analysis.foundation-measure`, `analysis.gosi-link`, `analysis.law-dates`, `analysis.numeric-ranges-sample`, `analysis.prefilter`, `analysis.q5-corpus`, `analysis.sym-analyze`, `analysis.tax-chain`, `analysis.tax-ops`, `analysis.verbs`, `llm.batch-fetch-all`, `llm.batch-list`, `llm.batch-plan`, `llm.bench-diag`, `llm.bench-llm`, `llm.ladder`, `llm.sym-trial`, `quality.check-pins`, `quality.grounding`, `quality.linkcheck`, `quality.spdx`, `quality.transdefects-check`, `quality.transdefects-sample`, `lean.backtranslate`, `lean.check`, `lean.civil-minor-table`, `lean.pipa-build`, `lean.to-korean`, `lean.validate`, `export.analyses`, `export.data`, `export.precedent`, `export.release`, `export.split`, `ml.goldv2`, `ml.leaderboard`.
- 산출물이나 단계를 밝히지 않고 아무 실행이나 받는 옵션 (명령 16개): `analysis.extract-rules` (`--gate`), `analysis.foundation-measure` (`--run`), `analysis.law-dates` (`--run`), `analysis.numeric-ranges-sample` (`--run`), `analysis.official-unknown-words` (`--findings`), `analysis.sym-analyze` (`--run`), `llm.batch-map` (`--from-run`), `llm.decider` (`--lean-run`), `quality.grounding` (`--run`), `quality.transdefects-check` (`--run`, `--gate`), `lean.sym-lean-batch` (`--run`), `export.analyses` (`--run`), `export.data` (`--run`), `ml.build` (`--run`), `ml.gate` (`--run`), `ml.triage` (`--run`).
- 어떤 등록 단계도 출력하지 않는 산출물을 입력으로 쓰는 곳: 없음.
