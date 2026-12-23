import io, zipfile, re, os, shutil, subprocess, tempfile, logging, xml.etree.ElementTree as ET
from pathlib import Path
from fastapi import HTTPException, UploadFile
from starlette.concurrency import run_in_threadpool
from ..core.security import uid,now
from ..intelligence.isolated import extract_isolated

MIMES={".pdf":"application/pdf",".docx":"application/vnd.openxmlformats-officedocument.wordprocessingml.document",".dotx":"application/vnd.openxmlformats-officedocument.wordprocessingml.template"}
def validate_upload(name,data,template=False):
    ext=Path(name).suffix.lower()
    if ext not in ((".pdf",".docx",".dotx") if template else (".pdf",".docx")):
        raise HTTPException(415,"Choose a PDF or DOCX file"+(" or DOTX template." if template else "."))
    if ext==".pdf":
        if not data.startswith(b"%PDF-"):raise HTTPException(415,"Invalid PDF signature.")
    else:
        try:
            with zipfile.ZipFile(io.BytesIO(data)) as z:
                entries=z.infolist()
                if len(entries)>1000 or sum(i.file_size for i in entries)>65*1024*1024:raise ValueError("Archive exceeds expanded size limit.")
                if len({i.filename for i in entries})!=len(entries) or any(i.filename.startswith(("/", "\\")) or ".." in i.filename.replace("\\","/").split("/") for i in entries):raise ValueError("Unsafe archive member.")
                if any(i.flag_bits&1 for i in entries):raise ValueError("Encrypted archive.")
                if "word/document.xml" not in z.namelist() or "[Content_Types].xml" not in z.namelist():raise ValueError("Not a Word document.")
                if any(any(x in i.filename.lower() for x in ("vbaproject","activex/","embeddings/","oleobject")) for i in entries):raise ValueError("Active or embedded objects are not accepted.")
                for i in entries:
                    if i.filename.endswith(".rels"):
                        root=ET.fromstring(z.read(i.filename))
                        if any(x.get("TargetMode","").lower()=="external" and not x.get("Type","").endswith("/hyperlink") for x in root):raise ValueError("External resource relationship.")
                if any(b"<!DOCTYPE" in z.read(member) or b"<!ENTITY" in z.read(member) for member in ("word/document.xml","[Content_Types].xml")):raise ValueError("DTD documents are not accepted.")
                if b"macroEnabled" in z.read("[Content_Types].xml"):raise ValueError("Macro documents are not accepted.")
                if any(i.file_size>25*1024*1024 for i in entries):raise ValueError("Expanded member exceeds limit.")
        except (ValueError,zipfile.BadZipFile,RuntimeError,ET.ParseError) as e:raise HTTPException(415,"Unsupported or unsafe Word archive.") from e
    return ext,MIMES[ext]
def malware_scan(data,ext):
    require=os.getenv("RESUMEIQ_REQUIRE_MALWARE_SCAN","false").lower()=="true"
    scanner=shutil.which(os.getenv("RESUMEIQ_CLAMSCAN","clamscan"))
    if not scanner:
        if require:raise HTTPException(503,"Document scanning is unavailable. Uploads are temporarily disabled.")
        return
    with tempfile.TemporaryDirectory(prefix="resumeiq-scan-") as d:
        path=Path(d)/("file"+ext);path.write_bytes(data)
        try:result=subprocess.run([scanner,"--no-summary",str(path)],stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL,timeout=30)
        except (OSError,subprocess.SubprocessError):
            if require:raise HTTPException(503,"Document scanning is unavailable.")
            return
        if result.returncode==1:raise HTTPException(415,"The file did not pass malware scanning.")
        if result.returncode!=0 and require:raise HTTPException(503,"Document scanning is unavailable.")
def unlink_private(settings,storage_name):
    if not re.fullmatch(r"[a-f0-9]{32}\.(pdf|docx|dotx)",storage_name):return
    try:(settings.data_dir/"private_files"/storage_name).unlink(missing_ok=True)
    except OSError:logging.getLogger("resumeiq").error("Private file cleanup failed; administrator cleanup required.")
async def receive_document(upload:UploadFile,request,user,template=False):
    settings=request.app.state.settings
    name=re.sub(r"[\x00-\x1f\x7f]","",Path((upload.filename or "file").replace("\\","/")).name)[:240]
    data=await upload.read(settings.max_upload+1);await upload.close()
    if not data:raise HTTPException(422,"Empty file.")
    if len(data)>settings.max_upload:raise HTTPException(413,"File exceeds the upload size limit.")
    ext,mime=validate_upload(name,data,template)
    async with request.app.state.extract_slots:
        await run_in_threadpool(malware_scan,data,ext)
        text,note=await run_in_threadpool(extract_isolated,data,ext)
    id=uid();storage_name=id+ext;folder=settings.data_dir/"private_files";folder.mkdir(parents=True,exist_ok=True)
    with (folder/storage_name).open("xb") as output:
        output.write(data)
    try:os.chmod(folder/storage_name,0o600)
    except OSError:pass
    row={"id":id,"owner_id":user["id"],"original_name":name,"mime":mime,"storage_name":storage_name,"byte_size":len(data),"extracted_text":text,"extraction_note":note,"created_at":now()}
    try:
        with request.app.state.db.connection() as c:
            c.execute("INSERT INTO documents(id,owner_id,original_name,mime,storage_name,byte_size,extracted_text,extraction_note,created_at) VALUES(?,?,?,?,?,?,?,?,?)",tuple(row.values()))
    except BaseException:
        (folder/storage_name).unlink(missing_ok=True);raise
    return row
def public_doc(row):
    return {k:row[k] for k in ["id","original_name","mime","byte_size","extracted_text","extraction_note","created_at"]}
def owner_document(conn,id,owner):
    row=conn.one("SELECT * FROM documents WHERE id=? AND owner_id=?",(id,owner))
    if not row:raise HTTPException(404,"Document not found.")
    return row
