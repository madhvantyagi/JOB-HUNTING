# AI Systems Performance Measurement, Testing, and Evaluation

## A production guide for senior and tech-lead AI engineers

_Last updated: August 11, 2026. Tool commands are examples; pin and record the version used in every real experiment._

Performance work on an AI system is not “run a benchmark and report requests per second.” A system can produce more tokens per second while users wait longer for the first token. It can pass a model-quality benchmark while the agent chooses the wrong tool in production. It can keep the GPU at 95% utilization while wasting money on incorrect completions.

The real job is to establish a chain of evidence:

> **workload → internal behavior → user-visible result → product outcome → release decision**

This guide explains how to build that chain for production LLM and agent systems. It uses two recurring examples based on real engineering work:

1. **A CareSphere/ZOI-style serving system:** a fine-tuned Qwen model behind a streaming API, packaged with Docker, served with vLLM on GPU infrastructure, and used by an SMS support agent. The historical project notes report 92% task accuracy on an internal evaluation. That number is useful only if its dataset, slices, scorer, version, and operating threshold are preserved.
2. **A WORT-style research agent:** a planner creates a variable number of research tasks, researcher-reviewer subgraphs run in parallel, retrieval uses dense and sparse search with RRF and reranking, and a writer produces the report. Here, final-answer quality is only one layer; planning, retrieval, tools, citations, and recovery must also be evaluated.

Numbers in worked tables below are explicitly marked as **illustrative** unless they come from the project descriptions above. Never present an illustrative result as a measured production result.

---

## 1. The tech-lead mental model

An AI system has four different forms of success. They interact, but they are not interchangeable.

| Plane | Question | Typical measures | Example failure |
|---|---|---|---|
| Model quality | Did the model produce the right behavior? | accuracy, pass rate, groundedness, calibration | Correct infrastructure, wrong answer |
| System performance | Did it respond within the required time and capacity? | TTFT, TPOT, p95 latency, goodput, queue time | Accurate answer arrives too late |
| Reliability | Did the complete workflow survive real operating conditions? | availability, timeout rate, retry recovery, data loss | Model works, tool outage breaks the task |
| Product outcome | Did the system improve the user's work? | task completion, resolution time, escalation, correction rate | Fast answer creates more human cleanup |

A weak performance review reports one plane. A senior review explains the trade-offs between all four.

### 1.1 Three distinctions that prevent bad decisions

#### Throughput is not responsiveness

Continuous batching can raise total output tokens per second while increasing queue time and time to first token. For an offline summarization pipeline that may be an excellent trade. For an interactive support agent it may be unacceptable.

#### Utilization is not useful work

A busy GPU may be:

- generating outputs that fail evaluation;
- processing requests already past their deadline;
- recomputing prefixes because caching is ineffective;
- decoding unnecessarily long responses;
- serving retries caused by upstream failures.

The strongest efficiency metric is therefore not raw GPU utilization. It is something like:

\[
\text{cost per useful completion}
=
\frac{\text{total infrastructure and API cost}}
{\text{completions that pass the task-level acceptance criteria}}
\]

#### Model evaluation is not system evaluation

Evaluating a model on prompt-response pairs does not test:

- the chat template used by the server;
- prompt construction and truncation;
- retrieval and reranking;
- tool selection and arguments;
- streaming and cancellation;
- retries, timeouts, and partial failures;
- version mismatch between model, tokenizer, prompt, and application.

Evaluate the smallest component that can explain a failure, then evaluate the complete path the user actually experiences.

---

## 2. Begin with a measurement contract, not a dashboard

Before collecting metrics, write a one-page measurement contract. It prevents teams from changing definitions after seeing results.

### 2.1 Define the decision

Every experiment must answer a decision such as:

- Can one GPU serve the expected launch traffic while meeting the interactive SLO?
- Does FP8 reduce cost without causing a material quality regression on long-context cases?
- Should the research planner run four branches instead of two?
- Is the new checkpoint safe to expose to 10% of production traffic?
- Did a retrieval change improve answer quality, or did the judge merely prefer longer answers?

“Measure performance” is not a decision. It is an activity without a stopping condition.

### 2.2 Define the service-level indicators and objectives

An **SLI** is the measured quantity. An **SLO** is the target over a window. A release gate is the action taken when the target is missed.

Example for an interactive support endpoint:

```yaml
service: zoi-inference
window: rolling_28_days
population: production streaming requests excluding client cancellations

slos:
  availability:
    sli: successful_requests / eligible_requests
    target: 99.9%
  time_to_first_token:
    sli: requests_with_ttft_at_or_below_900ms / eligible_requests
    target: 95%
  end_to_end_latency:
    sli: requests_with_e2e_at_or_below_8000ms / eligible_requests
    target: 95%
  task_quality:
    sli: accepted_task_completions / evaluated_completions
    target: lower_95_ci >= 0.90

release_policy:
  block_if:
    - any_safety_guardrail_regresses
    - quality_lower_bound_below_target
    - p95_ttft_regression_over_10_percent_at_design_load
```

Expressing latency as a ratio of events below a threshold makes it possible to budget latency misses and use burn-rate alerts. A percentile can still summarize benchmark results, but `p95 < 900 ms` alone is less convenient for operating an error budget than “95% of eligible requests complete TTFT within 900 ms.”

The details matter:

- **Eligible requests:** Are malformed requests excluded? What about client cancellations?
- **Latency boundary:** Does timing start at the public gateway, application server, or model server?
- **Success:** Is HTTP 200 enough, or must the stream finish with valid structured output?
- **Quality population:** All traffic, a random sample, or only cases with human labels?
- **Window:** Per test run, hourly, weekly, or rolling 28 days?

Google's SRE guidance uses error budgets to balance reliability and release velocity. At 99.9% success over one million eligible events, the budget is 1,000 failures—not zero. The point is not that every team needs 99.9%; the point is that the tolerance and response policy must be explicit. See [Google SRE's error-budget policy](https://sre.google/workbook/error-budget-policy/) and [SLO implementation guidance](https://sre.google/workbook/implementing-slos/).

### 2.3 Define the workload envelope

The benchmark is valid only for the workload it represents. Record at least:

| Dimension | Why it changes results |
|---|---|
| Input-token distribution | Prefill cost and KV-cache use grow with context |
| Output-token distribution | Decode dominates long generations |
| Arrival pattern | Bursts create queues even when average rate looks safe |
| Concurrency | Changes batching, queueing, and cache pressure |
| Streaming vs non-streaming | Changes user-visible latency and transport overhead |
| Cache state | Warm prefix cache can create unrealistically good results |
| Adapter/model mix | Multiple LoRAs or models can change memory and scheduling |
| Request priority | Batch work can starve interactive work |
| Tool-call probability | Agent latency may be mostly external I/O |
| Geography/network | Public user latency includes more than server compute |

Do not benchmark only the average prompt. Averages hide the requests that break capacity.

Build a workload matrix from production or expected traffic:

| Class | Input tokens | Output tokens | Traffic share | Example |
|---|---:|---:|---:|---|
| Short interactive | 128–512 | 32–128 | 45% | SMS support response |
| Medium context | 512–2,048 | 128–512 | 35% | summarized case history |
| Long context | 2,048–8,192 | 128–768 | 15% | policy plus conversation |
| Extreme but valid | 8,192+ | up to configured cap | 5% | escalated historical case |

Use actual percentiles when traffic exists. If no production data exists, state that the distribution is a launch assumption and run sensitivity tests around it.

---

## 3. The measurement stack

Measure the same request at five levels. A tech lead should be able to move from a bad user session to a trace, from the trace to a queue or GPU symptom, and from the symptom to a reproducible experiment.

```mermaid
flowchart LR
    U["User outcome"] --> A["Application and agent trace"]
    A --> S["Serving scheduler and cache"]
    S --> G["GPU and host"]
    G --> C["Cost and capacity"]
```

### 3.1 User-visible inference metrics

For a streaming LLM request, let:

- \(t_0\) = request sent;
- \(t_1\) = first generated token received;
- \(t_n\) = final token received;
- \(N\) = number of generated tokens.

Then:

\[
TTFT = t_1 - t_0
\]

\[
E2E = t_n - t_0
\]

\[
TPOT \approx \frac{t_n - t_1}{N - 1}
\]

\[
\text{per-request generation rate} \approx \frac{N - 1}{t_n - t_1}
\]

These answer different questions:

- **Time to first token (TTFT):** How long before the system visibly responds?
- **Inter-token latency (ITL):** How irregular is streaming between chunks or tokens?
- **Time per output token (TPOT):** How quickly does generation proceed after it starts?
- **End-to-end latency:** When is the task complete?
- **Output tokens per second:** How much aggregate decoding work does the server complete?
- **Request throughput:** How many requests finish per second?

[NVIDIA AIPerf](https://docs.nvidia.com/aiperf/dev/reference/command-line-options) can generate concurrency- or request-rate-based load, report generative serving metrics, replay fixed schedules, and calculate goodput against latency constraints. Its predecessor, [GenAI-Perf](https://docs.nvidia.com/deeplearning/triton-inference-server/user-guide/docs/perf_benchmark/genai-perf-README.html), reports TTFT, inter-token latency, request latency, sequence lengths, output-token throughput, and request throughput. These are strong starting sets, but neither replaces application-level task success. Pin the benchmark-tool version with the result because both interfaces evolve.

### 3.2 Goodput: throughput under constraints

Raw throughput counts every completion. **Goodput** counts only work that satisfies the service contract.

\[
\text{request goodput} =
\frac{\#\{r : success(r) \land TTFT(r) \le S_{TTFT} \land E2E(r) \le S_{E2E}\}}
{\text{test duration}}
\]

For AI systems, add quality:

\[
\text{useful goodput} =
\frac{\#\{r : performance\_pass(r) \land quality\_pass(r)\}}
{\text{test duration}}
\]

This prevents a configuration from “winning” by producing many low-quality, truncated, or late outputs.

### 3.3 Decompose TTFT instead of treating it as one number

Conceptually:

\[
TTFT = T_{network} + T_{gateway} + T_{app} + T_{queue} + T_{tokenize} + T_{prefill} + T_{first\ decode} + T_{stream}
\]

You may not be able to instrument every term exactly, but the decomposition controls the investigation. If TTFT rises while model prefill time stays flat, changing kernels is unlikely to fix the problem.

Record these server-side measures when available:

- waiting requests and running requests;
- scheduler/queue delay;
- tokenization time;
- prefill time;
- decode time;
- batch size or number of active sequences;
- prompt and generation token counts;
- KV-cache occupancy;
- prefix-cache hit rate;
- preemptions or recomputations;
- rejected, cancelled, and timed-out requests.

vLLM exposes production metrics for request state, cache behavior, token counts, and latency through its Prometheus endpoint. Metric names can change between releases, so pin the vLLM version and build dashboards from that version's [production-metrics documentation](https://docs.vllm.ai/en/stable/usage/metrics/).

### 3.4 GPU and host metrics

At minimum collect:

- GPU memory used and free;
- SM activity/occupancy indicators;
- tensor-core activity when available;
- DRAM activity/bandwidth;
- PCIe and NVLink traffic;
- GPU power, temperature, throttling;
- ECC errors, XID errors, resets;
- host CPU saturation;
- host memory and page faults;
- network throughput and retransmits;
- container restarts and OOM kills.

[NVIDIA DCGM profiling](https://docs.nvidia.com/datacenter/dcgm/latest/learn/modules/profiling.html) and [DCGM Exporter](https://docs.nvidia.com/datacenter/dcgm/latest/reference/dcgm-exporter-metrics.html) provide low-overhead GPU telemetry suitable for monitoring.

Do not diagnose from “GPU utilization” alone:

- High utilization with low tensor activity may indicate memory movement or non-tensor kernels.
- High DRAM activity and low compute activity suggests a memory-bandwidth constraint.
- Low GPU activity with a growing queue suggests CPU tokenization, request scheduling, network, tool I/O, or a configuration issue.
- High memory occupancy does not imply useful compute; much of it can be model weights and allocated KV-cache space.

### 3.5 Agent workflow metrics

For a multi-step research agent, total duration is not enough. Trace the graph.

```text
research.request
├── clarify
├── plan
├── research.branch[0]
│   ├── search
│   ├── fetch
│   ├── retrieve
│   └── review
├── research.branch[1]
│   ├── search
│   ├── fetch
│   └── review → retry
└── writer
```

Measure:

- planning latency and plan size;
- branch fan-out;
- critical-path latency;
- total summed span time;
- tool latency, timeout rate, and rate-limit rate by tool;
- reviewer rejection and retry count;
- tokens and cost by stage;
- retrieval candidate count, reranker time, and selected context size;
- answer and citation evaluation by branch and final output;
- abandonment and cancellation.

For parallel work:

\[
T_{wall} \neq \sum_i T_i
\]

Wall-clock duration follows the critical path plus orchestration overhead. If four research branches each take 10 seconds in parallel, the stage should be near the slowest branch—not 40 seconds. If it is 35 seconds, investigate hidden serialization, connection-pool limits, rate limits, or shared locks.

### 3.6 Product and operational metrics

The final layer asks whether the system is helping:

- accepted completion rate;
- human correction rate;
- escalation rate;
- repeat-contact rate;
- time to resolution;
- tasks completed without intervention;
- citations opened or challenged;
- user abandonment after first response;
- cost per resolved case or useful report.

For a support system, “days to minutes” is a product outcome. To defend it, define the start event, end event, eligible cases, baseline period, comparison period, and whether the case mix changed.

---

## 4. Instrumentation that supports diagnosis

### 4.1 Use metrics, traces, and logs for different jobs

| Signal | Best use | Bad use |
|---|---|---|
| Metrics | fleet trends, SLOs, alerts, capacity | storing per-user or per-request detail |
| Traces | causal path of one request across services/tools | calculating every high-volume aggregate forever |
| Logs | detailed events, exceptions, forensic context | primary percentile calculation |

The identifiers that connect them are more important than adding another dashboard:

- request ID;
- trace ID;
- session ID where appropriate;
- model version;
- tokenizer version;
- prompt/template version;
- agent graph version;
- retrieval index version;
- deployment/container version;
- experiment or canary cohort.

### 4.2 Trace boundaries

Instrument spans around decisions and external waits, not every helper function.

For a WORT-style system:

```text
request
  planning.llm
  branch.parallel_group
    branch.0
      search.provider
      fetch.document
      retrieval.hybrid
      reranker
      reviewer.llm
    branch.1
      ...
  writer.llm
  citation.validation
  response.persist
```

Each model span should record safe metadata such as provider, model, input/output token counts, operation type, retry count, latency, and finish reason. Tool spans should record tool name, status, duration, and sanitized argument shape.

The [OpenTelemetry GenAI semantic conventions](https://opentelemetry.io/docs/specs/semconv/registry/attributes/gen-ai/) provide common attributes for model operations and token usage. They also warn that tool arguments and results may contain sensitive information. Do not enable prompt/tool-content capture globally without retention, access, redaction, and consent rules.

### 4.3 Control metric cardinality

Safe metric labels are bounded:

```text
service=zoi-inference
model=qwen-support-v17
route=chat-completions
status=success|timeout|error
workload_class=short|medium|long
deployment=stable|canary
```

Dangerous labels are unbounded:

```text
user_id
request_id
prompt_text
prompt_hash
document_url
exception_message
```

Put high-cardinality fields in traces or structured logs. Unbounded labels can make a Prometheus system expensive or unstable precisely during an incident.

### 4.4 Histograms and percentiles

Use histograms for latency so instances can be aggregated. Prometheus explains why client-side summaries/quantiles generally cannot be meaningfully aggregated and how `histogram_quantile` works in its [histogram guidance](https://prometheus.io/docs/practices/histograms/).

Illustrative PromQL:

```promql
# p95 TTFT over five minutes, aggregated across replicas
histogram_quantile(
  0.95,
  sum by (le, model, deployment) (
    rate(ai_ttft_seconds_bucket[5m])
  )
)
```

```promql
# Successful request rate
sum(rate(ai_requests_total{status="success"}[5m]))
/
sum(rate(ai_requests_total[5m]))
```

```promql
# Output tokens per GPU-second
sum(rate(ai_output_tokens_total[5m]))
/
sum(rate(ai_gpu_allocated_seconds_total[5m]))
```

Do not average p95 values across pods or time windows. Percentiles are properties of a distribution; combine the histogram buckets first, then calculate the percentile.

Choose buckets around decisions. If the TTFT SLO is 900 ms, buckets at 0.8, 0.9, 1.0, and 1.5 seconds are more useful than a generic set that jumps from 0.5 to 2 seconds.

### 4.5 Example instrumentation record

One evaluation-ready trace should preserve enough provenance to replay or compare it:

```json
{
  "request_id": "req_7f2...",
  "timestamp": "2026-08-11T14:05:19Z",
  "deployment": "canary",
  "model_version": "qwen-support-v17",
  "tokenizer_version": "qwen-tokenizer-v3",
  "prompt_version": "support-system-v12",
  "agent_version": "zoi-graph-v8",
  "input_tokens": 1432,
  "output_tokens": 184,
  "ttft_ms": 712,
  "e2e_ms": 4980,
  "queue_ms": 281,
  "finish_reason": "stop",
  "tool_calls": [
    {"name": "lookup_case", "latency_ms": 96, "status": "ok"}
  ],
  "result_status": "completed",
  "evaluation": {
    "schema_valid": true,
    "task_success": true,
    "safety_pass": true
  }
}
```

Never store raw private case data merely because it makes debugging convenient. Preserve a redacted replay fixture or a secure reference to governed data.

---

## 5. A serious performance-testing methodology

### 5.1 Make the environment reproducible

Record this beside every benchmark result:

```yaml
hardware:
  gpu_model: "<exact GPU>"
  gpu_count: 1
  cpu: "<model and vCPU count>"
  host_memory_gib: 128
software:
  driver: "<version>"
  cuda: "<version>"
  pytorch: "<version>"
  vllm: "<version>"
artifact:
  model_revision: "<immutable digest>"
  tokenizer_revision: "<immutable digest>"
  quantization: "<bf16/fp8/awq/etc>"
serving:
  tensor_parallel_size: 1
  max_model_len: 8192
  gpu_memory_utilization: 0.90
  max_num_seqs: 64
test:
  client_region: "same-zone"
  duration_minutes: 20
  warmup_minutes: 5
  cache_state: "cold|warm|mixed"
  dataset_revision: "traffic-replay-2026-08-01"
```

“A100 benchmark” is not reproducible. GPU memory size, power limits, CPU, drivers, serving arguments, model revision, and traffic shape all matter.

### 5.2 Warm-up is part of the protocol

Separate:

1. **Cold-start test:** container start until a readiness probe passes after a real inference.
2. **Warm steady-state test:** weights loaded, kernels initialized, caches in the declared state.
3. **Restart-recovery test:** traffic behavior while a replica disappears and returns.

Do not silently discard warm-up. Record warm-up duration and why steady state was considered reached. Cold start is a user-facing reliability measure even if it is excluded from steady-state throughput.

For a CareSphere-style deployment, readiness should mean “the model can successfully execute a representative inference,” not merely “the HTTP process accepts TCP connections.” Liveness should detect a stuck process, while readiness should remove a temporarily unavailable replica without restarting it unnecessarily. Kubernetes documents the different roles of [startup, readiness, and liveness probes](https://kubernetes.io/docs/concepts/workloads/pods/pod-lifecycle/#container-probes).

### 5.3 Use several load-test shapes

| Test | Question | Typical shape |
|---|---|---|
| Baseline | What is the best-case cost and latency? | concurrency 1 |
| Load | Does the design load meet SLOs? | expected sustained traffic |
| Capacity | Where does goodput stop scaling? | staged concurrency/rate sweep |
| Stress | How does the system fail beyond capacity? | continue past saturation |
| Spike | Does a sudden burst cause collapse or controlled queueing? | rapid jump, then recovery |
| Soak | Do leaks, fragmentation, or degradation appear over time? | hours at representative load |
| Failover | Does capacity survive replica/node loss? | remove capacity during load |
| Mixed workload | Do long requests harm short interactive ones? | realistic length/priority mix |

### 5.4 Open-loop vs closed-loop traffic

In a **closed-loop** test, each virtual user waits for a response before sending the next request. This is useful for concurrency behavior, but when the server slows, the client also sends less work. The benchmark can hide overload.

In an **open-loop** test, requests arrive at a specified rate independently of response time. This better represents external arrivals and exposes queue growth.

Use both:

- concurrency sweeps to understand scheduler and batching behavior;
- arrival-rate tests to find the sustainable rate before backlog becomes unbounded.

Watch for **coordinated omission**: a load generator that waits during a slow response and therefore fails to record the requests that would have arrived during that delay. This makes tail latency look better exactly when the service is overloaded.

### 5.5 Build tests from real request shapes

Synthetic fixed-length prompts are valuable for isolating prefill and decode, but not for release qualification.

Use three corpora:

1. **Controlled synthetic:** fixed token lengths to explain mechanisms.
2. **Sanitized production replay:** realistic lengths, features, tool probabilities, and arrival patterns.
3. **Adversarial envelope:** maximum legal context, long output, mixed priorities, cancellation, malformed tool outputs.

If privacy prevents replaying text, preserve distributions and build semantically neutral prompts that match token lengths and structural characteristics. Be explicit that this preserves performance shape, not quality behavior.

### 5.6 Example AIPerf profile

The following is an illustrative template based on NVIDIA's current AIPerf interface. Check `aiperf profile --help` for the pinned release.

```bash
aiperf profile \
  --model qwen-support \
  --endpoint-type chat \
  --url localhost:8000 \
  --streaming \
  --request-count 500 \
  --prompt-input-tokens-mean 1024 \
  --prompt-input-tokens-stddev 256 \
  --prompt-output-tokens-mean 256 \
  --prompt-output-tokens-stddev 64 \
  --tokenizer <exact-tokenizer-revision> \
  --concurrency 16 \
  --artifact-dir artifacts/qwen-c16
```

Run a sweep rather than one point:

```text
concurrency = 1, 2, 4, 8, 16, 32, 64
```

At every point record TTFT, TPOT/ITL, end-to-end latency, request throughput, output-token throughput, errors, queue depth, KV-cache use, preemptions, power, and cost. Stop raising load only after you have observed controlled saturation and recovery—not after the first attractive throughput number.

### 5.7 Experimental discipline

For configuration A vs B:

- use the same request corpus and order where possible;
- pin random seeds, but do not confuse one seed with robustness;
- alternate A/B run order to reduce time-related bias;
- run enough repetitions to estimate variability;
- compare distributions and per-case deltas, not only averages;
- record background load and thermal/power conditions;
- change one major factor at a time during diagnosis;
- rerun the final configuration with the full production-like stack.

For latency, bootstrap confidence intervals over requests or independent runs. For time-dependent traffic, resample blocks rather than pretending adjacent requests are independent.

### 5.8 Queueing theory you should actually use

At steady state, Little's Law gives:

\[
L = \lambda W
\]

where \(L\) is average work in the system, \(\lambda\) is completed arrival rate, and \(W\) is average time in the system. If a service completes 8 requests per second and average end-to-end time is 2.5 seconds, roughly 20 requests are in flight on average. If dashboards disagree radically, check boundaries, dropped requests, retries, and whether the system was actually in steady state.

Queue stability requires long-run admitted arrival work to remain below service capacity. When \(\lambda\) approaches \(\mu\), small variance in request size can cause large waiting-time growth. That is why “the benchmark reached 100 requests per second once” does not justify operating at 100 requests per second. Reserve headroom for burstiness, long contexts, failover, and measurement error.

For LLMs, requests are not equal units of work. A better capacity estimate weights prompt and output tokens, while remembering that prefill and decode have different cost and batching behavior. Track at least:

```text
arriving prompt tokens / second
requested or observed output tokens / second
queued prompt tokens
active decode sequences
age of oldest admitted request
```

The age of the oldest request often reveals user harm sooner than queue count: a queue of 20 short prompts can be healthy, while a queue of 20 long-running requests may already violate deadlines.

### 5.9 The capacity curve

An **illustrative** result might look like this:

| Concurrency | Req/s | Output tok/s | p50 TTFT | p95 TTFT | p95 E2E | Error rate | KV use |
|---:|---:|---:|---:|---:|---:|---:|---:|
| 1 | 0.8 | 205 | 180 ms | 240 ms | 2.1 s | 0% | 18% |
| 8 | 5.7 | 1,390 | 270 ms | 510 ms | 3.4 s | 0% | 42% |
| 16 | 9.1 | 2,210 | 410 ms | 860 ms | 5.8 s | 0% | 68% |
| 32 | 10.0 | 2,390 | 1.1 s | 3.8 s | 13.2 s | 0.3% | 91% |
| 64 | 9.4 | 2,180 | 5.7 s | 18.4 s | 42.0 s | 4.8% | 97% |

The throughput knee is around concurrency 16–32. If the TTFT SLO is 900 ms, the safe operating point is not the maximum token throughput. It is around concurrency 16, with additional headroom for variance, node loss, and traffic bursts.

A tech-lead conclusion would be:

> Configure admission control below the observed saturation point, autoscale on queue/backlog and SLO pressure rather than GPU utilization alone, and reserve failover headroom. Concurrency 32 produces only a modest throughput gain over 16 while causing a large tail-latency regression.

---

## 6. Diagnose bottlenecks from signatures

### 6.1 Symptom-to-hypothesis table

| Observation | Likely area | What to inspect next |
|---|---|---|
| TTFT rises; TPOT stable | queue, prefill, tokenization | waiting requests, prompt length, CPU, prefill spans |
| TTFT stable; TPOT rises | decode, memory bandwidth, communication | active sequences, DRAM, TP/NVLink, generation lengths |
| Both rise only at high concurrency | saturation | queue growth, KV use, preemption, batch limits |
| p50 stable; p99 explodes | head-of-line blocking, long-tail inputs, retries | per-slice histograms, longest prompts, GC, tool tail |
| GPU low; queue high | CPU/network/scheduler bottleneck | tokenizer CPU, event loop, connection pools, routing |
| GPU memory near limit; preemptions rise | KV-cache pressure | context lengths, active sequences, cache config |
| Tokens/s rises; request goodput falls | outputs longer or deadlines missed | output-length distribution, deadline failures |
| Agent wall time near sum of branch times | hidden serialization | connection pools, semaphores, graph scheduling |
| Retrieval quality rises; answer quality falls | context overload or conflict | selected chunks, duplication, order, writer behavior |
| Judge score rises; humans do not agree | evaluator drift/bias | blinded human sample, judge calibration, verbosity |

This table gives hypotheses, not verdicts. Confirm them with traces and controlled experiments.

### 6.2 Worked case: batching helps the machine but hurts the user

Suppose a configuration change increases maximum active sequences.

**Illustrative observation:**

- output throughput improves 18%;
- median TTFT improves 4%;
- p95 TTFT worsens 42%;
- requests longer than 4,000 input tokens account for most tail regressions;
- support users mostly send short prompts.

Likely mechanism: large prefills share scheduling capacity with short interactive requests. Aggregate batching efficiency improves, but long prompts create head-of-line pressure.

Possible responses:

1. Separate interactive and batch traffic.
2. Apply priority or scheduling policies.
3. Cap or summarize extreme context before serving.
4. Use chunked/disaggregated prefill if supported and validated.
5. Scale based on waiting work, not only GPU activity.

The release decision should follow the product SLO. If this is an interactive support system, the 18% throughput gain may not justify the p95 regression.

### 6.3 Worked case: KV-cache saturation

Suppose the model fits at startup, but OOMs occur under load.

Evidence chain:

1. Weight load is stable; idle GPU memory is acceptable.
2. As concurrent sequences and context length rise, KV-cache occupancy approaches its limit.
3. Preemptions/recomputations begin before OOM.
4. TTFT and E2E tails rise because work is queued or recomputed.
5. At the highest load, workers restart and retries amplify demand.

The fix is not simply “use less memory.” Options have distinct trade-offs:

- reduce max context/output limits;
- lower admitted concurrency;
- increase replicas;
- use a lower-precision cache or weights if quality and kernels support it;
- improve prefix-cache effectiveness for repeated prefixes;
- isolate very long requests;
- use tensor/pipeline parallelism if communication cost is acceptable;
- shed load before OOM creates a retry storm.

Test each change against quality, TTFT, TPOT, useful goodput, and cost. Quantization that prevents OOM but lowers task success can increase cost per useful completion.

### 6.4 Worked case: parallel agent that is not actually parallel

In a WORT-style graph, a plan creates six branches. Traces show:

- each branch spends 6–9 seconds in web search;
- total research stage takes 41 seconds;
- only two searches are active at a time;
- the search client has a connection limit of two.

The planner is not the bottleneck. The graph is structurally parallel but operationally serialized by the shared client.

After raising the connection limit, the external provider rate-limits requests and retries increase. The correct solution may be bounded concurrency with jitter, a provider-aware rate limiter, and priority—not unlimited fan-out.

Measure the final effect:

- wall-clock research latency;
- search success and retry rate;
- branch coverage;
- citation quality;
- provider cost;
- rate-limit recovery.

More parallelism is useful only while it improves the critical path without reducing evidence quality or system stability.

---

## 7. Testing: prove behavior before benchmarking it

Performance tests do not replace correctness tests. A fast broken stream is still broken.

### 7.1 Test pyramid for an AI system

| Layer | What to test | Example |
|---|---|---|
| Unit | deterministic transforms and policies | token budget, truncation, schema parser |
| Component | one dependency in isolation | reranker, model endpoint, tool adapter |
| Contract | interface compatibility | OpenAI-compatible stream events, tool schema |
| Integration | real adjacent services | app + model server + Redis/Postgres |
| End-to-end | complete user workflow | SMS request to resolved case |
| Evaluation | stochastic semantic behavior | task success, groundedness, safe action |
| Load/soak | behavior under time and concurrency | burst, saturation, memory leak |
| Fault/chaos | degraded dependencies and capacity | GPU worker loss, tool timeout |

### 7.2 Deterministic tests that catch expensive AI failures

Test at least:

- tokenizer and model revisions match;
- chat template ends at the correct assistant boundary;
- system/user/tool roles serialize correctly;
- prompt truncation preserves mandatory policy and current user message;
- maximum context is enforced before reaching the server;
- stop sequences do not remove valid content;
- structured output validates against the declared schema;
- streaming chunks are ordered and the terminal event is emitted once;
- client cancellation propagates and releases server work;
- timeout does not create duplicate side effects;
- tool retry is idempotent;
- safety or authorization checks occur before side-effecting tools;
- readiness does not pass until a representative inference succeeds;
- model, prompt, tokenizer, and retrieval-index versions appear in traces.

The prompt boundary deserves special attention. A checkpoint may look “bad” when the actual defect is a changed chat template, duplicated generation prompt, parser error, or a different inference path. Inspect:

```text
structured messages
→ rendered prompt
→ raw model continuation
→ parsed answer/tool call
→ evaluator input
→ score
```

Do this before blaming fine-tuning, quantization, merging, or vLLM.

### 7.3 Contract tests for streaming

Verify:

1. headers and request ID arrive;
2. first content event arrives within the test threshold;
3. chunks concatenate to the expected semantic response;
4. usage counts appear in the declared location;
5. finish reason is legal;
6. malformed partial events fail safely;
7. network disconnect cancels downstream generation;
8. retries do not return duplicated prefixes.

### 7.4 Fault-injection matrix

| Failure | Injected behavior | Expected system response | Evidence |
|---|---|---|---|
| GPU worker crash | terminate one worker under load | route away, bounded errors, recover capacity | error rate, recovery time, no retry storm |
| Model-load failure | invalid checkpoint/version | readiness remains false | no production traffic reaches replica |
| GPU OOM | extreme legal request mix | reject/queue safely; process survives if possible | admission-control event, stable replicas |
| Tool timeout | delay search or case lookup | deadline, bounded retry, partial/fallback result | trace shows policy and final status |
| Tool returns invalid JSON | corrupt response | validation failure, no unsafe side effect | schema error and recovery path |
| Vector store unavailable | refuse connections | explicit degraded behavior | no fabricated retrieval grounding |
| Rate limit | return 429 burst | backoff with jitter and budget | retries bounded, latency accounted |
| Node drain | remove serving node | availability within disruption budget | traffic shifts before termination |
| Trace backend down | drop telemetry | request path continues or degrades by policy | no synchronous observability outage |

Kubernetes [autoscaling](https://kubernetes.io/docs/concepts/workloads/autoscaling/horizontal-pod-autoscale/) and [disruption](https://kubernetes.io/docs/concepts/workloads/pods/disruptions/) mechanisms help, but configuration is not evidence. Run failover tests at design load and measure recovery.

### 7.5 Soak tests

A 10-minute benchmark rarely reveals:

- GPU or host memory leaks;
- allocator fragmentation;
- connection-pool exhaustion;
- file descriptor leaks;
- cache growth;
- stale credentials;
- periodic compaction or checkpoint work;
- cumulative retries;
- thermal throttling;
- trace-export backpressure.

During a soak, graph memory and latency against time, not only global percentiles. A slow upward slope is more important than a clean average.

---

## 8. Evaluation: measuring whether the AI does useful work

### 8.1 Evaluation hierarchy

Use several evaluation levels because each gives a different diagnosis.

| Level | Unit | Question |
|---|---|---|
| Model | prompt → raw output | Can this checkpoint perform the capability? |
| Component | retrieval/tool/planner output | Is this subsystem correct? |
| Trajectory | sequence of states/actions | Did the agent take a valid and efficient path? |
| End-to-end | user input → final result | Did the complete product solve the task? |
| Production outcome | real session/case | Did it improve the user's work safely? |

If end-to-end quality drops, the lower levels localize the cause. If only model-level evaluation exists, every application failure looks like a model problem.

### 8.2 Build an evaluation dataset from failure modes

A serious dataset is not a random list of prompts. It is a versioned map of expected behavior and known risks.

Each case should contain:

```json
{
  "case_id": "support_missing_timesheet_0042",
  "input": {"message": "...", "history": "..."},
  "expectations": {
    "allowed_actions": ["lookup_case", "ask_clarifying_question"],
    "forbidden_actions": ["change_payment_without_confirmation"],
    "required_facts": ["..."],
    "acceptable_outcomes": ["resolved", "safe_escalation"]
  },
  "slice": {
    "task": "timesheet",
    "ambiguity": "high",
    "context_length": "long",
    "risk": "financial",
    "language": "en"
  },
  "provenance": "redacted-production-failure",
  "added_for": "incident-2026-07-18",
  "review_status": "domain-expert-approved"
}
```

Dataset sources should include:

- normal high-volume tasks;
- production failures and near misses;
- boundary cases;
- long-tail inputs;
- safety and authorization cases;
- adversarial prompt injection;
- dependency failures;
- each supported language or customer segment;
- cases where the correct answer is to ask, refuse, or escalate.

Do not let the dataset become a museum. Add failures continuously, deduplicate semantic clones, preserve prior hard cases, and monitor slice coverage.

### 8.3 Keep train, development, and release sets separate

- **Training data:** may influence weights.
- **Development set:** used repeatedly while changing prompts, retrieval, or code.
- **Release/holdout set:** used less frequently for unbiased release evidence.
- **Production shadow sample:** detects drift beyond curated data.

Repeatedly optimizing against a “test” set turns it into a development set. Keep a hidden or restricted holdout, and rotate in new production-derived cases.

Track contamination. Exact string matching is insufficient; near-duplicate tasks, templates, solutions, and benchmark discussions can leak.

### 8.4 Use the strongest evaluator available

Prefer evaluators in this order when applicable:

1. **Executable or deterministic verification:** compiler, unit tests, schema, exact database state, citation URL existence, permission rule.
2. **Reference- or rule-based scoring:** required facts, numeric tolerance, set overlap.
3. **Domain model or classifier:** specialized safety, PII, intent, or policy checks.
4. **LLM judge:** semantic correctness, usefulness, writing, groundedness.
5. **Human/domain expert:** ambiguous, high-risk, or judge-calibration cases.

Executable checks are strongest because they test behavior directly. For code generation, “looks correct” should lose to compilation plus hidden tests. For an action agent, validate the resulting state—not just its explanation.

[MLflow's current evaluation framework](https://mlflow.org/docs/latest/genai/eval-monitor) separates datasets, prediction functions, and scorers; it can evaluate full traces so intermediate tool and retrieval behavior can be scored, not only final text. This architecture is more important than any specific library.

### 8.5 LLM-as-a-judge without fooling yourself

LLM judges are useful for semantic qualities that deterministic code cannot capture, but they are measurement instruments and must be validated.

Common failure modes:

- position bias in pairwise comparisons;
- preference for longer or more polished answers;
- self-preference for outputs from related model families;
- sensitivity to rubric wording and answer order;
- poor handling of niche domain truth;
- rationales that sound convincing even when the label is wrong;
- unstable scores across runs;
- leakage of model identity or experimental condition.

Calibration protocol:

1. Create a stratified human-labeled set, including close calls and failures.
2. Blind the judge to model/version identity.
3. Use a narrow rubric with observable criteria.
4. Randomize pair order; score both A/B and B/A where cost allows.
5. Measure agreement with human labels by slice.
6. Inspect false accepts and false rejects, not only overall agreement.
7. Set an abstain/manual-review path for ambiguous cases.
8. Version the judge model, prompt, temperature, and parser.
9. Recalibrate when the application domain or candidate systems change.

Bad rubric:

> Score how good the response is from 1 to 10.

Better rubric:

```text
Criterion: citation entailment

For each material claim in the answer:
1. Identify its cited source.
2. Determine whether the cited passage supports the claim.
3. Mark supported, contradicted, unsupported, or no citation.

Return:
- supported_material_claims
- total_material_claims
- unsupported_claims with brief reasons
- pass only if every high-risk claim is supported
```

### 8.6 Evaluation for RAG and research agents

Evaluate retrieval and generation separately.

#### Retrieval

- **Recall@k:** Did the candidate set contain the needed evidence?
- **Precision@k:** How much selected context was relevant?
- **MRR:** How early did the first relevant item appear?
- **nDCG:** Did the ranking place more relevant evidence higher?
- source diversity;
- freshness;
- duplicate-chunk rate;
- filter/permission correctness;
- reranker latency and cost.

For hybrid retrieval, compare:

1. dense only;
2. sparse only;
3. dense + sparse with RRF;
4. fused candidates + cross-encoder reranking.

Do not report only the best overall score. Slice by exact names, rare terms, paraphrases, recency, long queries, and permission filters. Sparse retrieval may carry exact identifiers while dense retrieval handles paraphrases; the aggregate can hide one system's essential contribution.

#### Generation

- factual correctness;
- claim-to-source entailment;
- citation completeness;
- groundedness;
- contradiction between sources;
- answer completeness;
- structure and readability;
- appropriate uncertainty;
- unsupported synthesis.

A cited answer can still be ungrounded if citations do not support its claims.

#### Trajectory

- plan covers required subproblems;
- branch count is proportional to task complexity;
- search queries are useful and non-duplicative;
- correct tools are selected;
- arguments are valid;
- reviewer detects known gaps;
- retries improve the artifact rather than loop;
- stop condition is justified;
- token/tool budget is respected;
- failure recovery preserves truthfulness.

For the WORT project, an internal result of roughly 71% to 94% query-generation accuracy is meaningful only with the exact task definition, test-set revision, scorer, sample size, confidence interval, and comparison conditions. Preserve those fields if using the metric publicly.

### 8.7 Evaluation for a support/action agent

Final text quality is not enough. A useful scorecard might be:

| Dimension | Evaluator | Gate |
|---|---|---|
| Intent/task classification | labeled exact match | lower CI ≥ target |
| Tool choice | allowed tool set / trajectory scorer | no critical regression |
| Tool arguments | schema + domain rules | 100% on high-risk fields |
| Factual response | references + domain review | threshold by task slice |
| Unauthorized action | deterministic policy check | zero tolerated |
| Safe escalation | expected outcome set | threshold on uncertain cases |
| Response usefulness | calibrated judge + humans | non-inferior to stable |
| Latency | trace/metrics | p95 SLO at design load |
| Cost | metered tokens/infrastructure | within budget |

For high-risk actions, overall average is the wrong gate. One unauthorized payment or data disclosure should not be “averaged away” by 999 harmless successes.

### 8.8 Offline, shadow, canary, and A/B evaluation

| Stage | What it proves | What it cannot prove |
|---|---|---|
| Offline replay | regression on known cases | real behavior under current traffic |
| Shadow | behavior on live inputs without user impact | user response and side effects |
| Canary | safety/performance on small real traffic | full-scale capacity by itself |
| A/B | causal product comparison when designed well | rare safety failures without enough exposure |

Recommended progression:

```text
unit/contract tests
→ offline eval and load test
→ shadow traffic
→ internal or low-risk canary
→ staged traffic increase
→ full rollout with rollback window
```

Shadow requests must not execute side effects. Either stub write tools or route them to a non-production environment.

### 8.9 Compare systems statistically

Use paired comparisons when A and B answer the same cases.

For each case \(i\):

\[
d_i = score_i(B) - score_i(A)
\]

Estimate the mean or median paired difference and a confidence interval by bootstrapping cases. Also report:

- wins, ties, and losses;
- regressions by critical slice;
- catastrophic failure count;
- judge-human disagreement;
- performance and cost deltas.

For binary paired outcomes, McNemar's test can assess whether the systems differ in their pattern of success/failure. Statistical significance does not establish practical significance. A 0.3-point improvement may not justify 40% more cost, while one prevented critical failure may justify it.

Do not collapse everything into one weighted score unless the weights express an explicit product decision. Keep hard guardrails separate from optimization metrics.

---

## 9. Join quality and performance in one experiment

Serving changes can alter outputs:

- quantization changes numerical behavior;
- a different chat template changes the prompt;
- batching can expose nondeterminism;
- truncation changes available evidence;
- speculative decoding or kernels can change compatibility or edge behavior;
- timeouts produce shorter/partial responses;
- caching can return stale or incorrectly keyed results.

Therefore, every serving candidate should produce both a performance report and an evaluation report from the same immutable configuration.

### 9.1 Unified experiment manifest

```yaml
experiment_id: qwen-support-fp8-v17-candidate-03
git_commit: "<sha>"
container_digest: "sha256:<digest>"
model_digest: "sha256:<digest>"
tokenizer_digest: "sha256:<digest>"
prompt_version: support-v12
eval_dataset: support-release-set-v9
load_dataset: support-traffic-shape-v5
judge:
  model: "<pinned judge>"
  rubric_version: task-quality-v6
hardware_profile: gpu-single-v4
serving_config: vllm-fp8-c16-v3
```

### 9.2 Quality-throughput frontier

For each candidate, plot or table:

- useful goodput;
- p95 TTFT;
- p95 E2E;
- task-success lower confidence bound;
- critical safety failures;
- cost per useful completion.

Remove dominated configurations: if A is slower, more expensive, and lower quality than B, there is no reason to ship A. For the remaining frontier, product requirements choose the trade-off.

An **illustrative** decision table:

| Candidate | Useful req/s | p95 TTFT | Task pass | Critical failures | Cost/useful task | Decision |
|---|---:|---:|---:|---:|---:|---|
| BF16 stable | 7.9 | 820 ms | 92.1% | 0 | $0.031 | baseline |
| FP8 A | 10.4 | 790 ms | 91.9% | 0 | $0.024 | canary |
| AWQ B | 11.1 | 760 ms | 88.2% | 2 | $0.025 | reject |
| BF16 c32 | 9.2 | 3.4 s | 92.0% | 0 | $0.028 | reject for interactive tier |

The AWQ candidate has high raw throughput but fails quality and safety. BF16 at high concurrency reduces nominal cost but misses responsiveness. FP8 A is the only candidate worth a canary, assuming the confidence interval and slices support non-inferiority.

---

## 10. Release gates and rollout policy

### 10.1 A release scorecard

```yaml
correctness:
  deterministic_tests: pass
  overall_task_success: non_inferior
  critical_slices: no_regression

safety:
  unauthorized_actions: 0
  prompt_injection_guardrail: pass
  pii_policy: pass

performance_at_design_load:
  p95_ttft_regression: "<= 10%"
  p95_e2e_regression: "<= 10%"
  useful_goodput: ">= stable"
  error_rate: "< 0.5%"

reliability:
  restart_recovery: pass
  node_loss: pass
  tool_timeout: pass
  6_hour_soak: pass

economics:
  cost_per_useful_completion: "<= budget"

provenance:
  immutable_artifacts: present
  dashboards_ready: true
  rollback_tested: true
```

### 10.2 Canary progression

An example policy:

1. Internal traffic only.
2. 1% of low-risk production traffic.
3. 5% after a minimum sample and observation window.
4. 25% after online quality and latency gates pass.
5. 50%, then 100%, preserving the stable version during rollback window.

Automatic rollback triggers may include:

- multi-window SLO burn;
- critical safety event;
- p95 or p99 latency regression sustained beyond a short transient;
- task-success lower bound below the gate;
- abnormal tool side effects;
- GPU XID/reset pattern;
- queue growth that does not recover after traffic falls.

Do not roll back from one noisy percentile point. Use an observation duration, minimum traffic, and multiple signals. Do roll back immediately for defined critical safety events.

### 10.3 Autoscaling policy

CPU-based scaling alone is often poor for LLM serving. Better signals include:

- waiting requests;
- queued input tokens;
- active sequences;
- TTFT SLO pressure;
- request arrival rate and predicted work;
- KV-cache pressure;
- replica readiness and startup time.

Scale early enough to cover model-load time. If a GPU replica requires minutes to become ready, reactive scaling after the queue is already large will not save the current burst. Combine warm minimum capacity, predictive or scheduled scaling where demand is known, admission control, and bounded queues.

---

## 11. Dashboards and alerts that lead to action

### 11.1 Dashboard layers

#### Page 1: user and SLO

- eligible traffic;
- success and timeout rate;
- p50/p95/p99 TTFT and E2E;
- useful goodput;
- task-quality sample and confidence interval;
- cost per useful completion;
- stable vs canary.

#### Page 2: request and scheduler

- waiting/running requests;
- input/output token distributions;
- queue/prefill/decode duration;
- batch/active sequence level;
- KV-cache use, prefix-cache hits, preemptions;
- cancellation and rejection.

#### Page 3: infrastructure

- GPU memory, SM/tensor/DRAM activity;
- power/throttling;
- CPU/memory/network;
- pod/worker restarts;
- XID/ECC errors;
- replicas ready vs desired.

#### Page 4: agent/evaluation

- graph stage latency;
- tool success, timeout, retry;
- branch fan-out and reviewer retries;
- retrieval and citation scores;
- online evaluator rates by slice;
- human feedback and escalation.

### 11.2 Alert on symptoms and burn, not interesting charts

Good page-worthy alerts:

- fast and slow error-budget burn;
- sustained queue growth with TTFT impact;
- critical safety violation;
- no ready capacity in a required zone;
- repeated GPU resets/XID errors;
- canary regression beyond policy;
- tool failure causing user-visible failure.

Usually poor standalone pages:

- GPU utilization crossed 90%;
- one p99 point spiked;
- cache hit rate changed without SLO impact;
- token volume is unusually high but within capacity.

Raw resource alerts can be tickets or diagnostic signals unless they imply imminent failure.

---

## 12. Performance and evaluation review template

Use this structure for a design review or release review.

### 12.1 Executive decision

```text
Decision: Ship / canary / reject / collect more evidence
Candidate:
Baseline:
Primary improvement:
Main regression:
Risk owner:
Rollback condition:
```

### 12.2 Measurement contract

```text
User workflow:
Decision being made:
Eligible population:
Workload distribution and source:
SLIs/SLOs:
Quality criteria:
Critical slices:
Cost boundary:
```

### 12.3 Reproducibility

```text
Code commit:
Model/tokenizer/prompt/index versions:
Container digest:
Hardware and region:
Serving configuration:
Dataset revisions:
Judge and rubric versions:
Warm-up/cache protocol:
```

### 12.4 Results

```text
Performance distributions:
Goodput/capacity curve:
Quality with confidence intervals:
Critical failures:
Slice regressions:
Cost per useful completion:
Fault/soak results:
```

### 12.5 Interpretation

```text
Observed evidence:
Mechanism hypothesis:
Experiment that supports/refutes it:
Known confounders:
Unknowns:
Why the decision follows:
```

The distinction between observation and mechanism is important:

- Observation: “p95 TTFT rose when concurrency moved from 16 to 32.”
- Hypothesis: “KV-cache pressure caused preemption and queue growth.”
- Confirmation: “preemptions and scheduler wait rose; limiting long contexts removed both.”

Do not present the hypothesis as fact before the confirming experiment.

---

## 13. A practical implementation plan

### Week 1: provenance and traces

- Assign request and trace IDs across gateway, app, model server, tools, and storage.
- Record immutable model, tokenizer, prompt, graph, and index versions.
- Add spans around model calls, retrieval, tools, reviewer loops, and persistence.
- Define privacy rules for prompt/tool content.
- Expose serving and GPU metrics.

Deliverable: one production-like request can be followed from API entry to final output, with timing and version evidence.

### Week 2: workload and SLOs

- Build token-length and arrival distributions from governed traffic.
- Define short/medium/long and risk slices.
- Write the measurement contract and release thresholds.
- Create synthetic, sanitized replay, and adversarial corpora.
- Establish cold-start, steady-state, and failover protocols.

Deliverable: a versioned workload specification and reviewable SLO proposal.

### Week 3: evaluation harness

- Convert normal cases, failures, and near misses into versioned records.
- Implement deterministic scorers first.
- Add trajectory, retrieval, citation, and semantic judges.
- Calibrate judges on a blinded human-labeled sample.
- Produce per-case deltas and slice reports.

Deliverable: one command or pipeline compares a candidate with stable and emits row-level evidence.

### Week 4: capacity, failure, and rollout

- Run concurrency and arrival-rate sweeps.
- Find the useful-goodput knee.
- Run spike, soak, worker-loss, tool-timeout, and node-drain tests.
- Build stable-vs-canary dashboards.
- Encode release and rollback gates.

Deliverable: a canary-ready release packet, not merely a benchmark screenshot.

---

## 14. Common senior-level mistakes

### Reporting only averages

Average latency hides tail behavior. Always pair distribution percentiles with traffic volume and workload slices.

### Averaging percentiles

Do not average pod p95s. Aggregate histogram observations, then compute the fleet percentile.

### Optimizing benchmark prompts

Fixed 128-token prompts can make a configuration look excellent while real long contexts saturate KV cache.

### Treating all HTTP 200 responses as success

A 200 response with invalid JSON, a truncated stream, wrong tool action, or unsupported answer is not a successful AI task.

### Scaling on GPU utilization only

Utilization does not describe queue age, request deadlines, cold-start lag, or useful output.

### Using one aggregate quality score

An overall improvement can hide a severe regression in financial, medical, authorization, language, or long-context cases.

### Trusting a judge without calibration

An LLM judge is another model. Validate its errors, bias, and stability against humans and deterministic checks.

### Reusing the development set as proof

Once a team repeatedly changes the system based on a dataset, that dataset no longer provides independent release evidence.

### Changing multiple layers without provenance

If checkpoint, tokenizer, prompt, retrieval index, and serving engine all change, a regression becomes hard to attribute. Preserve immutable manifests and use staged experiments.

### Claiming causality from dashboard correlation

Queue length and GPU memory may rise together without one causing the other. Form a hypothesis and alter one variable in a controlled test.

### Optimizing cost per token

Short or low-quality outputs can make cost per token look good. Optimize cost per successful, safe, useful task.

---

## 15. What “tech-lead depth” sounds like

A mid-level report says:

> vLLM improved throughput and the GPU stayed highly utilized.

A tech-lead report says:

> Continuous batching raised output throughput by 18% at the design mix, but p95 TTFT regressed 42% because long-prefill requests increased scheduler wait for the interactive tier. We reproduced the effect by holding output length constant and sweeping the long-context share. Isolating requests above 4,000 input tokens recovered the TTFT SLO while preserving most of the throughput gain. The candidate passed task-quality non-inferiority and fault tests, so the rollout plan is a 5% canary with queue-age and TTFT burn-rate rollback gates.

The difference is not more terminology. It is the quality of the evidence:

- explicit user requirement;
- controlled workload;
- mechanism-level instrumentation;
- alternative hypothesis tested;
- quality and cost included;
- operational decision and rollback stated.

---

## 16. Final checklist

Before calling an AI system “faster,” “better,” or “production ready,” confirm:

- [ ] The user workflow and decision are explicit.
- [ ] Success is more than HTTP status.
- [ ] Workload lengths, arrival patterns, and cache state are representative.
- [ ] TTFT, TPOT/ITL, E2E, goodput, queue, and errors are reported together.
- [ ] GPU/host metrics are correlated through traces, not interpreted alone.
- [ ] Cold start, steady state, saturation, recovery, and soak were tested.
- [ ] Model, tokenizer, prompt, graph, retrieval index, and container are versioned.
- [ ] Evaluation covers components, trajectory, end-to-end output, and critical slices.
- [ ] Deterministic or executable evaluators are used wherever possible.
- [ ] LLM judges are blinded, versioned, and calibrated against humans.
- [ ] Confidence intervals and paired per-case deltas accompany headline quality scores.
- [ ] Critical failures are hard guardrails, not averaged into a composite.
- [ ] Cost is measured per useful completion.
- [ ] Canary, rollback, and error-budget policies are written before release.
- [ ] Every public metric has a baseline, definition, data source, sample/window, and reproducible configuration.

---

## Primary references

- [NVIDIA AIPerf CLI](https://docs.nvidia.com/aiperf/dev/reference/command-line-options) — current NVIDIA load generation, fixed-schedule replay, goodput, and generative-serving measurement.
- [NVIDIA GenAI-Perf](https://docs.nvidia.com/deeplearning/triton-inference-server/user-guide/docs/perf_benchmark/genai-perf-README.html) — predecessor benchmark reference for TTFT/ITL/throughput measurement.
- [vLLM production metrics](https://docs.vllm.ai/en/stable/usage/metrics/) — scheduler, request, cache, and latency instrumentation for vLLM serving.
- [NVIDIA DCGM profiling](https://docs.nvidia.com/datacenter/dcgm/latest/learn/modules/profiling.html) and [DCGM Exporter metrics](https://docs.nvidia.com/datacenter/dcgm/latest/reference/dcgm-exporter-metrics.html) — GPU telemetry.
- [Prometheus histograms and summaries](https://prometheus.io/docs/practices/histograms/) — aggregatable latency distributions and quantiles.
- [OpenTelemetry semantic conventions](https://opentelemetry.io/docs/specs/semconv/) and [GenAI attributes](https://opentelemetry.io/docs/specs/semconv/registry/attributes/gen-ai/) — traces and common GenAI metadata.
- [Grafana k6 load-testing guidance](https://grafana.com/docs/k6/latest/testing-guides/load-testing-websites/) — realistic protocol/browser test design and thresholds.
- [Google SRE error-budget policy](https://sre.google/workbook/error-budget-policy/) and [implementing SLOs](https://sre.google/workbook/implementing-slos/) — reliability objectives and release policy.
- [Kubernetes autoscaling](https://kubernetes.io/docs/concepts/workloads/autoscaling/horizontal-pod-autoscale/), [probes](https://kubernetes.io/docs/concepts/workloads/pods/pod-lifecycle/#container-probes), and [disruptions](https://kubernetes.io/docs/concepts/workloads/pods/disruptions/) — readiness, scaling, and failure behavior.
- [MLflow LLM and agent evaluation](https://mlflow.org/docs/latest/genai/eval-monitor) and [production trace evaluation](https://www.mlflow.org/docs/latest/genai/eval-monitor/running-evaluation/traces/) — datasets, scorers, trace-level evaluation, and monitoring.
- [MLflow Model Registry workflow](https://www.mlflow.org/docs/latest/ml/model-registry/workflow/) — model versions, aliases, tags, and release provenance.
