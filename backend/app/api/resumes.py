import json,re
from fastapi import APIRouter,Request,Depends,HTTPException
from fastapi.responses import Response
from ..core.security import get_user,require_role,uid,now
from ..core.schemas import ResumePayload
from ..storage.files import owner_document
from ..exports.resume_export import pdf_resume,docx_resume
router=APIRouter(prefix="/resumes",tags=["Editable resumes"])
def get_resume(c,id,owner):
    row=c.one("SELECT * FROM resumes WHERE id=? AND owner_id=?",(id,owner))
    if not row:raise HTTPException(404,"Resume not found.")
    row["content"]=json.loads(row.pop("content_json"));row["formatting"]=json.loads(row.pop("format_json"));return row
def validate_payload(c,payload,owner):
    if not payload.title.strip():raise HTTPException(422,"Resume title is required.")
    ids=[s.id for s in payload.content.sections]
    if len(ids)!=len(set(ids)):raise HTTPException(422,"Resume sections must have unique IDs.")
    if payload.document_id:owner_document(c,payload.document_id,owner)
@router.get("")
def list_resumes(request:Request,user=Depends(get_user)):
    require_role(user,"js")
    with request.app.state.db.connection() as c:return c.all("SELECT id,title,created_at,updated_at FROM resumes WHERE owner_id=? ORDER BY updated_at DESC",(user["id"],))
@router.get("/{id}")
def read_resume(id:str,request:Request,user=Depends(get_user)):
    require_role(user,"js")
    with request.app.state.db.connection() as c:return get_resume(c,id,user["id"])
@router.post("",status_code=201)
def create(payload:ResumePayload,request:Request,user=Depends(get_user)):
    require_role(user,"js");id=uid();stamp=now()
    with request.app.state.db.connection() as c:
        validate_payload(c,payload,user["id"]);c.execute("INSERT INTO resumes VALUES(?,?,?,?,?,?,?,?)",(id,user["id"],payload.title,payload.content.model_dump_json(),payload.formatting.model_dump_json(),payload.document_id,stamp,stamp))
        return get_resume(c,id,user["id"])
@router.put("/{id}")
def update(id:str,payload:ResumePayload,request:Request,user=Depends(get_user)):
    require_role(user,"js")
    with request.app.state.db.connection() as c:
        get_resume(c,id,user["id"]);validate_payload(c,payload,user["id"])
        c.execute("UPDATE resumes SET title=?,content_json=?,format_json=?,document_id=?,updated_at=? WHERE id=? AND owner_id=?",(payload.title,payload.content.model_dump_json(),payload.formatting.model_dump_json(),payload.document_id,now(),id,user["id"]))
        return get_resume(c,id,user["id"])
@router.post("/{id}/duplicate",status_code=201)
def duplicate(id:str,request:Request,user=Depends(get_user)):
    require_role(user,"js")
    with request.app.state.db.connection() as c:
        old=get_resume(c,id,user["id"]);new=uid();stamp=now()
        c.execute("INSERT INTO resumes VALUES(?,?,?,?,?,?,?,?)",(new,user["id"],(old["title"]+" (copy)")[:180],json.dumps(old["content"]),json.dumps(old["formatting"]),old["document_id"],stamp,stamp))
        return get_resume(c,new,user["id"])
@router.delete("/{id}")
def delete(id:str,request:Request,user=Depends(get_user)):
    require_role(user,"js")
    with request.app.state.db.connection() as c:
        if c.execute("DELETE FROM resumes WHERE id=? AND owner_id=?",(id,user["id"])).rowcount!=1:raise HTTPException(404,"Resume not found.")
    return {"ok":True}
@router.post("/export/{kind}")
def export(kind:str,payload:ResumePayload,user=Depends(get_user)):
    require_role(user,"js")
    if kind not in ("pdf","docx"):raise HTTPException(422,"Select PDF or DOCX.")
    data=pdf_resume(payload) if kind=="pdf" else docx_resume(payload)
    name=re.sub(r"[^A-Za-z0-9_-]+","_",payload.title)[:90] or "Resume"
    mime="application/pdf" if kind=="pdf" else "application/vnd.openxmlformats-officedocument.wordprocessingml.document"
    return Response(data,media_type=mime,headers={"Content-Disposition":f'attachment; filename="{name}.{kind}"',"Cache-Control":"no-store"})
