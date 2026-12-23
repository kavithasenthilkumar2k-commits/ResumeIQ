import io,re,zipfile,tempfile,os,xml.etree.ElementTree as ET
from pathlib import Path
from .ocr import ocr_available,ocr_page
from pypdf import PdfReader
from docx import Document

MAX_TEXT=100000
NS={"w":"http://schemas.openxmlformats.org/wordprocessingml/2006/main"}
def word_xml(data):
    with zipfile.ZipFile(io.BytesIO(data)) as z:return ET.fromstring(z.read("word/document.xml"))
def extract_document(data,ext,source_path=None):
    try:
        if ext==".pdf":
            reader=PdfReader(io.BytesIO(data))
            if reader.is_encrypted:return "","Password-protected PDF: paste the resume text or upload an unlocked copy."
            if len(reader.pages)>100:return "","PDF exceeds extraction page limit (100); use a shorter document."
            parts=[];ocr_count=0;missing=0;ocr_enabled=os.getenv("RESUMEIQ_OCR_ENABLED","true").lower()=="true" and ocr_available()
            with tempfile.TemporaryDirectory(prefix="resumeiq-ocr-") as folder:
                pdf=source_path or Path(folder)/"resume.pdf"
                if not source_path:pdf.write_bytes(data)
                for index,page in enumerate(reader.pages,1):
                    try:part=(page.extract_text() or "").strip()
                    except Exception:part=""
                    # Keep ordinary text; OCR only sparse pages with raster images.
                    if len(re.sub(r"\W","",part))<25:
                        try:has_images=bool(page.images)
                        except Exception:has_images=True
                        if has_images and ocr_enabled and ocr_count<5:
                            ocr_count+=1;read=ocr_page(pdf,index,folder)
                            if len(read)>len(part):part=read
                        if has_images and len(re.sub(r"\W","",part))<25:missing+=1
                    parts.append(part)
                    if sum(map(len,parts))>=MAX_TEXT:break
            text="\n".join(parts).strip()[:MAX_TEXT]
            if not text:return "","No usable text extracted. OCR may be unavailable or unable to read this scan. Review the original and paste text."
            note="Text extracted. Verify section order and content against the original."
            if ocr_count:note=f"Local OCR attempted on {ocr_count} image page(s). Review OCR text against the original; recognition errors are possible."
            if missing:note+=f" {missing} image page(s) need manual review."
            return text,note
        root=word_xml(data)
        text="\n".join("".join(t.text or "" for t in p.findall(".//w:t",NS)) for p in root.findall(".//w:p",NS)).strip()[:MAX_TEXT]
        if not text:return "","No usable text extracted. Review the original and paste text."
        return text,"Text extracted. Verify section order and content against the original."
    except Exception:
        return "","Automatic extraction unavailable. Review the original and paste text."
SECTION_NAMES={
 "summary":"Professional summary","professional summary":"Professional summary","profile":"Professional summary","career objective":"Professional summary","objective":"Professional summary",
 "education":"Education","educational qualifications":"Education","academics":"Education",
 "experience":"Experience","work experience":"Experience","professional experience":"Experience","employment":"Experience","internships":"Internships",
 "projects":"Projects","academic projects":"Projects","technical skills":"Technical skills","skills":"Technical skills","certifications":"Certifications","achievements":"Achievements","awards":"Achievements","publications":"Publications","additional information":"Additional information","languages":"Languages"}
def parse_sections(text):
    from ..core.security import uid
    sections=[];label="Additional information";buf=[]
    for line in text.splitlines():
        clean=line.strip()
        normalized=clean.rstrip(":").strip().lower()
        if normalized in SECTION_NAMES:
            if buf:sections.append({"id":uid(),"title":label,"text":"\n".join(buf).strip()[:20000],"visible":True})
            label=SECTION_NAMES[normalized];buf=[]
        elif clean:buf.append(clean)
    if buf:sections.append({"id":uid(),"title":label,"text":"\n".join(buf).strip()[:20000],"visible":True})
    return sections[:30]
def import_structure(data,ext,text):
    from ..core.schemas import ResumeFormat
    fmt=ResumeFormat(source="Imported Word reference" if ext in (".docx",".dotx") else "Imported PDF reference").model_dump()
    sections=parse_sections(text)
    if ext in (".docx",".dotx"):
        try:
            with zipfile.ZipFile(io.BytesIO(data)) as z:
                root=ET.fromstring(z.read("word/document.xml"))
                sect=root.find(".//w:sectPr",NS)
                if sect is not None:
                    mar=sect.find("w:pgMar",NS)
                    if mar is not None:
                        val=mar.get("{"+NS["w"]+"}left")
                        if val:fmt["margin_mm"]=min(30,max(10,round(int(val)*25.4/1440)))
                    sz=sect.find("w:pgSz",NS)
                    if sz is not None and 12000<=int(sz.get("{"+NS["w"]+"}w","0"))<=12500:fmt["page_size"]="Letter"
                    cols=sect.find("w:cols",NS)
                    if cols is not None and cols.get("{"+NS["w"]+"}num")=="2":fmt["layout"]="double"
                # Prefer the Normal style, then explicit body run settings.
                props=[]
                if "word/styles.xml" in z.namelist():
                    styles=ET.fromstring(z.read("word/styles.xml"))
                    normal=next((x for x in styles.findall("w:style",NS) if x.get("{"+NS["w"]+"}styleId")=="Normal"),None)
                    if normal is not None:props.append(normal)
                props.append(root)
                for pr in props:
                    fonts=pr.findall(".//w:rFonts",NS)
                    for f in fonts:
                        name=f.get("{"+NS["w"]+"}ascii","")
                        if name in ("Arial","Calibri","Times New Roman","Georgia","Verdana","Cambria","Courier New"):fmt["font"]=name;break
                    val=pr.find(".//w:sz",NS)
                    if val is not None:fmt["font_size"]=max(9,min(16,round(int(val.get("{"+NS["w"]+"}val","22"))/2)))
                    spacing=pr.find(".//w:spacing",NS)
                    if spacing is not None and spacing.get("{"+NS["w"]+"}lineRule","auto")=="auto":
                        line=spacing.get("{"+NS["w"]+"}line")
                        if line:fmt["spacing"]=round(max(1,min(2,int(line)/240)),1)
                    if fonts or val is not None:break
                for style in root.findall(".//w:p",NS):
                    label="".join(t.text or "" for t in style.findall(".//w:t",NS)).strip().lower().rstrip(":")
                    if label in SECTION_NAMES:
                        color=style.find(".//w:color",NS)
                        size=style.find(".//w:sz",NS)
                        if color is not None:
                            val=color.get("{"+NS["w"]+"}val","")
                            if re.fullmatch(r"[0-9A-Fa-f]{6}",val):fmt["accent"]="#"+val
                        if size is not None:fmt["heading_size"]=max(10,min(20,round(int(size.get("{"+NS["w"]+"}val","26"))/2)))
                        break
        except (KeyError,ValueError,ET.ParseError,zipfile.BadZipFile):pass
    return {"sections":sections,"formatting":fmt,"note":"Imported editable text/section structure and supported page settings. For a Word source, use original-layout editing to retain existing tables and styles. Review the exported document."}
