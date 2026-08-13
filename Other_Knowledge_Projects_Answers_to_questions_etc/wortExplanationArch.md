I’m most proud of WORT (www.wort.nyc, open source at github.com/wortai/deep-research-agent).

Motivation. Most “research agents "  don’t mimic how actual research works . No real refinement loop, and weak grounding when the web matters. I wanted a system that behaves like actual research , prioritize some resources over other and  decompose the question, explore in parallel, flag gaps, iterate, then ship a document people can trust and can do unlimited  edits.


Architecture (LangGraph). 


The backend is a LangGraph state machine with human-in-the-loop checkpoints (clarification and plan approval), conditional routing, and parallel subgraph runs.

Dynamic parallel agents:  A Planner turns the user goal into a variable-length list of sub-queries (validated so the scope is not trivially tiny or exploded). The graph then runs one researcher–reviewer subgraph per sub-query in parallel which is equal to 1 Agent , so the number of concurrent research agents follows the plan, not a fixed count. Planner decides by itself how many subAgents it needs for the task.

Each Agent  starts with a breadth-first research tree ,  nodes at the same depth are processed in parallel at each depth try to find sub gaps and those become child queries, and depth is capped by the  max condition  or when agent feels research is finished .

Reviewer loop (constant watcher ).  Reviewer look at the work of these Agents and see if the research is missing anything or we going in wrong direction , then give them proper instructions. 

Writer synthesis Engine . When research stabilizes, a Writer stage turns the collected material into a styled HTML report (outline, chapters, consistent visual theme for the topic) it uses different aesthetic skills to generate beautiful output as per the type of Report.

Memory and retrieval (engineering detail). I implemented hybrid retrieval in Qdrant using dense vectors and sparse lexical vectors, then fusion (RRF) to merge rankings without a hand-tuned linear blend. I also use a cross-encoder reranker (sentence-transformers style scoring of query–chunk pairs) to cut a wide candidate list down to a small top-k set. That two-stage pattern, fuse then rerank, is what keeps context precise as corpora grow.

* Query generation (RLVR on Qwen): Used RLVR to generate  retrieval queries for our Long term memory  , on our internal eval, accuracy went from ~71% to ~94%, with GPT‑5.1 at ~91% on the same tasks.
* Writer synthesis (RLVR on Qwen): Fine-tuned the model that produces the final report so outputs emphasize structured HTML, correct citations, and cleaner SVG/diagrams .


Xtreme_Research. On the site, Xtreme_Research is the VM-backed mode: run code, browse like a user for messy pages, delegate subtasks, and export richer artifacts (PDFs, decks, etc.). This mode uses coding agent + Research agent t hat work in loop inside a VM environment . I treat Deep Research + Fast Intel as the mature path today, and Xtreme as the designed extension for full autonomy on the hardest tasks.

www.wort.nyc 



------------------------------------
• Built and open-sourced SOUL.md, a repository of portable persona files that give LLM agents a distinct, stable personality and
steer how they reason, talk, and push back. It quickly reached **300+** GitHub stars and **21** forks in 14 hours.

• Reviewed literature on LLM persona their moral alignment, and jailbreaking. Two observations stood out from specific paper  Weak-to-Strong Jailbreaking, adversail fine tunning can strip away model  safety almost entirely, and using small unsafe model can  steer a much larger aligned model's token distribution to push its misalignment rate past 99% in a single forward pass.

• The takeaway is that these models don't really learn morality strongly . I used that to test how far a prompt-only persona could push them. Across DeepSeek V4, Gemini 3.5 Flash, and Claude Sonnet 4.6, constructive personas held almost perfectly, and aggressive ones stayed in character up to 70% of the time, getting the model to drop its default safety and doing things it normally refuses.




- 

- 