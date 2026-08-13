# Building a Production Coding Agent

How to build an LLM agent that edits files, runs terminals, and iterates inside
its own cloud sandbox — from a 150-line v1 to a production system on LangGraph
or Deep Agents.

> Sources: [E2B](https://github.com/e2b-dev/E2B),
> [LangGraph](https://github.com/langchain-ai/langgraph),
> [Deep Agents](https://docs.langchain.com/oss/python/deepagents/overview),
> [mini-SWE-agent](https://github.com/SWE-agent/mini-swe-agent),
> [OpenHands](https://github.com/OpenHands/OpenHands),
> [SWE-agent ACI (NeurIPS 2024)](https://arxiv.org/abs/2405.15793).

---

## 1. The whole idea in one loop

A coding agent is an LLM in a loop with tools wired to a sandbox. It is not a
chatbot that suggests code; it **acts** on a real filesystem and uses the
output as feedback.

```mermaid
flowchart LR
  Task[Task] --> LLM[LLM]
  LLM --> Action[Tool call]
  Action --> Sandbox[Sandbox: files + shell]
  Sandbox --> Obs[Observation]
  Obs --> LLM
  LLM --> Done[submit]
```

> The loop in one sentence: send the task plus the tool list to the LLM → it
> returns a tool call → you execute that tool **inside the sandbox** → you feed
> the result back as the next message → repeat until it calls `submit`.

Everything below is this loop plus the engineering that makes it reliable,
isolated, and observable in production.

### The decision, made for you (v1)

| Layer | Pick | Why |
|-------|------|-----|
| LLM access | **LiteLLM** | One call for Claude/GPT/etc.; swap models with a string |
| Action style | **JSON tool calls** | Structured, validated, reliable on strong models |
| Tools | **5 core**: read, edit, bash, search, submit | Nothing else until you need it |
| Sandbox | **E2B** microVM | Cloud, own filesystem + terminal, ~150 ms spawn |
| Edit method | **`str_replace`** exact match | Highest reliability |
| Orchestration | **Raw loop first**, then LangGraph/Deep Agents | Learn mechanics before adding a framework |

Start raw (Section 4). Move to LangGraph when you need persistence, human
approval, or streaming (Section 5). Move to Deep Agents when you want planning
and subagents out of the box (Section 6).

---

## 2. The sandbox — the agent's computer

The agent must run in an environment with **its own filesystem** so it can
clone repos, edit freely, and run tests without touching your machine or
another user's work. This is the single most important production decision.

| Option | Isolation | Cold start | Best for |
|--------|-----------|------------|----------|
| Local subprocess | None | Instant | Throwaway prototyping on your own repo only |
| **Docker** | Namespace | ~10–20 s | Self-hosted, CI, full control, no cloud bill |
| **E2B microVM** | Firecracker VM | ~150 ms | Cloud product, many parallel sandboxes |

For a cloud product where the agent "stays in the cloud," **E2B is the default**.
It is a real Linux microVM with a Python/JS SDK that gives you files and a
terminal directly:

```python
from e2b import Sandbox

sandbox = Sandbox.create(timeout=900)          # a fresh cloud computer
sandbox.commands.run("git clone <repo> /workspace")
sandbox.files.write("/workspace/main.py", code)
result = sandbox.commands.run("cd /workspace && pytest -q")
sandbox.kill()                                  # free it when done
```

**Docker** is the same model with `docker exec` instead of the SDK. Use it when
you want to self-host and already run containers (the CareSphere/Ingelt setup).
The agent loop is identical; only the execution backend changes.

### Keep the backend swappable

Define one interface so the loop never cares whether it is on E2B, Docker, or
local. Every framework (mini-SWE-agent, Deep Agents, smolagents) uses this
pattern.

```python
from typing import Protocol

class Workspace(Protocol):
    """Everything the agent's tools call. One implementation per backend."""
    def read(self, path: str) -> str: ...
    def write(self, path: str, content: str) -> None: ...
    def exec(self, command: str, timeout: int = 120) -> tuple[str, int]: ...  # (output, exit_code)
    def teardown(self) -> None: ...
```

`E2BWorkspace` wraps `sandbox.files`/`sandbox.commands`; `DockerWorkspace` wraps
`docker exec`. Swapping dev → prod is one class, not a rewrite.

---

## 3. Provisioning — giving the agent what it needs

> This is the part most tutorials skip: an empty sandbox is a bare Linux box.
> Provisioning is the deterministic setup **you** run before the loop so the
> agent starts in a workspace where it can actually succeed.

Think of it as onboarding an engineer on day one. There are five things.

| # | Provide | Deliver via | Miss it and… |
|---|---------|-------------|--------------|
| 1 | **The code** | `git clone` or `files.write` | it edits nothing |
| 2 | **A runnable env** (deps, runtime) | `pip/npm install` or a baked template | tests never run |
| 3 | **Secrets & config** | `envs=` at create time | the app crashes on startup |
| 4 | **The task + rules** | system + user message | it wanders |
| 5 | **The tools** | functions wired to the workspace | it can only talk |

The rule that makes agents reliable: **do steps 1–3 yourself, in code, before
handing control to the model.** Do not make the agent guess how to install
deps or where the repo lives — that wastes turns and is flaky. Set the table,
then let it eat.

```mermaid
flowchart TB
  Create[Create sandbox + pass secrets as envs] --> Code[Clone repo / write files]
  Code --> Deps[Install dependencies]
  Deps --> Smoke[Smoke test: run the test suite ONCE]
  Smoke --> Prompt[Build system prompt from real facts]
  Prompt --> Loop[Start agent loop]
```

```python
# 1+3: secrets as env vars (NEVER in the prompt — they leak into logs)
sandbox = Sandbox.create(
    envs={"DATABASE_URL": os.environ["TEST_DATABASE_URL"]},
    timeout=900,
)

# 2: code in (scoped token for private repos)
sandbox.commands.run(
    "git clone https://x-access-token:$GH_TOKEN@github.com/you/repo.git /workspace",
    envs={"GH_TOKEN": os.environ["GH_TOKEN"]},
)

# 2: deps — install once, assert success
setup = sandbox.commands.run("cd /workspace && pip install -r requirements.txt", timeout=300)
assert setup.exit_code == 0, f"Provisioning failed:\n{setup.stderr}"

# Smoke test: establish the baseline BEFORE the agent touches anything
baseline = sandbox.commands.run("cd /workspace && pytest -q")
```

**The smoke test earns its keep:** if tests fail during *your* provisioning, it
is a setup bug (yours to fix). If they pass now and fail later, it is the
agent's change (its job to fix). That one check ends hours of confusing the two.

**At scale, bake a template.** Snapshot git, node, python, and your libraries
into a custom E2B template (or a Docker base image) so every sandbox starts
warm instead of running `pip install` each time.

**Lifecycle:** one sandbox per task/user (isolation is the point); `kill()` after
a one-shot job; `pause`/`resume` if the user iterates on the same workspace.

### Common provisioning mistakes

| Mistake | Symptom | Fix |
|---------|---------|-----|
| Deps not installed | First `pytest` → ImportError | Install + assert exit code 0 |
| Secrets in the prompt | Key leaks into the trajectory | Pass via `envs=` |
| No baseline | Can't tell setup bugs from agent bugs | Smoke test first |
| Relative paths | "file not found" mid-task | Mandate `/workspace/...` absolute paths |
| Sandbox times out | Loop dies silently | Raise `timeout=`; keepalive on long runs |

---

## 4. The tools and the v1 loop

Five capabilities cover almost everything. Names vary; semantics do not.

| Tool | Purpose | Production notes |
|------|---------|------------------|
| `read_file` | Bounded file context | Return line numbers; default ~200-line window; truncate with a note |
| `edit_file` | Apply changes | **Exact `str_replace`**: fail on 0 or >1 match; lint after; rollback on syntax error |
| `run_bash` | Tests, deps, git, build | Merge stdout+stderr; timeout; cap output ~10K chars; non-interactive env |
| `search_codebase` | Find files/symbols | `rg -l`; paths only; cap ~50 results; exclude `node_modules` |
| `submit` | Clean termination | Explicit done signal — never trust "I'm done" in prose |

Two non-obvious rules that matter most:

- **Edit reliability comes from exact-match string replace.** Reject the edit
  unless `old_string` appears exactly once, then lint the result and roll back
  on a syntax error (the SWE-agent ACI pattern). This single tool is where
  agents most often fail; spend your effort here.
- **Termination must be an explicit tool.** Without a `submit` sentinel, agents
  hit the step cap, stop mid-edit, or claim completion without finishing.

### Complete v1: raw loop + LiteLLM + E2B (~150 lines)

This is a full working agent. Numbered comments map to the loop above.

```python
import os, json
import litellm
from e2b import Sandbox

MODEL = "anthropic/claude-sonnet-4-6"
MAX_STEPS = 40

TOOLS = [
    {"type": "function", "function": {
        "name": "read_file", "description": "Read a file, optionally a line range.",
        "parameters": {"type": "object", "properties": {
            "path": {"type": "string"}, "start_line": {"type": "integer"},
            "end_line": {"type": "integer"}}, "required": ["path"]}}},
    {"type": "function", "function": {
        "name": "edit_file", "description": "Replace an exact, unique string.",
        "parameters": {"type": "object", "properties": {
            "path": {"type": "string"}, "old_string": {"type": "string"},
            "new_string": {"type": "string"}},
            "required": ["path", "old_string", "new_string"]}}},
    {"type": "function", "function": {
        "name": "run_bash", "description": "Run a shell command in /workspace.",
        "parameters": {"type": "object", "properties": {
            "command": {"type": "string"}}, "required": ["command"]}}},
    {"type": "function", "function": {
        "name": "search_codebase", "description": "ripgrep; returns file paths.",
        "parameters": {"type": "object", "properties": {
            "pattern": {"type": "string"}}, "required": ["pattern"]}}},
    {"type": "function", "function": {
        "name": "submit", "description": "Call when done and tests pass.",
        "parameters": {"type": "object", "properties": {
            "summary": {"type": "string"}}, "required": ["summary"]}}},
]

def execute_tool(sandbox: Sandbox, name: str, args: dict) -> str:
    try:
        if name == "read_file":
            lines = sandbox.files.read(args["path"]).splitlines()
            s = args.get("start_line", 1) - 1
            e = args.get("end_line", min(s + 200, len(lines)))
            return "\n".join(f"{i+1}| {l}" for i, l in enumerate(lines[s:e], s))
        if name == "edit_file":
            content = sandbox.files.read(args["path"])
            n = content.count(args["old_string"])
            if n != 1:
                return f"Error: old_string matched {n} times; it must match exactly once."
            sandbox.files.write(
                args["path"], content.replace(args["old_string"], args["new_string"], 1))
            return f"Edited {args['path']}."
        if name == "run_bash":
            r = sandbox.commands.run(f"cd /workspace && {args['command']}", timeout=120)
            return ((r.stdout + r.stderr).strip()[:10000]
                    or "Command ran successfully with no output.")
        if name == "search_codebase":
            r = sandbox.commands.run(
                f"cd /workspace && rg -l {json.dumps(args['pattern'])} | head -50")
            return r.stdout or "No matches."
        if name == "submit":
            return "__SUBMITTED__"
    except Exception as exc:
        return f"Error: {exc}"     # feed errors back; never crash the loop
    return f"Unknown tool: {name}"

def run_agent(repo_url: str, task: str):
    sandbox = Sandbox.create(
        envs={"DATABASE_URL": os.environ.get("TEST_DATABASE_URL", "")}, timeout=900)
    try:
        sandbox.commands.run(f"git clone {repo_url} /workspace", timeout=120)
        setup = sandbox.commands.run(
            "cd /workspace && pip install -r requirements.txt", timeout=300)
        assert setup.exit_code == 0, f"Provisioning failed:\n{setup.stderr}"
        baseline = sandbox.commands.run("cd /workspace && pytest -q")

        messages = [
            {"role": "system", "content":
                "You are a software engineering agent in a Linux sandbox.\n"
                "Repository: /workspace. Run tests with: pytest -q.\n"
                "Read before editing; run tests after changes; use /workspace paths;\n"
                "call submit only when tests pass.\n"
                f"Baseline test output:\n{baseline.stdout[-1500:]}"},
            {"role": "user", "content": task},
        ]

        for _ in range(MAX_STEPS):
            msg = litellm.completion(model=MODEL, messages=messages, tools=TOOLS).choices[0].message
            messages.append(msg.model_dump())
            if not msg.tool_calls:
                messages.append({"role": "user", "content": "Use a tool or call submit."})
                continue
            for call in msg.tool_calls:
                args = json.loads(call.function.arguments)
                result = execute_tool(sandbox, call.function.name, args)
                if result == "__SUBMITTED__":
                    print("DONE:", args["summary"])
                    print(sandbox.commands.run("cd /workspace && git diff").stdout)
                    return
                messages.append({"role": "tool", "tool_call_id": call.id, "content": result})
        print("Hit max steps without submit.")
    finally:
        sandbox.kill()

if __name__ == "__main__":
    run_agent("https://github.com/you/example.git",
              "The /health endpoint returns 500. Find and fix the bug, add a test.")
```

That is a complete agent. The rest of this doc is about making it
production-grade: persistence, human approval, planning, safety, and scale.

---

## 5. Production on LangGraph

A raw loop has no persistence, no way to pause for human approval, no streaming,
and no resume after a crash. LangGraph gives you all of these by modeling the
same `agent → tools → agent` cycle as a graph with a checkpointed state.

If you have built LangGraph agents before (WORT.AI, job-outreach flows), this is
the identical shape with filesystem/shell tools instead of domain tools.

### The graph

```python
from langgraph.graph import StateGraph, MessagesState, START, END
from langgraph.prebuilt import ToolNode, tools_condition
from langgraph.checkpoint.postgres import PostgresSaver
from langchain_core.tools import tool
from langchain.chat_models import init_chat_model

# Tools are bound to ONE sandbox via a closure. Each session builds its own
# graph (or injects the sandbox through config) so tool calls hit the right VM.
def build_tools(sandbox):
    @tool
    def read_file(path: str, start_line: int = 1, end_line: int | None = None) -> str:
        """Read a file, optionally a line range."""
        lines = sandbox.files.read(path).splitlines()
        end_line = end_line or min(start_line + 199, len(lines))
        return "\n".join(f"{i+1}| {l}" for i, l in enumerate(lines[start_line-1:end_line], start_line-1))

    @tool
    def edit_file(path: str, old_string: str, new_string: str) -> str:
        """Replace an exact, unique string in a file."""
        content = sandbox.files.read(path)
        if content.count(old_string) != 1:
            return f"Error: old_string matched {content.count(old_string)} times; must be exactly 1."
        sandbox.files.write(path, content.replace(old_string, new_string, 1))
        return f"Edited {path}."

    @tool
    def run_bash(command: str) -> str:
        """Run a shell command in /workspace."""
        r = sandbox.commands.run(f"cd /workspace && {command}", timeout=120)
        return ((r.stdout + r.stderr).strip()[:10000] or "OK, no output.")

    @tool
    def submit(summary: str) -> str:
        """Call when the task is done and tests pass."""
        return f"SUBMITTED: {summary}"

    return [read_file, edit_file, run_bash, submit]


def build_graph(sandbox, checkpointer):
    tools = build_tools(sandbox)
    model = init_chat_model("anthropic:claude-sonnet-4-6").bind_tools(tools)

    def agent(state: MessagesState):
        return {"messages": [model.invoke(state["messages"])]}

    g = StateGraph(MessagesState)
    g.add_node("agent", agent)
    g.add_node("tools", ToolNode(tools))           # runs tool calls, appends results
    g.add_edge(START, "agent")
    g.add_conditional_edges("agent", tools_condition)  # tool call? → tools, else → END
    g.add_edge("tools", "agent")
    return g.compile(
        checkpointer=checkpointer,                 # persistence + resume
        interrupt_before=["tools"],                # pause for human approval (see below)
    )
```

### What the framework buys you

**1. Persistence and resume (checkpointer).** Every step is saved to the
checkpointer keyed by a `thread_id`. If the process crashes or the user comes
back tomorrow, you resume the exact state. Use `PostgresSaver` (or
`SqliteSaver` for dev), not in-memory, in production.

```python
with PostgresSaver.from_conn_string(os.environ["DATABASE_URL"]) as ckpt:
    ckpt.setup()
    graph = build_graph(sandbox, ckpt)
    config = {"configurable": {"thread_id": session_id},
              "recursion_limit": 80}              # hard cap on steps
    graph.invoke({"messages": [("user", task)]}, config)
```

**2. Human-in-the-loop approval.** `interrupt_before=["tools"]` pauses the graph
before any tool runs. Inspect the pending action; approve, edit, or reject it,
then resume. This is how you gate destructive shell commands in a real product.

```python
state = graph.get_state(config)
pending = state.next                              # ("tools",) means a tool is queued
if pending and is_dangerous(state):
    # show the user the exact command; on approval:
    graph.invoke(None, config)                    # resume from the checkpoint
```

**3. Streaming.** Stream tokens and tool events to a UI as they happen instead
of waiting for the whole run:

```python
for chunk in graph.stream({"messages": [("user", task)]}, config, stream_mode="updates"):
    emit_to_ui(chunk)                             # node-by-node updates
```

**4. Robust tool errors.** Wrap `ToolNode` with `handle_tool_errors=True` (or a
custom fallback) so a failing tool returns a message to the model instead of
killing the graph — the same "feed errors back" rule as the raw loop.

### When to reach for LangGraph

Use it the moment you need any of: a session a user can resume, approval gates
on dangerous actions, streaming to a UI, branching/retrying, or durable state
across a multi-hour task. Skip it while you are still learning the loop.

---

## 6. Production on Deep Agents

Deep Agents is an opinionated harness **on top of LangGraph** that ships the
pieces you would otherwise hand-build: a planning tool, a virtual filesystem,
subagents for context isolation, and pluggable backends. Reach for it when you
want those features without wiring them yourself.

```python
from deepagents import create_deep_agent

agent = create_deep_agent(
    tools=[read_file, edit_file, run_bash, search_codebase, submit],
    instructions=(
        "You are a senior software engineer working in /workspace. "
        "Plan with write_todos before large changes. Read before editing. "
        "Run the test suite after every change. Submit only when tests pass."
    ),
)
result = agent.invoke({"messages": [("user", task)]})
```

What you get for free, and why each matters for hard coding tasks:

- **Planning (`write_todos`).** The agent writes and updates an explicit todo
  list, which keeps it on track across long multi-file changes instead of
  losing the thread halfway through.
- **Virtual filesystem + context offload.** Large tool results (a 5,000-line
  test log) are written to files instead of dumped into the context window,
  then read back in slices. This is the main lever against context bloat.
- **Subagents (`task` tool).** Spin up a fresh agent with its own clean context
  for a sub-problem ("find every call site of `foo`"), so the main agent's
  window stays focused. Same pattern as your WORT.AI dynamic sub-agents.
- **Pluggable backends.** Swap the filesystem/shell backend (in-memory →
  local → sandbox) without touching agent logic — point it at your E2B/Docker
  workspace for production.
- **Human-in-the-loop.** Inherited from LangGraph interrupts.

### Custom subagents

Define specialists with their own prompts and tool subsets. The manager
delegates; each subagent runs in isolation and returns only its result.

```python
agent = create_deep_agent(
    tools=[...],
    instructions="You orchestrate a coding task. Delegate research to subagents.",
    subagents=[
        {"name": "explorer",
         "description": "Maps the codebase and finds relevant files.",
         "prompt": "Search and read only. Return a list of files and why each matters.",
         "tools": ["read_file", "search_codebase"]},   # no edit/bash — read-only
        {"name": "tester",
         "description": "Writes and runs tests.",
         "prompt": "Write a failing test that reproduces the bug, then verify the fix.",
         "tools": ["read_file", "edit_file", "run_bash"]},
    ],
)
```

**Rule of thumb:** a single linear agent with the five tools beats most complex
multi-agent setups. Add subagents only for context isolation or parallel
exploration — not by default.

### LangGraph vs Deep Agents

| You want… | Use |
|-----------|-----|
| Full control over graph shape, custom nodes, custom state | **Raw LangGraph** |
| Batteries-included planning, subagents, FS offload | **Deep Agents** |
| To learn how it actually works first | **Raw loop (Section 4)** |

Both run on the same LangGraph runtime, so checkpointing, streaming, and
interrupts work in either.

---

## 7. Production concerns

The loop is the easy part. These are what separate a demo from a product.

### Safety and isolation

Untrusted model output runs arbitrary code. The sandbox is your blast radius.

- **Always sandbox.** Never run agent commands on the host. E2B/Docker is
  mandatory, not optional.
- **Network egress.** Restrict outbound traffic from the sandbox to what the
  task needs (package registries, the target repo). Block the rest to prevent
  exfiltration.
- **Command gating.** In a user-facing product, route destructive actions
  (`rm -rf`, `git push`, `curl | sh`) through a human-approval interrupt
  (Section 5) or an allowlist.
- **Path validation.** Confine file tools to `/workspace`; reject `..` traversal.
- **Resource limits.** Set CPU/memory/time caps per sandbox so a runaway
  process can't run up a bill or wedge the box.

### Cost and context control

- **Cap steps** (`recursion_limit` / `MAX_STEPS`) — the main runaway-cost guard.
- **Truncate tool output** (~10K chars) and offload large results to files
  (Deep Agents does this automatically).
- **Model routing:** a cheap model for search/triage, a strong model for edits.
- **Trim history:** summarize or drop old turns on long sessions before the
  window fills.

### Observability

You cannot debug what you cannot see. Trace every step.

- **LangSmith** (native to LangGraph/Deep Agents) records each node, tool call,
  and token count — the fastest way to see *why* an agent did something.
- **Persist the trajectory.** The full message list is the audit log; with a
  checkpointer it is already durable. Keep it for replay and for fine-tuning.
- **Metrics that matter:** steps-to-done, tool error rate, % runs hitting the
  step cap, cost per task, sandbox spawn time.

### Concurrency and scale

- **One sandbox per task/user**, always. Pool and reuse warm sandboxes from a
  baked template to cut cold starts.
- **Cap concurrent sandboxes** and queue overflow; each is real CPU/RAM.
- **Always tear down** in a `finally` block. Leaked sandboxes are the most
  common surprise cloud bill.

### Evaluation

- **Run tests externally, not inside `submit`.** Let the agent edit and run its
  own tests for feedback, but score the final patch in a separate harness that
  applies the diff and runs the project's suite. This prevents the agent
  overfitting to the test output it can see — the SWE-bench design.
- **Build a small regression set** of real tasks from your domain and track
  pass rate as you change prompts, tools, or models.

---

## 8. Suggested build order

1. **v1 raw loop + E2B** (Section 4). Get one real bug fixed end to end.
2. **Harden the tools.** Exact-match edit with lint+rollback; output truncation;
   error feedback. This is where reliability is won.
3. **Solidify provisioning** (Section 3): template-baked deps, baseline smoke test.
4. **Move to LangGraph** (Section 5) when you need resume, approval, or streaming.
5. **Add safety** (Section 7): egress limits, command gating, path validation.
6. **Add Deep Agents / subagents** (Section 6) only if tasks need planning or
   context isolation.
7. **Add observability + an eval set** (Section 7) before you trust it with users.

---

## 9. References

**Sandbox**
- [E2B](https://github.com/e2b-dev/E2B) · [coding-agents use case](https://e2b.dev/docs/use-cases/coding-agents) · [how Manus uses E2B](https://e2b.dev/blog/how-manus-uses-e2b-to-provide-agents-with-virtual-computers)

**Frameworks**
- [LangGraph](https://github.com/langchain-ai/langgraph) · [Deep Agents overview](https://docs.langchain.com/oss/python/deepagents/overview) · [smolagents](https://github.com/huggingface/smolagents)

**Reference agents to read**
- [mini-SWE-agent](https://github.com/SWE-agent/mini-swe-agent) (~100-line loop) · [minimal-agent.com](https://minimal-agent.com/) · [OpenHands](https://github.com/OpenHands/OpenHands) · [Aider](https://github.com/Aider-AI/aider) · [Cline](https://github.com/cline/cline)

**Papers / patterns**
- [SWE-agent ACI (NeurIPS 2024)](https://arxiv.org/abs/2405.15793) — tool design matters as much as model choice
- [CodeAct](https://arxiv.org/abs/2402.01030) — code as the universal action
- [Anthropic: code execution with MCP](https://www.anthropic.com/engineering/code-execution-with-mcp)
- [SWE-bench](https://www.swebench.com/) — external eval on real GitHub issues

**Related in this repo**
- WORT.AI — LangGraph multi-agent patterns · `scripts/run_job_agent.py` — loop + tool wiring reference

---

*Last updated: 2026-05-28*
