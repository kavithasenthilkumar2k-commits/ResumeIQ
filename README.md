# ResumeIQ — source project v1.1 — Batches D–F

A tested local full-stack application based on the locked ResumeIQ design. It has two workspaces (Job Seeker and HR Professional), a shared catalogue of 120 roles, private persistent resume storage, editable resume content and formats, PDF/DOCX exports, resume analysis, multi-role screening and manual shortlisting.

## Run locally (Windows / VS Code)

Prerequisites: Python 3.11 or 3.12, a terminal, and internet access to install dependencies. Node.js is optional, only needed to run the frontend checks. A separate frontend server, database installation, or API key is not needed for the default local application.

1. Extract the ZIP. Open the **ResumeIQ** folder (the folder containing this README) in VS Code.
2. Open Terminal → New Terminal (PowerShell):

```powershell
py -m venv .venv
.\.venv\Scripts\python.exe -m pip install --upgrade pip
.\.venv\Scripts\python.exe -m pip install -r backend/requirements.txt
.\.venv\Scripts\python.exe -m uvicorn backend.app.main:app --host 127.0.0.1 --port 8000
```

3. Open **http://127.0.0.1:8000/** in your browser.
4. Choose your workspace, create an account and sign in. To test both workspaces use two distinct email addresses. Accounts have one immutable role; switching workspaces requires signing in to the appropriate account.
5. Use Ctrl+C in the terminal to stop the local server. Run the last command again to restart; saved data is retained.

On macOS/Linux, use `python3 -m venv .venv`, then replace `.\.venv\Scripts\python.exe` with `.venv/bin/python`.

The first startup automatically creates the SQLite database and seeds the role catalogue. Data is written to `data/resumeiq.sqlite3` and uploaded documents to `data/private_files/`. Do not commit or publish this data folder. The source archive contains no real user or candidate records.

## Project layout

```
ResumeIQ/
  frontend/
    index.html                   HTML entry point
    src/
      main.js                    Routing + interaction dispatch
      state.js                   Workspace state
      styles/                    Locked palette and responsive app CSS
      pages/
        common.js                First page, login/account settings
        builder.js               Editable resume builder / My Resumes
        seeker.js                ATS, JD match, career fit, preferences
        hr.js                    Roles, openings, screening, review, pipeline, reports
      components/ui.js           Reusable UI
      services/api.js            HTTP client, upload, export
    tests/render.test.mjs        Page rendering checks
    package.json                 Frontend validation commands
  backend/
    app/
      main.py                    FastAPI application, static frontend
      api/                       Auth, documents, resumes, preferences, analysis and HR endpoints
      core/                      Settings, schema validation, DB and session security
      intelligence/              Resume extraction and requirement matching
      services/                  Role catalogue, password reset mail and optional AI
      storage/                   Private uploaded file handling
      exports/                   PDF/DOCX generation
    requirements.txt
    constraints-tested.txt       Optional tested dependency constraints
    requirements-postgres.txt
    requirements-dev.txt
  database/
    schema.sql                   Database schema
    seeds/roles.json             120 roles across 11 domains
  tests/test_application.py      API integration tests
  tests/test_advanced.py         OCR, Word, privacy, backup and security tests
  tests/browser_e2e.py          Chromium workflows
  deployment/                    Local runner, proxy, backup, smoke checks
  .github/workflows/ci.yml        Automated validation workflow
  docs/                          Feature lock, architecture, testing notes
  .env.example                   Environment variable reference
  .gitignore
  Dockerfile
  compose.yaml
```

## Functionality and data flow

- Job Seeker: choose a career stage and domains; build or import a resume; edit format, fonts, sizes, colour, content, order, visibility, spacing, margins and layout; export; save drafts; get checklist-based ATS guidance, JD comparisons and role recommendations; add/remove job preferences.
- HR: select multiple roles (20 software/IT, 10 each in ten other domains); create/edit/delete openings; upload PDF/DOCX; review original files and extracted evidence; manually shortlist a candidate for one or more roles; keep every original in Received; export role-wise reports.
- Password reset email works when an SMTP server is configured. The default installation reports that mail is not configured. Password reset flow is tested with mocked delivery.
- Matching is deterministic, contextual requirement coverage with curated aliases and negation checks, not automated hiring or a validated ATS score. Local OCR supports scanned PDFs when Tesseract and Poppler are available (English by default; up to five image pages per file). Review OCR against originals. Word DOCX/DOTX sources support original-layout text editing with optional font overrides and editable Word download, in addition to the structured builder. Complex PDF layouts are reconstructed, not recreated exactly. Source resources are linked rather than redistributed; review imported layouts and exported files.

## Configuration

The backend reads operating-system environment variables. Copying `.env.example` alone does **not** set them for a direct Uvicorn run. Set necessary variables in your terminal, for example:

```powershell
$env:RESUMEIQ_DATA_DIR = "C:\ResumeIQData"
$env:RESUMEIQ_PUBLIC_ORIGIN = "http://127.0.0.1:8000"
```

Keep the local default with no DB URL. For PostgreSQL, install `backend/requirements-postgres.txt` and set `RESUMEIQ_DATABASE_URL` to a valid private database connection string. Core API integration tests have been executed against a real PostgreSQL 16.2 server as well as SQLite.

An optional generic job-description drafting service and seeker practice-guidance service use `RESUMEIQ_AI_API_KEY`, `RESUMEIQ_AI_MODEL` and `RESUMEIQ_AI_BASE_URL`. It defaults to a local draft generator and sends no uploaded resumes to an external provider. Optional seeker practice guidance sends only validated catalogue role and skill names after the user confirms; the AI transport and fallback are tested with a mock, not a live API key. Never put a real key in frontend files or version control.

## OCR and original-layout editing

- Install Tesseract OCR and Poppler (the `tesseract` and `pdftoppm` executables) and ensure both are on PATH. The Dockerfile installs these tools. For Windows, install approved releases of both utilities; optionally set `RESUMEIQ_TESSERACT` and `RESUMEIQ_PDFTOPPM` to their full executable paths. Default OCR language is English; use RESUMEIQ_OCR_LANG with installed language packs. Scanned pages are processed locally, with limits and a manual correction path.
- Import Word DOCX/DOTX. **Apply imported format and sections** opens the structured editor. **Edit original Word layout** edits body text blocks in the original package while retaining other Word parts such as tables, styles, media and section properties. Download the edited DOCX, then re-import it if needed. Native output is best effort and does not recreate arbitrary PDF geometry, Word field codes, drawings, textbox text or all complex mixed-run formatting.
- For PDF export, requested installed TrueType fonts are used where supported; other fonts fall back to compatible installed fonts. Word output stores the chosen font. Exact preview/export pagination and multilingual shaping depend on font and renderer.

## Tests

From the project root:

```powershell
.\.venv\Scripts\python.exe -m pip install -r backend/requirements-dev.txt
.\.venv\Scripts\python.exe -m unittest discover -s tests -p "test_*.py" -v
cd frontend
npm run check
npm test
cd ..
.\.venv\Scripts\python.exe -m playwright install chromium
.\.venv\Scripts\python.exe tests/browser_e2e.py
```

The browser test starts a temporary local server with synthetic accounts and data. If you use an existing Chromium binary, set RESUMEIQ_TEST_CHROMIUM to its path. PostgreSQL core tests require a disposable database named resumeiq_test and the optional requirements; see deployment README. API docs are at http://127.0.0.1:8000/docs in local mode. The application does not need Playwright or Node.js to run. See [validation](docs/VALIDATION.md) for exact pass counts and scope.

## Deployment

The Dockerfile and Compose configuration include PostgreSQL, OCR, health checks, optional ClamAV scanning and persistent volumes. YAML is parsed and PostgreSQL is verified independently. The actual container build and live public deployment are not executed here. Follow [deployment notes](deployment/README.md), including TLS, scanner configuration, backups, privacy and load/security verification. Use synthetic data until public-launch requirements are satisfied.

## Sample files

The synthetic PDF/DOCX resumes in `tests/fixtures/` are provided for testing uploads, analysis and shortlisting. They are not employer-endorsed templates.
