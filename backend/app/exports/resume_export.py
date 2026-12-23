from io import BytesIO
from pathlib import Path
import os
from html import escape
from reportlab.lib.pagesizes import A4,letter
from reportlab.lib.colors import HexColor
from reportlab.lib.styles import ParagraphStyle
from reportlab.platypus import BaseDocTemplate,PageTemplate,Frame,Paragraph,Spacer,KeepTogether,FrameBreak
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.lib.units import mm
from docx import Document
from docx.shared import Pt, Mm, RGBColor
from docx.enum.section import WD_SECTION
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from ..core.schemas import ResumePayload

def font_pair(font):
    # Prefer installed requested TrueType font on Windows or common Microsoft font directories.
    names={"Arial":("arial.ttf","arialbd.ttf"),"Calibri":("calibri.ttf","calibrib.ttf"),"Times New Roman":("times.ttf","timesbd.ttf"),"Georgia":("georgia.ttf","georgiab.ttf"),"Verdana":("verdana.ttf","verdanab.ttf"),"Cambria":("cambria.ttf","cambriab.ttf"),"Courier New":("cour.ttf","courbd.ttf")}
    family="LiberationMono" if font=="Courier New" else "LiberationSerif" if font in ("Times New Roman","Georgia","Cambria") else "LiberationSans"
    fallback=("Courier","Courier-Bold") if family.endswith("Mono") else ("Times-Roman","Times-Bold") if family.endswith("Serif") else ("Helvetica","Helvetica-Bold")
    candidates=[]
    for root in (Path(os.getenv("WINDIR","C:/Windows"))/"Fonts",Path("/usr/share/fonts/truetype/msttcorefonts"),Path("/usr/share/fonts/truetype/msttcorefonts/")):
        if root.is_dir() and font in names:
            lookup={x.name.casefold():x for x in root.glob("*") if x.suffix.lower()==".ttf"}
            a,b=names[font]
            if a in lookup and b in lookup:candidates.append(("Selected"+font.replace(" ",""),lookup[a],lookup[b]))
    for root in (Path("/usr/share/fonts/truetype/liberation2"),Path("/usr/share/fonts/truetype/liberation")):
        candidates.append((family,root/(family+"-Regular.ttf"),root/(family+"-Bold.ttf")))
    for name,regular,bold in candidates:
        if regular.exists() and bold.exists():
            try:
                for key,path in ((name,regular),(name+"Bold",bold)):
                    if key not in pdfmetrics.getRegisteredFontNames():pdfmetrics.registerFont(TTFont(key,str(path)))
                return name,name+"Bold"
            except Exception:continue
    return fallback
def pdf_resume(payload:ResumePayload):
    c,f=payload.content,payload.formatting
    out=BytesIO();pagesize=A4 if f.page_size=="A4" else letter
    margin=f.margin_mm*mm;w,h=pagesize
    regular,bold=font_pair(f.font);accent=HexColor(f.accent)
    body=ParagraphStyle("resume-body",fontName=regular,fontSize=f.font_size,leading=f.font_size*f.spacing,spaceAfter=3,splitLongWords=True)
    heading=ParagraphStyle("resume-heading",fontName=bold if f.heading_bold else regular,fontSize=f.heading_size,leading=f.heading_size*1.2,textColor=accent,spaceBefore=f.section_spacing,spaceAfter=4,keepWithNext=True)
    name_style=ParagraphStyle("name",fontName=bold,fontSize=f.name_size,leading=f.name_size*1.2,textColor=accent,spaceAfter=5)
    contact=" · ".join(x for x in (c.email,c.phone,c.location,c.links) if x)
    doc=BaseDocTemplate(out,pagesize=pagesize,leftMargin=margin,rightMargin=margin,topMargin=margin,bottomMargin=margin,title=payload.title)
    full=Frame(margin,margin,w-2*margin,h-2*margin,id="full",leftPadding=0,rightPadding=0,topPadding=0,bottomPadding=0)
    story=[Paragraph(escape(c.name or "Your name"),name_style)]
    if c.title:story.append(Paragraph(escape(c.title),body))
    if contact:story.append(Paragraph(escape(contact),body))
    def frame(x,y,width,height,id):return Frame(x,y,width,height,id=id,leftPadding=0,rightPadding=0,topPadding=0,bottomPadding=0)
    if f.layout=="double":
        gap=12;cw=(w-2*margin-gap)/2
        header_h=sum(p.wrap(w-2*margin,h)[1]+p.getSpaceAfter()+p.getSpaceBefore() for p in story)+8
        header_h=min(h-2*margin-70,header_h)
        first_height=h-2*margin-header_h
        doc.addPageTemplates([
            PageTemplate(id="first",frames=[frame(margin,h-margin-header_h,w-2*margin,header_h,"header"),frame(margin,margin,cw,first_height,"left-first"),frame(margin+cw+gap,margin,cw,first_height,"right-first")],autoNextPageTemplate="continuation"),
            PageTemplate(id="continuation",frames=[frame(margin,margin,cw,h-2*margin,"left"),frame(margin+cw+gap,margin,cw,h-2*margin,"right")])])
        story.append(FrameBreak())
    else:doc.addPageTemplates(PageTemplate(id="resume",frames=[full]))
    for sec in c.sections:
        if not sec.visible or not sec.text.strip():continue
        story.append(Paragraph(escape(sec.title.upper()),heading))
        for line in sec.text.splitlines():
            if not line.strip():continue
            if line.strip().startswith(("•","- ")):
                line=("- " if f.bullet=="dash" else "• " if f.bullet=="dot" else "")+line.strip().lstrip("•- ").strip()
            story.append(Paragraph(escape(line),body))
    doc.build(story);return out.getvalue()
def docx_resume(payload:ResumePayload):
    c,f=payload.content,payload.formatting;doc=Document();sec=doc.sections[0]
    sec.page_width=Mm(210 if f.page_size=="A4" else 215.9);sec.page_height=Mm(297 if f.page_size=="A4" else 279.4)
    sec.top_margin=sec.bottom_margin=sec.left_margin=sec.right_margin=Mm(f.margin_mm)
    normal=doc.styles["Normal"];normal.font.name=f.font;normal.font.size=Pt(f.font_size);normal.paragraph_format.line_spacing=f.spacing;normal.paragraph_format.space_after=Pt(3)
    accent=RGBColor.from_string(f.accent[1:])
    p=doc.add_paragraph();r=p.add_run(c.name or "Your name");r.bold=True;r.font.name=f.font;r.font.size=Pt(f.name_size);r.font.color.rgb=accent
    if c.title:doc.add_paragraph(c.title)
    contact=" · ".join(x for x in (c.email,c.phone,c.location,c.links) if x)
    if contact:doc.add_paragraph(contact)
    if f.layout=="double":
        sec=doc.add_section(WD_SECTION.CONTINUOUS)
        cols=sec._sectPr.find(qn("w:cols"))
        if cols is None:cols=OxmlElement("w:cols");sec._sectPr.append(cols)
        cols.set(qn("w:num"),"2");cols.set(qn("w:space"),"480")
    for section in c.sections:
        if not section.visible or not section.text.strip():continue
        p=doc.add_paragraph();p.paragraph_format.space_before=Pt(f.section_spacing);p.paragraph_format.keep_with_next=True
        r=p.add_run(section.title.upper());r.font.name=f.font;r.font.size=Pt(f.heading_size);r.bold=f.heading_bold;r.font.color.rgb=accent
        for line in section.text.splitlines():
            if not line.strip():continue
            if line.strip().startswith(("•","- ")):
                line=("- " if f.bullet=="dash" else "• " if f.bullet=="dot" else "")+line.strip().lstrip("•- ").strip()
            doc.add_paragraph(line)
    out=BytesIO();doc.save(out);return out.getvalue()
