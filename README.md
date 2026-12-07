# GitPulse V3

GitPulse is a local-first repository intelligence and developer profiling workspace built with Next.js + React + TypeScript and FastAPI.

## What changed in V3

The frontend was rebuilt around the supplied dark power-tool design reference: near-black canvas, restrained surfaces, hairline borders, inset/key-like highlights, neutral primary actions, dense typography and minimal accent use. GitPulse keeps its own identity through warm gold (`#E6C84F`) and cyan (`#39C6CF`) rather than copying the reference brand color. The reference emphasizes a dark cockpit, Inter/mono typography and border/inset elevation rather than floating SaaS cards.

The application now uses the full viewport instead of centered max-width page wrappers. Settings in particular is a true full-width workspace with Overview, Connections, Runtime, Appearance, Editor, Analysis and Privacy sections.

### Frontend features

- full-width application shell with icon rail + command bar
- `Ctrl/Cmd + K` command palette
- full-screen repository Code Chat / AI Review workbench
- Monaco editor with Settings-controlled minimap + word wrap
- repository pinning
- repository JSON export
- repository Markdown intelligence report export
- copyable repository context (`owner/repo@sha` + health/risk)
- repository dependency graph, top-level source roots, hotspots, languages and recent commits
- structural repository brief + optional AI summary
- local code search even when no AI provider is configured
- deterministic Quick Review + optional AI Deep Review
- real GitHub PR impact analysis
- changelog editor / copy / download
- developer profile export
- activity search, filters and export
- theme, density, reduced-motion and editor preferences
- explicit backend/provider diagnostics and live AI connection test

## Runtime — no Docker

Normal GitPulse uses:

- Next.js + React + TypeScript
- FastAPI
- SQLite for persistence
- built-in local background jobs
- built-in local repository vector index
- optional GitHub token
- optional LLM provider

**Docker, Redis, Qdrant, Celery, WSL and a desktop agent are not required.**

## API keys

The ZIP intentionally does **not** contain a real `.env` file, so extracting this build over an existing project will not overwrite the `.env` where you already stored keys.

Keep secrets only in the project-root `.env`.

Public GitHub repository/developer analysis works without a key. A GitHub token is optional but recommended for higher API limits:

```env
GITHUB_TOKEN=...
```

Code Chat, AI Deep Review and AI Repository Summary need one provider, for example Groq:

```env
LLM_PROVIDER=groq
LLM_MODEL=llama-3.3-70b-versatile
GROQ_API_KEY=...
```

OpenAI, OpenRouter, DeepSeek and Ollama are also supported. Open **Settings → Connections** and use **Test AI connection** to verify it is genuinely working.

## First-time setup — Windows PowerShell

From the project root:

```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\python.exe -m pip install --upgrade pip
.\.venv\Scripts\python.exe -m pip install -r .\apps\api-gateway\requirements.txt
cd .\apps\frontend
npm install
cd ..\..
```

If `.env` does not exist yet:

```powershell
Copy-Item .env.example .env
```

If you already have `.env` with your keys, **do not run that copy command**.

## Manual startup

### Terminal 1 — backend

From the project root:

```powershell
.\.venv\Scripts\python.exe -m uvicorn app.main:app --app-dir ".\apps\api-gateway" --reload --host 127.0.0.1 --port 8000
```

Backend docs: `http://localhost:8000/docs`

### Terminal 2 — frontend

```powershell
cd .\apps\frontend
npm run dev
```

Open: `http://localhost:3000`

No worker, Docker service, Redis/Qdrant service or desktop agent needs to be started.

## Main routes

```text
/dashboard
/repositories
/repository/[owner]/[repo]
/repository/[owner]/[repo]/chat
/repository/[owner]/[repo]/review
/repository/[owner]/[repo]/pull-requests
/repository/[owner]/[repo]/changelog
/developers
/developer/[username]
/activity
/settings
```

## UI redesign pass

This copy includes the GitPulse visual redesign documented in `UI_REDESIGN.md`: larger typography, GitHub-inspired surfaces, a pulse-based dashboard identity, redesigned workflow cards, an animated analysis pipeline, and upgraded repository/workbench presentation.

### One-click Windows launcher

After the normal first-time setup, double-click:

```text
RUN_GITPULSE.bat
```

It opens the backend and frontend in separate terminals and then opens the dashboard in your browser.
