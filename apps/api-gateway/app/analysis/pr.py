from __future__ import annotations
from collections import Counter,defaultdict
from app.core.github_client import GitHubClient, parse_pr

def analyze_pr(url: str):
    owner,repo,num=parse_pr(url); gh=GitHubClient(); pr=gh.pull(owner,repo,num); files=gh.pull_files(owner,repo,num); commits=gh.pull_commits(owner,repo,num)
    changed=[]; dirs=Counter(); risks=[]
    for f in files:
        path=f.get("filename",""); dirs[path.split('/')[0] if '/' in path else '(root)']+=1
        patch=f.get("patch") or ""
        changed.append({"path":path,"status":f.get("status"),"additions":f.get("additions",0),"deletions":f.get("deletions",0),"changes":f.get("changes",0),"patch":patch[:12000]})
        low=path.lower()
        if any(x in low for x in ["auth","security","payment","migration","schema","permission"]): risks.append({"path":path,"reason":"Touches a high-sensitivity module"})
    total_changes=sum(x["changes"] for x in changed); spread=len(dirs)
    risk_score=min(100,total_changes/8 + spread*7 + len(risks)*12)
    assessment="MERGE" if risk_score<38 else "REVIEW" if risk_score<72 else "BLOCK"
    # BLOCK here means GitPulse recommends blocking until manual review, not that the code is known unsafe.
    nodes=[{"id":x["path"],"label":x["path"].split('/')[-1],"kind":"changed"} for x in changed]
    edges=[]
    bydir=defaultdict(list)
    for x in changed: bydir[x["path"].split('/')[0]].append(x["path"])
    for group in bydir.values():
        for a,b in zip(group,group[1:]): edges.append({"source":a,"target":b,"kind":"same-module"})
    tests=[]
    for d in dirs:
        tests.append(f"Run focused tests for {d} and its API/integration boundary")
    if risks: tests.append("Run authentication/security regression tests before merge")
    return {"owner":owner,"repo":repo,"number":num,"title":pr.get("title"),"author":(pr.get("user") or {}).get("login"),"state":pr.get("state"),"html_url":pr.get("html_url"),"base":(pr.get("base") or {}).get("ref"),"head":(pr.get("head") or {}).get("ref"),"additions":pr.get("additions",0),"deletions":pr.get("deletions",0),"changed_files":pr.get("changed_files",len(changed)),"commits":len(commits),"assessment":assessment,"risk_score":round(risk_score,1),"assessment_note":"Heuristic impact guidance based on visible PR metadata, changed paths and diff size. Human review remains required.","files":changed,"sensitive_changes":risks,"affected_modules":[{"module":k,"changed_files":v} for k,v in dirs.most_common()],"recommended_tests":tests[:8],"graph":{"nodes":nodes,"edges":edges}}
