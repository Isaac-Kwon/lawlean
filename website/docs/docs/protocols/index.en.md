# Protocols

The shared contracts between the pipeline, the daemon, its clients and the viewer. The pages include the contract files of `docs/contracts/` in the repository, so they show the current text.

| Contract | Schema id | Page |
|---|---|---|
| Run manifest and stage registry | `lawlean.run/v1`, `lawlean.stage/v1` | [Run manifest and stages](run.md) |
| Input data and collections | `lawlean.collection/v1` | [Dataset layout](dataset.md) |
| Published analysis data | `lawlean.export/v2` | [Export format](export.md) |
| Local HTTP and WebSocket API | `/v1` | [Daemon API](daemon-api.md) |
| Viewer data access | TypeScript | [Viewer DataSource](datasource.md) |
| Unit identifiers | | [ID scheme](../ids.md) |

JSON Schemas and examples are in `schemas/` of the repository; `python schemas/validate.py` checks them.
