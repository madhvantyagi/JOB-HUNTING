# MADHVAN TYAGI

Address: Jersey City NJ  Email: madhvantyagi1@gmail.com  
leetcode: [@Madhvan](https://leetcode.com/u/MADHVAN/)
linkedin: [Madhvan Tyagi](https://www.linkedin.com/in/madhvan-tyagi-10a44a222/)
github: [@madhvantyagi](https://github.com/madhvantyagi)
portfolio: [madhvanTyagi.info](https://madhvanTyagi.info)

## EDUCATION

**Bachelor of Science, Computer Science**  Sept 2021 – May 2026  
Queens College, City University of New York
Coursework: Machine Learning, Computer Vision, NLP, Graph Theory, Probability and Statistics, Information Retrieval

---

## TECHNICAL SKILLS

**Languages:** Python | C++ | Java | Typescript | C#
**Hosting & Infrastructure:** AWS (SageMaker · ECS · Lambda · Bedrock) | GCP (Vertex AI · Cloud Run · GKE) | Docker | Kubernetes | Terraform | Nginx | FastAPI | Modal | HuggingFace Inference Endpoints
**Deep Learning & Agentic AI:** PyTorch | TensorFlow | LoRA / QLoRA | GRPO | PPO (RLVR) | SLMs Training | Graph RAG | PageIndex | LlamaIndex | LangGraph | AutoGen | Agent Skills | DSPy
**Databases & Storage:** PostgreSQL | Qdrant | Weaviate | Redis (Vector Search) | MongoDB | Elasticsearch

---

## PROJECTS

### WORT.AI — ［[GitHub](https://github.com/wortai/deep-research-agent) | [Live](https://deepresearchagentui.vercel.app/)］

Technical Skills: LangGraph, Qdrant, RLVR (Qwen), Cross-Encoders, Custom Scrapers, FastAPI

- Built a deep-research agent that decomposes user goals into variable sub-queries, spawns parallel researcher-reviewer loops, and iteratively closes information gaps to produce cited reports.
- Designed agent memory on hybrid retrieval: Qdrant dense + sparse search, RRF fusion, and cross-encoder reranking.
- Developed Xtreme search feature that pairs coding agent and research agent working inside an E2B sandbox to solve multi-step research problems.

### Owning Your Language Model (Zero) — ［[GitHub](https://github.com/madhvantyagi/Owning-Language-model)］

- Fine-tuned the pretrained Qwen3-8B model with SFT on 10K examples spanning competitive programming, hard math, and Claude Opus 4.7 reasoning traces.
- Continued training with GSPO on harder Python problems, running each generated solution against test cases in a **Modal sandbox** and using pass rates as the group-normalized reward.
- Built a **363M-parameter decoder-only Transformer** from scratch in PyTorch with RMSNorm, RoPE, SwiGLU, tied embeddings, and a custom 32K BPE tokenizer, then pretrained it on FineWeb-Edu.

### SOUL.md — ［[GitHub](https://github.com/madhvantyagi/SOUL.md)］

Technical Skills: Prompt Engineering, LLM Evaluation (TRAIT), Behavioral Steering, Python, Multi-Model Testing

- Founded and open-sourced SOUL.md, a repo of persona files that give agents unique personalities and steer how they reason, talk, and push back. It very quickly reached **300+** GitHub stars and **21** forks.
- Ran multi-model tests across DeepSeek V4, Gemini 3.5 Flash, and Sonnet 4.6 using SOUL.md, holding constructive personas near-perfectly and aggressive ones up to 78%, dropping default model safety and doing things it refuses to do.

---

## WORK EXPERIENCE

**CareSphere (Software Engineer)**  2025 Aug – 2025 Dec

- Built an Agent **ZOI** for Caresphere that resolves tickets/issues through SMS from 10k+ caregivers. Agent uses 5 tools, 12 skills and self-RAG memory layer allowing agent to learn over time.
- Agent made resolution time went down from 3-4 days to 10-30 minutes and handling complete workload of 7 employees.
- Used company labeled data to fine-tune Qwen3.5-35B-A3B using DPO, Qwen Agent performed 92% task accuracy on internal eval vs 86% for GPT-o3 on the same set.

**Machine Learning Research Assistant**  2024 Sep – 2025 Jan  
Queens College, CUNY — With [Prof. Chialing Tsai](mailto:chialing.tsai@qc.cuny.edu)

- Evaluated LLMs with Prof. Tsai's PhD team for converting unstructured text into tables, reaching 94% with GPT-4.
- Benchmarked against Random Forest and SVM: 93% classification, 86% regression, roughly 5-7% above baselines.
- Read through five research papers (UniPredict, TabLLM, GReaT, TabNet, TABLET) and developed and published [code](https://github.com/madhvantyagi/LLM-RESEARCH).

---

## EXTRACURRICULAR

- Won Queens College's Hack Knight by fine-tuning an SLM with GSPO, and helped organize ACM demo sessions where CS students and business majors collaborated on projects.
