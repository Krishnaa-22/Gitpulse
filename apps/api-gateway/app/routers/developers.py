from fastapi import APIRouter,Depends,HTTPException
from sqlalchemy.orm import Session
from app.core.database import get_db
from app.core.models import DeveloperProfileModel,ActivityModel
from app.core.schemas import DeveloperAnalyzeRequest
from app.analysis.developer import analyze_developer
from app.core.github_client import GitHubError
router=APIRouter(prefix="/api/developers",tags=["developers"])

@router.post("/analyze")
def analyze(payload:DeveloperAnalyzeRequest,db:Session=Depends(get_db)):
    try: data=analyze_developer(payload.username)
    except GitHubError as e: raise HTTPException(e.status_code,str(e))
    row=db.query(DeveloperProfileModel).filter_by(username=payload.username).first() or DeveloperProfileModel(username=payload.username)
    m=data["metrics"]; row.display_name=data.get("display_name"); row.avatar_url=data.get("avatar_url"); row.location=data.get("location"); row.profile_url=data.get("profile_url"); row.commits=data["activity"]["observed_push_commits"]; row.pull_requests=data["activity"]["observed_pull_request_events"]; row.issues_opened=data["activity"]["observed_issue_events"]; row.stars=data["repositories"]["stars"]; row.forks=data["repositories"]["forks"]; row.diversity=m["diversity"]; row.consistency=m["consistency"]; row.footprint=m["collaboration_footprint"]; row.domain_specialization=m["domain_specialization"]; row.hireability_score=m["engineering_profile_score"]; row.specialization_badges=data["badges"]; row.technologies=data["technologies"]; row.domains=data["domains"]; row.evidence=data["evidence"]; row.raw_data=data
    db.add(row); db.add(ActivityModel(kind="developer",title=f"Developer analysis · {payload.username}",target=payload.username,details={"score":m["engineering_profile_score"]})); db.commit(); db.refresh(row); return data

@router.get("/{username}")
def get_profile(username:str,db:Session=Depends(get_db)):
    row=db.query(DeveloperProfileModel).filter_by(username=username).first()
    if not row: raise HTTPException(404,"Developer has not been analyzed yet.")
    return row.raw_data
