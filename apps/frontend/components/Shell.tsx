"use client";
import Link from "next/link";
import {usePathname,useRouter} from "next/navigation";
import {useEffect,useMemo,useState} from "react";
import {api} from "@/lib/api";
import {
  Activity,Bot,Code2,Command,FolderGit2,GitPullRequest,Keyboard,LayoutDashboard,
  MessageSquareCode,Moon,Search,Settings,ShieldCheck,Sun,UserRoundSearch,UsersRound,
  WandSparkles,Zap
} from "@/components/icons";

const nav=[
  ["Overview","/dashboard",LayoutDashboard],
  ["Repositories","/repositories",FolderGit2],
  ["Developers","/developers",UsersRound],
  ["Activity","/activity",Activity],
] as const;
const intelligence=[
  ["Code Chat","/repositories?intent=chat",MessageSquareCode],
  ["AI Review","/repositories?intent=review",ShieldCheck],
  ["PR Impact","/repositories?mode=pr",GitPullRequest],
  ["Changelog","/repositories?intent=changelog",WandSparkles],
] as const;

export default function Shell({children}:{children:React.ReactNode}){
  const path=usePathname();const router=useRouter();
  const [cmd,setCmd]=useState(false);const [query,setQuery]=useState("");
  const [theme,setTheme]=useState("dark");const [system,setSystem]=useState<any>(null);

  useEffect(()=>{
    const savedTheme=localStorage.getItem("gp-theme")||"dark";
    const density=localStorage.getItem("gp-density")||"comfortable";
    setTheme(savedTheme);document.documentElement.dataset.theme=savedTheme;document.documentElement.dataset.density=density;document.documentElement.dataset.motion=localStorage.getItem("gp-reduced-motion")==="on"?"reduced":"full";
    const key=(e:KeyboardEvent)=>{
      if((e.ctrlKey||e.metaKey)&&e.key.toLowerCase()==="k"){e.preventDefault();setCmd(v=>!v)}
      if(e.key==="Escape")setCmd(false);
    };
    const refresh=()=>api.system().then(setSystem).catch(()=>setSystem(null));
    window.addEventListener("keydown",key);window.addEventListener("gp-system-refresh",refresh as EventListener);refresh();
    return()=>{window.removeEventListener("keydown",key);window.removeEventListener("gp-system-refresh",refresh as EventListener)};
  },[]);

  const toggleTheme=()=>{const next=theme==="dark"?"light":"dark";setTheme(next);localStorage.setItem("gp-theme",next);document.documentElement.dataset.theme=next;window.dispatchEvent(new CustomEvent("gp-theme",{detail:next}))};
  const go=(href:string)=>{setCmd(false);setQuery("");router.push(href)};
  const commands=useMemo(()=>[
    ["Analyze repository","/repositories",FolderGit2,"Index code, architecture and history"],
    ["Open Code Chat","/repositories?intent=chat",MessageSquareCode,"Analyze a repo, then jump into cited RAG"],
    ["Run AI Review","/repositories?intent=review",ShieldCheck,"Quick scan or provider-backed deep review"],
    ["Analyze pull request","/repositories?mode=pr",GitPullRequest,"Inspect blast radius and changed modules"],
    ["Analyze developer","/developers",UserRoundSearch,"Build an evidence-backed engineering profile"],
    ["Generate changelog","/repositories?intent=changelog",WandSparkles,"Create editable release notes"],
    ["Open activity","/activity",Activity,"Browse previous analyses"],
    ["Settings & diagnostics","/settings",Settings,"Providers, runtime, appearance and limits"],
  ] as any[],[]);
  const visible=commands.filter(([label,, ,meta])=>(label+" "+meta).toLowerCase().includes(query.toLowerCase()));
  const aiReady=!!system?.llm?.configured;

  return <div className="gp-shell">
    <aside className="gp-rail" aria-label="Primary navigation">
      <Link href="/dashboard" className="gp-rail-logo" data-tip="GitPulse"><span>GP</span></Link>
      <div className="gp-rail-divider"/>
      <nav className="gp-rail-group">{nav.map(([label,href,Icon])=><RailLink key={label} label={label} href={href} path={path} Icon={Icon}/>)}</nav>
      <div className="gp-rail-divider"/>
      <nav className="gp-rail-group">{intelligence.map(([label,href,Icon])=><RailLink key={label} label={label} href={href} path={path} Icon={Icon}/>)}</nav>
      <div className="gp-rail-spacer"/>
      <button className="gp-rail-link" data-tip="Command palette" onClick={()=>setCmd(true)}><Command size={18}/></button>
      <Link href="/settings" className={`gp-rail-link ${path==="/settings"?"active":""}`} data-tip="Settings"><Settings size={18}/></Link>
    </aside>

    <div className="gp-app">
      <header className="gp-topbar">
        <div className="gp-top-context"><span className="gp-top-brand">GitPulse</span><span className="gp-slash">/</span><span>{crumb(path)}</span></div>
        <button className="gp-top-command" onClick={()=>setCmd(true)}><Search size={14}/><span>Search GitPulse or run a command</span><kbd>Ctrl K</kbd></button>
        <div className="gp-top-actions"><Link href="/settings" className={`gp-ai-chip ${aiReady?"ready":""}`} title={aiReady?"AI provider is configured":"AI-only features need a provider key"}><span className="gp-status-dot-inline"/><Bot size={13}/><span>{aiReady?`${system?.llm?.provider||"AI"} ready`:"AI setup"}</span></Link></div>
      </header>
      <main className="gp-main">{children}</main>
    </div>

    <nav className="gp-mobile-nav">{nav.slice(0,3).map(([label,href,Icon])=><Link key={label} href={href} aria-label={label}><Icon size={18}/></Link>)}<Link href="/activity" aria-label="Activity"><Activity size={18}/></Link><Link href="/settings" aria-label="Settings"><Settings size={18}/></Link></nav>

    {cmd&&<div className="gp-command" onMouseDown={e=>{if(e.target===e.currentTarget)setCmd(false)}}>
      <div className="gp-command-box" role="dialog" aria-modal="true" aria-label="GitPulse command palette">
        <div className="gp-command-search"><Search size={17}/><input autoFocus className="gp-command-input" placeholder="Search commands…" value={query} onChange={e=>setQuery(e.target.value)}/><span className="gp-kbd">Esc</span></div>
        <div className="gp-command-label">Commands</div>
        <div className="gp-command-results">{visible.map(([label,p,Icon,meta]:any)=><button key={label} className="gp-command-item" onClick={()=>go(p)}><span className="gp-command-icon"><Icon size={15}/></span><div><strong>{label}</strong><span>{meta}</span></div><span className="gp-command-enter">↵</span></button>)}</div>
        <div className="gp-command-sep"/>
        <button className="gp-command-item" onClick={toggleTheme}><span className="gp-command-icon">{theme==="dark"?<Sun size={15}/>:<Moon size={15}/>}</span><div><strong>{theme==="dark"?"Switch to light theme":"Switch to midnight theme"}</strong><span>Appearance preference is stored locally</span></div><Keyboard size={14}/></button>
        {!aiReady&&<button className="gp-command-item gp-command-warning" onClick={()=>go("/settings")}><span className="gp-command-icon"><Zap size={15}/></span><div><strong>Finish AI setup</strong><span>Code Chat, Deep Review and AI Summary need one provider</span></div><span className="gp-command-enter">↵</span></button>}
      </div>
    </div>}
  </div>
}

function RailLink({label,href,path,Icon}:{label:string;href:string;path:string;Icon:any}){
  const active=label==="Overview"?path==="/dashboard":label==="Repositories"?(path==="/repositories"||(/^\/repository\/[^/]+\/[^/]+$/.test(path))):label==="Developers"?(path==="/developers"||path.startsWith("/developer/")):label==="Activity"?path==="/activity":label==="Code Chat"?path.endsWith("/chat"):label==="AI Review"?path.endsWith("/review"):label==="PR Impact"?path.endsWith("/pull-requests"):label==="Changelog"?path.endsWith("/changelog"):false;
  return <Link className={`gp-rail-link ${active?"active":""}`} href={href} data-tip={label} aria-label={label}><Icon size={18}/></Link>
}
function crumb(path:string){if(path==="/"||path==="/dashboard")return"Workspace";const p=path.split("/").filter(Boolean);if(p[0]==="repository"&&p.length>=3){const tail=p[3]?` · ${p[3].replace("pull-requests","PR impact")}`:"";return `${p[1]}/${p[2]}${tail}`}if(p[0]==="developer"&&p[1])return `@${p[1]}`;return p.map(x=>x.replace(/-/g," ")).join(" / ")||"Workspace"}
