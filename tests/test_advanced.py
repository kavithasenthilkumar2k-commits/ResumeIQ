"""Batch D–F regression tests. External AI/SMTP use mocked transport."""
import io,json,os,unittest,zipfile,tempfile,shutil
from pathlib import Path
from unittest.mock import patch,MagicMock
from fastapi.testclient import TestClient
from docx import Document
from docx.shared import Pt, Mm
from PIL import Image,ImageDraw,ImageFont
from backend.app.core.config import Settings
from backend.app.main import create_app
from backend.app.intelligence.analysis import role_evidence,role_recommendations
from backend.app.intelligence.isolated import extract_isolated
from backend.app.intelligence.ocr import ocr_available
from backend.app.storage.files import validate_upload
from backend.app.services.ai_service import learning_guidance
from backend.app.core.guards import Limiter
PASS="test-password-12345"
def native_sample():
    d=Document();d.styles["Normal"].font.name="Georgia";d.styles["Normal"].font.size=Pt(12);d.sections[0].left_margin=Mm(20)
    p=d.add_paragraph();p.add_run("Jane ").bold=True;p.add_run("Example")
    d.add_heading("Skills",1);t=d.add_table(rows=1,cols=2);t.cell(0,0).text="Python";t.cell(0,1).text="SQL"
    out=io.BytesIO();d.save(out);return out.getvalue()
class AdvancedTests(unittest.TestCase):
    def setUp(self):
        self.env=patch.dict(os.environ,{"RESUMEIQ_AI_API_KEY":"","RESUMEIQ_AI_MODEL":"","RESUMEIQ_REQUIRE_MALWARE_SCAN":"false","RESUMEIQ_OCR_ENABLED":"true","RESUMEIQ_OCR_LANG":"eng"});self.env.start();self.addCleanup(self.env.stop)
        self.tmp=tempfile.TemporaryDirectory()
        self.settings=Settings(Path(self.tmp.name),"",False,"http://testserver",2*1024*1024)
        self.client=TestClient(create_app(self.settings));self.client.__enter__()
    def tearDown(self):self.client.__exit__(None,None,None);self.tmp.cleanup()
    def register(self,role="js",tag="adv"):
        r=self.client.post("/api/v1/auth/register",json={"role":role,"email":tag+"@example.test","name":"Example","password":PASS});self.assertEqual(r.status_code,201,r.text)
        return r.json()
    def upload(self,data,name="sample.docx"):
        r=self.client.post("/api/v1/documents?template=true",files={"file":(name,data)});self.assertEqual(r.status_code,201,r.text);return r.json()
    def test_context_aliases_and_negation(self):
        r=role_evidence("Built RESTful APIs with PostgreSQL and AWS.\nNo Docker experience.\nLearning Kubernetes.\nJavaScript only.",["REST API","PostgreSQL","AWS","Docker","Kubernetes","Java"])
        status={x["skill"]:x["status"] for x in r["requirements"]}
        self.assertEqual(status["REST API"],"Evidence found");self.assertEqual(status["Docker"],"Not found");self.assertEqual(status["Kubernetes"],"Limited evidence");self.assertEqual(status["Java"],"Not found")
        self.assertNotIn("Docker",r["found"])
        self.assertIn("REST API",role_evidence("Built RESTful web services",["REST API"])["found"])
        self.assertIn("AWS",role_evidence("Configured Amazon Web Services",["AWS"])["found"])
    @unittest.skipUnless(ocr_available(),"Tesseract and Poppler unavailable")
    def test_real_scanned_pdf_ocr(self):
        image=Image.new("RGB",(1400,1000),"white");draw=ImageDraw.Draw(image)
        try:font=ImageFont.truetype("DejaVuSans.ttf",45)
        except OSError:
            try:font=ImageFont.truetype("arial.ttf",45)
            except OSError:self.skipTest("Test font unavailable.")
        draw.multiline_text((60,100),"SAMPLE STUDENT\nSkills: Python and PostgreSQL\nBuilt REST API projects",font=font,fill="black",spacing=20)
        stream=io.BytesIO();image.save(stream,format="PDF",resolution=150.0)
        data=stream.getvalue();self.register()
        response=self.client.post("/api/v1/documents",files={"file":("scan.pdf",data)})
        self.assertEqual(response.status_code,201,response.text);r=response.json()
        self.assertIn("Python",r["extracted_text"]);self.assertIn("OCR",r["extraction_note"])
    def test_native_word_preservation_and_import(self):
        self.register();source=native_sample();doc=self.upload(source)
        route="/api/v1/documents/"+doc["id"]
        structured=self.client.post(route+"/template-import",json={}).json()
        self.assertEqual(structured["formatting"]["font"],"Georgia");self.assertEqual(structured["formatting"]["font_size"],12);self.assertEqual(structured["formatting"]["margin_mm"],20)
        payload=self.client.get(route+"/native-template").json();blocks=payload["blocks"]
        self.assertTrue(any(x["text"]=="Python" for x in blocks))
        edit=next(x for x in blocks if x["text"]=="Jane Example")
        r=self.client.post(route+"/native-template/export",json={"blocks":[{"index":edit["index"],"text":"New Candidate"}]})
        self.assertEqual(r.status_code,200,r.text[:200]);edited=Document(io.BytesIO(r.content))
        self.assertEqual(edited.paragraphs[0].text,"New Candidate")
        self.assertEqual(edited.tables[0].cell(0,0).text,"Python")
        self.assertTrue(edited.paragraphs[0].runs[0].bold)
        self.assertEqual(round(edited.sections[0].left_margin.mm),20)
        with zipfile.ZipFile(io.BytesIO(source)) as a,zipfile.ZipFile(io.BytesIO(r.content)) as b:
            self.assertEqual(a.read("word/styles.xml"),b.read("word/styles.xml"))
            self.assertEqual(a.namelist(),b.namelist())
        r2=self.client.post(route+"/native-template/export",json={"blocks":[{"index":edit["index"],"text":"Second"}],"font":"Arial","font_size":14,"accent":"#16774E"})
        d2=Document(io.BytesIO(r2.content));self.assertEqual(d2.paragraphs[0].runs[0].font.name,"Arial")
        self.assertEqual(d2.paragraphs[0].runs[0].font.size.pt,14)
        self.client.cookies.clear();self.register(tag="other")
        self.assertEqual(self.client.get(route+"/native-template").status_code,404)
    def test_docx_rejection_and_malware_fail_closed(self):
        self.register()
        stream=io.BytesIO()
        with zipfile.ZipFile(stream,"w") as z:z.writestr("word/document.xml","<bad/>");z.writestr("[Content_Types].xml","");z.writestr("word/embeddings/evil.bin",b"x")
        r=self.client.post("/api/v1/documents",files={"file":("bad.docx",stream.getvalue())});self.assertEqual(r.status_code,415)
        with patch.dict(os.environ,{"RESUMEIQ_REQUIRE_MALWARE_SCAN":"true","RESUMEIQ_CLAMSCAN":"/nonexistent/scanner"}):
            r=self.client.post("/api/v1/documents",files={"file":("good.docx",native_sample())});self.assertEqual(r.status_code,503)
    def test_ai_guidance_catalogue_only(self):
        self.register()
        self.assertEqual(self.client.post("/api/v1/analysis/learning-guidance",json={"role_id":10000,"skills":["private@example.test"]}).status_code,422)
        mocked=MagicMock();mocked.json.return_value={"choices":[{"message":{"content":"Build a small Docker project and document the steps."}}]}
        with patch.dict(os.environ,{"RESUMEIQ_AI_API_KEY":"not-real","RESUMEIQ_AI_MODEL":"test-model"}),patch("backend.app.services.ai_service.httpx.Client") as client:
            transport=client.return_value.__enter__.return_value;transport.post.return_value=mocked
            r=self.client.post("/api/v1/analysis/learning-guidance",json={"role_id":10000,"skills":["Docker"]});self.assertEqual(r.status_code,200,r.text)
            self.assertEqual(r.json()["source"],"Configured AI provider")
            sent=transport.post.call_args.kwargs["json"]
            self.assertNotIn("example.test",json.dumps(sent));self.assertIn("Docker",json.dumps(sent))
        r=self.client.post("/api/v1/analysis/learning-guidance",json={"role_id":10000,"skills":["Docker"]});self.assertIn("Docker",r.json()["text"])
    def test_headers_rate_limit_and_body_limit(self):
        r=self.client.get("/");self.assertIn("frame-ancestors 'none'",r.headers["content-security-policy"])
        self.assertEqual(r.headers["x-frame-options"],"SAMEORIGIN")
        for _ in range(5):self.client.post("/api/v1/auth/forgot-password",json={"email":"test@example.test"})
        self.assertEqual(self.client.post("/api/v1/auth/forgot-password",json={"email":"test@example.test"}).status_code,429)
        r=self.client.post("/api/v1/auth/login",content=b"x"*(4*1024*1024+1),headers={"Content-Type":"application/json"});self.assertEqual(r.status_code,413)
    def test_delete_original_and_account_data(self):
        u=self.register();d=self.upload(native_sample());route="/api/v1/documents/"+d["id"]
        self.assertTrue(list((Path(self.tmp.name)/"private_files").iterdir()))
        self.assertEqual(self.client.delete(route).status_code,200);self.assertEqual(self.client.get(route+"/original").status_code,404)
        self.assertFalse(list((Path(self.tmp.name)/"private_files").iterdir()))
        self.upload(native_sample())
        self.assertEqual(self.client.post("/api/v1/auth/delete-account",json={"password":"wrong"}).status_code,403)
        self.assertEqual(self.client.post("/api/v1/auth/delete-account",json={"password":PASS}).status_code,200)
        self.assertEqual(self.client.get("/api/v1/auth/me").status_code,401);self.assertFalse(list((Path(self.tmp.name)/"private_files").iterdir()))
    def test_candidate_deletion_clears_evidence(self):
        self.register("hr")
        result=self.client.post("/api/v1/hr/candidates/upload",files={"files":("test.docx",native_sample())}).json()
        c=result["candidates"][0];id=c["id"]
        r=self.client.post("/api/v1/hr/screening",json={"candidate_ids":[id],"roles":[{"key":"role:10000"}]});self.assertEqual(r.status_code,200)
        self.assertEqual(self.client.put("/api/v1/hr/candidates/"+id+"/shortlist",json={"role_keys":["role:10000"]}).status_code,200)
        self.assertEqual(self.client.delete("/api/v1/hr/candidates/"+id).status_code,200)
        self.assertEqual(self.client.get("/api/v1/hr/screening").json(),[])
        self.assertEqual(self.client.get("/api/v1/hr/candidates").json(),[])
        self.assertEqual(self.client.get("/api/v1/documents/"+c["document_id"]+"/original").status_code,404)
        self.assertFalse(list((Path(self.tmp.name)/"private_files").iterdir()))
    def test_offline_sqlite_backup_restore(self):
        from deployment.sqlite_backup import backup,restore
        self.register();source=native_sample();d=self.upload(source);archive=Path(self.tmp.name).parent/(Path(self.tmp.name).name+"-backup.zip")
        with tempfile.TemporaryDirectory() as other:
            try:
                backup(Path(self.tmp.name),archive);restore(archive,other)
                settings=Settings(Path(other),"",False,"http://testserver",2*1024*1024)
                with TestClient(create_app(settings)) as copy:
                    self.assertEqual(copy.post("/api/v1/auth/login",json={"email":"adv@example.test","password":PASS,"role":"js"}).status_code,200)
                    self.assertEqual(copy.get("/api/v1/documents/"+d["id"]+"/original").content,source)
            finally:archive.unlink(missing_ok=True)
    def test_password_reset_single_use(self):
        self.register()
        with patch("backend.app.api.auth.mail_enabled",return_value=True),patch("backend.app.api.auth.send_reset") as send:
            self.assertEqual(self.client.post("/api/v1/auth/forgot-password",json={"email":"adv@example.test"}).status_code,200)
            reset_token=send.call_args.args[1]
        newpass="replacement-password-123"
        self.assertEqual(self.client.post("/api/v1/auth/reset-password",json={"token":reset_token,"password":newpass}).status_code,200)
        self.assertEqual(self.client.get("/api/v1/auth/me").status_code,401)
        self.assertEqual(self.client.post("/api/v1/auth/reset-password",json={"token":reset_token,"password":"a-third-password-123"}).status_code,400)
        self.assertEqual(self.client.post("/api/v1/auth/login",json={"email":"adv@example.test","password":newpass,"role":"js"}).status_code,200)
