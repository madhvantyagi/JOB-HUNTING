"""
Position-wise feed-forward network (the "MLP block" of a Transformer).

After self-attention has *mixed information across positions*, the MLP
*mixes information across features at each position independently*.

================================================================================
1. THE SHAPE
================================================================================

For each token vector ``h_t ∈ R^D`` we apply the same two-layer MLP:
    z_t = GELU(W_1 · h_t + b_1)        with W_1 ∈ R^{4D × D}
    y_t = W_2 · z_t + b_2              with W_2 ∈ R^{D × 4D}

Two linear maps with a non-linearity in between. Note ``y_t`` only depends
on ``h_t``, never on its neighbours — that is why it is called "position-
wise". In code we use a single linear layer over the last dimension; PyTorch
broadcasts over (B, T) for free.

================================================================================
2. WHY 4D? — universal approximation needs room
================================================================================

The Transformer's MLP almost always uses an inner dimension of 4D. Two
reasons:

(a) **Capacity.** The MLP is the only place in a Transformer block where
    learned per-feature non-linearity happens. Attention is, mathematically,
    just a sequence of linear maps glued together by softmax weights.
    Without the MLP, stacking blocks would still be a *piecewise-linear*
    function of the input. The MLP injects real curvature.

(b) **Universal approximation.** A two-layer net with width >> D can
    approximate arbitrary continuous functions on a compact set. Width 4D
    is the empirical sweet spot between expressivity and compute.

================================================================================
3. WHY GELU AND NOT RELU?
================================================================================

GELU is a smooth, *non-monotonic* activation:
    GELU(x) = x · Φ(x),  where Φ is the standard Gaussian CDF.

* Smooth ⇒ no kink in the gradient at 0 ⇒ training is more stable.
* Φ(x) acts as a *probabilistic gate*: it scales x by the probability
  that a sample from N(0,1) is at most x. So small negative inputs are
  attenuated rather than zeroed out (unlike ReLU). Information leaks
  through, gradients keep flowing.

Empirically GELU outperforms ReLU on language tasks. The exact choice
matters less than the fact that *some* non-linearity is present — if you
removed it, the two linears would collapse to a single linear map and the
block would have zero added capacity.

================================================================================
4. THE GEOMETRY: "WRITING TO MEMORY"
================================================================================

A clean way to think about ``y_t = W_2 · GELU(W_1 · h_t)``:

* ``W_1`` has 4D *rows*; each row is a learned probe direction in R^D.
  Computing ``W_1 · h_t`` measures how much h_t aligns with each probe.
* GELU keeps the strong activations and softly suppresses the weak ones.
* ``W_2`` has D rows and 4D *columns*; each column is a "write direction"
  in the residual stream R^D. The output ``y_t`` is a weighted sum of
  those columns, with weights given by which probes fired.

So the MLP behaves like a learned key-value memory: the rows of W_1 are
keys, the columns of W_2 are values, and GELU is a soft lookup. Recent
mechanistic-interpretability work has found exactly this structure inside
trained Transformers.

================================================================================
5. GRADIENTS
================================================================================

∂L/∂W_2 = (∂L/∂y_t) · z_t^T              — outer product of incoming
                                            gradient and inner activations.
∂L/∂W_1 receives gradient through W_2 and the GELU derivative GELU'(·),
which is bounded and smooth, so vanishing gradients are not an issue.
"""

from __future__ import annotations

import torch
import torch.nn as nn

from .config import SLMConfig


class FeedForward(nn.Module):
    """Two-layer MLP with GELU, applied independently at every position."""

    def __init__(self, cfg: SLMConfig):
        super().__init__()
        hidden = 4 * cfg.n_embd
        self.fc = nn.Linear(cfg.n_embd, hidden, bias=cfg.bias)   # W_1: D -> 4D
        self.act = nn.GELU()
        self.proj = nn.Linear(hidden, cfg.n_embd, bias=cfg.bias) # W_2: 4D -> D
        self.drop = nn.Dropout(cfg.dropout)

    def forward(self, x: torch.Tensor) -> torch.Tensor:
        """Parameters: x of shape (B, T, D). Returns: same shape."""
        return self.drop(self.proj(self.act(self.fc(x))))
