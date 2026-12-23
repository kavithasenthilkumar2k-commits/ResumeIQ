# ResumeIQ — locked design and feature baseline

**Baseline:** v1.0 design approval, 23 December 2026.  
**Status:** interactive HTML prototype, not a deployed production application.  
**Change control:** preserve this page structure, workflows, and design palette. Add, remove or redesign features only on the project owner's explicit request.

## Design lock

- One product, two workspaces, with role selection as the first screen.
- Minimal green-and-white design: primary green #16774E, dark green #0F5C3B, off-white #F7F9F7, white #FFFFFF, border #DFE6E1, charcoal #203029. Preserve current typography, compact controls, neutral tables and unobtrusive sidebar.
- No gradients, decorative illustrations, excessive cards or duplicated counts.
- Top navigation retains Switch role and the profile. Account Settings contains profile details, without a separate Workspace card.
- Interview Readiness Check is excluded.

## Job Seeker — locked pages

| Page | Approved functionality |
|---|---|
| Overview | Career stage and target field; resume builder, career-fit upload entry point, recent resumes and tools. |
| Resume Builder | Editable resume sections, live preview, draft, PDF print/download, import entry point, fixed structures based on public resume references. Students, interns, freshers, experienced professionals and career switchers. |
| My Resumes | Edit, duplicate, remove and manage resume variants. |
| ATS Resume Check | Formatting, readability and improvement guidance; no guarantee of ATS success. |
| Job Description Match | Resume versus specifically supplied JD; positive improvement language. |
| Skill Gap & Career Fit | Select one or more desired domains → upload PDF/DOCX or use current resume → extract/review text → suggest suitable roles in selected domains and related alternative roles → positive strengths and learning suggestions. No HR-style evidence-status labels. |
| Job Preferences | Add/remove preferences containing domain, role, location and employment type; save suggested roles. No live job board. |
| Account Settings | Profile and career details. No Workspace card. |

## Resume template source policy

Use publicly available company-published template collections and resume guidance, primarily relevant to Indian applications. Preserve the distinction between an actual published template and employer guidance. Do not represent a generic format as an official hiring-company template. Do not recreate proprietary template artwork or claim endorsement.

- Naukri India student template collection: https://www.naukri.com/naukri360/resume-templates/student
- Microsoft official Word resume templates: https://support.microsoft.com/en-us/word/use-a-template-to-create-a-resume
- Google resume structure guidance: https://services.google.com/fh/files/misc/resumetipshandout2016.pdf
- Accenture India recruiting guidance: https://www.accenture.com/in-en/blogs/blogs-careers/what-happens-to-a-resume-after-you-click-submit
- CBSE educational sample format (India): https://cbseacademic.nic.in/web_material/Curriculum20/publication/srsec/emp-XII.pdf#page=13

The prototype links to the sources and previews fixed, generic content structures; it does not redistribute employer-owned templates or copy exact proprietary layouts.

## HR Professional — locked pages

| Page | Approved functionality |
|---|---|
| Overview | Select one or more job roles to display; Received and role-specific shortlist summary. No total job opening count or Needs Review count. |
| Job Openings | Initially empty with grey non-editable example rows; add/view/delete actual custom openings. Deleting an opening removes its role-specific assignments but preserves original resumes. |
| Job Description Builder | Define a vacancy with role, employment type, location, experience, skills and description. |
| Resume Screening | 1. Select one or more job roles (predefined roles or custom openings). 2. Upload multiple PDF/DOCX resumes or choose received files. 3. Extract resume information. 4. Display illustrative requirement-coverage scores and supporting text. 5. HR manually reviews and shortlists by one or more roles. HR can edit role requirements for the screening session. |
| Candidate Pipeline | Received list has all resumes without job roles; original attachment can be viewed/downloaded. Shortlisted candidates appear under one or more applicable job roles, while remaining in Received. No separate Shortlist sidebar. |
| Reports | Role-wise shortlist summaries, candidate records and CSV export. |
| Account Settings | HR profile/company details. No Workspace card. |

## Shared role catalogue

120 predefined roles: 20 Software/IT, plus 10 each for Engineering/Manufacturing, Finance/Accounting, Banking/Insurance, Sales/Marketing, Human Resources, Design/Creative, Healthcare, Education, Operations/Logistics and Administration/Customer Service. The role requirements are illustrative starting points, not verified employer or regulatory requirements. Specific openings and HR-edited requirements override defaults in the HR screening session.

## Analysis boundaries and implementation

- The prototype runs in an open browser tab, without a server or account database. Uploaded files stay local and original attachments remain available in that session.
- Best-effort local text extraction supports simple text PDFs and DOCX. Scans, complex encodings, legacy DOC and some PDFs need manual pasted text; extraction failure is not treated as zero coverage.
- Role suggestions and HR percentages use equal-weight keyword overlap against example role requirements. HR evidence statuses distinguish contextual text, limited evidence and no matching text. These are not proof of skill, eligibility, automated hiring scores or final hiring decisions. HR must review evidence and make decisions manually.
- Seeker-facing results are positive role suggestions, relevant strengths and skills to build; detailed negative evidence-status labels appear only on HR side.
- ATS and specific JD-match reports remain clearly labelled illustrative sample views. Production-grade parsing/OCR, validated occupational role requirements and qualification logic, durable storage, authentication, privacy/access controls, reliable template import and export, and backend analysis remain implementation work.
- No hiring decision is automated and no guarantee of job eligibility or ATS passage is offered.

## Validation

JavaScript checks cover all 16 navigable page routes, 120 roles, domain selection, recommendations, preferences, template source selection, PDF/DOCX test extraction, HR multi-role screening, attachment review, role-specific shortlist, job creation/deletion and reporting. Full browser visual verification was unavailable in this execution environment.

## Approved subsequent customization addition
Import permitted external PDF/DOCX/DOTX templates with best-effort structure extraction. Edit fonts, sizes, accent colors, margins, spacing, headings, bullet style, page size, section ordering/visibility and layout; export PDF and DOCX. Keep content separate from formatting. Original template fidelity is not guaranteed.

## v1.1 implementation update (D–F)
The locked prototype and all approved navigation remain unchanged. The functional application now uses durable authenticated storage, original-file review, real local OCR when installed, contextual role evidence, source Word layout editing, explicit deletion/privacy controls and deployment/test tooling. This update supersedes the prototype-only limitations above where verified in docs/VALIDATION.md. AI provider credentials, actual Docker deployment and full public security verification remain separate operational gates.
