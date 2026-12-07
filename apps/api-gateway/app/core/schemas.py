from __future__ import annotations
from pydantic import BaseModel, Field
from typing import Any

class ProfileCreate(BaseModel):
    username: str
    commits: int = 0
    pull_requests: int = 0
    issues_opened: int = 0
    issues_closed: int = 0
    stars: int = 0
    forks: int = 0
    pr_reviews: int = 0
    ci_cd_adoption: int = 0
    documentation: int = 0
    diversity: float = 0
    domain_specialization: float = 0
    footprint: int = 0
    consistency: float = 0

class ProfileResponse(ProfileCreate):
    id: int
    hireability_score: float | None = None
    specialization_badges: list[str] = []
    model_config = {"from_attributes": True}

class RepositoryAnalyzeRequest(BaseModel):
    url: str | None = None
    owner: str | None = None
    repo: str | None = None
    branch: str | None = None

class DeveloperAnalyzeRequest(BaseModel):
    username: str = Field(min_length=1, max_length=100)

class PRAnalyzeRequest(BaseModel):
    url: str

class ChatRequest(BaseModel):
    question: str = Field(min_length=2, max_length=5000)
    top_k: int = Field(default=6, ge=1, le=12)

class ReviewRequest(BaseModel):
    owner: str | None = None
    repo: str | None = None
    branch: str | None = None
    paths: list[str] | None = None
    use_ai: bool = True

class ChangelogRequest(BaseModel):
    owner: str
    repo: str
    limit: int = Field(default=20, ge=1, le=100)

class LegacyRepoAnalyzeRequest(BaseModel):
    owner: str
    repo: str
    file_path: str
    old_ref: str | None = None
    new_ref: str | None = None
    branch: str = "main"

class APIStatus(BaseModel):
    status: str
    details: dict[str, Any] = {}
