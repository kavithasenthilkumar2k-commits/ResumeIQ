"""Integration tests against an isolated temporary database and actual HTTP endpoints."""
import unittest,io,json,zipfile,os
from unittest.mock import patch
from tempfile import TemporaryDirectory
from pathlib import Path
from fastapi.testclient import TestClient
from pypdf import PdfReader
from docx import Document
from reportlab.pdfgen import canvas
from backend.app.main import create_app
from backend.app.core.config import Settings

def word_resume(text):
    out=io.BytesIO();d=Document()
    for line in text.splitlines():d.add_paragraph(line)
    d.save(out);return out.getvalue()
def pdf_resume(text):
    out=io.BytesIO();p=canvas.Canvas(out)
    for i,line in enumerate(text.splitlines()):p.drawString(50,780-i*20,line)
    p.showPage();p.save();return out.getvalue()
TEXT="Example Candidate\nEducation\nB.E. Computer Science\nProjects\nDeveloped Python, FastAPI and PostgreSQL REST API using Git and SQL.\nSkills\nPython, SQL, Java, Selenium\nEmail: candidate@example.test"
PASS="secure-test-pass-123"

class ApplicationTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.env=patch.dict(os.environ,{"RESUMEIQ_AI_API_KEY":"","RESUMEIQ_AI_MODEL":"","RESUMEIQ_REQUIRE_MALWARE_SCAN":"false","RESUMEIQ_OCR_ENABLED":"true"});cls.env.start();cls.addClassCleanup(cls.env.stop)
        cls.tmp=TemporaryDirectory()
        url=os.getenv("RESUMEIQ_TEST_DATABASE_URL","")
        if url and "resumeiq_test" not in url:raise RuntimeError("Use an isolated database named resumeiq_test.")
        cls.settings=Settings(Path(cls.tmp.name),url,False,"http://testserver",2*1024*1024)
        cls.app=create_app(cls.settings)
        cls.client=TestClient(cls.app);cls.client.__enter__()
    @classmethod
    def tearDownClass(cls):
        cls.client.__exit__(None,None,None);cls.tmp.cleanup()
    def setUp(self):
        self.client.cookies.clear()
        self.counter=0
    def register(self,role,tag):
        r=self.client.post("/api/v1/auth/register",json={"email":f"{tag}@example.test","password":PASS,"name":tag,"role":role})
        self.assertEqual(r.status_code,201,r.text)
        return r.json()
    def get(self,path):return self.client.get("/api/v1"+path)
    def post(self,path,body):return self.client.post("/api/v1"+path,json=body)
    def put(self,path,body):return self.client.put("/api/v1"+path,json=body)
    def delete(self,path):return self.client.delete("/api/v1"+path)
    def assert_ok(self,r,code=200):
        self.assertEqual(r.status_code,code,r.text[:1500]);return r.json()
    def upload(self,data,filename,template=False):
        r=self.client.post("/api/v1/documents"+("?template=true" if template else ""),files={"file":(filename,data)})
        return self.assert_ok(r,201)
    def test_01_public_and_auth_isolation(self):
        self.assertEqual(self.client.get("/").status_code,200)
        self.assertEqual(self.client.get("/src/main.js").status_code,200)
        self.assertEqual(self.get("/health").status_code,200)
        self.assertEqual(self.get("/roles").status_code,401)
        u=self.register("js","auth-user")
        self.assertEqual(self.assert_ok(self.get("/auth/me"))["role"],"js")
        self.assertEqual(self.get("/hr/openings").status_code,403)
        self.assertEqual(self.client.post("/api/v1/auth/logout",json={}).status_code,200)
        self.assertEqual(self.get("/auth/me").status_code,401)
        self.assertEqual(self.post("/auth/login",{"email":u["email"],"password":PASS,"role":"hr"}).status_code,401)
        self.assertEqual(self.post("/auth/login",{"email":u["email"],"password":PASS,"role":"js"}).status_code,200)
        self.assertEqual(self.client.post("/api/v1/auth/logout",json={},headers={"Origin":"https://evil.example"}).status_code,403)
    def test_02_catalogue_and_preferences(self):
        self.register("js","catalogue-user")
        data=self.assert_ok(self.get("/roles"));roles=data["roles"]
        self.assertEqual(len(roles),120);self.assertEqual(len(data["domains"]),11)
        self.assertEqual(sum(r["domain"]=="Software / IT" for r in roles),20)
        for domain in data["domains"]:
            if domain!="Software / IT":self.assertEqual(sum(r["domain"]==domain for r in roles),10)
        pref=self.assert_ok(self.post("/preferences",{"role_id":10000,"location":"Chennai","employment_type":"Internship"}),201)
        self.assertEqual(self.assert_ok(self.get("/preferences"))[0]["title"],"Python Developer")
        self.assert_ok(self.delete("/preferences/"+pref["id"]));self.assertEqual(self.assert_ok(self.get("/preferences")),[])
        self.assertEqual(self.post("/preferences",{"role_id":999,"location":"","employment_type":"Any"}).status_code,422)
    def test_03_validated_uploads_and_template_import(self):
        self.register("js","upload-user")
        d=self.upload(word_resume(TEXT),"Resume.docx",True)
        self.assertIn("Developed Python",d["extracted_text"])
        imp=self.assert_ok(self.post("/documents/"+d["id"]+"/template-import",{}));self.assertTrue(imp["sections"])
        p=self.upload(pdf_resume(TEXT),"Resume.pdf");self.assertIn("Developed Python",p["extracted_text"])
        original=self.client.get("/api/v1/documents/"+p["id"]+"/original")
        self.assertEqual(original.status_code,200);self.assertTrue(original.content.startswith(b"%PDF"))
        self.assertEqual(self.client.post("/api/v1/documents",files={"file":("malicious.pdf",b"hello")}).status_code,415)
        self.assertEqual(self.client.post("/api/v1/documents",files={"file":("bad.docx",b"not-a-zip")}).status_code,415)
        self.assertEqual(self.client.post("/api/v1/documents",files={"file":("too-big.pdf",b"%PDF-"+b"x"*(2*1024*1024))}).status_code,413)
        owner_cookie=self.client.cookies.get("resumeiq_session")
        self.client.cookies.clear();self.register("js","other-file-user")
        self.assertEqual(self.client.get("/api/v1/documents/"+p["id"]+"/original").status_code,404)
    def test_04_career_and_jd_and_ats(self):
        self.register("js","career-user")
        r=self.assert_ok(self.post("/analysis/career-fit",{"text":TEXT,"domains":["Software / IT"]}))
        self.assertTrue(r["suggested"]);self.assertTrue(any("Python" in x["strengths"] for x in r["suggested"]))
        self.assertNotIn("Limited evidence",json.dumps(r));self.assertNotIn("Not found",json.dumps(r))
        a=self.assert_ok(self.post("/analysis/ats",{"text":TEXT}));self.assertTrue(a["checks"])
        j=self.assert_ok(self.post("/analysis/jd-match",{"text":TEXT,"description":"Python, SQL, Docker and Git required"}));self.assertGreater(j["score"],0);self.assertIn("Docker",j["skills_to_build"])
        self.assertEqual(self.post("/analysis/career-fit",{"text":TEXT,"domains":["unknown"]}).status_code,422)
    def test_05_resume_crud_customisation_exports(self):
        self.register("js","resume-user")
        payload={"title":"Technical Resume","content":{"name":"Example Candidate","title":"Engineer","email":"candidate@example.test","sections":[{"id":"s1","title":"Projects","text":"Developed Python API\n- Tested endpoints","visible":True},{"id":"s2","title":"Hidden","text":"DO NOT EXPORT","visible":False}]},"formatting":{"font":"Georgia","font_size":12,"heading_size":14,"accent":"#16774E","layout":"double","page_size":"Letter","spacing":1.3,"margin_mm":17,"bullet":"dash"}}
        r=self.assert_ok(self.post("/resumes",payload),201)
        self.assertEqual(r["formatting"]["layout"],"double")
        self.assertEqual(self.assert_ok(self.get("/resumes"))[0]["title"],"Technical Resume")
        payload["title"]="Edited Resume";r=self.assert_ok(self.put("/resumes/"+r["id"],payload))
        self.assertEqual(r["title"],"Edited Resume")
        dup=self.assert_ok(self.post("/resumes/"+r["id"]+"/duplicate",{}),201);self.assertNotEqual(dup["id"],r["id"])
        for kind in ("pdf","docx"):
            f=self.client.post("/api/v1/resumes/export/"+kind,json=payload)
            self.assertEqual(f.status_code,200,f.text[:500])
            if kind=="pdf":
                output="\n".join(p.extract_text() for p in PdfReader(io.BytesIO(f.content)).pages)
                self.assertIn("Python",output);self.assertNotIn("DO NOT EXPORT",output)
            else:
                doc=Document(io.BytesIO(f.content));output="\n".join(p.text for p in doc.paragraphs);self.assertIn("Python",output);self.assertNotIn("DO NOT EXPORT",output)
        self.assert_ok(self.delete("/resumes/"+dup["id"]))
        self.client.cookies.clear();self.register("js","other-resume-user")
        self.assertEqual(self.get("/resumes/"+r["id"]).status_code,404)
        self.assertEqual(self.delete("/resumes/"+r["id"]).status_code,404)
    def test_06_hr_workflow_isolation_and_reports(self):
        self.register("hr","hr-user")
        self.assertEqual(self.assert_ok(self.get("/hr/openings")),[])
        self.assertEqual(self.get("/resumes").status_code,403)
        opening=self.assert_ok(self.post("/hr/openings",{"title":"Backend engineer","employment_type":"Full-time","location":"Chennai","experience":"0–3 years","requirements":["Python","SQL","Docker"],"description":"Backend development"}),201)
        upload=self.client.post("/api/v1/hr/candidates/upload",files=[("files",("Candidate_A.docx",word_resume(TEXT))),("files",("Candidate_B.pdf",pdf_resume(TEXT))),("files",("Wrong.pdf",b"invalid"))])
        data=self.assert_ok(upload,201);self.assertEqual(len(data["candidates"]),2);self.assertEqual(len(data["errors"]),1)
        c=data["candidates"][0];self.assertEqual(c["shortlist_keys"],[])
        self.assertEqual(self.client.get("/api/v1/documents/"+c["document_id"]+"/original").status_code,200)
        results=self.assert_ok(self.post("/hr/screening",{"candidate_ids":[x["id"] for x in data["candidates"]],"roles":[{"key":"role:10000","requirements":["Python","Docker"]},{"key":"job:"+opening["id"]}]}))
        self.assertEqual(len(results["candidates"]),2);self.assertEqual(len(results["roles"]),2)
        self.assertEqual(results["candidates"][0]["matches"][0]["score"],50)
        self.assertEqual(results["candidates"][0]["matches"][0]["requirements"][1]["status"],"Not found")
        shortlist=self.assert_ok(self.put("/hr/candidates/"+c["id"]+"/shortlist",{"role_keys":["role:10000","job:"+opening["id"]]}));self.assertEqual(len(shortlist["shortlist_keys"]),2)
        self.assertEqual(len(self.assert_ok(self.get("/hr/candidates"))),2)
        r=self.assert_ok(self.get("/hr/reports"));self.assertEqual(r["received"],2);self.assertEqual(r["shortlisted"],1);self.assertEqual(len(r["roles"]),2)
        self.assertIn("Candidate",self.get("/hr/reports.csv").text)
        self.assert_ok(self.delete("/hr/openings/"+opening["id"]))
        self.assertEqual(self.assert_ok(self.get("/hr/candidates/"+c["id"]))["shortlist_keys"],["role:10000"])
        self.assertEqual(self.client.get("/api/v1/documents/"+c["document_id"]+"/original").status_code,200)
        self.client.cookies.clear();self.register("hr","other-hr")
        self.assertEqual(self.get("/hr/candidates/"+c["id"]).status_code,404)
        self.assertEqual(self.put("/hr/candidates/"+c["id"]+"/shortlist",{"role_keys":["role:10000"]}).status_code,404)
        self.assertEqual(self.get("/hr/reports").json()["received"],0)
    def test_07_empty_extraction_and_persistence(self):
        self.register("hr","empty-extraction")
        empty_pdf=pdf_resume("")
        data=self.assert_ok(self.client.post("/api/v1/hr/candidates/upload",files={"files":("Blank.pdf",empty_pdf)}),201)
        c=data["candidates"][0]
        r=self.assert_ok(self.post("/hr/screening",{"candidate_ids":[c["id"]],"roles":[{"key":"role:10000"}]}))
        self.assertIsNone(r["candidates"][0]["matches"][0]["score"])
        # Fresh app/database connection retains data.
        with TestClient(create_app(self.settings)) as other:
            login=other.post("/api/v1/auth/login",json={"email":"empty-extraction@example.test","password":PASS,"role":"hr"})
            self.assertEqual(login.status_code,200)
            self.assertEqual(len(other.get("/api/v1/hr/candidates").json()),1)
    def test_08_account_settings_jd_draft(self):
        self.register("hr","settings-hr")
        r=self.client.patch("/api/v1/auth/me",json={"name":"Priya","profile":{"company":"Example Co","designation":"HR","role":"js"}})
        self.assertEqual(r.status_code,200);self.assertEqual(r.json()["role"],"hr");self.assertNotIn("role",r.json()["profile"])
        result=self.assert_ok(self.post("/hr/job-description",{"role":"Backend Developer","requirements":["Python","SQL"]}))
        self.assertIn("Python",result["text"])

if __name__=="__main__":unittest.main(verbosity=2)
