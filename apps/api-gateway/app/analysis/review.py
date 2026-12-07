from __future__ import annotations
import json, re, uuid
from app.rag.providers import LLMProvider, ProviderSetupError

PATTERNS=[
("high","Security","Potential hard-coded secret",re.compile(r"(?i)(api[_-]?key|secret|password|token)\s*[=:]\s*['\"][^'\"]{8,}['\"]"),"Secrets in source can leak through Git history.","Move the value to environment/secret management and rotate exposed credentials."),
("high","Security","Potential SQL string interpolation",re.compile(r"(?i)(select|insert|update|delete).{0,80}(\+|f['\"]|format\()"),"String-built SQL can create injection risk when user input reaches the query.","Use parameterized queries or an ORM query builder."),
("medium","Logic","Broad exception handling",re.compile(r"except\s+(Exception|BaseException)\s*:\s*(?:\n\s*)?(pass|return)?"),"Broad silent error handling can hide failures and corrupt control flow.","Catch specific exceptions and log or propagate actionable context."),
("medium","Maintainability","Debug print in application code",re.compile(r"(^|\n)\s*print\("),"Ad-hoc prints are difficult to filter and can expose runtime data.","Use structured logging with appropriate levels."),
("low","Performance","Possible synchronous HTTP call in hot path",re.compile(r"requests\.(get|post|put|delete)\("),"Blocking HTTP calls can constrain async request workers.","Use an async client in async paths or isolate the call in a worker."),
]

def static_review(files: list[dict]):
    findings=[]
    for f in files:
        content=f.get("content") or ""
        lines=content.splitlines()
        for severity,category,title,pat,why,fix in PATTERNS:
            for m in list(pat.finditer(content))[:4]:
                line=content[:m.start()].count("\n")+1
                findings.append({"id":str(uuid.uuid4())[:8],"severity":severity,"category":category,"title":title,"description":m.group(0)[:160],"file":f.get("path"),"line_start":line,"line_end":min(len(lines),line+2),"why_it_matters":why,"potential_impact":"Review required; severity is pattern-based, not proof of exploitability.","suggested_fix":fix,"confidence":0.72,"source":"static"})
    return findings

def _extract_json(raw: str):
    text=(raw or "").strip()
    if text.startswith("```"):
        text=re.sub(r"^```(?:json)?\s*|\s*```$","",text,flags=re.S).strip()
    try:
        return json.loads(text)
    except json.JSONDecodeError:
        # Some providers prepend a one-line explanation despite the JSON-only prompt.
        candidates=[]
        if "[" in text and "]" in text: candidates.append(text[text.find("["):text.rfind("]")+1])
        if "{" in text and "}" in text: candidates.append(text[text.find("{"):text.rfind("}")+1])
        for candidate in candidates:
            try:return json.loads(candidate)
            except json.JSONDecodeError:pass
        raise

def _safe_int(value, default=1):
    try:return max(1,int(value or default))
    except (TypeError,ValueError):return max(1,int(default))

def _ai_review(files: list[dict]):
    ranked=sorted(files,key=lambda f:(0 if any(x in (f.get("path") or "").lower() for x in ["auth","security","payment","api","service","db","database"]) else 1, -(f.get("size") or 0)))[:10]
    excerpts=[]
    for f in ranked:
        lines=(f.get("content") or "").splitlines()[:220]
        if lines: excerpts.append(f"FILE: {f.get('path')}\n"+"\n".join(f"{i+1}: {line}" for i,line in enumerate(lines)))
    if not excerpts:return []
    prompt='''Review the supplied repository excerpts for concrete bugs, security issues, bad logic, performance problems, and maintainability risks. Return ONLY JSON. Preferred shape: a JSON array. Each finding must contain: severity (critical|high|medium|low|info), category (Security|Performance|Logic|Maintainability), title, description, file, line_start, line_end, why_it_matters, potential_impact, suggested_fix, confidence (0-1). Do not invent files or lines. Prefer a few high-confidence findings over speculative ones. Returning [] is valid when there are no high-confidence findings.\n\n'''+"\n\n".join(excerpts)
    raw=LLMProvider().chat("You are a precise senior code reviewer. Output valid JSON only.",prompt)
    data=_extract_json(raw)
    if isinstance(data,dict):data=data.get("findings") or data.get("results") or []
    if not isinstance(data,list):return []
    out=[];valid_paths={f.get("path") for f in files}
    for item in data[:30]:
        if not isinstance(item,dict) or item.get("file") not in valid_paths:continue
        sev=str(item.get("severity","info")).lower()
        if sev not in {"critical","high","medium","low","info"}:sev="info"
        cat=str(item.get("category","Maintainability"))
        if cat not in {"Security","Performance","Logic","Maintainability"}:cat="Maintainability"
        start=_safe_int(item.get("line_start"),1);end=max(start,_safe_int(item.get("line_end"),start))
        try:confidence=max(0,min(1,float(item.get("confidence") if item.get("confidence") is not None else .5)))
        except (TypeError,ValueError):confidence=.5
        out.append({
            "id":str(uuid.uuid4())[:8],"severity":sev,"category":cat,"title":str(item.get("title","AI review finding"))[:160],
            "description":str(item.get("description",''))[:1200],"file":item.get("file"),"line_start":start,"line_end":end,
            "why_it_matters":str(item.get("why_it_matters",''))[:1200],"potential_impact":str(item.get("potential_impact",''))[:1200],"suggested_fix":str(item.get("suggested_fix",''))[:1600],"confidence":confidence,"source":"llm"
        })
    return out

def review_files(files: list[dict], use_ai: bool=True):
    findings=static_review(files);mode="static";ai_error=None;ai_status="not_requested"
    if use_ai:
        ai_status="running"
        try:
            ai=_ai_review(files);findings.extend(ai);mode="static+llm";ai_status="completed"
        except ProviderSetupError as e:
            ai_error=str(e);ai_status="not_configured"
        except Exception as e:
            ai_error=f"LLM review unavailable: {e}";ai_status="failed"
    dedup=[];seen=set()
    for f in findings:
        key=(f.get("file"),int(f.get("line_start") or 0),f.get("category"),f.get("title"))
        if key in seen:continue
        seen.add(key);dedup.append(f)
    order={"critical":4,"high":3,"medium":2,"low":1,"info":0};dedup.sort(key=lambda x:order[x["severity"]],reverse=True)
    hi=sum(1 for x in dedup if x["severity"] in {"critical","high"});med=sum(1 for x in dedup if x["severity"]=="medium")
    result="HARMFUL" if hi>=3 else "CAUTION" if hi or med>=3 else "SAFE"
    return {"result":result,"findings":dedup,"counts":{k:sum(1 for x in dedup if x["severity"]==k) for k in ["critical","high","medium","low","info"]},"mode":mode,"ai_status":ai_status,"ai_error":ai_error,"note":"Findings are review signals and require human validation; they are not proof that a vulnerability is exploitable."}
