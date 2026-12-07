from __future__ import annotations
import os,sys
from fastapi import FastAPI,Depends,HTTPException
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy.orm import Session

BASE_DIR=os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
if BASE_DIR not in sys.path: sys.path.append(BASE_DIR)

from app.core.config import get_settings
from app.core.database import Base,engine,get_db
from app.core.models import DeveloperProfileModel
from app.core.schemas import ProfileCreate,ProfileResponse,LegacyRepoAnalyzeRequest
from app.core.badges import generate_badges
from app.routers import repositories,developers,pr_review,activity,progress,system

Base.metadata.create_all(bind=engine)
s=get_settings(); app=FastAPI(title="GitPulse API",version="2.0.0",description="Repository intelligence and developer profiling API — local-first, Docker-free by default")
app.add_middleware(CORSMiddleware,allow_origins=s.cors_origin_list,allow_credentials=True,allow_methods=["*"],allow_headers=["*"])
for r in [repositories.router,developers.router,pr_review.router,activity.router,progress.router,system.router]: app.include_router(r)

@app.get("/health")
def health(): return {"status":"ok","service":"gitpulse-api","version":"2.0.0","runtime":"local-first"}
@app.get("/Check Health")
def legacy_health(): return {"status":"Monorepo API Gateway Layer is Active and Synchronized with Databases."}

@app.post("/profile/analyze",response_model=ProfileResponse)
def legacy_profile(profile_data:ProfileCreate,db:Session=Depends(get_db)):
    row=db.query(DeveloperProfileModel).filter_by(username=profile_data.username).first()
    if row: raise HTTPException(400,"User already analyzed and exists in Database.")
    inp=profile_data.model_dump(); vals=[inp["diversity"],inp["consistency"],inp["domain_specialization"],min(100,inp["footprint"])]
    normalized=[v*100 if 0<=v<=1 else v for v in vals]; score=round(sum(normalized)/4,1)
    inp["diversity"],inp["consistency"],inp["domain_specialization"]=normalized[0],normalized[1],normalized[2]
    row=DeveloperProfileModel(**inp,hireability_score=score,specialization_badges=generate_badges(inp)); db.add(row); db.commit(); db.refresh(row); return row

@app.post("/repo/analyze")
def legacy_repo(payload:LegacyRepoAnalyzeRequest):
    # Legacy compatibility: queue a normal repository analysis locally.
    from app.core.local_tasks import queue_repository_analysis
    task_id=queue_repository_analysis(payload.owner,payload.repo,payload.branch)
    return {"task_id":task_id,"status":"queued","backend":"local"}
@app.get("/repo/analyze/{task_id}")
def legacy_result(task_id:str):
    from app.core.local_tasks import task_result
    return task_result(task_id)
