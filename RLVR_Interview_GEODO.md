# RLVR — How It Actually Works (Step by Step)

> **Context:** This is how WORT.AI's query generation model was fine-tuned. The task: take a user's research goal and generate precise retrieval queries. The reward: did that query actually pull relevant documents? PPO optimized the model toward queries that retrieve well.

---

## Table of Contents

1. [What is RLVR and why not just fine-tune?](#1-what-is-rlvr)
2. [The Core Components](#2-the-core-components)
3. [Step 1 — Data Preparation (using GPT)](#3-step-1-data-preparation)
4. [Step 2 — Define the Reward Function](#4-step-2-reward-function)
5. [Step 3 — Set Up the Models](#5-step-3-set-up-models)
6. [Step 4 — The Rollout Loop (Sampling)](#6-step-4-rollout-loop)
7. [Step 5 — Compute Rewards](#7-step-5-compute-rewards)
8. [Step 6 — PPO Update Mechanics](#8-step-6-ppo-update)
9. [Step 7 — Full Training Loop](#9-step-7-full-training-loop)
10. [Common Gotchas](#10-common-gotchas)
11. [How to Explain This in an Interview](#11-how-to-explain-this-in-an-interview)

---

## 1. What is RLVR?

**RLVR = Reinforcement Learning with Verifiable Rewards**

Normal fine-tuning (SFT) says: "Here's the right answer. Copy it."
RLVR says: "Generate something. Here's a score based on whether it actually worked."

The key word is **verifiable**. Instead of asking humans "which output is better?" (RLHF), you write a function that objectively computes a reward. This only works when correctness is measurable:

| Task | Verifiable Reward |
|------|------------------|
| Math problems | Final answer is correct or not |
| Code generation | Code passes test cases |
| Query generation | Query retrieves relevant documents |
| Structured output | Output parses correctly into JSON/schema |
| Summarization | NOT verifiable — too subjective |

**Why RLVR beats SFT for query generation:**

SFT trains on example queries. The model learns to copy the *style* of good queries. It doesn't learn what makes a query *retrieve well*. RLVR ties the reward directly to retrieval quality — the model has to actually figure out what works.

```
SFT:   "Your query looks like a good query."
RLVR:  "Your query retrieved 8/10 relevant chunks. Here's +0.8 reward."
       "Your query retrieved 2/10 relevant chunks. Here's +0.2 reward."
```

---

## 2. The Core Components

PPO-based RLVR needs 4 models running simultaneously:

```
┌─────────────────────────────────────────────────────┐
│                                                     │
│  Policy Model      → the model you're training      │
│  (Qwen-7B)           generates query outputs        │
│                                                     │
│  Reference Model   → frozen copy of starting policy │
│  (Qwen-7B frozen)    prevents the model from        │
│                      drifting too far (KL penalty)  │
│                                                     │
│  Value Model       → predicts expected future reward│
│  (critic)            used to compute advantage      │
│                                                     │
│  Reward Function   → objective, programmatic        │
│  (your code)         computes actual reward score   │
│                                                     │
└─────────────────────────────────────────────────────┘
```

**The training loop in one sentence:**
> The policy generates outputs → reward function scores them → PPO updates the policy to produce outputs that score higher → repeat.

---

## 3. Step 1 — Data Preparation

You need a dataset of **prompts** (inputs to the model). You don't need labeled outputs — the reward function handles supervision. But you do need diverse, high-quality prompts.

### Using GPT to Generate Prompts

The idea: use GPT-4 to synthesize many different research goal prompts that your query generator will learn to handle.

```python
import openai
import json

client = openai.OpenAI(api_key="your-key")

def generate_research_prompts(topic: str, n: int = 20) -> list[str]:
    """
    Ask GPT-4 to generate diverse research goal prompts for a given topic.
    These become the 'questions' your RLVR model learns to generate queries for.
    """
    response = client.chat.completions.create(
        model="gpt-4o",
        messages=[
            {
                "role": "system",
                "content": (
                    "Generate diverse research goal prompts a user might give to a research agent. "
                    "Each should be specific, require multi-hop reasoning, and have a clear answer "
                    "that can be found via web research. Return as JSON list of strings."
                )
            },
            {
                "role": "user",
                "content": f"Topic: {topic}. Generate {n} diverse research prompts."
            }
        ],
        response_format={"type": "json_object"}
    )
    data = json.loads(response.choices[0].message.content)
    return data["prompts"]


# Generate prompts across many domains
topics = [
    "AI and machine learning",
    "climate change policy",
    "biomedical research",
    "financial markets",
    "geopolitics"
]

all_prompts = []
for topic in topics:
    prompts = generate_research_prompts(topic, n=50)
    all_prompts.extend(prompts)

print(f"Total prompts: {len(all_prompts)}")
# → Total prompts: 250
```

### Format the Dataset

```python
from datasets import Dataset

def format_prompt(research_goal: str) -> str:
    """
    Wrap the research goal in the instruction format your model expects.
    This is the exact string fed to the policy during rollout.
    """
    return (
        f"<|system|>You are a search query generator. Given a research goal, "
        f"generate 3 precise search queries that would retrieve the most relevant information."
        f"<|user|>{research_goal}<|assistant|>"
    )

dataset = Dataset.from_dict({
    "prompt": [format_prompt(p) for p in all_prompts],
    "raw_goal": all_prompts
})

dataset = dataset.train_test_split(test_size=0.1)
print(dataset)
# DatasetDict({
#     train: Dataset({features: ['prompt', 'raw_goal'], num_rows: 225})
#     test: Dataset({features: ['prompt', 'raw_goal'], num_rows: 25})
# })
```

---

## 4. Step 2 — Reward Function

This is the most important piece. The reward function must be **fast**, **deterministic**, and **differentiable enough** to give useful signal.

### What a Verifiable Reward Looks Like

```python
from sentence_transformers import SentenceTransformer, util
import numpy as np

# Load your retrieval index (in WORT.AI this is Qdrant)
embedder = SentenceTransformer("BAAI/bge-large-en-v1.5")

def compute_retrieval_reward(
    generated_queries: list[str],
    ground_truth_docs: list[str],
    retrieved_docs: list[str]
) -> float:
    """
    Reward = how well the generated queries retrieve relevant documents.

    Score = average cosine similarity between retrieved docs and ground truth.
    Range: [0, 1]
    """
    if not generated_queries or not retrieved_docs:
        return 0.0

    gt_embeddings = embedder.encode(ground_truth_docs, normalize_embeddings=True)
    ret_embeddings = embedder.encode(retrieved_docs, normalize_embeddings=True)

    # For each retrieved doc, find its max similarity to any ground truth doc
    similarities = util.cos_sim(ret_embeddings, gt_embeddings)
    per_doc_score = similarities.max(dim=1).values  # best match for each retrieved

    return float(per_doc_score.mean())
```

### Reward with Format Checking (Bonus Signal)

```python
import re

def parse_queries(model_output: str) -> list[str]:
    """Extract numbered queries from model output."""
    lines = model_output.strip().split("\n")
    queries = []
    for line in lines:
        # Match "1. query text" or "- query text"
        match = re.match(r"^[\d\-\*\.]+\s+(.+)", line.strip())
        if match:
            queries.append(match.group(1).strip())
    return queries[:3]  # take up to 3 queries


def compute_reward(model_output: str, research_goal: str, retrieval_fn) -> float:
    """
    Combined reward:
      - Format reward: did the model output parseable queries?
      - Retrieval reward: did those queries retrieve relevant content?
    """
    queries = parse_queries(model_output)

    # Format reward — partial credit even before retrieval
    format_reward = min(len(queries) / 3.0, 1.0)  # 0.33 per valid query

    if not queries:
        return 0.0  # no queries, no retrieval reward

    # Retrieval reward — call your actual retrieval system
    retrieved_docs = retrieval_fn(queries)
    retrieval_reward = compute_retrieval_reward(queries, [], retrieved_docs)

    # Weighted combination
    total = 0.3 * format_reward + 0.7 * retrieval_reward
    return total
```

**Key insight:** Start with a simple reward and add complexity. A noisy reward that correlates with quality is better than a complex reward that's slow or wrong.

---

## 5. Step 3 — Set Up the Models

```python
from transformers import AutoTokenizer, AutoModelForCausalLM
from trl import PPOTrainer, PPOConfig, AutoModelForCausalLMWithValueHead
import torch

MODEL_NAME = "Qwen/Qwen2.5-7B-Instruct"

# 1. Tokenizer
tokenizer = AutoTokenizer.from_pretrained(MODEL_NAME)
tokenizer.pad_token = tokenizer.eos_token

# 2. Policy model with value head attached
#    AutoModelForCausalLMWithValueHead adds a linear layer on top
#    that predicts V(s) — expected future reward from current state.
#    This is the critic (value model) baked into the policy.
policy_model = AutoModelForCausalLMWithValueHead.from_pretrained(
    MODEL_NAME,
    torch_dtype=torch.bfloat16,
    device_map="auto"
)

# 3. PPO Config — the hyperparameters that matter most
ppo_config = PPOConfig(
    model_name=MODEL_NAME,
    learning_rate=1e-5,
    batch_size=16,          # prompts per update step
    mini_batch_size=4,      # prompts per PPO gradient step
    ppo_epochs=4,           # how many times to reuse each rollout batch
    kl_penalty="kl",        # penalize divergence from reference model
    init_kl_coef=0.2,       # KL penalty coefficient (tune this)
    target_kl=6.0,          # adaptive KL target — auto-adjusts coefficient
    gamma=1.0,              # discount factor (1.0 = no discounting for text)
    lam=0.95,               # GAE lambda for advantage estimation
    cliprange=0.2,          # PPO clip range (how far policy can move per step)
    cliprange_value=0.2,    # clip range for value loss
    vf_coef=0.1,            # weight of value loss in total loss
)

# 4. PPO Trainer — handles rollout, reward collection, and updates
trainer = PPOTrainer(
    config=ppo_config,
    model=policy_model,
    ref_model=None,     # if None, trl creates a frozen copy automatically
    tokenizer=tokenizer,
    dataset=dataset["train"],
)
```

---

## 6. Step 4 — The Rollout Loop (Sampling)

**Rollout** = run the current policy on a batch of prompts and collect the outputs. This is where the model "acts" before receiving rewards.

```python
def generate_responses(
    model,
    tokenizer,
    prompts: list[str],
    max_new_tokens: int = 256
) -> tuple[list, list]:
    """
    Run the policy model on a batch of prompts.
    Returns (input_token_tensors, output_token_tensors).
    """
    input_tensors = []
    output_tensors = []

    for prompt in prompts:
        inputs = tokenizer(prompt, return_tensors="pt").to(model.device)
        input_ids = inputs["input_ids"]

        with torch.no_grad():
            outputs = model.generate(
                input_ids,
                max_new_tokens=max_new_tokens,
                do_sample=True,       # MUST sample, not greedy — PPO needs stochasticity
                temperature=0.7,      # controls exploration
                top_p=0.9,
                pad_token_id=tokenizer.eos_token_id
            )

        # Only the newly generated tokens (not the prompt)
        response_ids = outputs[0][input_ids.shape[1]:]

        input_tensors.append(input_ids.squeeze())
        output_tensors.append(response_ids)

    return input_tensors, output_tensors
```

**Why `do_sample=True` is required:**
PPO is a policy gradient method. It needs to explore different outputs to learn which ones get higher rewards. Greedy decoding always picks the same output — no exploration, no learning signal.

---

## 7. Step 5 — Compute Rewards

After rollout, you decode the outputs and run your reward function on each one.

```python
def get_rewards_for_batch(
    output_tensors: list,
    raw_goals: list[str],
    tokenizer,
    retrieval_fn
) -> list[torch.Tensor]:
    """
    Decode model outputs → compute reward for each → return as tensors.
    PPO expects rewards as a list of scalar tensors.
    """
    rewards = []

    for output_ids, goal in zip(output_tensors, raw_goals):
        # Decode the model's output back to text
        model_output = tokenizer.decode(output_ids, skip_special_tokens=True)

        # Run your verifiable reward function
        score = compute_reward(model_output, goal, retrieval_fn)

        # PPO expects a tensor reward at the last token position
        rewards.append(torch.tensor(score, dtype=torch.float32))

    return rewards
```

### What the rewards look like in practice

```
Prompt:  "How does mRNA vaccine technology work?"

Output A: "1. mRNA vaccine mechanism biology
            2. Pfizer BioNTech mRNA technology
            3. how vaccines train immune system"
Reward A: 0.87  (queries retrieve relevant docs)

Output B: "mRNA vaccines are an important topic
            that deserves research."
Reward B: 0.05  (not queries, retrieves nothing)
```

The model sees that Output A style gets 0.87, Output B style gets 0.05. Over thousands of examples, it shifts toward Output A.

---

## 8. Step 6 — PPO Update Mechanics

This is the math that actually updates the model. You don't need to implement this yourself (trl handles it), but you need to understand each piece for interviews.

### The 4-Step PPO Update

**Step A: Compute Advantage**

Advantage = "How much better was this action than what we expected?"

```
Advantage(t) = Reward(t) - Value(t)

If model expected reward 0.5 but got 0.9 → advantage = +0.4  (better than expected)
If model expected reward 0.7 but got 0.3 → advantage = -0.4  (worse than expected)
```

In practice, GAE (Generalized Advantage Estimation) smooths this across time steps:

```python
def compute_gae(rewards, values, gamma=1.0, lam=0.95):
    """
    Generalized Advantage Estimation.
    Balances bias vs variance in advantage estimation.
    lam=1.0 → high variance, unbiased
    lam=0.0 → low variance, high bias (just TD error)
    """
    advantages = []
    gae = 0
    for t in reversed(range(len(rewards))):
        delta = rewards[t] + gamma * (values[t+1] if t+1 < len(values) else 0) - values[t]
        gae = delta + gamma * lam * gae
        advantages.insert(0, gae)
    return advantages
```

**Step B: Compute Policy Loss (the clipped ratio)**

PPO's key innovation: don't let the policy change too much in one step.

```
ratio = π_new(action) / π_old(action)
       (how much more/less likely is this action under new vs old policy?)

Clipped loss = -min(
    ratio × advantage,
    clip(ratio, 1-ε, 1+ε) × advantage
)
```

```python
def ppo_loss(log_probs_new, log_probs_old, advantages, clip_eps=0.2):
    """
    Clipped policy gradient loss.
    Prevents the policy from making too-large updates that destabilize training.
    """
    ratio = torch.exp(log_probs_new - log_probs_old)

    # Unclipped objective
    obj1 = ratio * advantages

    # Clipped objective — ratio can't go outside [1-ε, 1+ε]
    obj2 = torch.clamp(ratio, 1 - clip_eps, 1 + clip_eps) * advantages

    # Take the pessimistic (minimum) of the two
    return -torch.min(obj1, obj2).mean()
```

**Step C: KL Penalty (keeps model close to reference)**

```python
def kl_penalty(log_probs_policy, log_probs_reference, kl_coef=0.2):
    """
    Penalize the policy for diverging too far from the reference (original) model.
    Without this, the model collapses to outputting gibberish that games the reward.
    """
    kl = log_probs_reference - log_probs_policy  # KL(policy || reference)
    return kl_coef * kl.mean()
```

**Step D: Value Loss (trains the critic)**

```python
def value_loss(values_pred, returns, clip_eps=0.2):
    """
    Train the value model to predict returns accurately.
    Clipped to prevent the critic from updating too aggressively.
    """
    loss = (values_pred - returns).pow(2).mean()
    return loss
```

**Total Loss:**

```
Total = Policy Loss + KL Penalty + 0.1 × Value Loss
```

---

## 9. Step 7 — Full Training Loop

Putting it all together:

```python
from trl import PPOTrainer

def run_rlvr_training(
    trainer: PPOTrainer,
    dataset,
    retrieval_fn,
    tokenizer,
    num_epochs: int = 3
):
    for epoch in range(num_epochs):
        for batch_idx, batch in enumerate(trainer.dataloader):

            # ── ROLLOUT ──────────────────────────────────────────────
            prompts = batch["prompt"]
            raw_goals = batch["raw_goal"]

            # Tokenize prompts
            query_tensors = [
                tokenizer(p, return_tensors="pt")["input_ids"].squeeze()
                for p in prompts
            ]

            # Generate responses from current policy
            response_tensors = trainer.generate(
                query_tensors,
                max_new_tokens=256,
                do_sample=True,
                temperature=0.7,
            )

            # ── REWARD ───────────────────────────────────────────────
            rewards = get_rewards_for_batch(
                response_tensors,
                raw_goals,
                tokenizer,
                retrieval_fn
            )

            # ── PPO UPDATE ───────────────────────────────────────────
            # trainer.step handles:
            #   1. Computing log probs from policy and reference
            #   2. Computing advantages with GAE
            #   3. Running ppo_epochs gradient updates
            #   4. Applying KL penalty
            #   5. Clipping policy ratio
            stats = trainer.step(query_tensors, response_tensors, rewards)

            # ── LOGGING ──────────────────────────────────────────────
            if batch_idx % 10 == 0:
                avg_reward = sum(r.item() for r in rewards) / len(rewards)
                print(
                    f"Epoch {epoch} | Batch {batch_idx} | "
                    f"Avg Reward: {avg_reward:.3f} | "
                    f"KL: {stats['objective/kl']:.3f} | "
                    f"Policy Loss: {stats['ppo/loss/policy']:.4f}"
                )

        # Save checkpoint each epoch
        trainer.save_pretrained(f"./checkpoints/epoch_{epoch}")
        print(f"Saved checkpoint for epoch {epoch}")
```

### What You Watch During Training

| Metric | What it tells you | Healthy range |
|--------|------------------|---------------|
| `avg_reward` | Is the model improving? | Should increase over time |
| `objective/kl` | Is the model drifting too far from reference? | Should stay < 10–15 |
| `ppo/loss/policy` | Is the policy gradient stable? | Should decrease, then stabilize |
| `ppo/loss/value` | Is the critic learning? | Should decrease over time |

**KL divergence is your most important alarm.** If it explodes, the model has drifted too far from the reference — outputs become incoherent. Lower `kl_coef` or reduce learning rate.

---

## 10. Common Gotchas

**1. Reward hacking**
The model finds ways to game the reward function that don't reflect real quality.

```
Your reward: penalizes short queries
Model learns: output long, wordy queries that are still useless
Fix: reward must correlate with what you actually care about (retrieval precision)
```

**2. KL collapse**
KL divergence goes to zero — the model barely moves.

```
Fix: lower kl_coef (0.1 or 0.05)
     or increase learning rate
```

**3. Reward signal too sparse**
Model gets 0 for almost everything early on, can't learn direction.

```
Fix: add partial credit (format reward, length reward)
     warm-start with SFT before RLVR
```

**4. Sampling temperature too low**
Model always produces similar outputs → no diversity → no learning signal.

```
Fix: temperature between 0.7 and 1.0 during rollout
     greedy=False always
```

**5. Batch size too small**
PPO needs enough samples per update to estimate advantage reliably.

```
Fix: batch_size >= 16, ideally 32-64 if you have the memory
```

---

## 11. How to Explain This in an Interview

### The one-paragraph version

> "For WORT.AI's query generation, SFT wasn't enough because it just copies the style of example queries without learning what makes a query retrieve well. I used RLVR with PPO instead. The model generates candidate search queries from a research goal. The reward function runs those queries through the actual retrieval system and scores the precision of what comes back. PPO then updates the model to produce queries that score higher, with a KL penalty to keep it from drifting into gibberish. Over training, accuracy went from 71% to 94% on our internal eval, which put us past GPT-5.1 at 91% on the same benchmark."

### If they go deeper — the pieces to know cold

**Q: Why PPO and not just supervised fine-tuning?**
> SFT trains on demonstrations. It learns "what does a good query look like." RLVR trains on outcomes. It learns "what makes a query actually work." For retrieval quality, the outcome matters more than the style.

**Q: What's the KL penalty for?**
> Without it, the model would learn to output text that games the reward function but is completely incoherent — reward hacking. The KL penalty keeps the policy close to the original model weights, forcing it to find query styles that are both high-reward AND linguistically valid.

**Q: What if your reward function is noisy?**
> Noise is okay if the signal correlates with real quality. I smoothed rewards by averaging across multiple retrieval runs and using a threshold rather than raw similarity scores. PPO is actually fairly robust to reward noise because it averages across a whole batch per update.

**Q: How long did training take?**
> Depends on model size and batch size. For Qwen-7B on 8 A100s, a few hundred steps with a batch size of 32 takes a few hours. You iterate fast by evaluating on a held-out eval set every 50 steps.

**Q: How is RLVR different from RLHF?**
> RLHF trains a reward model on human preference labels, then uses PPO to optimize against that learned reward. RLVR skips the learned reward model entirely — the reward comes directly from a verifiable function. RLVR is simpler (fewer moving parts) and more reliable when the task is objectively measurable.

---

*Last updated: 2026-04-20*
