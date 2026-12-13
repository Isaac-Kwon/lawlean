<p align="center">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="docs/brand/lawlean-logo-dark.svg">
    <img src="docs/brand/lawlean-logo.svg" alt="Lawlean" width="280">
  </picture>
</p>

# Lawlean — formalizing Korean statutes in Lean 4 / 한국 법령 → Lean 4 형식화

<!-- dataset not uploaded yet; re-enable when published: [![DOI](https://zenodo.org/badge/DOI/10.5281/zenodo.25047670.svg)](https://doi.org/10.5281/zenodo.25047670) -->

Lawlean turns Korean statutes ([legalize-kr](https://github.com/legalize-kr/legalize-kr)) into a reference graph, rule-based analyses, an LLM-produced intermediate representation and Lean 4 code.
It aims at a linked, machine-checkable network of provisions that people can also read.
What it reports are review candidates, not verdicts: legal discretion and interpretation may make them valid.

## Install

Python 3, git, and Lean 4 (only for the Lean steps). See [QUICKSTART.md](QUICKSTART.md#install).

## License

- Code: Apache License 2.0 (see [LICENSE](LICENSE) and [NOTICE](NOTICE)); every source file carries an `SPDX-License-Identifier` line, checked by `scripts/dev/spdx.py --check`.
- Corpus-derived data published in lawlean-data, and the separate lawlean-lean repository, are under CC BY-NC-SA 4.0.
- Korean statute texts are public works and are not covered by the project license.
- Third-party components keep their own licenses ([THIRD_PARTY_NOTICES.md](THIRD_PARTY_NOTICES.md)).

코드는 Apache License 2.0 입니다. lawlean-data 의 법령 파생 데이터와 별도 저장소 lawlean-lean 은 CC BY-NC-SA 4.0 입니다. 법령 원문은 공공저작물이라 프로젝트 라이선스의 적용 대상이 아닙니다.

## Documentation

| Document | Content |
|---|---|
| [QUICKSTART.md](QUICKSTART.md) | install, get the data, run the pipeline, checks, visualization |
| [docs/](docs/README.md) | documentation index |
| [docs/purpose.md](docs/purpose.md) ([한국어](docs/purpose.ko.md)) | why this project exists |
| [INSTRUCTIONS.md](INSTRUCTIONS.md) | method and conventions (section index into `docs/method/`) |
| [sym/SPEC.md](sym/SPEC.md) | symbolic IR that maps to Lean |
| [docs/layout.md](docs/layout.md) | repository layout |

- Website: https://lawlean.isaack.dev/ (한국어: https://lawlean.isaack.dev/ko/), analysis: https://lawlean.isaack.dev/analysis/
- Usage and protocol documentation: https://isaack.dev/lawlean/ (source in `website/`)

<!-- dataset not uploaded yet; re-enable when published:
## Citation / 인용

Dataset: Minjae Kwon, *Lawlean Dataset: Korean Legislation Formalized in Lean 4, with Citation-Graph Analyses*, Zenodo, [doi:10.5281/zenodo.25047670](https://doi.org/10.5281/zenodo.25047670). See [`CITATION.cff`](CITATION.cff) (GitHub's "Cite this repository" uses it). The code repository will get its own DOI later.
데이터셋 인용은 위 DOI 를 써 주세요. 코드 저장소 DOI 는 별도로 발급될 예정입니다.
-->
