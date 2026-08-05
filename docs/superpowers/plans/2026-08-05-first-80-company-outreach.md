# First 80 Companies Outreach Workbook Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Build a verified Excel workbook with distinct, recipient-aware cold-email drafts for every credible contact at the first 80 eligible companies in the remaining-company pool.

**Architecture:** A single auditable JavaScript builder imports the source and prior-selection workbooks with `@oai/artifact-tool`, selects companies and contacts, classifies job fit and recipient authority, generates subjects and drafts under `write_email.md`, and exports the final workbook. A separate verifier re-imports the workbook, checks structural and writing constraints, and renders all final sheets for visual review.

**Tech Stack:** Bundled Node.js, `@oai/artifact-tool`, JavaScript, Excel `.xlsx`.

## Global Constraints

- `/Users/choclate/Desktop/Job Hunting/write_email.md` is the controlling writing strategy.
- Use prior outreach memory only as supporting recipient, proof-routing, tone, and QA guidance.
- Select exactly 80 unique companies from the remaining-company pool, in original rank order, with at least one usable technical contact email.
- Include every credible contact for each selected company and make same-company messages substantively different.
- Prefer direct-role asks for openings requiring about zero to three years; use an adjacent-opening ask for seniority or hard-requirement gaps.
- Do not create or send Gmail drafts.
- Use only the bundled `@oai/artifact-tool` runtime for workbook authoring.

---

### Task 1: Select companies, openings, and credible contacts

**Files:**
- Create: `scripts/build_first_80_outreach.mjs`
- Read: `/Users/choclate/Desktop/Companies_Extract/NycJobswithemails.xlsx`
- Read: `outputs/2026-08-04-email-outreach-50pct/NycJobs_50pct_personalized_emails.xlsx`

**Interfaces:**
- Consumes: source workbook job, company, and LinkedIn-contact sheets plus the first-batch company selection.
- Produces: `selectOutreachRows(): { companies: CompanySelection[], contacts: OutreachContact[] }` with exactly 80 unique companies.

- [ ] **Step 1: Add selection assertions before draft generation**

Assert exactly 80 unique companies, at least one credible contact per company, unique recipient emails, technical-category eligibility, and original-rank ordering.

- [ ] **Step 2: Run the builder and confirm the assertions fail before selection is implemented**

Run: `/Users/choclate/.cache/codex-runtimes/codex-primary-runtime/dependencies/node/bin/node scripts/build_first_80_outreach.mjs`

Expected: failure stating that company selection is not yet available.

- [ ] **Step 3: Implement remaining-pool selection and contact classification**

Import the two workbooks, identify companies not marked `Selected` in the first-batch selection sheet, join them to job and contact rows, parse preferred work/personal emails, sort by original rank, and take the first 80 companies with credible technical contacts.

- [ ] **Step 4: Run the selection assertions**

Expected: exactly 80 companies, all with at least one contact, and no duplicate recipient email.

### Task 2: Generate distinct subjects and emails under `write_email.md`

**Files:**
- Modify: `scripts/build_first_80_outreach.mjs`

**Interfaces:**
- Consumes: `CompanySelection` and `OutreachContact` records from Task 1.
- Produces: `buildDraft(company, contact): DraftRecord` containing subject, email body, evidence lane, recipient type, experience requirement, fit decision, ask type, and QA status.

- [ ] **Step 1: Add writing-QA assertions**

Check correct greeting, company, exact job title for direct-role asks, approved subject family, 110-to-200-word length, separate project/professional paragraphs when both are used, realistic recipient ask, raw Gmail-ready links, banned-phrase absence, and same-company text differentiation.

- [ ] **Step 2: Implement experience and fit classification**

Parse explicit experience requirements from available job text. Use `Direct role` for zero-to-three-year or reasonably close openings; use `Adjacent opening` for senior, staff, lead, principal, manager, director, degree, domain, or other hard gaps.

- [ ] **Step 3: Implement recipient-aware proof and ask routing**

Route recruiters, direct managers, adjacent managers, senior engineers, infrastructure/security leaders, and founders according to `write_email.md`. Select no more than two relevant proof lanes per email.

- [ ] **Step 4: Implement the approved subject families**

Choose among `Saw this job opening`, `New Grad SWE - AI/LLM Experience`, `Software Engineer - Python + LLMs`, `Built and Fine-Tuned Local LLMs`, confirmed `[Company]'s AI Team`, `CS Graduate Interested in [Exact Role]`, `AI Engineer - [Project Achievement]`, and `Application: [Exact Role] - Madhvan Tyagi` based on job and recipient context.

- [ ] **Step 5: Generate and validate every draft**

Expected: all draft assertions pass and same-company contacts have distinct opening, proof, company connection, and ask language.

### Task 3: Build, verify, and render the workbook

**Files:**
- Modify: `scripts/build_first_80_outreach.mjs`
- Create: `scripts/verify_first_80_outreach.mjs`
- Create: `outputs/2026-08-05-first-80-company-outreach/NycJobs_first_80_company_outreach.xlsx`

**Interfaces:**
- Consumes: validated `DraftRecord[]`.
- Produces: final workbook with `Summary`, `Selected Companies`, and `Email Drafts` sheets plus verification artifacts in `/private/tmp`.

- [ ] **Step 1: Write the workbook sheets and preserve source URLs**

Create formatted, filterable tables with frozen headers, wrapped email text, compact QA fields, and plain-text source URLs.

- [ ] **Step 2: Export and re-import the workbook**

Use `SpreadsheetFile.exportXlsx` and `SpreadsheetFile.importXlsx` with the bundled runtime.

- [ ] **Step 3: Verify values and writing constraints**

Confirm 80 unique companies, expected recipient count, unique emails, direct-versus-adjacent decisions, approved subjects, exact-title/body consistency, no formula errors, and no malformed links or banned wording.

- [ ] **Step 4: Render every final sheet**

Render `Summary`, representative top/middle/bottom ranges from `Selected Companies`, and representative top/middle/bottom ranges from `Email Drafts`. Inspect every image and repair clipping, widths, row heights, or unreadable formatting.

- [ ] **Step 5: Run the final verifier**

Run: `/Users/choclate/.cache/codex-runtimes/codex-primary-runtime/dependencies/node/bin/node scripts/verify_first_80_outreach.mjs`

Expected: zero problems, 80 companies, all recipient emails unique, and all preview files generated.
