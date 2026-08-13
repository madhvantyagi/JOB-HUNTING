"""
A single Transformer block.

Once we have attention and an MLP, a "block" is just the recipe for
combining them — and the *exact* recipe matters more than people realise.

================================================================================
1. PRE-NORM RESIDUAL FORMULATION
================================================================================

We use the modern "pre-norm" arrangement (GPT-2 / GPT-3 / LLaMA style):

    h <- h + Attention(LayerNorm(h))
    h <- h + FFN(LayerNorm(h))

Note **two** key features:

(a) **Residual connections.** The block does NOT replace ``h`` — it adds a
    correction. Mathematically each block computes
        h_{ℓ+1} = h_ℓ + f_ℓ(h_ℓ).
    The residual stream is preserved; sublayers only need to learn the
    *delta* they want to write into it. This is the single most important
    architectural choice for trainability:
        ∂L/∂h_ℓ = ∂L/∂h_{ℓ+1} · (I + ∂f_ℓ/∂h_ℓ).
    The identity ``I`` guarantees that gradients flow to early layers even
    if ∂f_ℓ/∂h_ℓ is small. Without residuals, deep Transformers do not
    train.

(b) **LayerNorm BEFORE the sublayer (pre-norm).** Older Transformers put
    LN *after* the residual addition (post-norm). Pre-norm is more stable
    in deep models because the residual path is a clean identity from
    bottom to top — no normalisation in the way.

================================================================================
2. WHAT LAYERNORM ACTUALLY DOES, GEOMETRICALLY
================================================================================

For a vector ``x ∈ R^D``, LayerNorm computes
    μ = (1/D) Σ_i x_i             (scalar mean)
    σ^2 = (1/D) Σ_i (x_i - μ)^2   (scalar variance)
    x̂_i = (x_i - μ) / sqrt(σ^2 + ε)
    y_i = γ_i · x̂_i + β_i        (γ, β learned per coordinate)

Geometric reading:
* Subtracting μ projects ``x`` onto the (D-1)-dimensional hyperplane
  orthogonal to the all-ones vector.
* Dividing by sqrt(σ^2 + ε) scales the result to (almost) unit norm in that
  hyperplane. So ``x̂`` lives on a hypersphere of fixed radius.
* γ, β are a learned per-axis affine transform that lets the model recover
  any specific scale and shift it likes.

Why this helps. The next sublayer's linear map ``W·x̂`` then operates on a
vector with controlled norm, regardless of how big upstream activations
got. That keeps gradients well-conditioned. (Note the difference from
BatchNorm — LN normalises *across features within one example*, not across
examples. That is why LN works at any batch size and at inference time.)

================================================================================
3. HOW THE BLOCK COMPOSES
================================================================================

After block ℓ, the residual stream contains:
    h_ℓ = x_emb + Σ_{k=0}^{ℓ-1} (attn_k + mlp_k)
That is a *sum of contributions* that any later layer can read selectively
(via Q/K/V projections that pick out subspaces written by earlier layers).
Mechanistic-interpretability work calls this the "residual stream as
communication channel": every block reads from it and writes to it; the
layers do not pass information sequentially the way they would in a plain
deep MLP.
"""

from __future__ import annotations

import torch
import torch.nn as nn

from .attention import CausalSelfAttention
from .config import SLMConfig
from .feedforward import FeedForward


class TransformerBlock(nn.Module):
    """One pre-norm Transformer block: LN -> Attn -> add, LN -> FFN -> add."""

    def __init__(self, cfg: SLMConfig):
        super().__init__()
        self.ln1 = nn.LayerNorm(cfg.n_embd, bias=cfg.bias)
        self.attn = CausalSelfAttention(cfg)
        self.ln2 = nn.LayerNorm(cfg.n_embd, bias=cfg.bias)
        self.ffn = FeedForward(cfg)

    def forward(self, x: torch.Tensor) -> torch.Tensor:
        # Sublayer 1: normalise -> attend -> ADD to residual.
        x = x + self.attn(self.ln1(x))
        # Sublayer 2: normalise -> MLP -> ADD to residual.
        x = x + self.ffn(self.ln2(x))
        return x
