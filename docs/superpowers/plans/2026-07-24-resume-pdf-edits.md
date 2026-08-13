# Resume PDF Edits Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Regenerate the AI, forward-deployed, and opinion resume PDFs with the requested subtitle, portfolio, and extracurricular edits while preserving the existing layouts and content.

**Architecture:** Keep Markdown sources as the reproducible source of truth and use `scripts/md_resume_to_pdf.py` for all final PDF generation. Reconstruct only the stale/missing source variants from their current PDF text, then validate page count, required text, and rendered page images.

**Tech Stack:** Markdown, Python, ReportLab, Poppler `pdftotext`/`pdfinfo`/`pdftoppm`.

## Global Constraints

- AI and FD extracurricular wording: “Won Hack Knight (Queens College) by fine-tuning an SLM with GSPO; through ACM, helped CS students present projects to business majors and collaborate across disciplines.”
- Remove the “Forward Deploy Engineer” subtitle only from the AI resume.
- Add `portfolio: [madhvanTyagi.info](https://madhvanTyagi.info)` to AI, FD, and OP contact blocks.
- Preserve the OP resume’s existing extracurricular section.
- Keep AI and FD to one page; preserve OP’s existing two-page content.
- Generate PDFs with `scripts/md_resume_to_pdf.py`.

### Task 1: Synchronize resume Markdown sources

**Files:**
- Modify: `MadhvanTyagiResume_ai2.md`
- Create: `MadhvanTyagi_fd.md`
- Create: `MadhvanTyagi_op2.md`

- [ ] Add the AI portfolio line and approved extracurricular wording while leaving its AI project/work content intact.
- [ ] Create the FD source from its current one-page PDF content, retaining the subtitle, adding the portfolio line, and using the approved extracurricular wording.
- [ ] Create the OP source from its current two-page PDF content, adding only the portfolio line and retaining its existing extracurricular entries.

### Task 2: Generate and validate PDFs

**Files:**
- Create: `Resumes/MadhvanTyagi_ai2.pdf`
- Create: `Resumes/MadhvanTyagi_fd.pdf`
- Create: `Resumes/MadhvanTyagi_op2.pdf`

- [ ] Render each source with `scripts/md_resume_to_pdf.py --compact`.
- [ ] Confirm AI and FD are one page and OP remains two pages.
- [ ] Extract text and confirm subtitle, portfolio, GSPO, and extracurricular requirements.
- [ ] Render final PDFs to PNG and inspect for clipping, overlap, or unreadable text.
