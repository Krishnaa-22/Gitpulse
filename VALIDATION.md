# GitPulse V3 validation

Validation performed on this generated project:

- Python source compilation: PASS
- FastAPI route/import smoke test: PASS
- Backend test suite: **6 passed**
- Local SQLite repository persistence: PASS
- Local hashing embedding provider: PASS (key-free)
- Local vector indexing/retrieval path: PASS
- Default task backend: `local`
- Default vector backend: `local`
- Docker / Redis / Qdrant / Celery worker: **not required**
- AI setup failures are explicit; the UI does not claim AI completed when no provider is configured
- TypeScript/TSX syntax transpile check: PASS across frontend source files

A full `next build` requires the npm dependencies from `apps/frontend/package.json` to be installed on the target machine with `npm install`.

## Normal runtime

Only two processes are required:

1. FastAPI backend on port 8000
2. Next.js frontend on port 3000

There is no desktop agent and no separate worker process in normal local mode.
