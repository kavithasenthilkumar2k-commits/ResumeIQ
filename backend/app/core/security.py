import hashlib, secrets, hmac, re
from datetime import datetime, timezone, timedelta
from fastapi import HTTPException, Request

COOKIE="resumeiq_session"
def now(): return datetime.now(timezone.utc).isoformat()
def expires(hours=24): return (datetime.now(timezone.utc)+timedelta(hours=hours)).isoformat()
def uid(): return secrets.token_hex(16)
def token(): return secrets.token_urlsafe(32)
def fingerprint(raw): return hashlib.sha256(raw.encode()).hexdigest()
def hash_password(password):
    salt=secrets.token_hex(16)
    return salt+"$"+hashlib.pbkdf2_hmac("sha256", password.encode(), bytes.fromhex(salt), 600_000).hex()
def verify_password(password, stored):
    try:
        salt, expected=stored.split("$",1)
        actual=hashlib.pbkdf2_hmac("sha256", password.encode(), bytes.fromhex(salt), 600_000).hex()
        return hmac.compare_digest(actual,expected)
    except (ValueError, TypeError): return False
def validate_email(email):
    email=email.strip().lower()
    if len(email)>254 or not re.fullmatch(r"[^\s@]+@[^\s@]+\.[^\s@]+",email): raise HTTPException(422,"Enter a valid email address.")
    return email
def validate_password(password):
    if not 10<=len(password)<=128: raise HTTPException(422,"Password must contain 10–128 characters.")
def get_user(request:Request):
    raw=request.cookies.get(COOKIE)
    if not raw: raise HTTPException(401,"Please sign in.")
    with request.app.state.db.connection() as c:
        user=c.one("SELECT u.id,u.email,u.name,u.role,u.profile_json FROM users u JOIN sessions s ON s.user_id=u.id WHERE s.token_hash=? AND s.expires_at>?",(fingerprint(raw),now()))
    if not user: raise HTTPException(401,"Session expired. Please sign in.")
    return user
def require_role(user,role):
    if user["role"]!=role: raise HTTPException(403,"This action is not available in your workspace.")
def public_user(user):
    import json
    return {"id":user["id"],"email":user["email"],"name":user["name"],"role":user["role"],"profile":json.loads(user.get("profile_json") or "{}")}
