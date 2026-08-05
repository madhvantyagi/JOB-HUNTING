# First 80 Companies Outreach Workbook Design

## Objective

Create an Excel workbook containing cold-email drafts for contacts at the first 80 selected companies in the full job-and-contact source workbook. More than one contact may be used per company because broader reach is intentional, but every same-company email must differ materially by recipient function, proof selection, and ask.

## Authoritative writing guidance

Use `/Users/choclate/Desktop/Job Hunting/write_email.md` as the controlling email-writing strategy and template. Apply `chat_memory.md`, `rule.md`, and the prior cold-email memory as mistake-prevention and proof-routing guidance. When guidance overlaps, preserve the concrete structure and wording constraints in `write_email.md` while using prior experience to improve recipient selection, subject choice, truthfulness, and quality assurance.

Every email must pass the recipient, authority, company, position, candidate-evidence, and realistic-ask checks defined in `write_email.md` before it is included.

## Company and opening selection

1. Work from the full source workbook, not only the earlier random 50% split.
2. Select the first 80 unique companies that have:
   - at least one usable email address;
   - at least one software, AI/ML, data, platform, infrastructure, QA/automation, or closely related technical opening;
   - enough job and contact information to write truthfully.
3. Prefer openings requesting approximately zero to three years of experience.
4. Treat a role as a direct target when its stated experience requirement is three years or fewer, or when the requirements are reasonably close to Madhvan's background despite imprecise wording.
5. When the listed opening is clearly too senior or has a hard unmet requirement, keep the company in scope but ask about a closer software, AI, data, or platform opening. Do not claim the senior title or unsupported experience.
6. Exclude contacts with no credible relationship to engineering, technical recruiting, the relevant product area, or the target opening.

## Recipient strategy

Use every credible contact available for each selected company. Tailor by recipient type:

- Direct engineering or hiring manager: role-specific evidence and a direct interview or assessment request.
- Adjacent engineering manager: function-relevant evidence and a request for the responsible hiring manager or a closer opening.
- Recruiter or talent contact: short, forwardable summary and consideration for the exact or closest relevant role.
- Staff or senior engineer: technical proof and a referral or introduction request.
- Founder or executive at a small company: ownership, product-building evidence, and a direct request for a shot.

Same-company messages cannot differ only by greeting or title. Each must change the opening, proof emphasis, company connection, and ask where the recipient's function differs.

## Subject-line system

Do not use the old `Madhvan Tyagi | Job Title` pattern. Choose the subject that best matches the role, recipient, and evidence. Approved families include:

- `Saw this job opening: [Exact Role]`
- `New Grad SWE - AI/LLM Experience`
- `Software Engineer - Python + LLMs`
- `Built and Fine-Tuned Local LLMs`
- `Interested in [Company]'s AI Team` only when current evidence confirms an AI team or AI-focused opening.
- `CS Graduate Interested in [Exact Role]`
- `AI Engineer - [Project Achievement]`
- `Application: [Exact Role] - Madhvan Tyagi`

Minor wording changes are allowed when they make the subject more accurate or concise. The exact job title must still appear in the email body.

Subject routing:

- Exact early-career opening: use `Saw this job opening`, `CS Graduate Interested in`, or `Application` with the exact title.
- Recruiter: prefer `Application` or `CS Graduate Interested in` because it is easy to route internally.
- AI/ML manager or founder: use an AI/LLM proof subject only when the body leads with the same proof.
- Backend/product role: use the role title or `Software Engineer - Python + LLMs` only when Python and LLM systems are relevant.
- Adjacent-opening outreach: use a company/team subject rather than pretending to apply to an unsuitable senior role.

## Email structure

Each email should be concise, normally 130 to 180 words:

1. A very short introduction chosen for the recipient and role, followed by a recipient-aware opener that names the exact role or explains the broader opening request.
2. One primary proof selected for the role:
   - backend/product: CareSphere services, APIs, PostgreSQL, Redis, AWS, testing, deployment, and production debugging;
   - AI/agent/model: WORT, the local-model training pipeline, retrieval, evaluation, and model-building depth;
   - data: structured-data research, SQL/data paths, evaluation, and operational analysis;
   - infrastructure/platform: deployment, observability, reliability, containers, cloud services, and production ownership;
   - healthcare: CareSphere's real caregiver workflows and production constraints.
3. A separate supporting project or professional paragraph when it materially strengthens the case. Personal projects and paid CareSphere work must stay in separate paragraphs. The professional paragraph should naturally begin with `Professionally, I worked...` when used.
4. One confirmed company or opening point. Do not explain the company to its employee or infer internal systems.
5. A direct ask appropriate to the recipient and fit decision.

## Workbook output

The workbook will include:

- `Selected Companies`: one row per selected company with chosen opening, experience requirement, direct-versus-adjacent decision, and source URLs.
- `Email Drafts`: one row per recipient with company, exact job title, recipient and title, recipient type, email, subject, draft, evidence lane, ask type, experience requirement, fit decision, and QA status.
- `Summary`: counts of selected companies, contacts, direct-role asks, adjacent-opening asks, and subject-family usage.

Existing source and reference sheets may be preserved when useful, but the final outreach tabs must be compact and reviewable.

## Quality checks

Before export:

1. Exactly 80 unique companies are selected.
2. Every selected company has at least one email draft.
3. Recipient email addresses are unique within the output.
4. Every draft contains the correct recipient name, company, and exact job title when targeting a listed opening.
5. Direct-role asks are used only when the experience requirement is approximately three years or fewer, or the fit is otherwise reasonably close.
6. Senior or hard-gap roles use an adjacent-opening ask.
7. Same-company messages are substantively different.
8. Subjects follow the approved families and match the proof used in the body.
9. No banned filler, unsupported claims, malformed links, or generic networking asks remain.
10. The workbook is re-imported, inspected, rendered, and visually checked before delivery.
