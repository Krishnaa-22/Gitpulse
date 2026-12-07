from __future__ import annotations
from collections import Counter
from datetime import datetime, timezone, timedelta
import math
from app.core.github_client import GitHubClient
from app.core.badges import generate_badges

DOMAIN_HINTS={"Frontend":{"react","vue","nextjs","frontend","typescript","javascript","css"},"Backend":{"fastapi","django","flask","spring","backend","api","server","express"},"AI/ML":{"machine-learning","ai","ml","pytorch","tensorflow","llm","data-science"},"DevOps":{"docker","kubernetes","devops","terraform","github-actions","ci"},"Systems":{"rust","c","cpp","operating-system","compiler","systems"},"Data":{"data","analytics","etl","sql","database","pandas"},"Mobile":{"android","ios","flutter","react-native","mobile"},"Security":{"security","cryptography","pentest","auth"}}

def _clamp(x): return max(0,min(100,round(float(x),1)))

def analyze_developer(username: str):
    gh=GitHubClient(); user=gh.user(username); repos=gh.user_repos(username,100)
    try: events=gh.user_events(username,100)
    except Exception: events=[]
    owned=[r for r in repos if not r.get("fork")]
    lang_bytes=Counter(); frameworks=Counter(); domains=Counter(); stars=0; forks=0; collab=0; ci=0; docs=0
    for r in repos:
        stars += int(r.get("stargazers_count") or 0); forks += int(r.get("forks_count") or 0)
        if int(r.get("forks_count") or 0)>0: collab+=1
        lang=r.get("language")
        if lang: lang_bytes[lang]+=1
        topics=set(r.get("topics") or [])
        text=" ".join([r.get("name") or "",r.get("description") or "",*topics]).lower()
        for d,hints in DOMAIN_HINTS.items():
            hit=sum(1 for h in hints if h in text)
            if hit: domains[d]+=hit
        if any(x in text for x in ["react","next","vue","fastapi","django","spring","docker","pytorch","tensorflow"]): frameworks.update([x for x in ["React","Next.js","Vue","FastAPI","Django","Spring","Docker","PyTorch","TensorFlow"] if x.lower().replace('.','') in text.replace('.','')])
        if r.get("has_wiki"): docs+=1
    active_dates=[]; commits=0; prs=0; issues=0
    for e in events:
        created=e.get("created_at")
        if created: active_dates.append(created[:10])
        typ=e.get("type")
        if typ=="PushEvent": commits += int((e.get("payload") or {}).get("size") or 0)
        elif typ=="PullRequestEvent": prs+=1
        elif typ=="IssuesEvent": issues+=1
    unique_days=len(set(active_dates)); window_days=90
    consistency=_clamp((unique_days/window_days)*75 + min(25, math.log2(commits+1)*4))
    nlangs=len(lang_bytes); entropy=0.0
    total=sum(lang_bytes.values()) or 1
    for v in lang_bytes.values():
        p=v/total; entropy -= p*math.log(p+1e-9,2)
    normalized_entropy=(entropy/math.log(max(2,nlangs),2))*100 if nlangs else 0
    breadth=min(100,nlangs*13 + len(frameworks)*7 + min(len(owned),12)*2)
    diversity=_clamp(0.55*normalized_entropy+0.45*breadth)
    max_domain=max(domains.values(),default=0); domain_total=sum(domains.values()) or 1
    specialization=_clamp(45 + (max_domain/domain_total)*55 if max_domain else 30)
    footprint=_clamp(min(45,collab*8)+min(25,prs*5)+min(15,issues*3)+min(15,math.log2(stars+1)*3))
    score=_clamp(0.23*diversity+0.28*consistency+0.22*footprint+0.27*specialization)
    domain_scores={d:_clamp(v/max(1,max_domain)*100) for d,v in domains.items()}
    primary=lang_bytes.most_common(6)
    tech=[{"name":k,"evidence_repositories":v} for k,v in primary]+[{"name":k,"evidence_repositories":v} for k,v in frameworks.most_common(6)]
    features={"diversity":diversity,"consistency":consistency,"footprint":footprint,"domain_specialization":specialization,"ci_cd_adoption":1 if ci else 0,"documentation":1 if docs else 0}
    top_repositories=[]
    for r in sorted(repos,key=lambda x:(int(x.get("stargazers_count") or 0),x.get("updated_at") or ""),reverse=True)[:10]:
        top_repositories.append({"name":r.get("name"),"full_name":r.get("full_name"),"url":r.get("html_url"),"description":r.get("description"),"language":r.get("language"),"stars":r.get("stargazers_count",0),"forks":r.get("forks_count",0),"topics":(r.get("topics") or [])[:6],"fork":bool(r.get("fork")),"updated_at":r.get("updated_at")})
    return {"username":username,"display_name":user.get("name"),"avatar_url":user.get("avatar_url"),"location":user.get("location"),"profile_url":user.get("html_url"),"bio":user.get("bio"),"followers":user.get("followers",0),"public_repos":user.get("public_repos",0),"metrics":{"diversity":diversity,"consistency":consistency,"collaboration_footprint":footprint,"domain_specialization":specialization,"engineering_profile_score":score},"activity":{"observed_public_events":len(events),"observed_active_days":unique_days,"observed_push_commits":commits,"observed_pull_request_events":prs,"observed_issue_events":issues},"repositories":{"observed":len(repos),"owned_non_fork":len(owned),"stars":stars,"forks":forks},"top_repositories":top_repositories,"technologies":tech,"domains":domain_scores,"badges":generate_badges(features),"evidence":{"note":"Metrics are transparent heuristics computed from currently visible public GitHub repository metadata and recent public events; they are not a hiring verdict.","language_repository_counts":dict(lang_bytes),"domain_signal_counts":dict(domains)}}
