export const $=s=>document.querySelector(s);
export const esc=s=>String(s??"").replace(/[&<>"']/g,ch=>({"&":"&amp;","<":"&lt;",">":"&gt;",'"':"&quot;","'":"&#39;"}[ch]));
export const btn=(label,action,cls="primary",attrs={})=>'<button type="button" class="'+esc(cls)+'" data-action="'+esc(action)+'" '+Object.entries(attrs).map(([k,v])=>k==="disabled"?(v?"disabled":""):k.startsWith("data-")?k+'="'+esc(v)+'"':"").join(" ")+'>'+esc(label)+'</button>';
export const link=(route,label,cls="secondary")=>'<a href="#'+esc(route)+'" class="btn '+esc(cls)+'">'+esc(label)+'</a>';
export const head=(title,desc="",actions="")=>'<div class="pagehead"><div><h1>'+esc(title)+'</h1><p>'+esc(desc)+'</p></div><div class="actions">'+actions+'</div></div>';
export const panel=(body,cls="")=>'<section class="panel '+cls+'">'+body+'</section>';
export const section=(title,body,action="")=>'<section class="section"><div class="section-head"><h2>'+esc(title)+'</h2>'+action+'</div>'+body+'</section>';
export const fine=t=>'<p class="fine">'+esc(t)+'</p>';
export const notice=t=>'<div class="notice">'+esc(t)+'</div>';
export const error=t=>'<div class="error-box" role="alert">'+esc(t)+'</div>';
export const badge=(t,cls="neutral")=>'<span class="badge '+esc(cls)+'">'+esc(t)+'</span>';
export const chip=s=>'<span class="chip">'+esc(s)+'</span>';
export const stat=(label,n,sub="")=>panel('<span>'+esc(label)+'</span><strong>'+esc(n)+'</strong>'+(sub?'<div class="fine">'+esc(sub)+'</div>':""),"stat");
export const grid=(n,...children)=>'<div class="grid'+n+'">'+children.join("")+'</div>';
export const empty=t=>'<div class="empty-example">'+esc(t)+'</div>';
export const input=(label,name,value="",type="text",extra="")=>'<div class="field"><label class="label" for="'+esc(name)+'">'+esc(label)+'</label><input id="'+esc(name)+'" name="'+esc(name)+'" type="'+esc(type)+'" value="'+esc(value)+'" '+extra+'></div>';
export const area=(label,name,value="",extra="")=>'<div class="field"><label class="label" for="'+esc(name)+'">'+esc(label)+'</label><textarea id="'+esc(name)+'" name="'+esc(name)+'" '+extra+'>'+esc(value)+'</textarea></div>';
export function select(label,name,options,current="",extra=""){return '<div class="field"><label class="label" for="'+esc(name)+'">'+esc(label)+'</label><select id="'+esc(name)+'" name="'+esc(name)+'" '+extra+'>'+options.map(o=>typeof o==="string"?{value:o,label:o}:o).map(o=>'<option value="'+esc(o.value)+'" '+(String(o.value)===String(current)?"selected":"")+'>'+esc(o.label)+'</option>').join("")+'</select></div>'}
export const table=(headers,rows)=>'<div class="table-wrap"><table><thead><tr>'+headers.map(h=>'<th>'+esc(h)+'</th>').join("")+'</tr></thead><tbody>'+rows.map(row=>'<tr>'+row.map(v=>'<td>'+v+'</td>').join("")+'</tr>').join("")+'</tbody></table></div>';
export const fileBox=(id,multiple=false,accept=".pdf,.docx",label="Choose resume file")=>'<label class="upload"><div><strong>'+esc(label)+'</strong><span class="fine">PDF or Word document</span><br><input type="file" id="'+esc(id)+'" data-change="'+esc(id)+'" accept="'+esc(accept)+'" '+(multiple?"multiple":"")+'></div></label>';
export const fieldValue=id=>$("#"+id)?.value??"";
export const checked=id=>!!$("#"+id)?.checked;
export const date=s=>s?new Date(s).toLocaleDateString("en-IN"):"—";
export function modal(title,body,wide=false){$("#overlay").innerHTML='<div class="modal" data-action="outside-modal"><div class="modal-inner '+(wide?"review-modal":"")+'" role="dialog" aria-modal="true" aria-label="'+esc(title)+'"><div class="modal-head"><h2>'+esc(title)+'</h2>'+btn("×","close-modal","modal-close")+'</div><div id="modal-error"></div>'+body+'</div></div>'}
export function closeModal(){$("#overlay").innerHTML=""}
let timer;
export function toast(message){let node=$("#toast");node.textContent=message;node.classList.remove("hidden");clearTimeout(timer);timer=setTimeout(()=>node.classList.add("hidden"),3500)}
export function displayError(message){const n=$("#modal-error")||$("#global-error");if(n)n.innerHTML=error(message);else toast(message)}
export function form(id,body,label){return '<form data-form="'+esc(id)+'">'+body+'<button class="primary" type="submit">'+esc(label)+'</button></form>'}
export function mini(){return '<div class="miniresume"><b>YOUR NAME</b><div>Target role</div><div class="sectionline">PROFILE</div><div class="line"></div><div class="line" style="width:80%"></div><div class="sectionline">EDUCATION</div><div class="line"></div><div class="sectionline">PROJECTS</div><div class="line"></div><div class="line"></div><div class="sectionline">SKILLS</div><div class="line"></div></div>'}
export function safeId(){return globalThis.crypto?.randomUUID?.()??String(Date.now())+Math.random().toString(16)}
