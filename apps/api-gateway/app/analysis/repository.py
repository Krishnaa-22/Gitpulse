from __future__ import annotations
import math, os, posixpath
from collections import Counter
from app.core.config import get_settings
from app.core.github_client import GitHubClient
from app.core.ast_analyzer import detect_language, analyze_code

IGNORE_PARTS={"node_modules","dist","build",".next","venv",".venv","vendor","target",".git","coverage","__pycache__"}
BINARY_EXT={".png",".jpg",".jpeg",".gif",".webp",".ico",".pdf",".zip",".gz",".tar",".woff",".woff2",".ttf",".mp4",".mp3",".exe",".dll",".so",".lock"}

def _safe_file(path,size):
    s=get_settings()
    parts=set(path.split("/"))
    return not(parts & IGNORE_PARTS) and os.path.splitext(path)[1].lower() not in BINARY_EXT and size <= s.max_file_bytes

def _resolve_import(path: str, imp: str, all_paths: set[str]):
    if imp.startswith("."):
        base=posixpath.normpath(posixpath.join(posixpath.dirname(path),imp))
    else:
        # Also resolve Python/project-absolute module paths when they correspond
        # to a real repository file; external packages simply won't match.
        base=imp.replace(".", "/")
    candidates=[base,base+".ts",base+".tsx",base+".js",base+".jsx",base+".py",base+".go",base+".java",posixpath.join(base,"__init__.py"),posixpath.join(base,"index.ts"),posixpath.join(base,"index.tsx"),posixpath.join(base,"index.js")]
    return next((c for c in candidates if c in all_paths),None)

def analyze_repository(owner: str, repo: str, branch: str|None=None, progress=None):
    gh=GitHubClient(); s=get_settings()
    def step(stage,p,msg):
        if progress: progress(stage,p,msg)
    step("CONNECTING_TO_GITHUB",5,"Connecting to GitHub")
    meta=gh.repo(owner,repo); branch=branch or meta.get("default_branch") or "main"
    step("FETCHING_REPOSITORY",14,"Fetching repository metadata")
    commits=gh.commits(owner,repo,branch,30); head_sha=commits[0]["sha"] if commits else branch
    tree=gh.tree(owner,repo,head_sha); entries=tree.get("tree",[])
    blobs=[x for x in entries if x.get("type")=="blob" and _safe_file(x.get("path",""),int(x.get("size") or 0))][:s.max_repo_files]
    langs=gh.languages(owner,repo)
    try: contributors=gh.contributors(owner,repo,20)
    except Exception: contributors=[]
    try: branches=gh.branches(owner,repo,20)
    except Exception: branches=[]
    try: pulls=gh.pulls(owner,repo,"all",30)
    except Exception: pulls=[]
    step("PARSING_SOURCE_TREE",28,f"Parsing {len(blobs)} source files")
    source_candidates=[b for b in blobs if detect_language(b["path"]) or b["path"].lower().endswith((".md",".json",".yml",".yaml",".toml"))][:s.max_index_files]
    files=[]; total=0
    for i,b in enumerate(source_candidates):
        if total>=s.max_total_source_bytes: break
        try: content=gh.raw_content(owner,repo,b["path"],head_sha)
        except Exception: continue
        total += len(content.encode(errors="ignore"))
        language=detect_language(b["path"])
        parsed=analyze_code(content,language)
        files.append({"path":b["path"],"language":language or "text","size":b.get("size",len(content)),"content":content,"symbols":parsed["symbols"],"imports":parsed["imports"]})
        if i and i%25==0: step("PARSING_SOURCE_TREE",28+int(20*i/max(1,len(source_candidates))),f"Parsed {i}/{len(source_candidates)} files")
    step("BUILDING_DEPENDENCY_GRAPH",52,"Mapping module dependencies")
    paths={f["path"] for f in files}; edges=[]
    for f in files:
        for imp in f["imports"]:
            target=_resolve_import(f["path"],imp,paths)
            if target: edges.append({"source":f["path"],"target":target,"kind":"import"})
    lang_total=sum(langs.values()) or 1
    lang_list=[{"name":k,"bytes":v,"share":round(v/lang_total*100,1)} for k,v in sorted(langs.items(),key=lambda x:x[1],reverse=True)]
    code_files=sum(1 for f in files if f["language"]!="text")
    test_files=sum(1 for f in files if "test" in f["path"].lower() or "spec" in f["path"].lower())
    total_lines=sum(len((f.get("content") or "").splitlines()) for f in files)
    symbol_count=sum(len(f.get("symbols") or []) for f in files)
    import_count=sum(len(f.get("imports") or []) for f in files)
    hotspots=[]
    for f in files:
        lines=len((f.get("content") or "").splitlines())
        symbols=len(f.get("symbols") or [])
        imports=len(f.get("imports") or [])
        score=round(lines*0.045 + symbols*2.8 + imports*1.4,1)
        hotspots.append({"path":f.get("path"),"language":f.get("language"),"lines":lines,"symbols":symbols,"imports":imports,"complexity_signal":score})
    hotspots.sort(key=lambda x:x["complexity_signal"],reverse=True)
    has_ci=any(x.get("path","").startswith(".github/workflows/") for x in entries)
    has_docs=any(x.get("path","").lower() in {"readme.md","contributing.md","docs/index.md"} for x in entries)
    has_license=any(x.get("path","").lower().startswith("license") for x in entries)
    score=50
    score+=min(12, math.log2(max(2,code_files))*2)
    score+=8 if test_files else 0; score+=8 if has_ci else 0; score+=6 if has_docs else 0; score+=4 if has_license else 0
    score+=min(8,len(contributors)); score=min(100,round(score,1))
    risk="Low" if score>=78 else "Moderate" if score>=58 else "Elevated"
    dirs=Counter(p.split('/')[0] for p in paths if '/' in p)
    return {
      "owner":owner,"repo":repo,"full_name":f"{owner}/{repo}","branch":branch,"commit_sha":head_sha,"health_score":score,"risk":risk,
      "metadata":{"description":meta.get("description"),"visibility":meta.get("visibility","public"),"html_url":meta.get("html_url"),"stars":meta.get("stargazers_count",0),"forks":meta.get("forks_count",0),"open_issues":meta.get("open_issues_count",0),"updated_at":meta.get("updated_at"),"default_branch":meta.get("default_branch"),"language":meta.get("language"),"size_kb":meta.get("size",0),"license":(meta.get("license") or {}).get("spdx_id"),"languages":lang_list,"contributors":[{"login":c.get("login"),"contributions":c.get("contributions"),"avatar_url":c.get("avatar_url")} for c in contributors],"recent_commits":[{"sha":c.get("sha","")[:8],"message":(c.get("commit") or {}).get("message","").splitlines()[0],"date":(((c.get("commit") or {}).get("author") or {}).get("date")),"author":((c.get("author") or {}).get("login") or (((c.get("commit") or {}).get("author") or {}).get("name")))} for c in commits[:12]],"pull_requests_inspected":len(pulls),"branches":[b.get("name") for b in branches if b.get("name")]},
      "tree":{"file_count":len(blobs),"indexed_file_count":len(files),"directories":[{"name":k,"files":v} for k,v in dirs.most_common(20)],"total_lines":total_lines,"symbols":symbol_count,"imports":import_count,"hotspots":hotspots[:20]},
      "files":files,
      "dependency_graph":{"nodes":[{"id":p,"label":p.split('/')[-1],"language":next((f["language"] for f in files if f["path"]==p),"text")} for p in sorted(paths)],"edges":edges},
      "signals":{"test_files":test_files,"ci":has_ci,"documentation":has_docs,"license":has_license,"contributors":len(contributors),"code_files":code_files,"total_lines":total_lines,"symbols":symbol_count,"imports":import_count}
    }
