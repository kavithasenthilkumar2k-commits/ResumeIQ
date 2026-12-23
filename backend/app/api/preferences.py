from fastapi import APIRouter,Depends,Request,HTTPException
from ..core.security import get_user,require_role,uid,now
from ..core.schemas import Preference
router=APIRouter(prefix="/preferences",tags=["Job preferences"])
@router.get("")
def list_preferences(request:Request,user=Depends(get_user)):
    require_role(user,"js")
    with request.app.state.db.connection() as c:return c.all("SELECT p.*,r.title,r.domain FROM preferences p JOIN job_roles r ON r.id=p.role_id WHERE owner_id=? ORDER BY created_at DESC",(user["id"],))
@router.post("",status_code=201)
def add(payload:Preference,request:Request,user=Depends(get_user)):
    require_role(user,"js");id=uid()
    with request.app.state.db.connection() as c:
        role=c.one("SELECT id FROM job_roles WHERE id=?",(payload.role_id,))
        if not role:raise HTTPException(422,"Unknown job role.")
        c.execute("INSERT INTO preferences VALUES(?,?,?,?,?,?)",(id,user["id"],payload.role_id,payload.location,payload.employment_type,now()))
    return {"id":id}
@router.delete("/{id}")
def delete(id:str,request:Request,user=Depends(get_user)):
    require_role(user,"js")
    with request.app.state.db.connection() as c:
        if c.execute("DELETE FROM preferences WHERE id=? AND owner_id=?",(id,user["id"])).rowcount!=1:raise HTTPException(404,"Preference not found.")
    return {"ok":True}
