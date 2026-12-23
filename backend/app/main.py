from contextlib import asynccontextmanager
import asyncio
from fastapi import FastAPI,Request,HTTPException
from fastapi.responses import FileResponse,JSONResponse
from fastapi.staticfiles import StaticFiles
from .core.config import Settings,ROOT
from .core.database import Database
from .core.guards import Limiter
from .api import auth,documents,analysis,preferences,resumes,hr

def create_app(settings=None):
    settings=settings or Settings.load()
    limiter=Limiter()
    @asynccontextmanager
    async def lifespan(app):
        app.state.db.initialise()
        app.state.extract_slots=asyncio.Semaphore(3)
        yield
    app=FastAPI(title="ResumeIQ",version="1.1.0",lifespan=lifespan,docs_url=None if settings.cookie_secure else "/docs",redoc_url=None if settings.cookie_secure else "/redoc",openapi_url=None if settings.cookie_secure else "/openapi.json")
    app.state.settings=settings;app.state.db=Database(settings)
    @app.middleware("http")
    async def protect(request:Request, call_next):
        # Same-origin cookie sessions: reject browser cross-origin state changes.
        if request.method not in ("GET","HEAD","OPTIONS") and request.url.path.startswith("/api/"):
            origin=request.headers.get("origin")
            allowed={settings.origin} if settings.cookie_secure else {settings.origin, str(request.base_url).rstrip("/")}
            if origin and origin not in allowed:return JSONResponse({"detail":"Cross-origin request rejected."},status_code=403)
            if request.headers.get("sec-fetch-site")=="cross-site":return JSONResponse({"detail":"Cross-origin request rejected."},status_code=403)
        if request.url.path.startswith("/api/"):
            path=request.url.path;client=request.client.host if request.client else "unknown"
            if request.method in ("POST","PUT","PATCH"):
                content_type=request.headers.get("content-type","")
                max_body=min(100*1024*1024,settings.max_upload*25+1024*1024) if content_type.startswith("multipart/form-data") else 4*1024*1024
                raw=request.headers.get("content-length")
                if raw is None:return JSONResponse({"detail":"Content-Length required."},status_code=411)
                try:size=int(raw)
                except ValueError:return JSONResponse({"detail":"Invalid Content-Length."},status_code=400)
                if size<0 or size>max_body:return JSONResponse({"detail":"Request exceeds the size limit."},status_code=413)
            rules={"/api/v1/auth/login":(30,900),"/api/v1/auth/register":(40,900),"/api/v1/auth/forgot-password":(5,900),"/api/v1/auth/reset-password":(10,900),"/api/v1/analysis/learning-guidance":(30,900),"/api/v1/auth/delete-account":(10,900)}
            if request.method=="POST" and path in rules:
                limit,window=rules[path];ok,retry=limiter.allowed((client,path),limit,window)
                if not ok:return JSONResponse({"detail":"Too many requests. Try again later."},status_code=429,headers={"Retry-After":str(retry)})
        response=await call_next(request)
        response.headers["X-Content-Type-Options"]="nosniff"
        response.headers["Referrer-Policy"]="no-referrer"
        response.headers["X-Frame-Options"]="SAMEORIGIN"
        response.headers["Permissions-Policy"]="camera=(), microphone=(), geolocation=()"
        if request.url.path=="/":
            response.headers["Content-Security-Policy"]="default-src 'self'; script-src 'self'; style-src 'self' 'unsafe-inline'; img-src 'self' data: blob:; connect-src 'self'; frame-src 'self' blob:; object-src 'none'; base-uri 'self'; form-action 'self'; frame-ancestors 'none'"
        if settings.cookie_secure:response.headers["Strict-Transport-Security"]="max-age=31536000"
        if request.url.path.startswith("/api/"):response.headers["Cache-Control"]="no-store"
        return response
    for r in (auth.router,documents.router,analysis.router,preferences.router,resumes.router,hr.router):app.include_router(r,prefix="/api/v1")
    @app.get("/api/v1/health")
    def health():return {"status":"ok","version":"1.1.0"}
    app.mount("/src",StaticFiles(directory=ROOT/"frontend/src"),name="assets")
    @app.get("/")
    def index():return FileResponse(ROOT/"frontend/index.html")
    return app
app=create_app()
