# ResumeIQ v1.1 — Batches D–F validation

Date: 23 December 2026

## Executed and passed

| Check | Result |
|---|---|
| SQLite API suite | 18 tests passed |
| PostgreSQL 16.2 core API suite | 8 tests passed against real TCP PostgreSQL server |
| JavaScript syntax and render checks | Passed, 20 public/workspace rendered routes |
| Actual Chromium browser test | Passed against local Uvicorn server at desktop and all 15 workspace routes at 390 px viewport |
| OCR | Real raster-only PDF processed through Poppler and Tesseract; Python/PostgreSQL extracted |
| Original Word layout | Verified DOCX body edits, font override, table cells, styles.xml, margins and original package parts |
| Evidence | Aliases, negation, exact supporting excerpts, positive seeker suggestions; not a decision engine |
| AI | Mock provider response, public catalogue-only prompt, rejection of unknown skills, local fallback |
| Security/privacy | Cross-account authorisation, upload validation, scanner fail-closed mode, headers, rate limit, request size, candidate/original/account removal |
| Backup | Offline SQLite backup/restore, restored original attachment byte-for-byte; PostgreSQL pg_dump/pg_restore verified matching counts across seven tables |
| Password reset | Mock email delivery, one-time token, old session revoked, new password works |
| Deployment files | Compose and CI YAML parsed, live application health/static requests |
 
Real browser suite exercises onboarding, both role accounts, structured editing and export, import and native Word export, ATS/JD/career fit, practice guidance, preferences, profile, job opening, bulk files, original attachment, multi-role comparison and shortlist, reports, mobile layout, deletion. An intrinsic mobile table width issue was detected, corrected, and retested. Desktop and mobile screenshots were inspected for overview, builder and pipeline.

## Limits and unexecuted checks

- No Docker daemon in the build environment. Compose/image execution, scanner signature update, TLS/proxy on a real host, public deployment and deployment load tests remain to be run. PostgreSQL itself was executed and verified independently.
- No real SMTP or AI credentials. Integration exercised using mocks and local fallback. The core recommendation engine uses local contextual rules and curated aliases, not a trained hiring classifier. Current optional AI is coaching advice rather than a candidate-ranking provider.
- OCR English by default and capped at five image-only pages per PDF; tool/language availability and OCR quality depend on deployment.
- Native Word package text editing preserves existing layout structures; no guarantee of exact rendering, especially text overflow, mixed formatting, fields, drawings and imported PDFs. Word source templates are linked to their publishers, not bundled without permission.
- Chromium version used: 158.0.8127.0. Cross-browser/device compatibility and full accessibility audit remain pending.
- Antivirus fail-closed behavior tested with scanner absent; no real ClamAV engine or signatures were available in the test environment. Production security review, consent/retention, organizational access and load testing remain required. Parser local subprocess isolation is not a full security sandbox.

The original feature lock remains the approved visual/functional baseline; v1.1 extends the implementation without adding new navigation pages.
