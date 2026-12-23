from fastapi import APIRouter,Depends,Request,HTTPException
from ..core.security import get_user,require_role
from ..core.schemas import CareerInput,JDInput,TextInput
from ..services.roles import catalogue,available_roles
from ..intelligence.analysis import ats_check,jd_match,role_recommendations
router=APIRouter(tags=["Career intelligence"])
@router.get("/roles")
def roles(request:Request,user=Depends(get_user)):
    with request.app.state.db.connection() as c:
        return {"domains":[d["name"] for d in c.all("SELECT name FROM domains ORDER BY name")],"roles":available_roles(c,user["id"])}
@router.post("/analysis/career-fit")
def career(payload:CareerInput,request:Request,user=Depends(get_user)):
    require_role(user,"js")
    with request.app.state.db.connection() as c:all_roles=catalogue(c)
    if not set(payload.domains)<={r["domain"] for r in all_roles}:raise HTTPException(422,"Unknown domain.")
    return role_recommendations(payload.text,all_roles,payload.domains)
@router.post("/analysis/ats")
def ats(payload:TextInput,user=Depends(get_user)):
    require_role(user,"js");return ats_check(payload.text)
@router.post("/analysis/jd-match")
def jd(payload:JDInput,request:Request,user=Depends(get_user)):
    require_role(user,"js")
    with request.app.state.db.connection() as c:return jd_match(payload.text,payload.description,catalogue(c))

from ..core.schemas import LearningInput
from ..intelligence.analysis import requirements
from ..services.ai_service import learning_guidance

@router.post("/analysis/learning-guidance")
def learning(payload:LearningInput,request:Request,user=Depends(get_user)):
    require_role(user,"js")
    with request.app.state.db.connection() as c:
        role=c.one("SELECT id,title,skills FROM job_roles WHERE id=?",(payload.role_id,))
    if not role:raise HTTPException(422,"Unknown catalogue role.")
    valid={x.casefold():x for x in requirements(role["skills"])}
    if any(x.strip().casefold() not in valid for x in payload.skills):raise HTTPException(422,"Choose skills from the role catalogue.")
    skills=list(dict.fromkeys(valid[x.strip().casefold()] for x in payload.skills))
    return learning_guidance(role["title"],skills)
