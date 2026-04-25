# Interview Prep — Geodo.ai

**Format:** 30-min call with Nadav Shanun (Co-founder, CEO)
**Company:** Geodo.ai — AI-native GTM platform, backed by Entrepreneurs First (EF F25), San Francisco
**Date prepped:** 2026-04-20

---

## 1. Who Is Nadav

- Moved from Israel ~3 years ago. EF F25 cohort (Entrepreneurs First — a respected SF accelerator that matches co-founders and backs them early).
- Background is electrical/robotics engineering (UCF), multiple NASA programs (L-SPACE, Cape Canaveral), and hardware/firmware work.
- Now pivoting fully into AI software. Geodo is his most serious startup bet so far. EF backing with $125K initial funding.
- He's young, ambitious, and building fast. He's not a traditional sales person — he's a technical founder trying to solve a GTM problem he personally experienced.
- He posted on Indie Hackers himself: "living through the GTM grind himself, Nadav built Geodo to be the tool he desperately wished existed."

**Read him as:** A builder who hates busywork and wants to give founders their time back. He'll probably respect directness, real technical depth, and people who've shipped things in production.

---

## 2. What Geodo Is Building

**Core idea:** An AI "digital twin" of your GTM workflow. It watches how you actually do outreach (screen recording + AI), learns your patterns, your voice, your ideal customer profile, and then automates that exact behavior so you're not copy-pasting LinkedIn messages all day.

**The problem they're solving:** Early-stage founders spend 60-70% of their day on GTM busywork — cold outreach, follow-ups, pipeline updates. Geodo handles execution so founders can focus on product and conversations that actually close deals.

**How it works (product layer):**
- Drop your website, Geodo maps your GTM automatically
- Natural language commands to run outreach sequences
- Real-time pipeline visibility (connects to Salesforce, HubSpot, Apollo, Stripe)
- The AI learns your voice, your buyers, your deal patterns
- Proactive: sees a prospect opened your email, cross-references their LinkedIn, drafts the right follow-up at the right time

**Where they are:** Very early. $125K EF seed. The product is live (geodo.ai has a demo), but they are still in early customer phase. You'd be one of the first engineers or early team members.

---

## 3. The Market They're In

The GTM AI space is crowded — Apollo, Clay, Outreach, Salesloft, and now HubSpot/Salesforce building AI natively. What makes Geodo's angle different (if it works) is the "learns from YOU specifically" piece. Most tools give you templates. Geodo is trying to clone your actual workflow.

The EF thesis is usually: find a specific, painful, repeated problem and build the most precise tool for it. Geodo's specific bet is on the personalization angle in outbound.

**You should know going in:** The category is real and growing. The differentiation is still being proven. That's fine — it's early stage.

---

## 4. Why Your Background Is Directly Relevant

Don't just say "I build AI things." Connect specifically:

| What Madhvan built | Why it maps to Geodo |
|--------------------|----------------------|
| WORT.AI — LangGraph state machine, parallel agents, BFS research trees, reviewer loops | Geodo is an agentic system. The same architecture questions (state machines, routing, reviewer loops, parallel execution) apply to a GTM agent that needs to track prospects, decide when to follow up, and handle branching conversations. |
| RLVR fine-tuning on Qwen (71% → 94%, beat GPT-5.1) | Geodo's personalization layer needs good model behavior. Fine-tuning for specific task quality is exactly the kind of work that makes a GTM agent sound like *you* instead of a template. |
| CareSphere AI Employee — autonomous agent with write-access DB operations, voice/text support tickets, 5000+ caregivers | This is a deployed production AI agent. Geodo is trying to build a production AI agent for GTM. The problems (reliability, edge cases, user trust in agent actions) are the same class of problem. |
| Redis caching, 80% load reduction, real traffic | Early startups need engineers who've debugged production at scale, not just built demos. |

---

## 5. Likely Questions and How to Answer Them

### "Tell me about yourself."
Keep it to 90 seconds. Lead with what you've shipped, not your resume.

> I'm finishing my CS degree at Queens College in May. The last couple years I've been building things in production — a workforce management platform at CareSphere that runs for 5000+ caregivers, and WORT.AI which is an AI research agent I built from scratch with my co-founder. On the research side I worked with a team of PhDs on LLM fine-tuning and we beat GPT-4's base performance on the task. I'm most drawn to early-stage work where the problem is real and the team is small.

---

### "What have you built that's most relevant to what we're doing?"

Talk about WORT.AI but frame it through the agentic lens, not the product pitch lens.

> WORT is an agentic research system. The core problem was: how do you get an AI to behave like it's actually thinking through a problem, not just doing one retrieval pass? I built a LangGraph state machine where a planner decomposes the goal, spins up one agent per sub-query, each agent does a BFS research tree, and a reviewer loop catches when the research is drifting. That same architecture question — how do you build an agent that branches, checks its own work, and knows when to stop — is the exact question you're dealing with in a GTM agent. The hard part is always the state management and the recovery from wrong turns.

---

### "Why Geodo? Why GTM?"

Be honest that you've used the product/seen the problem, and connect it to the kind of work you want to do.

> I've watched founders at early-stage companies spend hours on outreach that goes nowhere. The problem is real. What interested me about Geodo specifically is the personalization angle — that the system learns from you rather than giving you a template. That's the harder and more interesting version of the problem. The template tools already exist. Building something that actually mimics your judgment is a different class of challenge, and technically it's the kind of thing I've been working on.

---

### "What do you know about how we're building the product?"

Show you've done research. Don't recite the website back at them.

> From what I've read and seen in the demo — you're using screen recording plus AI to learn actual outreach patterns, and then automating those specific behaviors rather than templating them. The integration layer (Salesforce, HubSpot, Apollo) means the pipeline view is real, not just a mock. The interesting engineering problem is probably the learning loop: how do you make sure the AI's behavior drifts toward better versions of the user's style over time, not worse ones.

---

### "What's your experience with agents in production?"

> At CareSphere I shipped an autonomous AI agent that handled real support tickets and could execute write-access database operations — updating schedules, adjusting pay. That's the part people underestimate: getting an agent to take consequential actions reliably, not just generate text. The trust layer — when does the agent act vs. when does it ask — is the hardest problem. We solved it with a review-before-commit pattern on write operations.

---

### "What are you technically strongest in?"

Pick three things and don't list eight.

> Python backend and the AI layer — agents, retrieval, fine-tuning. I'm also solid on full-stack (React, Node, Postgres, AWS) which means I can own a feature end-to-end without handing off. And I've done enough model work (RLVR on Qwen, evaluation pipelines, the research) that I can work close to the model layer when needed, not just API calls.

---

### "What's a hard technical problem you've solved?"

Use the WORT retrieval story from your Q2 answer. It's concrete, has a specific failure, a specific fix, and a number at the end.

---

### "Are you okay working at a very early-stage company?"

> Yes, and I'd prefer it. Most of what I've done has been in small teams where I owned the whole thing. I'd rather have real responsibility early than wait for a scoped ticket at a big company.

---

### "What's your timeline?" 

> Graduating May 2026. Ready to start full-time right after, or part-time before if the timing works.

---

## 6. Questions to Ask Nadav

These are genuine questions, not softballs. Ask 2-3.

1. **"The personalization angle is what makes Geodo interesting to me — how are you actually building the 'learning from you' piece? Is it the screen recording approach or has that evolved?"**
   *(Shows you understand their technical bet and want to know where it actually is.)*

2. **"What's the biggest thing breaking right now in the product? What does the team spend most of its debugging time on?"**
   *(Early-stage founders respect people who want to know the real problems, not the pitch.)*

3. **"What does the team look like right now and what would my first 30 days actually look like?"**
   *(Practical, not fluffy. Good for you to know too.)*

4. **"You came from a hardware/engineering background. What made you land on GTM automation as the problem worth building?"**
   *(He's a founder. Asking about the founding decision shows genuine curiosity about him.)*

---

## 7. Things to Have Ready

- **Live links ready to pull up:** [wort.nyc](https://www.wort.nyc), [CareSphere live](https://main.d31a1663gstpo0.amplifyapp.com/?caregiverCode=AZT-1113), [ION](https://ionoptimize12.vercel.app/login), [GitHub LLM research](https://github.com/madhvantyagi/LLM-RESEARCH)
- **One-sentence descriptions for each project** in case he asks you to walk him through them quickly
- **Your RLVR number:** 71% → 94%, beat GPT-5.1 at 91%. Say it cleanly and without over-explaining.
- **Know EF:** Entrepreneurs First is the accelerator backing Geodo. They're legit — EF companies have gone on to raise from Sequoia, Accel, etc. Knowing this context shows you did homework.

---

## 8. Mindset Going In

Nadav is early. He needs people who can ship, who take ownership, and who don't need a manager. The 30-minute call is likely part technical screen, part vibe check, part founder pitch to you too.

Be direct. Don't over-explain. Have one or two specific opinions about what Geodo should build or where it's hard. Founders remember people who say something real, not people who agree with everything.

---

*Last updated: 2026-04-20*
