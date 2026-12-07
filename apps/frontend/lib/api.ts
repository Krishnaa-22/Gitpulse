export const API_URL=process.env.NEXT_PUBLIC_API_URL || "http://localhost:8000";
export class ApiError extends Error{status:number;constructor(message:string,status=500){super(message);this.status=status}}
async function req<T>(path:string,init?:RequestInit):Promise<T>{
  const r=await fetch(`${API_URL}${path}`,{...init,headers:{"Content-Type":"application/json",...(init?.headers||{})},cache:"no-store"});
  const body=await r.json().catch(()=>({detail:r.statusText}));
  if(!r.ok) throw new ApiError(typeof body.detail==="string"?body.detail:JSON.stringify(body.detail||body),r.status);
  return body as T;
}
export const api={
  health:()=>req<any>("/health"),
  system:()=>req<any>("/api/system/status"),
  testAI:()=>req<any>("/api/system/ai-test",{method:"POST",body:"{}"}),
  activity:()=>req<any[]>("/api/activity"),
  analyzeRepo:(value:string,branch?:string)=>req<any>("/api/repositories/analyze",{method:"POST",body:JSON.stringify({url:value,branch:branch||null})}),
  repoTask:(id:string)=>req<any>(`/api/repositories/tasks/${id}`),
  repo:(o:string,r:string)=>req<any>(`/api/repositories/${o}/${r}`),
  repoTree:(o:string,r:string)=>req<any>(`/api/repositories/${o}/${r}/tree`),
  file:(o:string,r:string,p:string)=>req<any>(`/api/repositories/${o}/${r}/file?path=${encodeURIComponent(p)}`),
  search:(o:string,r:string,q:string)=>req<any>(`/api/repositories/${o}/${r}/search?q=${encodeURIComponent(q)}`),
  chat:(o:string,r:string,q:string)=>req<any>(`/api/repositories/${o}/${r}/chat`,{method:"POST",body:JSON.stringify({question:q})}),
  review:(o:string,r:string,useAI=true)=>req<any>(`/api/repositories/${o}/${r}/review`,{method:"POST",body:JSON.stringify({use_ai:useAI})}),
  insights:(o:string,r:string)=>req<any>(`/api/repositories/${o}/${r}/insights`,{method:"POST",body:"{}"}),
  changelog:(o:string,r:string)=>req<any>(`/api/repositories/${o}/${r}/changelog`,{method:"POST",body:JSON.stringify({owner:o,repo:r,limit:30})}),
  developer:(u:string)=>req<any>(`/api/developers/${u}`),
  analyzeDeveloper:(u:string)=>req<any>("/api/developers/analyze",{method:"POST",body:JSON.stringify({username:u})}),
  analyzePR:(url:string)=>req<any>("/api/pr/analyze",{method:"POST",body:JSON.stringify({url})})
};
