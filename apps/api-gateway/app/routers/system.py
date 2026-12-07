from __future__ import annotations

from fastapi import APIRouter, HTTPException
from app.core.config import get_settings
from app.rag.providers import LLMProvider, ProviderSetupError

router = APIRouter(prefix="/api/system", tags=["system"])


def _provider_status(s):
    p = (s.llm_provider or "").lower() or None
    missing = None
    if p and not s.llm_configured:
        missing = s.llm_key_name
    if not p:
        missing = "LLM_PROVIDER + provider API key"
    return {
        "provider": p,
        "model": s.llm_model or None,
        "configured": s.llm_configured,
        "missing": missing,
        "supported": ["groq", "openai", "openrouter", "deepseek", "ollama"],
    }


@router.get("/status")
def status():
    s = get_settings()
    llm = _provider_status(s)
    return {
        "api": "ok",
        "runtime_mode": "local",
        "task_backend": "local",
        "vector_backend": "local",
        "github_token": bool(s.github_token),
        "github_note": "Optional for public repositories; recommended for higher GitHub API limits.",
        "llm": llm,
        "llm_provider": llm["provider"],
        "embedding_provider": s.embedding_provider,
        "database": "sqlite/local" if s.database_url.startswith("sqlite") else "configured",
        "features": {
            "repository_analysis": True,
            "static_review": True,
            "code_search": True,
            "local_rag_index": True,
            "code_chat": llm["configured"],
            "ai_deep_review": llm["configured"],
            "ai_repository_summary": llm["configured"],
            "developer_intelligence": True,
            "pr_impact": True,
            "changelog": True,
        },
        "limits": {
            "max_repo_files": s.max_repo_files,
            "max_file_bytes": s.max_file_bytes,
            "max_index_files": s.max_index_files,
            "max_total_source_bytes": s.max_total_source_bytes,
        },
    }


@router.post("/ai-test")
def ai_test():
    s = get_settings()
    if not s.llm_provider:
        raise HTTPException(422, "No LLM provider configured. Set LLM_PROVIDER in the root .env.")
    if not s.llm_configured:
        raise HTTPException(422, f"{s.llm_key_name or 'Local Ollama'} is not configured/available for provider {s.llm_provider}.")
    try:
        response = LLMProvider().chat(
            "This is a connectivity test. Follow the user instruction exactly.",
            "Reply with exactly: GITPULSE_AI_OK",
        ).strip()
        return {"ok": True, "provider": s.llm_provider, "model": s.llm_model or "provider default", "response": response[:160]}
    except ProviderSetupError as exc:
        raise HTTPException(422, str(exc))
    except Exception as exc:
        raise HTTPException(503, f"AI provider connection failed: {exc}")
