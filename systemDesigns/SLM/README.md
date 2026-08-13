# SLM — A Small Language Model from scratch (with deep math)

A clean, educational, decoder-only Transformer built in PyTorch.
Trains on **Tiny Shakespeare** (~1.1 MB, ~65-character vocabulary) and
generates plausible Elizabethan-flavoured English in a few minutes on a
laptop. Every file is annotated with the math behind the operations it
performs — not just *what* the code does, but *why* it works.

> Read [`docs/math.html`](docs/math.html) in a browser before, during,
> and after reading the code. It is the centerpiece of this project.

---

## What's in the box

```
SLM/
├── README.md
├── requirements.txt
├── data/
│   └── download.py            # fetches Tiny Shakespeare
├── slm/                       # the model — one concept per file
│   ├── __init__.py
│   ├── config.py              # hyperparameters (D, H, L, T, V)
│   ├── tokenizer.py           # character-level tokenizer + batching
│   ├── embeddings.py          # token + positional embeddings
│   ├── attention.py           # causal multi-head self-attention
│   ├── feedforward.py         # position-wise MLP (key-value memory view)
│   ├── block.py               # one pre-norm Transformer block
│   └── model.py               # the full SLM with weight-tied LM head
├── train.py                   # AdamW + cosine LR + grad clipping
├── generate.py                # autoregressive sampling (temp, top-k)
├── checkpoints/               # written by train.py
└── docs/
    ├── math.html              # the BIG one — read this in a browser
    ├── architecture.svg       # full forward pass (open in browser)
    ├── attention_flow.svg     # scaled dot-product attention, step by step
    ├── multi_head_attention.svg
    ├── embeddings_geometry.svg
    ├── residual_layernorm.svg
    └── images/
        ├── embedding_space.png
        ├── attention_visualization.png
        └── qkv_projections.png
```

---

## Quick start

```bash
cd SLM
python -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt

# Train (downloads data automatically). Default config ≈ 2.7M params.
python train.py --steps 3000

# Sample from the trained model.
python generate.py --prompt "ROMEO:" --max_new_tokens 400 --temperature 0.9 --top_k 40
```

On an Apple M-series laptop (MPS), a 6-layer / 192-dim / 6-head model
trains 3000 steps in ~6 minutes and reaches val loss ≈ 1.55 (random
baseline ≈ 4.17). On CPU it is slower but still tractable.

Sample after 3000 steps:

```
ROMEO:
What lights to night, dear thanks,
That thy faintive sward in dust hath not bear,
And speak with all the part of mine own ill...
```

---

## How to read this project

Open three things side by side:

1. `docs/math.html` in a browser  — the math intuition.
2. `docs/architecture.svg`         — the visual overview.
3. The corresponding source file in `slm/`.

| Concept | Math (HTML §) | Diagram | Code |
|---|---|---|---|
| The training objective | §1 | — | `train.py`, `model.forward` |
| Embeddings as points in ℝ^D | §2 | `embeddings_geometry.svg` | `slm/embeddings.py` |
| Q, K, V projections | §3 | `images/qkv_projections.png` | `slm/attention.py` |
| Softmax + √d_k scaling | §4 | `attention_flow.svg`, `images/attention_visualization.png` | `slm/attention.py` |
| Multi-head attention | §5 | `multi_head_attention.svg` | `slm/attention.py` |
| MLP as key–value memory | §6 | — | `slm/feedforward.py` |
| Residuals + LayerNorm | §7 | `residual_layernorm.svg` | `slm/block.py` |
| Loss surface + gradients | §8 | — | `slm/model.py` |
| Initialisation | §9 | — | `slm/model.py` (`_init_weights`) |
| Sampling (T, top-k) | §10 | — | `slm/model.py::generate`, `generate.py` |

---

## Design notes

**Why Tiny Shakespeare and not TinyStories?**
Two reasons. (1) Tiny Shakespeare has more diverse syntactic structure
(dialogue tags, verse, archaic English, punctuation) so the model has to
learn something richer than next-character frequency. (2) The corpus is a
single, uniform text — there are no document boundaries — which keeps
the data-loading code simple enough that it doesn't distract from the
model.

**Why character-level tokens?**
The 65-character vocabulary makes the embedding matrix small enough to
be visualised directly. After training you can do PCA on
`E_tok` and *see* the structure (vowels cluster, capitals cluster,
punctuation clusters). For production use, swap in BPE / SentencePiece —
the rest of the pipeline is unchanged.

**Why pre-norm and not post-norm?**
Pre-norm (LN inside the residual branch) gives a clean identity path for
gradients, which is essential for deep stacks. Post-norm trains in shallow
models but blows up at depth without learning-rate warmup tricks.

**Why weight tying between embedding and LM head?**
The token embedding maps `vocab → ℝ^D` and the LM head maps
`ℝ^D → vocab`. They are inverses-in-spirit, so tying them halves the
parameter count and forces a consistent geometry: the same direction
that *defines* a token on the way in is used to *score* it on the way
out.

**Why scaled init for output projections?**
Each block adds a sublayer output to the residual stream. After L
additions, variance grows like L. Scaling output projections by
`1/√(2L)` keeps activation variance ~constant in depth.

---

## Hyperparameters worth tweaking

| Flag | Default | What it controls |
|---|---|---|
| `--steps` | 3000 | training iterations |
| `--batch_size` | 32 | examples per gradient step |
| `--block_size` | 128 | context length T |
| `--n_embd` | 192 | residual-stream dimension D |
| `--n_head` | 6 | parallel attention heads H (must divide D) |
| `--n_layer` | 6 | depth L |
| `--lr` | 3e-4 | peak learning rate |
| `--warmup` | 100 | linear-warmup steps |

Try `--n_embd 384 --n_head 6 --n_layer 8 --steps 8000` for a noticeably
better model (~12M params, ~25 min on M-series).

---

## Provenance

The architecture is the standard GPT-style decoder; the project is
designed to read top-to-bottom in one sitting and to make every
mathematical choice transparent. The `docs/math.html` file is the
distinguishing piece — it explains the *geometric* meaning of Q, K, V,
why √d_k matters, what LayerNorm is doing in ℝ^D, and how cross-entropy
gradients shape the loss surface, with no equations left as black boxes.
