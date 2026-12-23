# Architecture

Browser (HTML, CSS, native JS ES modules) → same-origin JSON/multipart HTTP → FastAPI → SQLite by default or optional PostgreSQL. Private document bytes remain on server disk outside the served frontend directory. The database references files by random IDs; document access is authorized by owner. Session cookies are HttpOnly, SameSite=Strict, and optionally Secure for HTTPS. Passwords use salted PBKDF2; session and reset tokens are stored as hashes.

## Database entities

- users, sessions, password_resets: account identity, role and session management.
- domains, job_roles: shared role catalogue.
- documents: metadata, extracted text and private original file.
- resumes: editable structured content, formatting and optional imported document reference.
- preferences: job seeker preferred role/location/type.
- job_openings: recruiter-owned openings and requirements.
- candidates: recruiter-owned received resumes, name and corrected extraction.
- candidate_shortlists: independent candidate-to-role associations (catalogue and custom job keys).
- screening_sessions: persisted requirement comparisons for historical retrieval.

Each candidate remains in Received. Removing a custom opening removes its shortlist associations but not the candidate or original document. Reports count unique shortlist candidates and role-wise assignments separately.

## API

Interactive OpenAPI: /docs, JSON /openapi.json. All business API paths start /api/v1. 
- /auth: register, login, logout, me, forgot-password, reset-password
- /roles and /analysis: catalogue, ATS, career-fit, JD match
- /documents: upload, original attachment and template-import
- /resumes: CRUD, duplicate, PDF and DOCX export
- /preferences: CRUD (add/list/remove)
- /hr: openings, job-description, candidate upload/list/review, shortlist, screening session, reports and reports.csv

## Analysis

The software compares normalised requirement phrases with resume text and displays human-reviewable excerpts, not semantic or predictive hiring scores. Seeker-facing output uses positive strengths and development suggestions. Text-extraction failure returns an unavailable comparison, not a zero score. Resume originals are never altered by corrections.

## v1.1 additions

- Isolated parser subprocess with POSIX memory/CPU bounds and parent timeout; local Poppler/Tesseract OCR for sparse raster pages.
- Native Word text-edit and export API retains original body/table/package layout and optionally overrides font, size and colour. Structured editor remains independently editable and persistent.
- Contextual requirement matching with curated aliases, limited nearby action evidence and explicit negation checks; illustrative coverage remains transparent. Optional confirmed skill-practice request transmits only catalogue role/skill labels.
- Same-origin security headers, upload and request caps, bounded per-process rate limits, configurable malware scan (fail closed when required), password-reauthenticated account deletion, uploaded-document deletion, candidate deletion with evidence cleanup.
- SQLite offline backup/restore, PostgreSQL 16.2 integration test, CI pipeline, real browser test and reverse-proxy starter configuration.
