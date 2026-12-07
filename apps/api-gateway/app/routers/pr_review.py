from fastapi import APIRouter,Depends,HTTPException
from sqlalchemy.orm import Session
from app.core.database import get_db
from app.core.models import PullRequestAnalysisModel,ActivityModel,RepositoryAnalyticsModel
from app.core.schemas import PRAnalyzeRequest
from app.analysis.pr import analyze_pr
from app.core.github_client import GitHubError
router=APIRouter(prefix="/api/pr",tags=["pull requests"])

@router.post("/analyze")
def analyze(payload:PRAnalyzeRequest,db:Session=Depends(get_db)):
    try: data=analyze_pr(payload.url)
    except (GitHubError,ValueError) as e: raise HTTPException(getattr(e,"status_code",422),str(e))
    # If this repository was already analyzed, enrich the PR result with actual
    # dependency edges from the stored repository graph.
    repo_row=db.query(RepositoryAnalyticsModel).filter_by(owner=data["owner"],repo_name=data["repo"]).order_by(RepositoryAnalyticsModel.created_at.desc()).first()
    if repo_row and repo_row.dependency_graph:
        changed={f["path"] for f in data.get("files",[])}
        edges=repo_row.dependency_graph.get("edges",[])
        downstream=[]
        for edge in edges:
            # source imports target. If target changed, source may be affected.
            if edge.get("target") in changed and edge.get("source") not in changed:
                downstream.append(edge.get("source"))
        data["downstream_dependencies"]=sorted(set(downstream))[:60]
        data["graph"]["nodes"].extend({"id":p,"label":p.split('/')[-1],"kind":"affected"} for p in data["downstream_dependencies"] if p not in changed)
        data["graph"]["edges"].extend({"source":e.get("target"),"target":e.get("source"),"kind":"dependency-impact"} for e in edges if e.get("target") in changed and e.get("source") in data["downstream_dependencies"])
        if data["downstream_dependencies"]:
            data["recommended_tests"].append("Run regression tests for downstream modules identified from the stored dependency graph")
    row=PullRequestAnalysisModel(owner=data["owner"],repo=data["repo"],pr_number=data["number"],assessment=data["assessment"],data=data)
    db.add(row); db.add(ActivityModel(kind="pull_request",title=f"PR #{data['number']} · {data['owner']}/{data['repo']}",target=payload.url,details={"assessment":data["assessment"]})); db.commit(); return data
