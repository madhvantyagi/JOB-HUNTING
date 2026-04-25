# Chat memory — Madhvan Tyagi (job search)

This file is a living log. Update it as we learn. I will read it when helping with cover letters, resume edits, and role targeting.

---

## PastLearning

*Things that went wrong, were misunderstood, or should not be repeated. Short bullets, dated if useful.*

- **2026-04 (resume research / terminology miss):** We misread a suggested skill as **`gRPC`** and answered about **`GCP`**, then backed it with a **Poland-based** posting that was not the right market context for this search. **Fix:** when the user names a technical skill, confirm the exact term before reasoning from it; and when using job postings to justify resume wording, prefer **US-relevant** roles unless the user is targeting another market.

- **2026-04 (resume hygiene):** We let **skills repeat across sections** (`Python`, `SQL` showed up in both ML and programming skills), which wastes space and lowers information density. **Fix:** keep **ML skills method-focused** (e.g. fine-tuning, retrieval, evaluation, RLVR, transformers) and keep **programming skills stack-focused** (languages, frameworks, infra, databases, testing). Before finalizing any resume version, scan both skill blocks for duplicates.

- **2026-04:** Resume checkers flag “process-only” ML bullets (“engineered pipelines,” “novel approaches”) when **no outcome** is tied to that work. Fix: link pipelines to the **same metrics** already proven elsewhere, or add real counts (papers, experiments, datasets). Avoid filler like “extensive research analysis”; prefer **what the artifact did** (evaluation runs, fair comparisons, reproducible experiments).

- **2026-04 (outreach failure):** A **Cohesion** connection note was drafted **too generic** (only “agents in prod” + loose Cohesion parallel) and **wrong constraint** was assumed once (**200 words vs 200 characters**). It also underused **WORT.nyc**, which is the clearest public proof of deep-research + sub-agents + web intel. **Fix for next time:** (1) Confirm **character vs word** limit on the form. (2) **Skim the founder’s product URL** (e.g. `wort.nyc`) and name **one concrete layer** (Deep Research / sub-agents, Fast Intel web search, investment-report-style use case, Xtreme VM web runs). (3) **Balance** one line on **WORT** (what it does for research/signal) + one line on **production agents** (customer workflows / DB) + one line tying to **their** problem (earnings, alt data, analyst hours). (4) Omit stack buzzwords unless they asked (e.g. say “agents,” not framework names).

- **2026-04 (form question):** “What are you looking for in your next role? / What would you like to avoid?” was answered like a **second resume** (technology list, past employers, skill proof). The question centers on **role fit and environment**: scope of ownership, **industries or problem domains**, **team dynamics**, and **how the team builds software**; “technologies” is only *might include*. **Fix:** Answer those dimensions first. Use tech **sparingly** and only when it clarifies *what kind of workplace you want* (e.g. “teams that measure ML quality in production”), not to restate the resume.

---

## Language

*How to write cover letters and resume bullets so they read like you, not like a template or a model.*

### Tone and voice

- Write in **first person** where natural (“I built…”, “I worked on…”). Avoid stiff third person for cover letters.
- Prefer **concrete nouns and verbs** over abstract praise: name the system, the stack, the user, the outcome.
- **Vary sentence length.** One short sentence, then a longer one with a real detail. Flat rhythm reads synthetic.

### Sounding human (not “AI polished”)

- Cut filler: *leverage, synergy, passion for excellence, robust ecosystem, cutting-edge solutions* unless the job posting uses those words and you mirror them sparingly.
- Avoid **stock openers**: “I am writing to express my interest…” can be one line max; move fast to why this team and what you have already built.
- Do **not** list every technology in one sentence. Pick what matches the role and one proof point each.
- **Specific beats generic:** “scheduling APIs at scale for thousands of users” beats “scalable backend systems” with no context.

### Words employers often respond to

- Outcomes: *shipped, deployed, reduced latency, automated, owned, collaborated with, production, users, metrics, incidents, releases.*
- Responsibility: *end-to-end, on-call, stakeholder, requirements, tradeoffs, constraints.*
- Learning: *debugged, profiled, iterated, documented, reviewed.*

### Words or patterns to use sparingly

- Superlatives without proof: *world-class, revolutionary, unparalleled, deeply passionate about innovation.*
- Buzz stacks with no story: listing eight frameworks in one line.
- **Em dashes (—)** in every sentence. They are fine occasionally; overuse looks like generated copy. Prefer commas, periods, or parentheses.
- Hyphens for compound adjectives are fine (*real-time*, *full-stack*). Avoid long hyphen chains.

### Dashes (your note)

- **Em dash (—):** use rarely, for a sharp aside. Not between every clause.
- **En dash (–):** often used in dates and ranges; in plain prose, “2024 to 2025” or “from X to Y” is fine if you want a cleaner look.
- **Hyphen (-):** standard in technical compounds; keep.

### Make it genuinely better

- Tie **one** company sentence to **one** of your artifacts (CareSphere platform, WORT.AI, ION, LLM research repo) with a fact, not a claim.
- Close with a forward line (what you want to learn there), not a summary of how great you are.

### Form fields: “next role” / “what to avoid”

- **Read the prompt:** These fields ask for **preferences about the job and environment**, not a duplicate of your skills section. Lead with **ownership**, **domains you care about** (e.g. products with real users, research-heavy agents, ops-heavy systems), **collaboration style** (feedback, code review, autonomy), and **practices** (shipping cadence, testing culture, whether ML is measured after deploy).
- **Technologies:** Mention only if the form invites it or if one line clarifies fit (e.g. preference for backend-heavy vs ML-heavy teams). Avoid a comma-list of frameworks.

### Ultra-short outreach (LinkedIn connection, YC forms, ~200 characters)

- **Confirm the limit** (characters vs words). 200 **words** vs 200 **chars** changes everything.
- Lead with **one named artifact**: **WORT.nyc** when the role is research agents / signal from the web (Deep Research + spawned sub-agents, Fast Intel web search; public site also highlights **investment-style** report use cases and VM “Xtreme” web runs). Add **one** line on **production agents** (CareSphere) if space allows.
- Do **not** rely on generic “I build agents” without **WORT** or a **specific Cohesion parallel** (earnings, podcasts, X, analyst hours).
- **curl or open the product URL** before writing so the note matches their language.
- **Do not** pack product copy into a tiny note (lists like “Fast Intel + sub-agents + VM” read like random keywords). Prefer **two short sentences**: who you are, what you built in plain English, why their company, polite ask.
- **If LinkedIn already shows identity,** “who you are” can be **omitted**; the two sentences become: **(1) what you shipped (name WORT.nyc in plain English), (2) why them + ask.** Still **no** comma-separated skill stacks (“DB/API + safe writes + eval”).
- **Assistant failure mode (repeat):** After the user asked to drop the bio, drafts **reverted to keyword soup** and heavy **em dashes**, which breaks the rules above. **Before any outreach:** re-read this subsection and produce **at most two periods**, plain words, **one** WORT detail (e.g. deep research on the web, or report-style output), **one** production line (agents + databases **or** shipping discipline, not both if over budget), **one** Cohesion tie (filings / pods / X / analyst time).

---

## Skills

*Skill names only, grouped by the kind of roles they support. We refine this as we see real job postings and outcomes.*

### Software engineering (backend / platform / full-stack)

- Python  
- Node.js  
- PostgreSQL  
- Redis  
- REST APIs  
- AWS  
- Docker  
- Kubernetes  

### Software engineering (frontend / product)

- React  
- TypeScript  
- JavaScript  

### AI / ML engineering (applied)

- LangGraph  
- LLM fine-tuning  
- GPT-style models  
- NLP  
- RAG (retrieval; vector DBs such as Qdrant)  
- RLVR  
- SFT  
- TensorFlow  
- Scikit-Learn  

### Research / ML (methods)

- Deep neural networks  
- Transformers (BERT, GPT-class)  
- Tabular ML  

### General CS / tooling

- Java  
- C++  
- SQL  
- System design  
- Data structures & algorithms  
- Git  
- Testing (Jest, Cypress, Selenium, Mocha)  

### Domains that match your story (for targeting)

- Agentic workflows  
- Scheduling / workforce systems  
- Real-time systems  
- Information retrieval  

### WORT.nyc (public product story — use in outreach when relevant)

- **Fast Intel / Web_Search:** real-time search, cross-referencing, images, context memory.  
- **Deep_Research:** depth-tiered runs, **dynamic sub-agents**, synthesis; site lists use cases including **investment reports** and business analysis.  
- **Xtreme_Research:** VM, web crawl, spawn agents, file outputs.  
- **Repo / demo:** pair with GitHub / live link when the form allows.

---

## Jobs I applied

*Track applications so cover letters and follow-ups stay consistent. Add one row per application. Status is optional but useful.*

| Link | Company / listing title | Role (how we describe it) | Date applied | Status / notes |
|------|-------------------------|-----------------------------|--------------|----------------|
| | | | | |

**Example row (format only):**

| `https://…` | Acme — Software Engineer, Platform | Backend-oriented SWE; Python/Go services, Postgres, AWS | YYYY-MM-DD | Submitted |

---

## Upcoming interviews (reminders)

*Links and notes for slots coming up. Say “Mercor interview” in chat and we can pull from here.*

| Link | Company / platform | Notes |
|------|-------------------|--------|
| [Mercor — job / interview flow](https://work.mercor.com/jobs/apply/candidate_AAABnZmaFkiKT2ilNrhCgpfo/lascs_c680b71c-78b7-11f0-80e1-12f904e86541) | Mercor | Interview **soon** — open the link before the slot; refresh on posting details, resume match, and a short intro. |

**Full URL (copy/paste):** `https://work.mercor.com/jobs/apply/candidate_AAABnZmaFkiKT2ilNrhCgpfo/lascs_c680b71c-78b7-11f0-80e1-12f904e86541`

---

## Snapshot from resume (context for this chat)

- **Education:** B.S. Computer Science, Queens College (CUNY), Sept 2021 – May 2026.  
- **Experience:** SWE at CareSphere (workforce/scheduling, AI support agent, Redis/Postgres/AWS); ML RA (LLMs for tabular data, fine-tuning); intern at Ingelt Board (APIs, Jest/Cypress, Docker/K8s on AWS).  
- **Projects:** WORT.AI (research agent, LangGraph, Qdrant, RLVR); ION Productivity (React, TypeScript, Supabase).  
- **Location / contact:** Jersey City, NJ; email and LeetCode on resume file.

---

*Last updated: 2026-04-18 (PastLearning: “next role” form answered like resume; Language: form-field guidance)*
