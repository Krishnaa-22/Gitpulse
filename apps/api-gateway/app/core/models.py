from __future__ import annotations

from datetime import datetime, timezone
from sqlalchemy import Column, Integer, String, Float, DateTime, JSON, Text, Index
from app.core.database import Base

def now_utc():
    return datetime.now(timezone.utc)

class DeveloperProfileModel(Base):
    __tablename__ = "developer_profiles"
    id = Column(Integer, primary_key=True, index=True)
    username = Column(String(100), unique=True, nullable=False, index=True)
    display_name = Column(String(200), nullable=True)
    avatar_url = Column(Text, nullable=True)
    location = Column(String(200), nullable=True)
    profile_url = Column(Text, nullable=True)
    commits = Column(Integer, default=0)
    pull_requests = Column(Integer, default=0)
    issues_opened = Column(Integer, default=0)
    issues_closed = Column(Integer, default=0)
    stars = Column(Integer, default=0)
    forks = Column(Integer, default=0)
    pr_reviews = Column(Integer, default=0)
    ci_cd_adoption = Column(Integer, default=0)
    documentation = Column(Integer, default=0)
    diversity = Column(Float, default=0.0)
    domain_specialization = Column(Float, default=0.0)
    footprint = Column(Integer, default=0)
    consistency = Column(Float, default=0.0)
    hireability_score = Column(Float, nullable=True)
    specialization_badges = Column(JSON, nullable=True)
    technologies = Column(JSON, nullable=True)
    domains = Column(JSON, nullable=True)
    evidence = Column(JSON, nullable=True)
    raw_data = Column(JSON, nullable=True)
    created_at = Column(DateTime(timezone=True), default=now_utc)
    updated_at = Column(DateTime(timezone=True), default=now_utc, onupdate=now_utc)

class RepositoryAnalyticsModel(Base):
    __tablename__ = "repository_analytics"
    id = Column(Integer, primary_key=True, index=True)
    repo_name = Column(String(200), index=True, nullable=False)
    owner = Column(String(100), index=True, nullable=False)
    full_name = Column(String(320), index=True, nullable=False)
    branch = Column(String(200), nullable=True)
    commit_sha = Column(String(80), nullable=True)
    status = Column(String(40), default="complete")
    health_score = Column(Float, default=0)
    risk = Column(String(30), default="unknown")
    metadata_json = Column(JSON, nullable=True)
    tree_data = Column(JSON, nullable=True)
    files_data = Column(JSON, nullable=True)
    dependency_graph = Column(JSON, nullable=True)
    changelog_data = Column(JSON, nullable=True)
    review_data = Column(JSON, nullable=True)
    created_at = Column(DateTime(timezone=True), default=now_utc)

class RagChunkModel(Base):
    """Local, Docker-free repository vector index.

    Vectors are intentionally stored as JSON for portability and zero external
    services. Repositories are bounded by analysis limits, so a Python cosine
    scan is fast enough for the intended student/demo workload.
    """
    __tablename__ = "rag_chunks"
    id = Column(Integer, primary_key=True)
    owner = Column(String(100), index=True, nullable=False)
    repo = Column(String(200), index=True, nullable=False)
    branch = Column(String(200), nullable=True)
    commit_sha = Column(String(80), index=True, nullable=False)
    path = Column(String(500), index=True, nullable=False)
    language = Column(String(60), nullable=True)
    start_line = Column(Integer, nullable=False)
    end_line = Column(Integer, nullable=False)
    text = Column(Text, nullable=False)
    vector = Column(JSON, nullable=False)
    created_at = Column(DateTime(timezone=True), default=now_utc)

Index("ix_rag_repo_commit", RagChunkModel.owner, RagChunkModel.repo, RagChunkModel.commit_sha)

class PullRequestAnalysisModel(Base):
    __tablename__ = "pull_request_analyses"
    id = Column(Integer, primary_key=True)
    owner = Column(String(100), index=True)
    repo = Column(String(200), index=True)
    pr_number = Column(Integer, index=True)
    assessment = Column(String(30))
    data = Column(JSON)
    created_at = Column(DateTime(timezone=True), default=now_utc)

class ActivityModel(Base):
    __tablename__ = "activity"
    id = Column(Integer, primary_key=True)
    kind = Column(String(40), index=True)
    title = Column(String(300))
    target = Column(String(400), nullable=True)
    status = Column(String(40), default="complete")
    details = Column(JSON, nullable=True)
    created_at = Column(DateTime(timezone=True), default=now_utc)
