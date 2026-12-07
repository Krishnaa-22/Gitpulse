"use client";
import {useMemo,useState} from "react";
import {ReactFlow,Background,Controls,MarkerType} from "@xyflow/react";
export default function PRFlow({graph}:{graph:any}){
  const [selected,setSelected]=useState<string>("");
  const nodes=useMemo(()=>((graph?.nodes||[]).slice(0,42).map((n:any,i:number)=>({id:n.id,position:{x:(i%4)*200,y:Math.floor(i/4)*96},data:{label:n.label},style:{background:"var(--surface)",color:"var(--text)",border:`1px solid ${n.kind==="affected"?"var(--cyan)":"var(--border)"}`,borderRadius:8,fontSize:10,width:168,boxShadow:"var(--key-shadow)"}}))),[graph]);
  const ids=useMemo(()=>new Set(nodes.map((n:any)=>n.id)),[nodes]);
  const edges=useMemo(()=>((graph?.edges||[]).filter((e:any)=>ids.has(e.source)&&ids.has(e.target)).slice(0,80).map((e:any,i:number)=>({id:`e${i}`,source:e.source,target:e.target,markerEnd:{type:MarkerType.ArrowClosed,width:12,height:12},style:{stroke:e.kind==="dependency-impact"?"var(--gold)":"var(--cyan)",strokeWidth:1.2,opacity:.72}}))),[graph,ids]);
  if(!nodes.length)return <div className="gp-graph-empty">No local dependency edges were resolved for this view.</div>;
  return <div className="gp-flow"><ReactFlow nodes={nodes} edges={edges} fitView onNodeClick={(_,node)=>setSelected(node.id)} minZoom={.25} maxZoom={1.6}><Background gap={20} size={1}/><Controls/></ReactFlow>{selected&&<div className="gp-flow-selection mono" title={selected}>{selected}</div>}</div>
}
