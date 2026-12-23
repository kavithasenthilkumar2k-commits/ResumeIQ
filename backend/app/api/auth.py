import json,logging
from fastapi import APIRouter, Depends, HTTPException, Request, Response
from ..core.schemas import Register,Login,Profile,EmailRequest,ResetRequest
from ..core.security import *
from ..services.authentication import create_session,mail_enabled,send_reset
router=APIRouter(prefix="/auth",tags=["Authentication"])
def cookie(response,raw,settings):
    response.set_cookie(COOKIE,raw,max_age=settings.session_hours*3600,httponly=True,secure=settings.cookie_secure,samesite="strict",path="/")
@router.post("/register",status_code=201)
def register(payload:Register,request:Request,response:Response):
    email=validate_email(payload.email);validate_password(payload.password)
    if not payload.name.strip(): raise HTTPException(422,"Enter your name.")
    user={"id":uid(),"email":email,"name":payload.name.strip(),"role":payload.role,"profile_json":"{}"}
    with request.app.state.db.connection() as c:
        if c.execute("INSERT INTO users(id,email,password_hash,role,name,profile_json,created_at) VALUES(?,?,?,?,?,?,?) ON CONFLICT(email) DO NOTHING",(user["id"],email,hash_password(payload.password),payload.role,user["name"],"{}",now())).rowcount!=1:raise HTTPException(409,"An account already exists for that email.")
        raw=create_session(c,user["id"],request.app.state.settings.session_hours)
    cookie(response,raw,request.app.state.settings)
    return public_user(user)
@router.post("/login")
def login(payload:Login,request:Request,response:Response):
    email=validate_email(payload.email)
    with request.app.state.db.connection() as c:
        user=c.one("SELECT * FROM users WHERE email=?",(email,))
        if not user or user["role"]!=payload.role or not verify_password(payload.password,user["password_hash"]): raise HTTPException(401,"Invalid credentials or workspace.")
        old=request.cookies.get(COOKIE)
        if old:c.execute("DELETE FROM sessions WHERE token_hash=?",(fingerprint(old),))
        raw=create_session(c,user["id"],request.app.state.settings.session_hours)
    cookie(response,raw,request.app.state.settings)
    return public_user(user)
@router.post("/logout")
def logout(request:Request,response:Response):
    raw=request.cookies.get(COOKIE)
    if raw:
        with request.app.state.db.connection() as c:c.execute("DELETE FROM sessions WHERE token_hash=?",(fingerprint(raw),))
    response.delete_cookie(COOKIE,path="/",secure=request.app.state.settings.cookie_secure,samesite="strict",httponly=True)
    return {"ok":True}
@router.get("/me")
def me(user=Depends(get_user)): return public_user(user)
@router.patch("/me")
def update_profile(payload:Profile,request:Request,user=Depends(get_user)):
    if not payload.name.strip(): raise HTTPException(422,"Enter your name.")
    allowed={"stage","domains","location","company","designation"}
    profile={k:v for k,v in payload.profile.items() if k in allowed and (isinstance(v,str) and len(v)<=200 or isinstance(v,list) and len(v)<=20 and all(isinstance(x,str) and len(x)<=100 for x in v))}
    user["name"]=payload.name.strip();user["profile_json"]=json.dumps(profile)
    with request.app.state.db.connection() as c:c.execute("UPDATE users SET name=?,profile_json=? WHERE id=?",(user["name"],user["profile_json"],user["id"]))
    return public_user(user)
@router.post("/forgot-password")
def forgot(payload:EmailRequest,request:Request):
    if not mail_enabled(): raise HTTPException(503,"Password recovery email is not configured. Contact the administrator.")
    email=validate_email(payload.email)
    with request.app.state.db.connection() as c:
        user=c.one("SELECT id FROM users WHERE email=?",(email,))
        if user:
            raw=token();c.execute("DELETE FROM password_resets WHERE user_id=?",(user["id"],))
            c.execute("INSERT INTO password_resets VALUES(?,?,?)",(fingerprint(raw),user["id"],expires(.5)))
        else:raw=None
    if raw:
        try:send_reset(email,raw,request.app.state.settings.origin)
        except Exception:
            # Generic response to avoid account enumeration; actual mail must be monitored in deployment.
            logging.getLogger("resumeiq").error("Password reset email delivery failed.")
    return {"message":"If the email is registered, a reset link will be sent."}
@router.post("/reset-password")
def reset(payload:ResetRequest,request:Request):
    validate_password(payload.password)
    with request.app.state.db.connection() as c:
        row=c.one("SELECT user_id FROM password_resets WHERE token_hash=? AND expires_at>?",(fingerprint(payload.token),now()))
        if not row:raise HTTPException(400,"Invalid or expired reset link.")
        c.execute("UPDATE users SET password_hash=? WHERE id=?",(hash_password(payload.password),row["user_id"]))
        c.execute("DELETE FROM password_resets WHERE user_id=?",(row["user_id"],));c.execute("DELETE FROM sessions WHERE user_id=?",(row["user_id"],))
    return {"ok":True}

from ..core.schemas import AccountDelete
from ..storage.files import unlink_private

@router.post("/delete-account")
def delete_account(payload:AccountDelete,request:Request,response:Response,user=Depends(get_user)):
    with request.app.state.db.connection() as c:
        actual=c.one("SELECT password_hash FROM users WHERE id=?",(user["id"],))
        if not actual or not verify_password(payload.password,actual["password_hash"]):raise HTTPException(403,"Incorrect password.")
        files=c.all("SELECT storage_name FROM documents WHERE owner_id=?",(user["id"],))
        c.execute("DELETE FROM users WHERE id=?",(user["id"],))
    for item in files:unlink_private(request.app.state.settings,item["storage_name"])
    response.delete_cookie(COOKIE,path="/",secure=request.app.state.settings.cookie_secure,samesite="strict",httponly=True)
    return {"ok":True}
