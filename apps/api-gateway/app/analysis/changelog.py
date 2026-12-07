from __future__ import annotations
from app.core.github_client import GitHubClient

def generate_changelog(owner: str, repo: str, limit: int=20):
    gh=GitHubClient(); prs=gh.pulls(owner,repo,"closed",limit)
    merged=[p for p in prs if p.get("merged_at")]
    cats={"Added":[],"Changed":[],"Fixed":[],"Security":[],"Deprecated":[],"Removed":[]}
    for p in merged:
        title=(p.get("title") or "Untitled pull request").strip(); low=title.lower(); labels=[(x.get("name") or "").lower() for x in p.get("labels",[])]
        if any(x in low for x in ["security","vulnerability","cve"]) or "security" in labels: cat="Security"
        elif any(x in low for x in ["fix","bug","patch"]): cat="Fixed"
        elif any(x in low for x in ["remove","delete"]): cat="Removed"
        elif "deprecat" in low: cat="Deprecated"
        elif any(x in low for x in ["add","new","introduce","support","feat"]): cat="Added"
        else: cat="Changed"
        cats[cat].append({"title":title,"number":p.get("number"),"url":p.get("html_url"),"merged_at":p.get("merged_at")})
    lines=[f"# Changelog — {owner}/{repo}",""]
    for cat,items in cats.items():
        if not items: continue
        lines += [f"## {cat}"]+[f"- {i['title']} (#{i['number']})" for i in items]+[""]
    return {"owner":owner,"repo":repo,"categories":cats,"markdown":"\n".join(lines).rstrip()+"\n","source_pull_requests":len(merged)}
