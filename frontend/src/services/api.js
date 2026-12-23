const BASE="/api/v1";
export class ApiError extends Error {constructor(status,message){super(message);this.status=status}}
export async function api(path,options={}){
  const opts={credentials:"same-origin",...options,headers:{...options.headers}};
  if(opts.body!==undefined&&!(opts.body instanceof FormData)&&typeof opts.body!=="string"){
    opts.headers["Content-Type"]="application/json";opts.body=JSON.stringify(opts.body);
  }
  let r;
  try{r=await fetch(BASE+path,opts)}catch{throw new ApiError(0,"Unable to reach the server. Check that ResumeIQ is running.")}
  if(!r.ok){let message;try{const data=await r.json();message=Array.isArray(data.detail)?data.detail.map(x=>x.msg).join("; "):data.detail}catch{}throw new ApiError(r.status,message||"Request failed")}
  if(r.status===204)return null;
  return r.headers.get("content-type")?.includes("application/json")?r.json():r;
}
export const get=p=>api(p);
export const post=(p,b)=>api(p,{method:"POST",body:b});
export const put=(p,b)=>api(p,{method:"PUT",body:b});
export const patch=(p,b)=>api(p,{method:"PATCH",body:b});
export const del=p=>api(p,{method:"DELETE"});
export async function download(path,body,filename){
  let result=await api(path,body===undefined?{}:{method:"POST",body});
  let blob=await result.blob(),url=URL.createObjectURL(blob),a=document.createElement("a");
  a.href=url;a.download=filename;a.click();setTimeout(()=>URL.revokeObjectURL(url),1000);
}
export function uploadFile(file,template=false){let form=new FormData();form.append("file",file);return api("/documents"+(template?"?template=true":""),{method:"POST",body:form})}
export function uploadCandidates(files){let form=new FormData();for(const f of files)form.append("files",f);return api("/hr/candidates/upload",{method:"POST",body:form})}
export function original(id,download=false){return BASE+"/documents/"+encodeURIComponent(id)+"/original"+(download?"?download=true":"")}
