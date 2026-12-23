import {state,resetWorkspace} from "./state.js";
import {get,ApiError} from "./services/api.js";
import {$,error,displayError,closeModal,toast} from "./components/ui.js";
import {welcome,authPage,settings,shell,commonActions,commonForms} from "./pages/common.js";
import {overview,atsPage,jdPage,careerPage,preferencesPage,loadSeeker,seekerActions,seekerInputs,seekerChanges} from "./pages/seeker.js";
import {builderPage,resumesPage,builderActions,builderInputs,builderChanges} from "./pages/builder.js";
import {hrOverview,openingsPage,jdBuilder,screeningPage,pipelinePage,reportsPage,loadHR,hrActions,hrInputs,hrChanges} from "./pages/hr.js";

const pages={
 "js-overview":overview,"js-builder":builderPage,"js-resumes":resumesPage,"js-ats":atsPage,"js-match":jdPage,"js-career":careerPage,"js-preferences":preferencesPage,"js-settings":settings,
 "hr-overview":hrOverview,"hr-jobs":openingsPage,"hr-jd":jdBuilder,"hr-screen":screeningPage,"hr-pipeline":pipelinePage,"hr-reports":reportsPage,"hr-settings":settings
};
const publicRoutes=new Set(["welcome","login","register","forgot","reset-password"]);
const route=()=>location.hash.slice(1).split("?")[0]||"welcome";
let active="welcome",requestId=0;
export const ctx={route,go:r=>{if(route()===r)draw();else location.hash=r},draw};
function draw(){
 let r=route();
 if(!publicRoutes.has(r)&&!pages[r]){location.hash="welcome";return}
 if(pages[r]&&(!state.user||!r.startsWith(state.user.role+"-"))){location.hash=state.user?state.user.role+"-overview":"login";return}
 active=r;
 try{$("#app").innerHTML=r==="welcome"?welcome():publicRoutes.has(r)?authPage(r):shell(r,pages[r]())}catch(e){$("#app").innerHTML=error(e.message)}
 document.title="ResumeIQ — "+r.replace(/^(js|hr)-/,"").replaceAll("-"," ");
}
async function navigate(){
 let r=route(),id=++requestId;closeModal();
 if(pages[r]&&(!state.user||!r.startsWith(state.user.role+"-"))){if(!state.user)state.chosenRole=r.startsWith("hr-")?"hr":"js";ctx.go(state.user?state.user.role+"-overview":"login");return}
 if(r.startsWith("js-")){$("#app").innerHTML='<main class="main"><p>Loading…</p></main>';try{await loadSeeker(r)}catch(e){if(id===requestId)handleError(e);return}}
 if(r.startsWith("hr-")){$("#app").innerHTML='<main class="main"><p>Loading…</p></main>';try{await loadHR(r)}catch(e){if(id===requestId)handleError(e);return}}
 if(id!==requestId)return;draw();window.scrollTo(0,0);const nav=$(".sidebar nav"),item=$(".nav-link.active");if(nav&&item&&nav.scrollWidth>nav.clientWidth){nav.scrollLeft=Math.max(0,item.offsetLeft-nav.offsetLeft-(nav.clientWidth-item.offsetWidth)/2)}
}
function handleError(e){if(e instanceof ApiError&&e.status===401&&!publicRoutes.has(route())){state.user=null;resetWorkspace();location.hash="login";return}if(!$("#global-error")&&!$("#modal-error")){draw()}displayError(e.message||"An unexpected error occurred.")}
const actions={...commonActions,...builderActions,...seekerActions,...hrActions,"close-modal":()=>closeModal(),"outside-modal":(el,event)=>{if(event.target===el)closeModal()}};
const changes={...builderChanges,...seekerChanges,...hrChanges};
const inputs={...builderInputs,...seekerInputs,...hrInputs};
let pending=false;
async function invoke(fn,...args){if(pending)return;pending=true;document.body.setAttribute("aria-busy","true");try{await fn(...args)}catch(e){handleError(e)}finally{pending=false;document.body.removeAttribute("aria-busy")}}
document.addEventListener("click",event=>{let el=event.target.closest("[data-action]");if(!el||el.disabled)return;let code=el.dataset.action;if(code==="outside-modal"){if(event.target===el)closeModal();return}let fn=actions[code];if(fn){event.preventDefault();invoke(fn,el,ctx)}});
document.addEventListener("submit",event=>{let form=event.target.closest("[data-form]");if(!form)return;event.preventDefault();let fn=commonForms[form.dataset.form];if(fn)invoke(fn,ctx)});
document.addEventListener("change",event=>{let fn=changes[event.target.dataset.change];if(fn)invoke(fn,event.target,ctx)});
document.addEventListener("input",event=>{let fn=inputs[event.target.dataset.input];if(fn){try{fn(event.target,ctx)}catch(e){handleError(e)}}});
window.addEventListener("hashchange",navigate);
window.addEventListener("keydown",e=>{if(e.key==="Escape")closeModal()});
window.addEventListener("beforeunload",event=>{if(state.builderDirty){event.preventDefault();event.returnValue=""}});
try{state.user=await get("/auth/me")}catch(e){if(!(e instanceof ApiError&&e.status===401))toast(e.message)}
if(!location.hash)location.hash="welcome";
await navigate();
