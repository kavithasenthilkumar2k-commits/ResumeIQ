import {state} from "../state.js";
import {get,post,del,uploadFile,patch} from "../services/api.js";
import {esc,head,section,panel,grid,btn,link,fine,notice,table,empty,fileBox,area,select,fieldValue,input,modal,closeModal,chip,badge,date,toast,mini,$} from "../components/ui.js";
import {resumeText} from "./builder.js";

export async function loadSeeker(route){
 if(["js-overview","js-resumes","js-ats","js-match","js-career"].includes(route))state.resumes=await get("/resumes");
 if(route==="js-settings")state.documents=await get("/documents");
 if(route==="js-preferences")state.preferences=await get("/preferences");
 if(["js-overview","js-career","js-preferences","js-match"].includes(route)){let data=await get("/roles");state.roles=data.roles;state.domains=data.domains}
}
function textInput(id,key,label,existing){
 return fileBox("upload-"+key,false)+fine("Upload PDF/DOCX or paste resume text. Verify extracted information before analysis.")+
 '<div class="actions" style="margin:12px 0">'+btn("Use current draft","use-draft","secondary sm",{"data-key":key})+'</div>'+
 (state.resumes.length?select("Or select saved resume","saved-"+key,[{value:"",label:"Select saved resume"},...state.resumes.map(r=>({value:r.id,label:r.title}))],"",'data-change="use-saved" data-key="'+key+'"'):"")+
 area(label,id,existing,'data-input="analysis-text" data-key="'+key+'" placeholder="Upload a resume or paste your experience, skills and projects." style="min-height:165px"')
}
export function overview(){
 const profile=state.user.profile||{};return head("Overview","Manage your resumes and prepare for your next opportunity.",btn("New resume","new-resume","primary"))+
 grid(2,select("Career stage","dash-stage",["Student","Internship seeker","Fresher","Experienced professional","Career switcher"],profile.stage||"Fresher",'data-change="career-stage"')+select("Target field","dash-domain",state.domains,profile.domains?.[0]||"Software / IT",'data-change="target-domain"'))+
 '<section class="hero-job"><div><h2>Build your resume</h2><p>Choose a source format, import an authorised template or edit your resume content and formatting.</p><div class="actions">'+btn("Start from scratch","new-resume","primary")+btn("Browse templates","template-sources","secondary")+'</div></div>'+mini()+'</section>'+
 section("Find job roles that fit your resume",panel('<h3>Explore career fit</h3>'+fine("Choose preferred domains, upload a resume and discover relevant roles.")+link("js-career","Find suitable roles →","primary")))+
 section("Your tools",grid(3,[["ATS Resume Check","Review resume structure and common readability issues.","js-ats"],["Job Description Match","Compare your resume with a target role description.","js-match"],["Skill Gap & Career Fit","Find related roles and skills to develop.","js-career"]].map(([n,d,r])=>panel('<h3>'+n+'</h3>'+fine(d)+link(r,"Open tool →","quiet"))).join("")))+
 section("Recent resumes",state.resumes.length?table(["Resume","Updated","Action"],state.resumes.slice(0,5).map(r=>["<strong>"+esc(r.title)+"</strong>",date(r.updated_at),btn("Edit","edit-resume","secondary sm",{"data-id":r.id})])):empty("No resumes saved yet."),link("js-resumes","View all →","quiet"))
}
export function atsPage(){let result=state.atsResult;return head("ATS Resume Check","Assess text structure, readability and common resume issues.")+'<div class="split">'+panel('<h3>Choose a resume</h3>'+textInput("ats-text","ats","Resume text",state.atsText)+btn("Check resume","run-ats","primary"))+(result?panel('<h3>Basic checklist coverage</h3><div style="font-size:40px;color:var(--green);font-weight:700">'+result.score+'%</div><div class="bar"><span style="width:'+result.score+'%"></span></div>'+result.checks.map(c=>'<p>'+badge(c.met?"Good practice":"Tip",c.met?"good":"neutral")+' <strong>'+esc(c.name)+'</strong><span class="sub">'+esc(c.advice)+'</span></p>').join("")+notice(result.note)):panel('<h3>What this check covers</h3><p>Readable text · Contact information · Standard section headings · Impact-focused content · Concise writing</p>'+notice("Results are a basic checklist, not proof of compatibility with every ATS.")))+'</div>'}
export function jdPage(){let r=state.jdResult;return head("Job Description Match","Compare your resume with a specific job description.")+'<div class="split">'+panel('<h3>Resume & job description</h3>'+textInput("jd-resume","jd","Resume text",state.jdText)+area("Paste job description","jd-description",state.jdDesc,'data-input="jd-description" placeholder="Paste role requirements and responsibilities..."')+btn("Compare with job description","run-jd","primary"))+(r?panel('<h3>Requirement coverage</h3>'+(r.score===null?notice(r.note):'<div style="font-size:40px;color:var(--green);font-weight:700">'+r.score+'%</div><div class="bar"><span style="width:'+r.score+'%"></span></div><strong>Relevant strengths</strong><div>'+r.strengths.map(chip).join("")+'</div><p><strong>Skills to build on</strong></p><div>'+r.skills_to_build.map(chip).join("")+'</div>'+notice(r.note))):panel('<h3>Understand your match</h3>'+fine("The tool compares relevant role-catalogue terms in your job description with evidence in your resume.")+notice("Only add skills you can genuinely demonstrate.")))+'</div>'}
function roleCards(roles){return roles.length?'<div class="stack">'+roles.map(r=>panel('<h3>'+esc(r.title)+'</h3>'+fine(r.domain)+'<p><strong>Relevant strengths</strong></p><div>'+r.strengths.map(chip).join("")+'</div><p><strong>Build on your strengths</strong></p><div>'+r.skills_to_build.map(chip).join("")+'</div>'+btn("Save job preference","save-suggested","secondary sm",{"data-id":r.id})+btn("Practice suggestions","learning-guide","quiet sm",{"data-id":r.id}))).join("")+'</div>':empty("Add more details about coursework, projects, work and skills to explore relevant roles.")}
export function careerPage(){let r=state.careerResult;return head("Skill Gap Analysis & Career Fit","Choose your domains, upload your resume and discover roles worth exploring.")+'<div class="split">'+panel('<h3>1. Which domains interest you?</h3>'+fine("Choose one or more domains.")+'<div class="domain-options">'+state.domains.map(d=>'<label class="choice"><input type="checkbox" data-change="career-domain" value="'+esc(d)+'" '+(state.careerDomains.has(d)?"checked":"")+'> <span>'+esc(d)+'</span></label>').join("")+'</div>')+panel('<h3>2. Upload your resume</h3>'+textInput("career-text","career","Resume text",state.careerText)+btn("Find suitable job roles →","run-career","primary"))+'</div>'+(r?section("Suggested roles in your preferred domains",roleCards(r.suggested))+(r.related.length?section("Other roles worth exploring",roleCards(r.related)):"")+fine(r.note):"")}
function rolesFor(domain){return state.roles.filter(x=>x.type==="Catalogue role"&&x.domain===domain)}
export function preferencesPage(){return head("Job Preferences","Save the roles and domains you want to explore.",btn("+ Add job preference","add-preference","primary"))+(state.preferences.length?table(["Job role","Domain","Location","Employment type","Action"],state.preferences.map(p=>["<strong>"+esc(p.title)+"</strong>",esc(p.domain),esc(p.location),esc(p.employment_type),btn("Remove","remove-preference","secondary sm danger",{"data-id":p.id})])):empty("No job preferences yet. Add a role or save a career suggestion."))+section("Explore more opportunities",link("js-career","Find suitable roles →","secondary"))}
const keyName=key=>key+"Text";
function setText(key,text){state[keyName(key)]=text;state[key+"Result"]=null}
async function uploadTo(key,file,ctx){if(!file)return;toast("Extracting resume text…");const doc=await uploadFile(file);setText(key,doc.extracted_text);toast(doc.extraction_note);ctx.draw()}
function contentText(r){let c=r.content;return [c.name,c.title,c.email,c.phone,c.location,c.links,...c.sections.filter(s=>s.visible).map(s=>s.title+"\n"+s.text)].join("\n")}
export const seekerActions={
 "use-draft":(el,ctx)=>{setText(el.dataset.key,resumeText());ctx.draw()},
 "run-ats":async(el,ctx)=>{state.atsResult=await post("/analysis/ats",{text:state.atsText});ctx.draw()},
 "run-jd":async(el,ctx)=>{state.jdResult=await post("/analysis/jd-match",{text:state.jdText,description:state.jdDesc});ctx.draw()},
 "run-career":async(el,ctx)=>{if(!state.careerDomains.size)throw Error("Select at least one preferred domain.");if(!state.careerText.trim())throw Error("Upload or paste your resume text.");state.careerResult=await post("/analysis/career-fit",{text:state.careerText,domains:[...state.careerDomains]});ctx.draw()},
 "learning-guide":async el=>{let r=[...(state.careerResult?.suggested||[]),...(state.careerResult?.related||[])].find(x=>String(x.id)===el.dataset.id);if(!r)return;if(!confirm("Generate learning suggestions? Only the catalogue role and selected skill names may be sent to a configured AI provider. Your resume and personal details are not sent."))return;let guide=await post("/analysis/learning-guidance",{role_id:r.id,skills:r.skills_to_build.slice(0,4)});modal("Practice suggestions · "+r.title,fine(guide.source)+'<p style="white-space:pre-line">'+esc(guide.text)+'</p>')},
 "save-suggested":async el=>{await post("/preferences",{role_id:Number(el.dataset.id),location:"Any location",employment_type:"Any"});toast("Job preference saved.")},
 "add-preference":()=>{let domain=state.domains.includes("Software / IT")?"Software / IT":state.domains[0];modal("Add job preference",select("Domain","pref-domain",state.domains,domain,'data-change="pref-domain"')+select("Role","pref-role",rolesFor(domain).map(r=>({value:r.id,label:r.title})))+input("Preferred location","pref-location","Any location")+select("Employment type","pref-type",["Any","Full-time","Internship","Part-time","Contract"],"Any")+btn("Add preference","save-preference","primary"))},
 "save-preference":async(el,ctx)=>{await post("/preferences",{role_id:Number(fieldValue("pref-role")),location:fieldValue("pref-location")||"Any location",employment_type:fieldValue("pref-type")});state.preferences=await get("/preferences");closeModal();ctx.draw();toast("Preference added.")},
 "remove-preference":async(el,ctx)=>{await del("/preferences/"+el.dataset.id);state.preferences=await get("/preferences");ctx.draw();toast("Preference removed.")}
};
export const seekerInputs={
 "analysis-text":el=>setText(el.dataset.key,el.value),
 "jd-description":el=>{state.jdDesc=el.value;state.jdResult=null}
};
export const seekerChanges={
 "upload-ats":(el,ctx)=>uploadTo("ats",el.files[0],ctx),"upload-jd":(el,ctx)=>uploadTo("jd",el.files[0],ctx),"upload-career":(el,ctx)=>uploadTo("career",el.files[0],ctx),
 "use-saved":async(el,ctx)=>{if(!el.value)return;let data=await get("/resumes/"+el.value);setText(el.dataset.key,contentText(data));ctx.draw()},
 "career-domain":(el,ctx)=>{if(el.checked)state.careerDomains.add(el.value);else state.careerDomains.delete(el.value);state.careerResult=null;ctx.draw()},
 "pref-domain":el=>{$("#pref-role").innerHTML=rolesFor(el.value).map(r=>'<option value="'+r.id+'">'+esc(r.title)+'</option>').join("")},
 "career-stage":async(el)=>{state.user=await patch("/auth/me",{name:state.user.name,profile:{...state.user.profile,stage:el.value}})},
 "target-domain":async(el)=>{state.user=await patch("/auth/me",{name:state.user.name,profile:{...state.user.profile,domains:[el.value]}});state.careerDomains.add(el.value)}
};
