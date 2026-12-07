from __future__ import annotations

import re
from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.core.database import get_db
from app.core.models import RepositoryAnalyticsModel, ActivityModel
from app.core.schemas import RepositoryAnalyzeRequest, ChatRequest, ReviewRequest, ChangelogRequest
from app.core.github_client import parse_repo, GitHubError
from app.core.local_tasks import queue_repository_analysis, task_result
from app.analysis.review import review_files
from app.analysis.changelog import generate_changelog
from app.rag.index import query_repository
from app.rag.providers import ProviderSetupError, LLMProvider

router = APIRouter(prefix="/api/repositories", tags=["repositories"])


def latest(db, owner, repo):
    return db.query(RepositoryAnalyticsModel).filter_by(owner=owner, repo_name=repo).order_by(RepositoryAnalyticsModel.created_at.desc()).first()


@router.post("/analyze")
def start_analysis(payload: RepositoryAnalyzeRequest):
    try:
        if payload.url:
            owner, repo = parse_repo(payload.url)
        elif payload.owner and payload.repo:
            owner, repo = payload.owner, payload.repo
        else:
            raise ValueError("Repository URL or owner/repo is required.")
        task_id = queue_repository_analysis(owner, repo, payload.branch)
        return {"task_id": task_id, "status": "queued", "owner": owner, "repo": repo, "backend": "local"}
    except ValueError as exc:
        raise HTTPException(422, str(exc))


@router.get("/tasks/{task_id}")
def task_status(task_id: str):
    return task_result(task_id)


@router.get("/{owner}/{repo}")
def repo_result(owner: str, repo: str, db: Session = Depends(get_db)):
    row = latest(db, owner, repo)
    if not row:
        raise HTTPException(404, "Repository has not been analyzed yet.")
    return {
        "id": row.id, "owner": row.owner, "repo": row.repo_name, "full_name": row.full_name,
        "branch": row.branch, "commit_sha": row.commit_sha, "health_score": row.health_score,
        "risk": row.risk, "metadata": row.metadata_json, "tree": row.tree_data,
        "dependency_graph": row.dependency_graph, "review": row.review_data, "created_at": row.created_at,
    }


@router.get("/{owner}/{repo}/tree")
def repo_tree(owner: str, repo: str, db: Session = Depends(get_db)):
    row = latest(db, owner, repo)
    if not row:
        raise HTTPException(404, "Repository has not been analyzed yet.")
    return {
        "tree": row.tree_data,
        "files": [{"path": f.get("path"), "language": f.get("language"), "size": f.get("size"), "symbols": f.get("symbols", [])} for f in (row.files_data or [])],
    }


@router.get("/{owner}/{repo}/file")
def repo_file(owner: str, repo: str, path: str = Query(...), db: Session = Depends(get_db)):
    row = latest(db, owner, repo)
    if not row:
        raise HTTPException(404, "Repository has not been analyzed yet.")
    for f in row.files_data or []:
        if f.get("path") == path:
            return f
    raise HTTPException(404, "File not present in the indexed analysis.")


@router.get("/{owner}/{repo}/search")
def repo_search(owner: str, repo: str, q: str = Query(..., min_length=1, max_length=200), db: Session = Depends(get_db)):
    row = latest(db, owner, repo)
    if not row:
        raise HTTPException(404, "Analyze the repository first.")
    needle = q.lower().strip(); results = []
    for f in row.files_data or []:
        path = f.get("path", ""); content = f.get("content") or ""
        path_score = 3 if needle in path.lower() else 0
        for sym in f.get("symbols") or []:
            if needle in str(sym.get("name", "")).lower():
                results.append({"kind": "symbol", "path": path, "line": sym.get("start_line", 1), "label": sym.get("name"), "detail": sym.get("type"), "score": 5 + path_score})
        if path_score:
            results.append({"kind": "file", "path": path, "line": 1, "label": path, "detail": f.get("language"), "score": path_score})
        if needle in content.lower():
            for i, line in enumerate(content.splitlines(), 1):
                if needle in line.lower():
                    results.append({"kind": "code", "path": path, "line": i, "label": line.strip()[:140], "detail": f.get("language"), "score": 2 + path_score})
                    if sum(1 for x in results if x.get("path") == path and x.get("kind") == "code") >= 3:
                        break
    results.sort(key=lambda x: (-x["score"], x["path"], x.get("line", 0)))
    return {"query": q, "results": results[:60]}


@router.post("/{owner}/{repo}/chat")
def repo_chat(owner: str, repo: str, payload: ChatRequest, db: Session = Depends(get_db)):
    if not latest(db, owner, repo):
        raise HTTPException(404, "Analyze the repository first.")
    s = get_settings()
    if not s.llm_configured:
        key = s.llm_key_name or "a local Ollama model"
        raise HTTPException(503, f"Code Chat retrieval is indexed, but AI answers need an LLM. Set LLM_PROVIDER and {key} in the root .env, then restart the backend.")
    try:
        return query_repository(owner, repo, payload.question, payload.top_k)
    except ProviderSetupError as exc:
        raise HTTPException(503, str(exc))
    except Exception as exc:
        raise HTTPException(503, f"Code Chat is unavailable: {exc}")


@router.post("/{owner}/{repo}/review")
def repo_review(owner: str, repo: str, payload: ReviewRequest | None = None, db: Session = Depends(get_db)):
    row = latest(db, owner, repo)
    if not row:
        raise HTTPException(404, "Analyze the repository first.")
    use_ai = True if payload is None else payload.use_ai
    if use_ai and not get_settings().llm_configured:
        # Return a useful deterministic scan, but make the missing AI config explicit.
        data = review_files(row.files_data or [], use_ai=False)
        data["ai_error"] = "AI Deep Review is not configured. Add an LLM provider/key in .env. This result is the deterministic GitPulse scanner only."
        data["requested_ai"] = True
    else:
        data = review_files(row.files_data or [], use_ai=use_ai)
        data["requested_ai"] = use_ai
    row.review_data = data
    db.add(ActivityModel(kind="review", title=f"{'AI Deep Review' if use_ai else 'Quick Review'} · {owner}/{repo}", target=f"{owner}/{repo}", details={"result": data["result"], "findings": len(data["findings"]), "mode": data.get("mode")}))
    db.commit()
    return data


@router.post("/{owner}/{repo}/insights")
def repository_insights(owner: str, repo: str, db: Session = Depends(get_db)):
    row = latest(db, owner, repo)
    if not row:
        raise HTTPException(404, "Analyze the repository first.")
    s = get_settings(); meta = row.metadata_json or {}; tree = row.tree_data or {}; graph = row.dependency_graph or {}
    structural = {
        "summary": f"{row.full_name} contains {tree.get('indexed_file_count', 0)} indexed files and {len(graph.get('edges') or [])} resolved local dependency edges. GitPulse health is {row.health_score}/100 with {row.risk} structural risk.",
        "signals": meta.get("signals") or {},
        "hotspots": (tree.get("hotspots") or [])[:8],
        "architecture_modules": (tree.get("directories") or [])[:10],
    }
    if not s.llm_configured:
        return {"mode": "structural", **structural, "ai_error": "Configure an LLM provider/key in .env for the AI architecture summary."}
    files = row.files_data or []
    file_outline = []
    for f in sorted(files, key=lambda x: -(x.get("size") or 0))[:24]:
        syms = ", ".join(str(x.get("name")) for x in (f.get("symbols") or [])[:8])
        file_outline.append(f"- {f.get('path')} [{f.get('language')}] symbols: {syms or 'none detected'}")
    prompt = f"""Repository: {row.full_name}\nHealth: {row.health_score}/100\nRisk: {row.risk}\nDescription: {meta.get('description')}\nLanguages: {meta.get('languages')}\nSignals: {meta.get('signals')}\nDependency edges: {len(graph.get('edges') or [])}\nTop-level modules: {tree.get('directories')}\nFiles:\n""" + "\n".join(file_outline)
    try:
        answer = LLMProvider().chat(
            "You are GitPulse's senior repository architect. Produce a compact engineering brief with sections: Architecture, Important modules, Risk/quality observations, and What to inspect next. Do not invent details not present in the supplied repository evidence.",
            prompt,
        )
        return {"mode": "llm", **structural, "ai_summary": answer}
    except Exception as exc:
        return {"mode": "structural", **structural, "ai_error": f"AI summary failed: {exc}"}


@router.post("/{owner}/{repo}/changelog")
def changelog(owner: str, repo: str, payload: ChangelogRequest | None = None, db: Session = Depends(get_db)):
    try:
        data = generate_changelog(owner, repo, (payload.limit if payload else 20))
    except GitHubError as exc:
        raise HTTPException(exc.status_code, str(exc))
    row = latest(db, owner, repo)
    if row:
        row.changelog_data = data
    db.add(ActivityModel(kind="changelog", title=f"Changelog · {owner}/{repo}", target=f"{owner}/{repo}", details={"pull_requests": data["source_pull_requests"]}))
    db.commit()
    return data
