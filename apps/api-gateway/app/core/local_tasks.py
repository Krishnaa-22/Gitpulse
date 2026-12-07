from __future__ import annotations

import traceback
import uuid
from concurrent.futures import ThreadPoolExecutor
from threading import Lock

from app.core.database import Base, SessionLocal, engine
from app.core.models import ActivityModel, RepositoryAnalyticsModel
from app.core.progress import set_progress, get_progress

Base.metadata.create_all(bind=engine)
_executor = ThreadPoolExecutor(max_workers=2, thread_name_prefix="gitpulse-analysis")
_lock = Lock()
_results: dict[str, dict] = {}


def _set_result(task_id: str, payload: dict):
    with _lock:
        _results[task_id] = payload


def task_result(task_id: str) -> dict:
    with _lock:
        result = dict(_results.get(task_id) or {})
    if result:
        return {**get_progress(task_id), **result}
    return {**get_progress(task_id), "status": "pending"}


def queue_repository_analysis(owner: str, repo: str, branch: str | None = None) -> str:
    task_id = uuid.uuid4().hex
    set_progress(task_id, "PENDING", 0, "Queued in local GitPulse analysis engine")
    _set_result(task_id, {"status": "queued"})
    _executor.submit(_run_repository_analysis, task_id, owner, repo, branch)
    return task_id


def _run_repository_analysis(task_id: str, owner: str, repo: str, branch: str | None):
    from app.analysis.repository import analyze_repository
    from app.analysis.review import review_files
    from app.rag.index import index_repository

    def progress(stage: str, percent: int, message: str):
        set_progress(task_id, stage, percent, message)
        _set_result(task_id, {"status": "running"})

    try:
        data = analyze_repository(owner, repo, branch, progress)
        progress("GENERATING_EMBEDDINGS", 76, "Building local repository knowledge index")
        try:
            index_status = index_repository(owner, repo, data["branch"], data["commit_sha"], data["files"])
        except Exception as e:
            index_status = {"status": "unavailable", "error": str(e), "indexed": 0}

        from app.core.config import get_settings
        ai_enabled = get_settings().llm_configured
        progress("RUNNING_AI_REVIEW", 88, "Running AI + deterministic review" if ai_enabled else "Running deterministic review (AI key not configured)")
        # When an LLM is configured, the main Analyze action really does invoke
        # the AI reviewer. Without a key, ingestion still completes with the
        # deterministic scanner and the UI states that AI was skipped.
        review = review_files(data["files"], use_ai=ai_enabled)
        if not ai_enabled:
            review["ai_error"] = "AI review skipped because no LLM provider/key is configured. Quick review results are still available."

        db = SessionLocal()
        try:
            row = RepositoryAnalyticsModel(
                repo_name=repo,
                owner=owner,
                full_name=f"{owner}/{repo}",
                branch=data["branch"],
                commit_sha=data["commit_sha"],
                health_score=data["health_score"],
                risk=data["risk"],
                metadata_json={**data["metadata"], "signals": data["signals"], "index_status": index_status},
                tree_data=data["tree"],
                files_data=data["files"],
                dependency_graph=data["dependency_graph"],
                review_data=review,
            )
            db.add(row)
            db.add(ActivityModel(
                kind="repository",
                title=f"Repository analysis · {owner}/{repo}",
                target=f"{owner}/{repo}",
                details={"health_score": data["health_score"], "risk": data["risk"], "commit_sha": data["commit_sha"]},
            ))
            db.commit()
            db.refresh(row)
            record_id = row.id
        finally:
            db.close()

        result = {
            "record_id": record_id,
            "owner": owner,
            "repo": repo,
            "full_name": f"{owner}/{repo}",
            "index_status": index_status,
        }
        set_progress(task_id, "COMPLETE", 100, "Repository intelligence ready", {"record_id": record_id})
        _set_result(task_id, {"status": "success", "result": result})
    except Exception as exc:
        message = str(exc) or exc.__class__.__name__
        set_progress(task_id, "FAILED", 100, message)
        _set_result(task_id, {"status": "failed", "error": message, "trace": traceback.format_exc(limit=3)})
