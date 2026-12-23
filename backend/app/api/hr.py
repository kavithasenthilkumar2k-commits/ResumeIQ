import json,csv,io,asyncio
from fastapi import APIRouter,Depends,Request,UploadFile,File,HTTPException
from fastapi.responses import Response
from ..core.security import get_user,require_role,uid,now
from ..core.schemas import Opening,ScreeningInput,ShortlistInput,CandidateUpdate,AIPrompt
from ..services.roles import available_roles,role_map,resolve_roles
from ..services.ai_service import generate_job_description
from ..storage.files import receive_document
from ..intelligence.analysis import requirements,role_evidence
router=APIRouter(prefix="/hr",tags=["Recruiter workspace"])
def candidate(conn,id,owner):
    row=conn.one("SELECT c.*,d.original_name,d.mime,d.byte_size,d.extracted_text,d.extraction_note FROM candidates c JOIN documents d ON d.id=c.document_id WHERE c.id=? AND c.owner_id=?",(id,owner))
    if not row:raise HTTPException(404,"Candidate not found.")
    row["text"]=row["reviewed_text"] if row["reviewed_text"] is not None else row["extracted_text"]
    row["shortlist_keys"]=[x["role_key"] for x in conn.all("SELECT role_key FROM candidate_shortlists WHERE candidate_id=? ORDER BY role_key",(id,))]
    return row
def candidate_list(conn,owner):
    return [candidate(conn,r["id"],owner) for r in conn.all("SELECT id FROM candidates WHERE owner_id=? ORDER BY created_at DESC",(owner,))]
def opening_public(row):
    row["requirements"]=requirements(row["requirements"])
    return row
@router.get("/openings")
def openings(request:Request,user=Depends(get_user)):
    require_role(user,"hr")
    with request.app.state.db.connection() as c:return [opening_public(r) for r in c.all("SELECT * FROM job_openings WHERE owner_id=? ORDER BY created_at DESC",(user["id"],))]
@router.post("/openings",status_code=201)
def add_opening(payload:Opening,request:Request,user=Depends(get_user)):
    require_role(user,"hr");req=requirements(payload.requirements)
    if not payload.title.strip() or not req:raise HTTPException(422,"Enter a title and at least one requirement.")
    id=uid()
    with request.app.state.db.connection() as c:
        c.execute("INSERT INTO job_openings VALUES(?,?,?,?,?,?,?,?,?)",(id,user["id"],payload.title.strip(),payload.employment_type,payload.location,payload.experience,", ".join(req),payload.description,now()))
    return {"id":id}
@router.put("/openings/{id}")
def edit_opening(id:str,payload:Opening,request:Request,user=Depends(get_user)):
    require_role(user,"hr");req=requirements(payload.requirements)
    if not payload.title.strip() or not req:raise HTTPException(422,"Enter a title and at least one requirement.")
    with request.app.state.db.connection() as c:
        if c.execute("UPDATE job_openings SET title=?,employment_type=?,location=?,experience=?,requirements=?,description=? WHERE id=? AND owner_id=?",(payload.title.strip(),payload.employment_type,payload.location,payload.experience,", ".join(req),payload.description,id,user["id"])).rowcount!=1:raise HTTPException(404,"Opening not found.")
    return {"id":id}
@router.delete("/openings/{id}")
def delete_opening(id:str,request:Request,user=Depends(get_user)):
    require_role(user,"hr")
    with request.app.state.db.connection() as c:
        if c.execute("DELETE FROM job_openings WHERE id=? AND owner_id=?",(id,user["id"])).rowcount!=1:raise HTTPException(404,"Opening not found.")
        c.execute("DELETE FROM candidate_shortlists WHERE role_key=? AND candidate_id IN (SELECT id FROM candidates WHERE owner_id=?)",("job:"+id,user["id"]))
    return {"ok":True}
@router.post("/job-description")
def create_description(payload:AIPrompt,user=Depends(get_user)):
    require_role(user,"hr")
    try:return generate_job_description(payload.role,requirements(payload.requirements))
    except Exception as e:raise HTTPException(502,"JD generation provider unavailable. You can enter the description manually.") from e
@router.post("/candidates/upload",status_code=201)
async def upload_candidates(request:Request,files:list[UploadFile]=File(...),user=Depends(get_user)):
    require_role(user,"hr")
    if not 1<=len(files)<=25:raise HTTPException(422,"Upload 1–25 resumes per batch.")
    async def receive_one(f):
        try:
            doc=await receive_document(f,request,user);id=uid();name=doc["original_name"].rsplit(".",1)[0].replace("_"," ").replace("-"," ")[:160]
            with request.app.state.db.connection() as c:
                c.execute("INSERT INTO candidates(id,owner_id,document_id,name,reviewed_text,created_at) VALUES(?,?,?,?,?,?)",(id,user["id"],doc["id"],name,None,now()))
                return candidate(c,id,user["id"]),None
        except HTTPException as e:return None,{"file":f.filename,"error":e.detail}
    # Parser/scan concurrency is globally capped by extract_slots; preserve upload order.
    pairs=await asyncio.gather(*(receive_one(f) for f in files))
    return {"candidates":[item for item,error in pairs if item is not None],"errors":[error for item,error in pairs if error is not None]}
@router.get("/candidates")
def list_candidates(request:Request,user=Depends(get_user)):
    require_role(user,"hr")
    with request.app.state.db.connection() as c:return candidate_list(c,user["id"])
@router.get("/candidates/{id}")
def get_candidate(id:str,request:Request,user=Depends(get_user)):
    require_role(user,"hr")
    with request.app.state.db.connection() as c:return candidate(c,id,user["id"])
@router.patch("/candidates/{id}")
def update_candidate(id:str,payload:CandidateUpdate,request:Request,user=Depends(get_user)):
    require_role(user,"hr")
    if not payload.name.strip():raise HTTPException(422,"Enter a candidate name.")
    with request.app.state.db.connection() as c:
        candidate(c,id,user["id"]);c.execute("UPDATE candidates SET name=?,reviewed_text=? WHERE id=? AND owner_id=?",(payload.name.strip(),payload.text,id,user["id"]))
        return candidate(c,id,user["id"])
@router.put("/candidates/{id}/shortlist")
def shortlist(id:str,payload:ShortlistInput,request:Request,user=Depends(get_user)):
    require_role(user,"hr")
    with request.app.state.db.connection() as c:
        candidate(c,id,user["id"]);valid=role_map(c,user["id"]);keys=set(payload.role_keys)
        if not keys<=set(valid):raise HTTPException(422,"Invalid shortlist role.")
        c.execute("DELETE FROM candidate_shortlists WHERE candidate_id=?",(id,))
        for key in keys:c.execute("INSERT INTO candidate_shortlists VALUES(?,?,?)",(id,key,now()))
        return candidate(c,id,user["id"])
@router.post("/screening")
def screen(payload:ScreeningInput,request:Request,user=Depends(get_user)):
    require_role(user,"hr")
    with request.app.state.db.connection() as c:
        roles=resolve_roles(c,user["id"],payload.roles);ids=list(dict.fromkeys(payload.candidate_ids))
        people=[candidate(c,id,user["id"]) for id in ids]
        results=[{"id":person["id"],"name":person["name"],"file":person["original_name"],"matches":[{"key":role["key"],"title":role["title"],**role_evidence(person["text"],role["requirements"])} for role in roles]} for person in people]
        id=uid();result={"id":id,"roles":roles,"candidates":results,"note":"Illustrative requirement coverage only. HR must review evidence and decide manually."}
        c.execute("INSERT INTO screening_sessions VALUES(?,?,?,?,?)",(id,user["id"],payload.model_dump_json(),json.dumps(result),now()))
        return result
@router.get("/screening")
def list_screening(request:Request,user=Depends(get_user)):
    require_role(user,"hr")
    with request.app.state.db.connection() as c:return [{"id":row["id"],"created_at":row["created_at"],"result":json.loads(row["result_json"])} for row in c.all("SELECT id,created_at,result_json FROM screening_sessions WHERE owner_id=? ORDER BY created_at DESC LIMIT 20",(user["id"],))]
@router.get("/reports")
def report(request:Request,user=Depends(get_user)):
    require_role(user,"hr")
    with request.app.state.db.connection() as c:
        people=candidate_list(c,user["id"]);roles=role_map(c,user["id"])
        return {"received":len(people),"shortlisted":sum(bool(p["shortlist_keys"]) for p in people),"roles":[{"key":key,"title":r["title"],"count":sum(key in p["shortlist_keys"] for p in people)} for key,r in roles.items() if any(key in p["shortlist_keys"] for p in people)],"candidates":[{"id":p["id"],"name":p["name"],"file":p["original_name"],"roles":[roles[k]["title"] for k in p["shortlist_keys"] if k in roles]} for p in people]}
def csv_cell(value):
    value=str(value)
    return "'"+value if value.lstrip().startswith(("=","+","-","@")) else value
@router.get("/reports.csv")
def csv_report(request:Request,user=Depends(get_user)):
    data=report(request,user);out=io.StringIO();writer=csv.writer(out);writer.writerow(["Candidate","Original file","Shortlisted roles"])
    for r in data["candidates"]:writer.writerow([csv_cell(r["name"]),csv_cell(r["file"]),csv_cell("; ".join(r["roles"]))])
    return Response(out.getvalue(),media_type="text/csv",headers={"Content-Disposition":'attachment; filename="ResumeIQ_candidate_report.csv"',"Cache-Control":"no-store"})

from ..storage.files import unlink_private
@router.delete("/candidates/{id}")
def delete_candidate(id:str,request:Request,user=Depends(get_user)):
    require_role(user,"hr")
    with request.app.state.db.connection() as c:
        row=candidate(c,id,user["id"])
        doc=c.one("SELECT storage_name FROM documents WHERE id=? AND owner_id=?",(row["document_id"],user["id"]))
        # Clear comparison records containing this candidate's copied evidence.
        for session in c.all("SELECT id,request_json FROM screening_sessions WHERE owner_id=?",(user["id"],)):
            if id in json.loads(session["request_json"]).get("candidate_ids",[]):
                c.execute("DELETE FROM screening_sessions WHERE id=? AND owner_id=?",(session["id"],user["id"]))
        c.execute("DELETE FROM candidates WHERE id=? AND owner_id=?",(id,user["id"]))
        c.execute("DELETE FROM documents WHERE id=? AND owner_id=?",(row["document_id"],user["id"]))
    if doc:unlink_private(request.app.state.settings,doc["storage_name"])
    return {"ok":True}
