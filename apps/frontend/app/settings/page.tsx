"use client";
import {useEffect,useMemo,useState} from "react";
import {API_URL,api} from "@/lib/api";
import {Bot,Check,Copy,Database,KeyRound,Keyboard,Monitor,Palette,Server,ShieldCheck,SlidersHorizontal,TestTube2,Code2,RotateCcw,Info} from "@/components/icons";

type Tab="overview"|"connections"|"runtime"|"appearance"|"editor"|"analysis"|"privacy";
export default function Settings(){
 const [s,setS]=useState<any>(null);const [err,setErr]=useState("");const [tab,setTab]=useState<Tab>("overview");const [testing,setTesting]=useState(false);const [test,setTest]=useState<any>(null);const [backendTest,setBackendTest]=useState<any>(null);const [theme,setTheme]=useState("dark");const [density,setDensity]=useState("comfortable");const [copied,setCopied]=useState(false);
 const [minimap,setMinimap]=useState(true);const [wrap,setWrap]=useState(false);const [reducedMotion,setReducedMotion]=useState(false);
 useEffect(()=>{setTheme(localStorage.getItem("gp-theme")||"dark");setDensity(localStorage.getItem("gp-density")||"comfortable");setMinimap(localStorage.getItem("gp-editor-minimap")!=="off");setWrap(localStorage.getItem("gp-editor-wrap")==="on");setReducedMotion(localStorage.getItem("gp-reduced-motion")==="on");load()},[]);
 async function load(){try{setS(await api.system())}catch(e:any){setErr(e.message)}}
 async function testAI(){setTesting(true);setTest(null);try{setTest(await api.testAI())}catch(e:any){setTest({ok:false,error:e.message})}finally{setTesting(false)}}
 async function testBackend(){try{const x=await api.health();setBackendTest({ok:true,text:`${x.service||"GitPulse API"} · ${x.version||"online"}`})}catch(e:any){setBackendTest({ok:false,text:e.message})}}
 function setAppearance(nextTheme=theme,nextDensity=density){setTheme(nextTheme);setDensity(nextDensity);localStorage.setItem("gp-theme",nextTheme);localStorage.setItem("gp-density",nextDensity);document.documentElement.dataset.theme=nextTheme;document.documentElement.dataset.density=nextDensity;window.dispatchEvent(new CustomEvent("gp-theme",{detail:nextTheme}))}
 function setEditor(nextMinimap=minimap,nextWrap=wrap){setMinimap(nextMinimap);setWrap(nextWrap);localStorage.setItem("gp-editor-minimap",nextMinimap?"on":"off");localStorage.setItem("gp-editor-wrap",nextWrap?"on":"off");window.dispatchEvent(new Event("gp-editor-settings"))}
 function setMotion(next:boolean){setReducedMotion(next);localStorage.setItem("gp-reduced-motion",next?"on":"off");document.documentElement.dataset.motion=next?"reduced":"full"}
 function resetLocal(){["gp-theme","gp-density","gp-editor-minimap","gp-editor-wrap","gp-reduced-motion","gp-pinned-repos"].forEach(k=>localStorage.removeItem(k));setAppearance("dark","comfortable");setEditor(true,false);setMotion(false);window.dispatchEvent(new Event("gp-pins-changed"))}
 const ai=!!s?.llm?.configured;
 const envSnippet=useMemo(()=>`# root .env\nLLM_PROVIDER=${s?.llm?.provider||"groq"}\nLLM_MODEL=${s?.llm?.model||"llama-3.3-70b-versatile"}\n${s?.llm?.provider==="openai"?"OPENAI_API_KEY":s?.llm?.provider==="deepseek"?"DEEPSEEK_API_KEY":s?.llm?.provider==="openrouter"?"OPENROUTER_API_KEY":"GROQ_API_KEY"}=your_key_here\n\n# optional, raises GitHub rate limits\nGITHUB_TOKEN=your_token_here`,[s]);
 const tabs:[Tab,string,string][]=[["overview","Overview","Setup checklist"],["connections","Connections","AI & GitHub"],["runtime","Runtime","Backend status"],["appearance","Appearance","Theme & density"],["editor","Editor","Code workspace"],["analysis","Analysis","Limits & shortcuts"],["privacy","Privacy","Local data"]];
 return <div className="gp-container gp-settings-page">
   <div className="gp-page-head"><div><div className="gp-page-eyebrow">Configuration</div><h1 className="gp-page-title">Settings</h1><p className="gp-subtitle">Provider status, local runtime, appearance, editor behavior and analysis controls. The page now uses the full application workspace instead of a narrow centered container.</p></div><div className="gp-row"><span className="gp-badge success"><Database size={10}/>local-first</span><span className={`gp-badge ${ai?"success":"warning"}`}><Bot size={10}/>{ai?"AI connected":"AI setup needed"}</span></div></div>
   {err&&<div className="gp-error">{err}</div>}
   <div className="gp-settings-layout">
     <aside className="gp-settings-nav">{tabs.map(([id,label,meta])=><button key={id} className={tab===id?"active":""} onClick={()=>setTab(id)}><span>{label}</span><small>{meta}</small></button>)}</aside>
     <section className="gp-settings-content">
       {tab==="overview"&&<><SettingsHeader kicker="First run" title="Everything required to run GitPulse" text="The default runtime is deliberately simple: FastAPI, Next.js, SQLite and a built-in local task/vector engine. No Docker stack is required."/>
         <div className="gp-settings-table">
           <SetupRow icon={<Check size={14}/>} title="Python + Node.js" status="required" ready note="Used by the backend and frontend."/>
           <SetupRow icon={<Database size={14}/>} title="SQLite + local vector index" status="built in" ready note="Repository state and RAG chunks stay local."/>
           <SetupRow icon={<Server size={14}/>} title="External infrastructure" status="not needed" ready note="No Redis, Qdrant, Celery worker or Docker runtime is required in local mode."/>
           <SetupRow icon={<KeyRound size={14}/>} title="GitHub token" status="optional" ready={!!s?.github_token} note="Public repositories work without it; a token raises the GitHub API rate limit."/>
           <SetupRow icon={<Bot size={14}/>} title="One AI provider" status="AI features" ready={ai} note="Required only for Code Chat answers, AI Deep Review and AI Repository Summary."/>
         </div>
         <div className="gp-settings-actions"><button className="gp-btn gp-btn-primary" onClick={testBackend}>Test backend</button><button className="gp-btn" onClick={()=>{setTab("connections");setTest(null)}}>Configure AI</button>{backendTest&&<span className={`gp-inline-result ${backendTest.ok?"ok":"bad"}`}>{backendTest.text}</span>}</div>
       </>}

       {tab==="connections"&&<><SettingsHeader kicker="Connections" title="AI provider & GitHub" text="GitPulse reports setup failures explicitly. API keys remain in the root .env and are never exposed through this page."/>
         <div className="gp-settings-section"><div className="gp-settings-section-head"><div><strong>AI provider</strong><span>Code Chat, deep review and AI summaries</span></div><span className={`gp-status-pill ${ai?"on":""}`}>{ai?"Connected":"Setup required"}</span></div>
           <div className="gp-connection-grid"><Metric label="Provider" value={s?.llm?.provider||"Not selected"}/><Metric label="Model" value={s?.llm?.model||"Provider default"}/><Metric label="Secret status" value={ai?"Key detected":"Missing"}/><Metric label="Chat" value={s?.features?.code_chat?"Ready":"Setup"}/></div>
           {!ai&&s?.llm?.missing&&<div className="gp-warning">Missing configuration: <span className="mono">{s.llm.missing}</span></div>}
           <div className="gp-codeblock mono">{envSnippet}</div>
           <div className="gp-settings-actions"><button className="gp-btn" onClick={async()=>{await navigator.clipboard.writeText(envSnippet);setCopied(true);setTimeout(()=>setCopied(false),1200)}}><Copy size={13}/>{copied?"Copied":"Copy template"}</button><button className="gp-btn gp-btn-primary" onClick={testAI} disabled={testing}><TestTube2 size={13}/>{testing?"Testing…":"Test AI connection"}</button></div>
           {test&&<div className={test.ok?"gp-success":"gp-error"}>{test.ok?`Connected · ${test.provider} · ${test.model} · ${test.response}`:test.error}</div>}
         </div>
         <div className="gp-settings-section"><div className="gp-settings-section-head"><div><strong>GitHub</strong><span>Repository, developer and pull-request data</span></div><span className={`gp-status-pill ${s?.github_token?"on":""}`}>{s?.github_token?"Token detected":"Public mode"}</span></div><p className="gp-settings-copy">A token is optional for public data. Add <span className="mono">GITHUB_TOKEN=...</span> in the same root <span className="mono">.env</span> if you hit rate limits.</p></div>
       </>}

       {tab==="runtime"&&<><SettingsHeader kicker="Runtime" title="Local service status" text="Only two processes are needed during normal use: the FastAPI backend and Next.js frontend."/>
         <div className="gp-settings-table"><Status label="Backend API" on={s?.api==="ok"} note={API_URL}/><Status label="Background task engine" on={s?.task_backend==="local"} note={s?.task_backend||"unknown"}/><Status label="Vector index" on={s?.vector_backend==="local"} note={s?.vector_backend==="local"?"SQLite local store":s?.vector_backend}/><Status label="Database" on={!!s?.database} note={s?.database}/><Status label="Embeddings" on={!!s?.embedding_provider} note={`${s?.embedding_provider||"—"} · no cloud key needed for local_hashing`}/><Status label="AI provider" on={ai} note={ai?`${s.llm.provider} · ${s.llm.model||"provider default"}`:"Structural analysis remains available"}/></div>
         <div className="gp-settings-actions"><button className="gp-btn gp-btn-primary" onClick={testBackend}>Check backend now</button>{backendTest&&<span className={`gp-inline-result ${backendTest.ok?"ok":"bad"}`}>{backendTest.text}</span>}</div>
       </>}

       {tab==="appearance"&&<><SettingsHeader kicker="Appearance" title="Workspace presentation" text="Midnight is the intended GitPulse look: near-black canvas, hairline borders, tactile inset surfaces and restrained gold/cyan accents."/>
         <div className="gp-settings-section"><div className="gp-settings-section-head"><div><strong>Theme</strong><span>Stored in this browser</span></div></div><div className="gp-option-grid"><Option active={theme==="dark"} title="Midnight" note="Recommended · dark power-tool cockpit" icon={<Palette size={15}/>} onClick={()=>setAppearance("dark",density)}/><Option active={theme==="light"} title="Light" note="High-readability alternate theme" icon={<Monitor size={15}/>} onClick={()=>setAppearance("light",density)}/></div></div>
         <div className="gp-settings-section"><div className="gp-settings-section-head"><div><strong>Density</strong><span>Controls vertical spacing across tables and panels</span></div></div><div className="gp-option-grid"><Option active={density==="comfortable"} title="Comfortable" note="Balanced spacing" icon={<Monitor size={15}/>} onClick={()=>setAppearance(theme,"comfortable")}/><Option active={density==="compact"} title="Compact" note="More engineering data on screen" icon={<SlidersHorizontal size={15}/>} onClick={()=>setAppearance(theme,"compact")}/></div></div>
         <div className="gp-settings-section"><div className="gp-settings-section-head"><div><strong>Motion</strong><span>Reduce non-essential interface transitions</span></div></div><Toggle checked={reducedMotion} title="Reduced motion" note="Disables most hover/transition animation." onChange={setMotion}/></div>
       </>}

       {tab==="editor"&&<><SettingsHeader kicker="Editor" title="Code workspace behavior" text="These preferences apply to the Monaco editor used by Code Chat and AI Review."/>
         <div className="gp-settings-section"><Toggle checked={minimap} title="Editor minimap" note="Show the Monaco overview strip on the right side of source files." onChange={(v)=>setEditor(v,wrap)}/><Toggle checked={wrap} title="Word wrap" note="Wrap long code lines inside the editor instead of horizontal scrolling." onChange={(v)=>setEditor(minimap,v)}/></div>
         <div className="gp-settings-actions"><button className="gp-btn" onClick={()=>setEditor(true,false)}><RotateCcw size={13}/>Reset editor defaults</button></div>
       </>}

       {tab==="analysis"&&<><SettingsHeader kicker="Analysis" title="Repository safety limits & shortcuts" text="Large repositories are bounded before indexing so the local analyzer does not blindly ingest generated or oversized source trees."/>
         <div className="gp-connection-grid"><Metric label="Max repository files" value={s?.limits?.max_repo_files??"—"}/><Metric label="Max indexed files" value={s?.limits?.max_index_files??"—"}/><Metric label="Max bytes per file" value={s?.limits?.max_file_bytes??"—"}/><Metric label="Max source bytes" value={s?.limits?.max_total_source_bytes??"—"}/></div>
         <div className="gp-settings-section"><div className="gp-settings-section-head"><div><strong>Keyboard</strong><span>Fast paths across the workspace</span></div><Keyboard size={15}/></div><Shortcut keys="Ctrl / Cmd + K" label="Open command palette"/><Shortcut keys="Ctrl / Cmd + Enter" label="Send Code Chat question"/><Shortcut keys="Esc" label="Close command palette or focus overlay"/></div>
       </>}

       {tab==="privacy"&&<><SettingsHeader kicker="Privacy" title="Local data & secrets" text="GitPulse keeps UI preferences, pins and analysis metadata locally. Provider keys are read server-side from the root .env and are never returned to the browser."/>
         <div className="gp-settings-table"><SetupRow icon={<ShieldCheck size={14}/>} title="API keys" status="server only" ready note="Keys stay in the backend environment and are not rendered by the frontend."/><SetupRow icon={<Database size={14}/>} title="Analysis database" status="local SQLite" ready note="Repository/developer history is stored in the local project database."/><SetupRow icon={<Code2 size={14}/>} title="Repository code" status="read only" ready note="GitPulse parses source content; it does not execute analyzed repository code."/></div>
         <div className="gp-settings-section"><div className="gp-settings-section-head"><div><strong>Reset browser preferences</strong><span>Clears theme, density, editor options and pinned repositories only</span></div><Info size={14}/></div><button className="gp-btn" onClick={resetLocal}><RotateCcw size={13}/>Reset local preferences</button></div>
       </>}
     </section>
   </div>
 </div>
}

function SettingsHeader({kicker,title,text}:{kicker:string;title:string;text:string}){return <div className="gp-settings-header"><div className="gp-section-kicker">{kicker}</div><h2>{title}</h2><p>{text}</p></div>}
function SetupRow({icon,title,status,ready,note}:{icon:any;title:string;status:string;ready:boolean;note:string}){return <div className="gp-settings-row"><div className="gp-row" style={{alignItems:"flex-start"}}><span className={`gp-settings-icon ${ready?"ready":"warn"}`}>{icon}</span><div><div className="gp-section-title">{title}</div><div className="gp-list-meta">{note}</div></div></div><span className={`gp-badge ${ready?"success":"warning"}`}>{status}</span></div>}
function Status({label,on,note}:{label:string;on:boolean;note?:string}){return <div className="gp-settings-row"><div><div className="gp-section-title">{label}</div>{note&&<div className="gp-list-meta">{note}</div>}</div><span className={`gp-status-pill ${on?"on":""}`}>{on?"Ready":"Check"}</span></div>}
function Metric({label,value}:{label:string;value:any}){return <div className="gp-mini-metric"><strong>{String(value)}</strong><span>{label}</span></div>}
function Option({active,title,note,icon,onClick}:{active:boolean;title:string;note:string;icon:any;onClick:()=>void}){return <button className={`gp-option ${active?"active":""}`} onClick={onClick}><span className="gp-option-icon">{icon}</span><span><strong>{title}</strong><small>{note}</small></span><span className="gp-option-check">{active?"✓":""}</span></button>}
function Toggle({checked,title,note,onChange}:{checked:boolean;title:string;note:string;onChange:(value:boolean)=>void}){return <button className="gp-toggle-row" onClick={()=>onChange(!checked)}><span><strong>{title}</strong><small>{note}</small></span><span className={`gp-switch ${checked?"on":""}`} aria-hidden="true"><i/></span></button>}
function Shortcut({keys,label}:{keys:string;label:string}){return <div className="gp-shortcut-row"><span>{label}</span><kbd>{keys}</kbd></div>}
