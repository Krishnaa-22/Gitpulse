# GitPulse API contracts

Base URL for local development: `http://localhost:8000`

## Health / integration

- `GET /health` — API health.
- `GET /api/system/status` — safe integration status only; secret values are never returned.
- `POST /api/system/ai-test` — live provider connectivity test.
- `GET /api/activity` — persisted recent analysis activity.

## Repository intelligence

### Start analysis

`POST /api/repositories/analyze`

```json
{"url":"https://github.com/owner/repo","branch":null}
```

Returns a local background-job `task_id`. Poll `GET /api/repositories/tasks/{task_id}` until `status=success` or `status=failed`.

Progress stages include `CONNECTING_TO_GITHUB`, `FETCHING_REPOSITORY`, `PARSING_SOURCE_TREE`, `BUILDING_DEPENDENCY_GRAPH`, `GENERATING_EMBEDDINGS`, `RUNNING_AI_REVIEW`, `COMPLETE`, and `FAILED`.

### Stored analysis

- `GET /api/repositories/{owner}/{repo}`
- `GET /api/repositories/{owner}/{repo}/tree`
- `GET /api/repositories/{owner}/{repo}/file?path=src/...`
- `GET /api/repositories/{owner}/{repo}/search?q=...` — local symbol/code search; no LLM key required.

### Code Chat

`POST /api/repositories/{owner}/{repo}/chat`

```json
{"question":"Where is authentication handled?","top_k":6}
```

Uses the local SQLite vector index for retrieval and the configured LLM for the final answer. Returns exact source citations with path and line ranges. A provider key is required only for the generated answer; the local code index/search itself is key-free.

### Review

`POST /api/repositories/{owner}/{repo}/review`

```json
{"use_ai":true}
```

`use_ai=false` runs the deterministic scanner. `use_ai=true` adds bounded provider-backed review when an LLM is configured.

### Repository insights

`POST /api/repositories/{owner}/{repo}/insights`

Returns a structural architecture brief and adds an AI architecture summary when a provider is configured.

### Changelog

`POST /api/repositories/{owner}/{repo}/changelog`

```json
{"owner":"owner","repo":"repo","limit":30}
```

Returns structured categories plus editable Markdown.

## Developer intelligence

`POST /api/developers/analyze`

```json
{"username":"octocat"}
```

`GET /api/developers/{username}` returns the most recently stored analysis.

## PR impact

`POST /api/pr/analyze`

```json
{"url":"https://github.com/owner/repo/pull/148"}
```

Returns real GitHub PR metadata, changed files and patches, heuristic impact guidance, an impact graph, recommended tests, and — when a repository analysis already exists — downstream dependencies from the stored graph.

## Legacy compatibility

The original project routes remain available:

- `GET /Check Health`
- `POST /profile/analyze`
- `POST /repo/analyze`
- `GET /repo/analyze/{task_id}`
