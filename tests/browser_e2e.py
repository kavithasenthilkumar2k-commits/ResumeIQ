"""Real Chromium UI test (synthetic data only). Requires playwright + Chromium."""
import os,sys,subprocess,tempfile,time,socket,json
from pathlib import Path
from playwright.sync_api import sync_playwright,expect
import httpx
ROOT=Path(__file__).resolve().parents[1]
FIXTURES=ROOT/"tests/fixtures"
PASSWORD="synthetic-test-password-123"
def wait_health(url):
    for _ in range(100):
        try:
            if httpx.get(url+"/api/v1/health",timeout=.5,trust_env=False).status_code==200:return
        except httpx.HTTPError:pass
        time.sleep(.1)
    raise RuntimeError("Server did not start")
def action(page,name,scope=None):
    (scope or page).locator(f'[data-action="{name}"]').first.click()
def heading(page,text):expect(page.locator("main h1").first).to_contain_text(text)
def nav(page,route,title):
    page.locator(f'.sidebar a[href="#{route}"]').click()
    heading(page,title)
def register(page,role,email):
    page.locator(f'[data-action="choose-role"][data-role="{role}"]').click()
    heading(page,"Sign in")
    page.get_by_text("Create an account",exact=True).click()
    heading(page,"Create your account")
    page.locator("#auth-name").fill("Synthetic Test User")
    page.locator("#auth-email").fill(email)
    page.locator("#auth-password").fill(PASSWORD)
    page.locator('[data-form="register"] button').click()
    heading(page,"Overview" if role=="js" else "Recruitment overview")
def no_overflow(page):
    return page.evaluate("document.documentElement.scrollWidth <= innerWidth + 2")
def run(base,screenshots=None):
    with sync_playwright() as p:
        args=["--disable-dev-shm-usage"]
        launch={"headless":True,"args":args}
        if os.getenv("RESUMEIQ_TEST_CHROMIUM"):launch["executable_path"]=os.environ["RESUMEIQ_TEST_CHROMIUM"]
        b=p.chromium.launch(**launch)
        context=b.new_context(viewport={"width":1440,"height":900},accept_downloads=True)
        page=context.new_page();errors=[];page.on("pageerror",lambda err:errors.append(str(err)));page.on("dialog",lambda d:d.accept())
        page.goto(base);heading(page,"How will you use")
        if screenshots:page.screenshot(path=str(Path(screenshots)/"role-selection.png"))
        register(page,"js","browser-js@example.test")
        if screenshots:page.screenshot(path=str(Path(screenshots)/"seeker-overview.png"))
        nav(page,"js-builder","Resume Builder")
        page.locator("#resume-name").fill("Browser test resume")
        page.locator("#name").fill("Synthetic Candidate")
        page.locator("#title").fill("Python Developer")
        page.locator('[data-action="builder-section"]').filter(has_text="Projects").click()
        page.locator("#section-text").fill("Built Python REST APIs using PostgreSQL and Git.")
        page.locator('[data-action="builder-section"][data-id="format"]').click()
        page.locator("#font").select_option("Georgia")
        page.locator("#font_size").fill("12")
        expect(page.locator("#resume-preview")).to_contain_text("Python REST")
        action(page,"save-resume");expect(page.locator("#toast")).to_contain_text("Resume saved")
        for action_name,suffix in [("export-pdf",".pdf"),("export-docx",".docx")]:
            with page.expect_download() as dl:action(page,action_name)
            assert dl.value.suggested_filename.endswith(suffix)
        action(page,"import-template");page.locator("#import-resume").set_input_files(str(FIXTURES/"Sample_IT_Fresher.docx"))
        expect(page.locator("#import-status")).to_contain_text("Apply imported")
        action(page,"native-edit");expect(page.locator('[role="dialog"]')).to_contain_text("Edit original Word layout")
        page.locator('[id^="native-"]').filter(has_not=page.locator("select")).first.fill("Example Candidate Updated")
        with page.expect_download() as dl:action(page,"native-export")
        assert dl.value.suggested_filename.endswith(".docx")
        action(page,"close-modal")
        nav(page,"js-resumes","My Resumes");expect(page.locator("main")).to_contain_text("Browser test resume")
        action(page,"duplicate-resume");expect(page.locator("main")).to_contain_text("(copy)")
        nav(page,"js-ats","ATS Resume Check");page.locator("#upload-ats").set_input_files(str(FIXTURES/"Sample_IT_Fresher.pdf"))
        expect(page.locator("#ats-text")).to_have_value(__import__("re").compile("Python"));action(page,"run-ats");expect(page.locator("main")).to_contain_text("Basic checklist coverage")
        nav(page,"js-match","Job Description Match");page.locator("#jd-resume").fill("Built Python REST APIs using Git and PostgreSQL.")
        page.locator("#jd-description").fill("Python, REST API, Docker and SQL required");action(page,"run-jd");expect(page.locator("main")).to_contain_text("Relevant strengths")
        nav(page,"js-career","Skill Gap");page.locator('[data-change="career-domain"][value="Software / IT"]').check()
        page.locator("#career-text").fill("Built Python RESTful APIs using PostgreSQL, Git, SQL and FastAPI.")
        action(page,"run-career");expect(page.locator("main")).to_contain_text("Suggested roles")
        action(page,"learning-guide");expect(page.locator('[role="dialog"]')).to_contain_text("Practice suggestions");action(page,"close-modal")
        action(page,"save-suggested");expect(page.locator("#toast")).to_contain_text("Job preference saved")
        nav(page,"js-preferences","Job Preferences");expect(page.locator("main")).to_contain_text("Remove")
        action(page,"remove-preference");expect(page.locator("main")).to_contain_text("No job preferences")
        nav(page,"js-settings","Account settings");expect(page.locator("main")).to_contain_text("Data and privacy")
        page.locator("#profile-name").fill("Updated Test User");page.locator('[data-form="profile"] button').click();expect(page.locator("#toast")).to_contain_text("Profile saved")
        page.set_viewport_size({"width":390,"height":844});assert no_overflow(page),"mobile seeker settings overflow"
        for route,label in [("js-overview","Overview"),("js-resumes","My Resumes"),("js-ats","ATS Resume Check"),("js-match","Job Description Match"),("js-career","Skill Gap"),("js-preferences","Job Preferences")]:
            nav(page,route,label);assert no_overflow(page),route+" mobile overflow"
        nav(page,"js-builder","Resume Builder");assert no_overflow(page),"mobile builder overflow"
        if screenshots:page.screenshot(path=str(Path(screenshots)/"seeker-mobile.png"),full_page=True)
        page.set_viewport_size({"width":1440,"height":900});action(page,"logout");heading(page,"How will you use")
        register(page,"hr","browser-hr@example.test")
        if screenshots:page.screenshot(path=str(Path(screenshots)/"hr-overview.png"))
        nav(page,"hr-jobs","Job Openings");expect(page.locator("main")).to_contain_text("Example only")
        action(page,"new-opening");heading(page,"Job Description Builder")
        page.locator("#job-title").fill("Browser Backend Engineer");page.locator("#job-requirements").fill("Python, SQL, REST API")
        action(page,"generate-jd");expect(page.locator("#job-description")).to_have_value(__import__("re").compile("Python"))
        action(page,"save-opening");heading(page,"Job Openings");expect(page.locator("main")).to_contain_text("Browser Backend Engineer")
        nav(page,"hr-screen","Resume Screening")
        page.locator('[data-change="role-toggle"][data-kind="screen"][value="role:10000"]').check()
        page.locator('[data-change="role-toggle"][data-kind="screen"][value="role:10001"]').check()
        page.locator("#screen-upload").set_input_files([str(FIXTURES/"Sample_IT_Fresher.pdf"),str(FIXTURES/"Sample_Design_Fresher.docx")])
        expect(page.locator("main")).to_contain_text("Sample IT Fresher",timeout=60000)
        action(page,"run-screen");expect(page.locator("main")).to_contain_text("Illustrative requirement coverage")
        # Select a review from comparison results, not an unrelated table.
        action(page,"review-candidate");expect(page.locator('[role="dialog"]')).to_contain_text("Original resume attachment")
        with page.expect_download() as dl:page.get_by_text("Download original",exact=True).click()
        assert dl.value.suggested_filename.endswith((".pdf",".docx"))
        page.locator('[data-kind="review"][data-change="role-toggle"][value="role:10000"]').check()
        page.locator('[data-kind="review"][data-change="role-toggle"][value="role:10001"]').check()
        action(page,"save-shortlist");expect(page.locator("#toast")).to_contain_text("Role-specific shortlist saved")
        nav(page,"hr-pipeline","Candidate Pipeline");expect(page.locator("main")).to_contain_text("Shortlisted by job role")
        expect(page.locator("main")).to_contain_text("Python Developer");expect(page.locator("main")).to_contain_text("Java Developer")
        if screenshots:page.screenshot(path=str(Path(screenshots)/"hr-pipeline.png"),full_page=True)
        nav(page,"hr-reports","Reports");expect(page.locator("main")).to_contain_text("Python Developer")
        with page.expect_download() as dl:action(page,"report-csv")
        assert dl.value.suggested_filename.endswith(".csv")
        page.set_viewport_size({"width":390,"height":844});assert no_overflow(page),"mobile reports overflow"
        for route,label in [("hr-overview","Recruitment overview"),("hr-jobs","Job Openings"),("hr-jd","Job Description Builder"),("hr-screen","Resume Screening")]:
            nav(page,route,label);assert no_overflow(page),route+" mobile overflow"
        nav(page,"hr-pipeline","Candidate Pipeline");assert no_overflow(page),"mobile pipeline overflow"
        if screenshots:page.screenshot(path=str(Path(screenshots)/"hr-mobile.png"),full_page=True)
        action(page,"review-candidate");expect(page.locator('[role="dialog"]')).to_contain_text("Original resume attachment")
        assert no_overflow(page),"mobile review overflow"
        action(page,"delete-candidate");expect(page.locator("#toast")).to_contain_text("Candidate and original deleted")
        nav(page,"hr-settings","Account settings")
        action(page,"delete-account");page.locator("#delete-password").fill(PASSWORD);action(page,"confirm-delete-account");heading(page,"How will you use")
        assert not errors,errors
        print("PASS: actual Chromium workflows — 20 desktop/mobile route interactions, authentication, resume editing, exports, template import, ATS/JD/career guidance, preferences, openings, multiple uploads, comparisons, original files, multi-role shortlist, CSV, account and candidate deletion.")
        context.close();b.close()
if __name__=="__main__":
    with tempfile.TemporaryDirectory() as tmp:
        s=socket.socket();s.bind(("127.0.0.1",0));port=s.getsockname()[1];s.close()
        base=f"http://127.0.0.1:{port}"
        env={**os.environ,"RESUMEIQ_DATA_DIR":tmp,"RESUMEIQ_DATABASE_URL":"","RESUMEIQ_COOKIE_SECURE":"false","RESUMEIQ_PUBLIC_ORIGIN":base,"RESUMEIQ_AI_API_KEY":"","RESUMEIQ_AI_MODEL":"","RESUMEIQ_REQUIRE_MALWARE_SCAN":"false","RESUMEIQ_OCR_ENABLED":"true"}
        log=Path(tmp)/"server.log"
        with log.open("w") as f:
            proc=subprocess.Popen([sys.executable,"-m","uvicorn","backend.app.main:app","--host","127.0.0.1","--port",str(port)],cwd=ROOT,env=env,stdout=f,stderr=subprocess.STDOUT)
            try:
                wait_health(base);folder=os.getenv("RESUMEIQ_TEST_SCREENSHOTS")
                if folder:Path(folder).mkdir(parents=True,exist_ok=True)
                run(base,folder)
            except BaseException:
                print(log.read_text()[-4000:]);raise
            finally:proc.terminate();proc.wait(timeout=10)
