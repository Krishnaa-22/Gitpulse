"use client";
import Link from "next/link";
import {useEffect,useMemo,useState} from "react";
import {motion} from "framer-motion";
import AnalyzeBox from "@/components/AnalyzeBox";
import RecentActivity from "@/components/RecentActivity";
import PinnedRepositories from "@/components/PinnedRepositories";
import {api} from "@/lib/api";
import {
  Bot,Code2,GitPullRequest,ShieldCheck,UserRoundSearch,WandSparkles,ArrowUpRight,
  Database,MessageSquareCode,Network,Gauge,Activity,FolderGit2,Check,Zap
} from "@/components/icons";

const enter={hidden:{opacity:0,y:8},show:{opacity:1,y:0}};

export default function Dashboard(){
 const [system,setSystem]=useState<any>(null);const [activity,setActivity]=useState<any[]>([]);
 useEffect(()=>{api.system().then(setSystem).catch(()=>{});api.activity().then(setActivity).catch(()=>{})},[]);
 const ai=!!system?.llm?.configured;
 const week=useMemo(()=>activityPulse(activity),[activity]);
 const repoRuns=activity.filter(x=>x.kind==="repository").length;
 const workflows=[
   [Code2,"Repository intelligence","Map architecture, files, symbols, imports, hotspots and dependency edges.","/repositories","primary"],
   [MessageSquareCode,"Code Chat","Ask repository questions with file-level citations backed by the local code index.","/repositories?intent=chat","primary"],
   [ShieldCheck,"AI Review","Combine deterministic findings with an optional provider-backed deep review.","/repositories?intent=review","violet"],
   [GitPullRequest,"PR Impact","Trace changed files, affected modules and dependency blast radius before merge.","/repositories?mode=pr","blue"],
   [WandSparkles,"Changelog","Turn merged pull requests and commits into editable release notes.","/repositories?intent=changelog","gold"],
   [UserRoundSearch,"Developer profile","Build an evidence-backed view of public engineering breadth and cadence.","/developers","green"],
 ] as const;
 return <div className="gp-container gp-dashboard-page">
   <motion.section className="gp-hero-console gp-hero-redesign" initial="hidden" animate="show" variants={enter} transition={{duration:.35}}>
     <div className="gp-hero-copy">
       <div className="gp-page-eyebrow"><span className="gp-live-dot"/> Engineering intelligence workspace</div>
       <h1>Understand the codebase.<br/><span>See the change before it lands.</span></h1>
       <p>GitPulse turns repository structure, code history and pull-request changes into a workspace you can inspect, question and act on.</p>
       <div className="gp-hero-meta gp-hero-meta-left">
         <span className="gp-badge"><Database size={11}/> local-first runtime</span>
         <Link href="/settings" className={`gp-badge ${ai?"success":"warning"}`}><Bot size={11}/>{ai?`${system?.llm?.provider||"AI"} connected`:"AI setup optional"}</Link>
       </div>
     </div>
     <PulseMap ai={ai}/>
   </motion.section>

   <motion.div initial="hidden" animate="show" variants={enter} transition={{duration:.35,delay:.05}}><AnalyzeBox/></motion.div>

   <motion.section className="gp-overview-strip" initial="hidden" animate="show" variants={enter} transition={{duration:.35,delay:.1}}>
     <OverviewStat icon={Activity} label="Recent runs" value={activity.length} note="recorded analyses"/>
     <OverviewStat icon={FolderGit2} label="Repository runs" value={repoRuns} note="indexed workspaces"/>
     <OverviewStat icon={Bot} label="AI provider" value={ai?"Ready":"Local"} note={ai?(system?.llm?.provider||"configured"):"core tools still work"}/>
     <div className="gp-overview-stat gp-pulse-stat">
       <div className="gp-overview-icon"><Zap size={16}/></div>
       <div className="gp-overview-copy"><span>7-day activity</span><strong>{week.reduce((a,b)=>a+b.count,0)}</strong><small>analysis pulse</small></div>
       <div className="gp-mini-bars" aria-label="Seven day activity">{week.map((d,i)=><span key={i} title={`${d.label}: ${d.count}`} style={{height:`${Math.max(12,(d.count/(Math.max(...week.map(x=>x.count),1)))*100)}%`}}/>)}</div>
     </div>
   </motion.section>

   <section className="gp-section-block">
     <div className="gp-section-heading"><div><div className="gp-section-kicker">Workflows</div><h2>Move from repository to answer</h2><p>Pick the engineering question first. GitPulse opens the right workspace around it.</p></div><Link href="/repositories" className="gp-text-link">All repository tools <ArrowUpRight size={13}/></Link></div>
     <div className="gp-workflow-grid">{workflows.map(([Icon,title,body,href,tone],i)=><motion.div key={title} initial={{opacity:0,y:8}} animate={{opacity:1,y:0}} transition={{duration:.3,delay:.12+i*.035}} className={i<2?"gp-workflow-span":""}><Link className={`gp-workflow-card ${tone}`} href={href}><span className="gp-workflow-icon"><Icon size={18}/></span><div className="gp-workflow-copy"><strong>{title}</strong><span>{body}</span></div><span className="gp-workflow-arrow"><ArrowUpRight size={15}/></span></Link></motion.div>)}</div>
   </section>

   <section className="gp-dashboard-grid gp-dashboard-secondary">
     <PinnedRepositories/>
     <div className="gp-panel gp-runtime-card"><div className="gp-panel-head"><div><div className="gp-section-kicker">Readiness</div><div className="gp-section-title">Runtime checks</div></div><Link className="gp-text-link" href="/settings">Diagnostics <ArrowUpRight size={12}/></Link></div>
       <div className="gp-runtime-list">{[
         ["Repository analysis",true,"local parser + GitHub data"],["Code index",system?.features?.local_rag_index,"SQLite vector store"],["Code Chat",system?.features?.code_chat,ai?"provider ready":"provider optional"],["AI deep review",system?.features?.ai_deep_review,ai?"provider ready":"provider optional"],["PR impact",true,"GitHub diff + dependency graph"]
       ].map(([label,on,note]:any)=><div className="gp-status-row" key={label}><div className="gp-status-copy"><span className={`gp-readiness-icon ${on?"on":""}`}>{on?<Check size={11}/>:<span/>}</span><div><strong>{label}</strong><span>{note}</span></div></div><span className={`gp-status-pill ${on?"on":""}`}>{on?"Ready":"Setup"}</span></div>)}</div>
     </div>
   </section>

   <section className="gp-section-block gp-history-block"><div className="gp-section-heading compact"><div><div className="gp-section-kicker">History</div><h2>Continue where you left off</h2></div></div><RecentActivity/></section>
 </div>
}

function OverviewStat({icon:Icon,label,value,note}:{icon:any;label:string;value:any;note:string}){return <div className="gp-overview-stat"><div className="gp-overview-icon"><Icon size={16}/></div><div className="gp-overview-copy"><span>{label}</span><strong>{value}</strong><small>{note}</small></div></div>}

function PulseMap({ai}:{ai:boolean}){return <div className="gp-pulse-map" aria-hidden="true"><div className="gp-pulse-grid"/><div className="gp-pulse-orbit orbit-a"/><div className="gp-pulse-orbit orbit-b"/><div className="gp-pulse-line line-a"/><div className="gp-pulse-line line-b"/><div className="gp-pulse-line line-c"/><div className="gp-pulse-node node-core"><span><Gauge size={17}/></span><b>GitPulse</b><small>engine</small></div><div className="gp-pulse-node node-index"><span><Code2 size={14}/></span><b>Index</b></div><div className="gp-pulse-node node-graph"><span><Network size={14}/></span><b>Graph</b></div><div className="gp-pulse-node node-review"><span><ShieldCheck size={14}/></span><b>Review</b></div><div className={`gp-pulse-node node-ai ${ai?"ready":""}`}><span><Bot size={14}/></span><b>{ai?"AI ready":"AI"}</b></div><i className="gp-travel-pulse pulse-one"/><i className="gp-travel-pulse pulse-two"/></div>}

function activityPulse(rows:any[]){const now=new Date();return Array.from({length:7},(_,offset)=>{const d=new Date(now);d.setHours(0,0,0,0);d.setDate(d.getDate()-(6-offset));const next=new Date(d);next.setDate(next.getDate()+1);return {label:d.toLocaleDateString(undefined,{weekday:"short"}),count:rows.filter(x=>{const t=new Date(x.created_at);return t>=d&&t<next}).length}})}
