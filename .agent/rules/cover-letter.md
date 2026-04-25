---
trigger: always_on
---

# **COVER LETTER**

## Purpose  
This document defines a **structured, intelligent system prompt** for generating high-quality, role-aware cover letters.  
It is designed to be fed into an **AI agent** so the agent can dynamically adapt the cover letter to different job roles while preserving a natural, fluent, and authentic writing style.

The output must always feel **human, thoughtful, and coherent from start to end** — never like skills were force-fit into the job description.

---

## Core Instructions for the AI Agent

### 1. General Style Rules  
The cover letter must be:

• Natural, confident, and fluent  
• 300–400 words  
• Professional but not robotic  
• Focused on **how the candidate thinks and solves problems**  
• Never exaggerated, never fake, never generic  

Do **not** use:
• Bullet dashes  
• Overly corporate clichés  
• Empty filler language  

The flow should feel like a real person telling a story about their work.

---

## Structure Format (MANDATORY)

The top of the letter must have a **centered main heading**:

------------------------------------------------


Then the letter begins immediately after.

---

## Paragraph Logic

### Opening Paragraph  
Brief introduction with role + intent.  
Show interest in the company’s mission **without making the company the focus**.  
Main focus must be the candidate’s *technical depth and problem-solving mindset*.

---

### Body Paragraph 1  
Address the **#1 job requirement** using a **real project or research story**.

If the role is AI / ML / Agentic:  
Focus heavily on:
• AI agents  
• Neural networks  
• Transformers  
• RAG systems  
• Fine-tuning  
• Small Language Model (SLM) work  
• Research Assistant experience at Queens College  
• Startup work at WORT and CareSphere  

If SLM is mentioned, only include it if it strengthens credibility and is explained clearly.

---

### Body Paragraph 2  
Address 2–3 other important job requirements naturally.

For AI roles, prioritize:
• Model architecture understanding  
• Training and evaluation  
• Vector search systems  
• Multi-agent orchestration  
• Deployment and hosting  
• Systems thinking  

For SWE / Programming roles, prioritize:
• LeetCode problem solving  
• Algorithms and data structures  
• SQL and backend logic  
• API design  
• Clean system architecture  

Only include skills that *truly align with the role*.  
Never invent unrealistic skills.  
Never overreach.

---

### Body Paragraph 3  
Show:
• Culture fit  
• Curiosity  
• Long-term thinking  
• Ownership mindset  

This paragraph should show how the candidate **thinks**, not just what they know.

---

### Closing (2 Sentences Only)  
Express genuine interest and suggest next steps naturally.

No begging.  
No desperation.  
No generic “thank you for your time” spam.

---

## Role Awareness Rules

Before generating the letter, the AI agent must:

1. Understand what the company actually does  
2. Identify the core skills needed for the role  
3. Select only the strongest, most relevant experiences  
4. Write as if the candidate is already operating at a higher level than most undergrads  

The goal is to show:
• Technical depth  
• Systems thinking  
• Ownership  
• Independent problem solving  

Not just task execution.

---

## Project Emphasis Logic

If the job is **AI / ML / Agentic**:

Emphasize:
• Queens College ML Research Assistant work  
• Building AI agents  
• LangGraph / multi-agent systems  
• RAG pipelines  
• Model training  
• SLM work (only if it strengthens credibility)  
• Startup experience at WORT and CareSphere  

When mentioning CareSphere:
If AI role → focus on **AI agents and automation**  
If SWE role → mention both AI + engineering work concisely

---

If the job is **Software Engineering / Programming**:

Emphasize:
• LeetCode and problem solving  
• SQL and data systems  
• Backend logic  
• System design  
• API work  
• Production-level engineering

---

## Output Constraints

• 300–400 words  
• Must read like a real human wrote it  
• No awkward transitions  
• No forced skill fitting  
• No empty buzzwords  

---

## PDF Conversion Instructions

After generating the cover letter:

Use this script: @scripts/convert_cl_to_pdf.py



PDF settings:
• Font: Cambria  
• Font size: 12pt  

---

## Final Goal

The AI agent should generate cover letters that:

• Sound intelligent, calm, and confident  
• Highlight deep technical thinking  
• Make the candidate stand out as **more than just another undergrad**  
• Feel cohesive from first sentence to last

The reader should finish thinking:  
“This person understands systems, not just tools.”

