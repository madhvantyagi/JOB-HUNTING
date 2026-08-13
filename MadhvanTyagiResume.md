# MADHVAN TYAGI

Subtitle: Software Engineer

Address: Jersey City NJ  Email: madhvantyagi1@gmail.com  
leetcode: [@Madhvan](https://leetcode.com/u/MADHVAN/)
linkedin: [Madhvan Tyagi](https://www.linkedin.com/in/madhvan-tyagi-10a44a222/)
github: [@madhvantyagi](https://github.com/madhvantyagi)

## EDUCATION

**Bachelor of Science, Computer Science**  Sept 2021 – May 2026  
Queens College, City University of New York
Coursework: Machine Learning, Computer Vision, NLP, Graph Theory, Probability and Statistics, Information Retrieval

---

## Programming & Systems Skills

- **Languages:** Python • TypeScript / JavaScript • Java • C# • C++
- **Databases & Storage:** PostgreSQL • Redis • Qdrant • Weaviate • MongoDB • Elasticsearch
- **Backend, Distributed Systems & Platform:** FastAPI • gRPC • GraphQL • rate limiting • Kafka • AWS (ECS, Lambda, RDS, S3, Bedrock) • GCP (Vertex AI, Cloud Run, GKE) • Docker • Kubernetes • Terraform • Prometheus
- **Testing & Reliability:** Jest • Cypress • unit testing • integration testing • end-to-end testing • regression coverage • caching • performance tuning
- **AI Engineering:** LLM fine-tuning • RAG & document indexing • RLVR (PPO) • PyTorch • Transformer models

---

## PROJECTS

### WORT.AI — ［[GitHub](https://github.com/wortai/deep-research-agent) | [Live](https://deepresearchagentui.vercel.app/)］

Technical Skills: LangGraph, Qdrant, RLVR (Qwen), Cross-Encoders, Custom Scrapers, FastAPI

- Built a deep-research agent that decomposes user goals into variable sub-queries, spawns parallel researcher-reviewer loops, and iteratively closes information gaps to produce cited reports.
- Used RLVR to improve Qwen-based report generation for structured HTML outputs with stronger citations, cleaner SVG/chart rendering, and adaptable report aesthetics across different research topics.
- Designed Memory based on hybrid retrieval with Qdrant dense + sparse search, RRF fusion, and cross-encoder reranking to improve long-context retrieval precise in short-term memory.
- Added OpenTelemetry tracing across 4 FastAPI microservices, bringing debug time on long-running parallel research jobs down from hours to minutes.
- Fine-tuned Qwen using RLVR for generating web search queries, raising internal eval accuracy of Qwen from 71% to 94% and outperforming GPT-5.1 (91%) on the same task set.

### SOUL.md — ［[GitHub](https://github.com/madhvantyagi/SOUL.md)］

Technical Skills: Prompt Engineering, LLM Evaluation (TRAIT), Behavioral Steering, Python, Multi-Model Testing

- Founded and open-sourced SOUL.md, a repo of persona files that give agents unique personalities and steer how they reason, talk, and push back. It very quickly reached **300+** GitHub stars and **21** forks.
- Grounded the work in alignment and jailbreaking research (Weak-to-Strong Jailbreaking and related papers) to study how persona prompts interact with a model's built-in safety rules.
- Ran multi-model tests across DeepSeek V4, Gemini 3.5 Flash, and Sonnet 4.6 using SOUL.md, holding constructive personas near-perfectly and aggressive ones up to 78%, dropping default model safety and doing things it refuses to do.

---

## WORK EXPERIENCE

**CareSphere (Software Engineer)**  2025 Aug – 2025 Dec  

- Built an Agent **ZOI** for Caresphere that resolves tickets/issues through SMS from 10k+ caregivers. Agent uses 5 tools, 12 skills and self RAG memory layer allowing agent to learn over time.
- Agent made resolution time went down from 3-4 days to 10-30 minutes and handling complete workload of 7 employees.
- Managed Docker/AWS deployments and scaling for Agent ZOI and CareSphere backend services serving 10k+ caregivers; Redis/Postgres tuning cut peak scheduling load by 80% during shift-release traffic.
- Used company labeled data to fine-tune Qwen3.5-35B-A3B using DPO, Qwen Agent performed 92% task accuracy on internal eval vs 86% for GPT-o3 on the same set.

**Machine Learning Research Assistant**  2024 Sep – 2025 Jan  
Queens College, CUNY — With [Prof. Chialing Tsai](mailto:chialing.tsai@qc.cuny.edu)

- Led evaluation of LLMs for turning unstructured inputs into structured tabular data; on held-out examples GPT-4 reached ~94% structured-field accuracy versus ~81% for GPT-3.5 under the same scoring setup.
- Built fine-tuning and evaluation pipelines and benchmarked against classical methods, achieving 93% classification and 86% regression accuracy, roughly 40% ahead of traditional baselines.
- Designed reproducible experiment workflows from prior literature and published the research codebase on [GitHub](https://github.com/madhvantyagi/LLM-RESEARCH).

**Software Developer Intern (Ingelt Board)**  2023 Jun – 2023 Aug

- Built and optimized REST APIs for software used by 10,000+ users across India, reducing latency on the two slowest high-traffic endpoints after profiling and removing redundant DB work.
- Automated core regression coverage with Jest and Cypress, cutting pre-release validation from ~5 hours manually to ~90 minutes.
- Deployed two backend services with Docker and Kubernetes on AWS EC2, maintaining production-like staging ahead of release.

---

## EXTRACURRICULAR

**Top 5 Runner-up, [HackRU 2024](https://devpost.com/software/pickup-j7o4ea)** — Rutgers University  
Competed at Rutgers' flagship hackathon (500+ participants) and placed top 5 with [Pickup](https://devpost.com/software/pickup-j7o4ea).

**Winner, Hack Knight Hackathon** — Queens College, Spring 2025  
Fine-tuned a small language model using the R* reinforcement method with custom reward shaping. Presented findings to professors and industry engineers.

**Member, ACM (Association for Computing Machinery)** — Queens College  
Helped organize a cross-department demo session where CS students presented projects to a mixed audience of CS and business majors.
