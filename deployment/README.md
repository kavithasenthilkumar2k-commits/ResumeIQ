# Deployment — ResumeIQ v1.1

## Windows local evaluation
Open the project folder in VS Code and follow the root README, or execute `deployment/run_local.ps1` from a PowerShell terminal. Install Tesseract and Poppler to enable OCR. Use synthetic test data. The SQLite database and original files persist in data/.

## PostgreSQL without Docker
1. Create a private PostgreSQL 16 database and least-privilege application login with rights to its own database/schema. Install `backend/requirements-postgres.txt`.
2. Set RESUMEIQ_DATABASE_URL to the connection URL, using an encoded password; set RESUMEIQ_DATA_DIR to a private durable directory. Keep secrets in the environment, not committed files.
3. Run Uvicorn from the project root; it automatically creates the initial tables and seed catalogue. To test the adapter, use a **fresh disposable database named resumeiq_test** and set RESUMEIQ_TEST_DATABASE_URL to its URL, then run `python -m unittest discover -s tests -p test_application.py -v`. Never point tests at production.
4. PostgreSQL 16.2 integration and a test pg_dump/pg_restore round trip with matching row counts are verified in this build. A managed/cloud provider, networking, credentials, concurrency and actual production infrastructure remain target-environment checks.

## Docker + PostgreSQL (configuration provided; container engine unavailable here)
1. Install Docker with Compose.
2. Copy .env.example to .env. Set POSTGRES_PASSWORD to a strong random URL-safe password. Do not commit it. Use the same public origin in all settings.
3. Execute `docker compose config --quiet`, then `docker compose up --build -d`.
4. Check `docker compose ps` and run `python deployment/smoke_check.py http://127.0.0.1:8000`.
5. Only port 8000 is bound to loopback; database and original document volumes persist. Never use `docker compose down -v` unless you intend to delete the database and files.
6. OCR tools are installed in the image. For public mode, initialise scanner signatures: `docker compose --profile scanner run --rm clamav-update`. Schedule recurring signature refreshes. Set RESUMEIQ_REQUIRE_MALWARE_SCAN=true and redeploy app. The upload path fails closed if scanning is required but unavailable. Verify signature access and scanning with an approved test fixture before accepting real resumes.

## HTTPS public hosting
Run behind an HTTPS reverse proxy; `nginx/resumeiq.conf.example` is a starting configuration requiring your real DNS name, certificate and paths. Validate with the target nginx installation. Set RESUMEIQ_PUBLIC_ORIGIN to the exact HTTPS URL and RESUMEIQ_COOKIE_SECURE=true. In secure mode API docs are disabled and HSTS is enabled. Keep app/database ports private. FastAPI must run on a Python hosting environment, container or VPS; a static-only hosting plan is insufficient.

Use a single app worker until the in-process rate limiter is replaced with a shared rate limiter. The proxy example adds independent throttling. Limit request body sizes and configure reverse-proxy timeouts according to your tested batch sizes. Do not trust arbitrary forwarded headers.

## Email and AI
SMTP host, port, sender, credentials and TLS must be configured for actual reset email. Test actual mail delivery and one-time token expiry. Optional AI credentials must be set only on the server. The guidance call sends validated public catalogue labels, never original resumes or resume text. External delivery has been tested with mocks; live credentials and provider quality checks are not included in this build.

## Backup and restore
Stop the app before taking consistent offline backups of the database AND private_files folder. Keep backups on encrypted, access-controlled storage; do not share or publish them. The offline SQLite backup script was tested:
```
python deployment/sqlite_backup.py backup ./data /private/path/resumeiq-backup.zip
python deployment/sqlite_backup.py restore ./restored-data /private/path/resumeiq-backup.zip
```
The archive itself is **not encrypted**; encryption is the operator's responsibility. Restore only into a new empty directory and restart the app with RESUMEIQ_DATA_DIR set to it after verification. For PostgreSQL, use the target platform's encrypted database snapshots or pg_dump/pg_restore in addition to separately snapshotting the private file volume while writes are stopped. Verify restore in a disposable environment with the same schema. Account/candidate deletions remove active records and originals; backup retention must separately honor the administrator's deletion policies.

## Outstanding public-launch gates
- Execute actual Docker image build and scanner signature install, nginx/TLS configuration, real SMTP/AI setup and smoke/E2E tests on the target host.
- Run a security review, penetration and load tests with appropriate worker isolation, logging/monitoring, DB backup restore and a shared rate limiter at scale. Parser process limits are not a complete sandbox.
- Validate privacy notices, user consent, recruiter authorisation, retention, account verification, and multi-user organisational access if needed. Accounts currently own their own records. Candidate/attachment and account removal are implemented.
- Review representative Word/PDF layouts including multilingual text. OCR is best effort, English by default. Word editing preserves existing OOXML parts, not pixel-perfect typography. Automated matching is contextual textual evidence, not validated hiring suitability.
- Run browser tests on other target browsers and actual mobile devices. Current Chromium desktop/mobile tests passed.

Do not deploy real candidate data publicly until these gates are met.
