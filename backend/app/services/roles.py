from fastapi import HTTPException
from ..intelligence.analysis import requirements
def catalogue(conn):return conn.all("SELECT id,title,domain,skills FROM job_roles ORDER BY id")
def available_roles(conn,owner):
    roles=[{"key":"role:"+str(r["id"]),"title":r["title"],"domain":r["domain"],"requirements":requirements(r["skills"]),"type":"Catalogue role","id":r["id"]} for r in catalogue(conn)]
    roles.extend({"key":"job:"+r["id"],"title":r["title"],"domain":"Custom job openings","requirements":requirements(r["requirements"]),"type":"Job opening","id":r["id"]} for r in conn.all("SELECT * FROM job_openings WHERE owner_id=? ORDER BY created_at",(owner,)))
    return roles
def role_map(conn,owner):return {r["key"]:r for r in available_roles(conn,owner)}
def resolve_roles(conn,owner,choices):
    valid=role_map(conn,owner);result=[];seen=set()
    for choice in choices:
        key=choice.key
        if key in seen:continue
        if key not in valid:raise HTTPException(422,"Invalid or unavailable job role.")
        r=dict(valid[key])
        if choice.requirements is not None:r["requirements"]=requirements(choice.requirements)
        if not r["requirements"]:raise HTTPException(422,"Each selected role needs at least one requirement.")
        result.append(r);seen.add(key)
    if not result:raise HTTPException(422,"Select at least one job role.")
    return result
