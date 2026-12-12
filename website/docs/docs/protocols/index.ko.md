# 프로토콜

파이프라인, 데몬, 클라이언트, 뷰어가 함께 쓰는 계약입니다. 각 페이지는 저장소 `docs/contracts/` 의 계약 파일(영문)을 그대로 포함하므로 현재 내용을 보여 줍니다.

| 계약 | 스키마 id | 페이지 |
|---|---|---|
| 실행 manifest 와 단계 레지스트리 | `lawlean.run/v1`, `lawlean.stage/v1` | [실행 manifest 와 단계](run.md) |
| 입력 데이터와 collection | `lawlean.collection/v1` | [데이터 디렉터리](dataset.md) |
| 공개 분석 데이터 | `lawlean.export/v2` | [내보내기 형식](export.md) |
| 로컬 HTTP, WebSocket API | `/v1` | [데몬 API](daemon-api.md) |
| 뷰어의 데이터 접근 | TypeScript | [뷰어 DataSource](datasource.md) |
| 단위 식별자 | | [ID 체계](../ids.md) |

JSON Schema 와 예시는 저장소의 `schemas/` 에 있고, `python schemas/validate.py` 로 검사합니다.
