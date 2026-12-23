"""Native editable Word text blocks. Preserve original OOXML parts unless modified.
Never fetch source relationships or execute content.
"""
import io,zipfile
from lxml import etree
from fastapi import HTTPException
W="http://schemas.openxmlformats.org/wordprocessingml/2006/main"
NS={"w":W}
XML_SPACE="{http://www.w3.org/XML/1998/namespace}space"
def q(tag):return "{"+W+"}"+tag
def parse(data):return etree.fromstring(data,parser=etree.XMLParser(resolve_entities=False,no_network=True,load_dtd=False))
def read_document(data):
    with zipfile.ZipFile(io.BytesIO(data)) as archive:return parse(archive.read("word/document.xml"))
def editable(root):
    for i,p in enumerate(root.xpath("./w:body//w:p",namespaces=NS)):
        if p.xpath(".//w:fldChar|.//w:instrText|.//w:drawing|.//w:object|.//w:p",namespaces=NS):continue
        text_nodes=p.xpath("./w:r/w:t|./w:hyperlink/w:r/w:t",namespaces=NS)
        if text_nodes:
            text="".join(n.text or "" for n in text_nodes)
            if text.strip():yield i,p,text_nodes,text
def blocks(data):
    root=read_document(data)
    out=[{"index":i,"text":text[:3000]} for i,p,nodes,text in editable(root) if len(text)<=3000]
    return out[:150]
def apply_native(data,edits,font=None,font_size=None,accent=None):
    root=read_document(data);valid={i:(p,nodes,text) for i,p,nodes,text in editable(root) if len(text)<=3000}
    if set(edits)-set(valid):raise HTTPException(422,"A text block no longer exists.")
    for i,text in edits.items():
        if any(ord(ch)<32 and ch not in "\t" for ch in text):raise HTTPException(422,"Native text blocks support single-line text only.")
        p,nodes,previous=valid[i]
        # Distribute replacement across existing runs, retaining run properties.
        pos=0
        if text!=previous:
            for j,node in enumerate(nodes):
                count=len(node.text or "") if j<len(nodes)-1 else len(text)-pos
                node.text=text[pos:pos+count];pos+=count
                node.set(XML_SPACE,"preserve")
        if font or font_size or accent:
            for run in p.xpath("./w:r|./w:hyperlink/w:r",namespaces=NS):
                prop=run.find(q("rPr"))
                if prop is None:prop=etree.Element(q("rPr"));run.insert(0,prop)
                if font:
                    f=prop.find(q("rFonts"))
                    if f is None:f=etree.SubElement(prop,q("rFonts"))
                    for key in ("ascii","hAnsi","eastAsia","cs"):f.set(q(key),font)
                    for key in ("asciiTheme","hAnsiTheme","eastAsiaTheme","cstheme"):f.attrib.pop(q(key),None)
                if font_size:
                    for key in ("sz","szCs"):
                        x=prop.find(q(key))
                        if x is None:x=etree.SubElement(prop,q(key))
                        x.set(q("val"),str(font_size*2))
                if accent:
                    x=prop.find(q("color"))
                    if x is None:x=etree.SubElement(prop,q("color"))
                    x.set(q("val"),accent.lstrip("#"));x.attrib.pop(q("themeColor"),None)
    out=io.BytesIO()
    with zipfile.ZipFile(io.BytesIO(data)) as src,zipfile.ZipFile(out,"w",zipfile.ZIP_DEFLATED) as dest:
        for item in src.infolist():
            payload=src.read(item.filename)
            if item.filename=="word/document.xml":payload=etree.tostring(root,encoding="UTF-8",xml_declaration=True,standalone=True)
            # DOTX is a Word template package; convert document main content type for .docx.
            if item.filename=="[Content_Types].xml":
                payload=payload.replace(b"application/vnd.openxmlformats-officedocument.wordprocessingml.template.main+xml",b"application/vnd.openxmlformats-officedocument.wordprocessingml.document.main+xml")
            dest.writestr(item.filename,payload)
    return out.getvalue()
