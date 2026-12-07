"use client";
import Link from "next/link";
import {useEffect,useState} from "react";
import {FolderGit2,Pin} from "@/components/icons";
export default function PinnedRepositories(){
  const [pins,setPins]=useState<any[]>([]);
  useEffect(()=>{const load=()=>{try{setPins(JSON.parse(localStorage.getItem("gp-pinned-repos")||"[]"))}catch{setPins([])}};load();window.addEventListener("gp-pins-changed",load);window.addEventListener("storage",load);return()=>{window.removeEventListener("gp-pins-changed",load);window.removeEventListener("storage",load)}},[]);
  return <div className="gp-panel"><div className="gp-panel-head"><div><div className="gp-section-kicker">Pinned</div><div className="gp-section-title">Repository shortcuts</div></div><Pin size={14}/></div>{pins.length===0?<div className="gp-empty gp-empty-compact">Pin repositories from their workspace to keep them one click away.</div>:pins.map(p=><Link key={p.full_name} href={`/repository/${p.full_name}`} className="gp-list-row"><div className="gp-row"><span className="gp-row-icon"><FolderGit2 size={13}/></span><div><div className="gp-list-title mono">{p.full_name}</div><div className="gp-list-meta">{p.language||"mixed"}</div></div></div><span className="gp-command-enter">↗</span></Link>)}</div>
}
