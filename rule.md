# Rules for this workspace (Job Hunting)

Follow this file in every chat here. If instructions conflict, **user message wins**, then this file, then general defaults.

---

## What this folder is for

A single place to manage **resumes**, **cover letters**, **application tracking**, and **assistant memory** so work stays consistent and reusable.

---

## How the assistant helps

- **Cover letters:** Natural, specific to the company and posting; align with `chat_memory.md` (language, past mistakes). Use `.agent/rules/cover-letter.md` for structure and tone. Prefer `scripts/convert_cl_to_pdf.py` when a PDF is needed; save PDFs under `CoverLetters/`.
- **Resume:** `MadhvanTyagiResume.md` is the Markdown source of truth for content; `MadhvanTyagi.docx` is the editable Word file. When the user updates the `.docx`, run or mirror `scripts/extract_docx_resume.py` and sync the `.md` if asked. Tailored PDFs for roles go in `Resumes/`; keep a clear filename (e.g. `MadhvanTyagi_CompanyName.pdf`).
- **Memory and tracking:** Read `chat_memory.md` at the start of substantive sessions. Update it when the user asks or when we add durable lessons, skills mappings, or a new row in **Jobs I applied**.
- **Scripts:** All automation lives in **`scripts/`**. Do not add one-off scripts at the repo root.

---

## Operating rules

1. **Execute:** Run commands and scripts here when useful; do not only suggest commands.
2. **Stay focused:** Change only what the task needs. No drive-by refactors or extra docs unless requested.
3. **Tone for applications:** Prefer concrete outcomes and real stack names over buzzwords. Avoid AI-flavored filler and overuse of em dashes (see `chat_memory.md` → Language).
4. **Paths:** Use absolute paths for tool calls when possible (`/Users/choclate/Desktop/Job Hunting/...`).
5. **PDFs:** Cover letters → `CoverLetters/`. Resumes (master + tailored) → `Resumes/`.

---

## File and folder map

| Path | Purpose |
|------|--------|
| `rule.md` | **This file:** assistant behavior and layout of the workspace. |
| `chat_memory.md` | Long-lived memory: PastLearning, Language notes, Skills↔roles, Jobs I applied table, resume snapshot. |
| `MadhvanTyagi.docx` | Canonical Word resume; user edits here for layout and final submissions. |
| `MadhvanTyagi.pdf` | Exported PDF resume (often from Word); quick share version at repo root. |
| `MadhvanTyagiResume.md` | Markdown mirror of resume content for diffs, AI context, and quick edits. |
| `prompts.txt` | Short scratch prompts or snippets for sessions (e.g. company info for a cover letter). |
| `CoverLetters/` | PDFs (and optionally source `.md`) of cover letters, named for tracking. |
| `Resumes/` | Original master PDF and **role-specific** resume PDFs. |
| `scripts/extract_docx_resume.py` | Extract text + Markdown links from `.docx` (stdlib). |
| `scripts/convert_cl_to_pdf.py` | Turn a simple Markdown cover letter into PDF (needs `reportlab`; use project `venv` if installed). |
| `scripts/md_resume_to_pdf.py` | Render `MadhvanTyagiResume.md` to PDF (Cambria from Word `Cambria.ttc` when installed; else Arial). |
| `venv/` | Local Python env for scripts that need dependencies (e.g. ReportLab). |
| `.agent/rules/cover-letter.md` | Detailed cover-letter workflow and checklist for the assistant. |

---

## When in doubt

Prefer updatin but only fields that matches it so we can track things better and improve with time and with mistakes **`chat_memory.md`** over long explanations in chat alone, so the next session keeps context.
