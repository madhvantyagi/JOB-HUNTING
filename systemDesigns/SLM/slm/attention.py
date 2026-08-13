"""
Causal multi-head self-attention.

This is the most important file in the project. Read it slowly.

================================================================================
1. THE QUESTION ATTENTION ANSWERS
================================================================================

We have a sequence of vectors ``h_1, h_2, ..., h_T`` in R^D — one per
token position. Each ``h_t`` is the residual-stream representation of token
``t`` so far. We want to produce a *new* vector
    h'_t = (something that mixes information from h_1..h_t)
so that h'_t now contains relevant context from earlier in the sequence.

The simplest mixers are "average all previous tokens" or "take the last
one". Neither is good enough — sometimes the relevant context is the
subject of the sentence three words ago, sometimes it is a punctuation
mark, sometimes it is nothing at all. We need a **content-based**, learned
mixer. That is exactly what attention is.

================================================================================
2. THE Q, K, V METAPHOR — but with the math behind it
================================================================================

Each token vector ``h_t`` is projected through three learned linear maps:

    q_t = W_Q · h_t       (the **query**: "what am I looking for?")
    k_t = W_K · h_t       (the **key**:   "what do I advertise about myself?")
    v_t = W_V · h_t       (the **value**: "what would I contribute if attended to?")

W_Q, W_K, W_V ∈ R^{d_k × D} are learned matrices. They are *just* linear
maps from R^D to R^{d_k}; nothing magical. The names are interpretive.

Geometric intuition. W_Q and W_K project the residual stream into a single
shared subspace S_qk ⊂ R^{d_k} where similarity is measured by a dot
product. Whatever W_Q "asks" and whatever W_K "advertises" must end up in
the *same* coordinate system, otherwise the dot product q · k would be
random. Training learns this alignment: gradients push W_Q and W_K so that
queries and keys of *related* tokens point in the same direction, and
unrelated ones point in orthogonal directions.

W_V projects into a possibly different subspace S_v ⊂ R^{d_k}, the place
where the actual "information payload" lives. Note: it does NOT have to be
the same subspace as keys/queries; in fact disentangling the two has been
shown to help.

================================================================================
3. THE SCORE q·k AND WHY IT IS NORMALISED BY √d_k
================================================================================

For each pair (t, s) we compute a similarity score
    a_{t,s} = (q_t · k_s) / sqrt(d_k).

Why is the dot product the right notion of similarity?
    q · k = ||q|| ||k|| cos(angle(q, k)).
So large positive scores mean "the two vectors point the same way" —
content alignment. Sign matters: anti-aligned vectors push the score
negative and the softmax suppresses them strongly.

Why divide by sqrt(d_k)?
At init, q and k are roughly i.i.d. with each coordinate ~ N(0, 1). Their
dot product is a sum of d_k independent products with mean 0 and variance
1, so its standard deviation is sqrt(d_k). Without scaling, the softmax
input would have stddev sqrt(d_k), pushing it into a regime where one
entry dominates and gradients on the others vanish. Dividing by sqrt(d_k)
restores stddev≈1 and keeps the softmax in its useful range.

================================================================================
4. CAUSAL MASK
================================================================================

For language modelling we predict token t+1 from tokens 1..t. The model is
not allowed to "see the future", so we mask out a_{t,s} for s > t by
setting it to -∞ before the softmax (which then assigns 0 probability).

The mask is a strictly upper-triangular -∞ matrix; it is *fixed*, not
learned, and not trained.

================================================================================
5. SOFTMAX — turning scores into probabilities
================================================================================

For each query position t we apply softmax across the keys s:
    α_{t,s} = exp(a_{t,s}) / Σ_{s'} exp(a_{t,s'}).
α_t is then a probability distribution over the previous positions:
``α_{t,s}`` is "how much does t attend to s". The new token vector at t is

    h'_t = Σ_{s ≤ t} α_{t,s} · v_s.

That is the heart of attention: a *convex combination of value vectors*
where the weights depend on the query and keys. Convex combinations live
inside the convex hull of {v_1, ..., v_t}, so attention can never
extrapolate beyond what V already says — but it can be very precise about
which point in that hull to land on.

================================================================================
6. MULTIPLE HEADS — running attention in subspaces in parallel
================================================================================

A single head uses one (W_Q, W_K, W_V). But information at a token can be
"about subject", "about syntax", "about the previous punctuation", etc. To
let the model attend to several relations at once, we slice R^D into ``H``
non-overlapping subspaces, each of dimension d_k = D / H, and run a
separate attention computation in each:

    head_h(h_t) = Attention(Q_h h_t, K_h h_t, V_h h_t)

The H outputs (each in R^{d_k}) are concatenated back to R^D and projected
by W_O ∈ R^{D × D}. W_O lets heads *interact* — a useful direction in head
3's subspace might be reshaped by W_O into a vector in the residual stream
that other heads / layers can read.

Implementation note: in code we don't allocate H separate weight matrices.
We allocate one big W_QKV ∈ R^{3D × D} that produces (q, k, v) for every
head, then reshape to (B, T, H, d_k). This is mathematically equivalent
and fast on GPUs.

================================================================================
7. GRADIENT INTUITION
================================================================================

* ∂L/∂v_s flows through α_{t,s}: a value vector receives gradient
  proportional to how often it was attended to, weighted by how it
  affected downstream loss. So *useful* values get refined.

* ∂L/∂q_t and ∂L/∂k_s flow through softmax, which spreads the gradient
  across many keys. The combination softmax + dot-product gives a clean,
  well-behaved gradient: when a particular (q, k) pair is the right match,
  the loss can sharpen the distribution by *increasing* their alignment;
  when it is wrong, gradients drive them apart.

* The /sqrt(d_k) normalisation is critical for gradients too: it keeps
  the softmax soft enough that several (q, k) pairs receive non-zero
  gradient, rather than one winner taking all from epoch 1.
"""

from __future__ import annotations

import math

import torch
import torch.nn as nn
import torch.nn.functional as F

from .config import SLMConfig


class CausalSelfAttention(nn.Module):
    """Multi-head causal self-attention, vectorised across heads."""

    def __init__(self, cfg: SLMConfig):
        super().__init__()
        self.n_head = cfg.n_head
        self.head_dim = cfg.head_dim
        self.n_embd = cfg.n_embd
        self.dropout_p = cfg.dropout

        # Single fused projection produces Q, K, V for all heads at once.
        # Shape:  D -> 3D, then we reshape to (3, H, d_k).
        self.qkv = nn.Linear(cfg.n_embd, 3 * cfg.n_embd, bias=cfg.bias)

        # Output projection: mixes the heads back into the residual stream.
        self.proj = nn.Linear(cfg.n_embd, cfg.n_embd, bias=cfg.bias)

        self.attn_drop = nn.Dropout(cfg.dropout)
        self.resid_drop = nn.Dropout(cfg.dropout)

        # Causal mask: lower-triangular ones, broadcast over batch and heads.
        # Registered as a buffer so it moves with .to(device) but is not learned.
        mask = torch.tril(torch.ones(cfg.block_size, cfg.block_size))
        self.register_buffer("causal_mask", mask.view(1, 1, cfg.block_size, cfg.block_size))

    def forward(self, x: torch.Tensor) -> torch.Tensor:
        """
        Parameters
        ----------
        x : (B, T, D) — residual stream coming in.

        Returns
        -------
        y : (B, T, D) — residual stream after one round of attention.
        """
        B, T, D = x.shape

        # 1) Project to Q, K, V in one matmul, then split.
        qkv = self.qkv(x)                                            # (B, T, 3D)
        q, k, v = qkv.split(self.n_embd, dim=-1)                     # 3 x (B, T, D)

        # 2) Reshape into heads: (B, T, D) -> (B, H, T, d_k).
        #    The transpose puts heads next to batch so per-head matmul is cheap.
        q = q.view(B, T, self.n_head, self.head_dim).transpose(1, 2)  # (B, H, T, d_k)
        k = k.view(B, T, self.n_head, self.head_dim).transpose(1, 2)  # (B, H, T, d_k)
        v = v.view(B, T, self.n_head, self.head_dim).transpose(1, 2)  # (B, H, T, d_k)

        # 3) Scaled dot-product attention scores. (B, H, T_q, T_k).
        #    att[b,h,i,j] = (q[b,h,i] · k[b,h,j]) / sqrt(d_k).
        att = (q @ k.transpose(-2, -1)) / math.sqrt(self.head_dim)

        # 4) Causal mask: zero out positions where key index > query index.
        att = att.masked_fill(self.causal_mask[:, :, :T, :T] == 0, float("-inf"))

        # 5) Softmax over keys -> attention weights α (each row sums to 1).
        att = F.softmax(att, dim=-1)
        att = self.attn_drop(att)

        # 6) Weighted sum of values: y[b,h,i] = Σ_j α[b,h,i,j] · v[b,h,j].
        y = att @ v                                                  # (B, H, T, d_k)

        # 7) Concatenate heads back to (B, T, D) and project through W_O.
        y = y.transpose(1, 2).contiguous().view(B, T, D)             # (B, T, D)
        y = self.resid_drop(self.proj(y))                            # (B, T, D)
        return y
