from fastapi import APIRouter,Depends,Request,UploadFile,File,HTTPException,Query
from fastapi.responses import FileResponse
from ..core.security import get_user,require_role
from ..storage.files import receive_document,public_doc,owner_document
from ..intelligence.resume_parser import import_structure
router=APIRouter(prefix="/documents",tags=["Original resume files"])
@router.post("",status_code=201)
async def upload(request:Request,file:UploadFile=File(...),template:bool=Query(False),user=Depends(get_user)):
    if template:require_role(user,"js")
    row=await receive_document(file,request,user,template)
    return public_doc(row)
@router.get("/{id}")
def metadata(id:str,request:Request,user=Depends(get_user)):
    with request.app.state.db.connection() as c:return public_doc(owner_document(c,id,user["id"]))
@router.get("/{id}/original")
def original(id:str,request:Request,download:bool=False,user=Depends(get_user)):
    with request.app.state.db.connection() as c:row=owner_document(c,id,user["id"])
    path=request.app.state.settings.data_dir/"private_files"/row["storage_name"]
    if not path.is_file():raise HTTPException(404,"Original file unavailable.")
    return FileResponse(path,media_type=row["mime"],filename=row["original_name"],content_disposition_type="attachment" if download or row["mime"]!="application/pdf" else "inline",headers={"Cache-Control":"private, no-store","X-Content-Type-Options":"nosniff"})
@router.post("/{id}/template-import")
def template_import(id:str,request:Request,user=Depends(get_user)):
    require_role(user,"js")
    with request.app.state.db.connection() as c:row=owner_document(c,id,user["id"])
    path=request.app.state.settings.data_dir/"private_files"/row["storage_name"]
    return import_structure(path.read_bytes(),path.suffix,row["extracted_text"])

from ..intelligence.native_template import blocks,apply_native
from ..core.schemas import NativeTemplateEdit
from fastapi.responses import Response

def word_source(request,id,user):
    require_role(user,"js")
    with request.app.state.db.connection() as c:row=owner_document(c,id,user["id"])
    path=request.app.state.settings.data_dir/"private_files"/row["storage_name"]
    if path.suffix not in (".docx",".dotx"):raise HTTPException(422,"Original-layout editing is available for DOCX and DOTX.")
    if not path.is_file():raise HTTPException(404,"Original template unavailable.")
    return path.read_bytes()

@router.get("/{id}/native-template")
def native_template(id:str,request:Request,user=Depends(get_user)):
    return {"blocks":blocks(word_source(request,id,user)),"note":"Edit text in the original Word package. Tables, styles, images and section geometry are retained where possible; verify the downloaded document in Word."}

@router.post("/{id}/native-template/export")
def export_native(id:str,payload:NativeTemplateEdit,request:Request,user=Depends(get_user)):
    edits={b.index:b.text for b in payload.blocks}
    if len(edits)!=len(payload.blocks):raise HTTPException(422,"Duplicate text block.")
    data=apply_native(word_source(request,id,user),edits,payload.font,payload.font_size,payload.accent)
    return Response(data,media_type="application/vnd.openxmlformats-officedocument.wordprocessingml.document",headers={"Content-Disposition":'attachment; filename="ResumeIQ_edited_template.docx"',"Cache-Control":"no-store"})

from ..storage.files import unlink_private
@router.get("")
def my_documents(request:Request,user=Depends(get_user)):
    require_role(user,"js")
    with request.app.state.db.connection() as c:
        return c.all("SELECT id,original_name,byte_size,created_at FROM documents WHERE owner_id=? ORDER BY created_at DESC",(user["id"],))
@router.delete("/{id}")
def remove_document(id:str,request:Request,user=Depends(get_user)):
    require_role(user,"js")
    with request.app.state.db.connection() as c:
        row=owner_document(c,id,user["id"])
        c.execute("DELETE FROM documents WHERE id=? AND owner_id=?",(id,user["id"]))
    unlink_private(request.app.state.settings,row["storage_name"])
    return {"ok":True}
