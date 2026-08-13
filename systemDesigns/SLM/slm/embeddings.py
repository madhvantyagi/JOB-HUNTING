"""
Token + positional embeddings.

This file answers one question:
    "How do we turn an integer id into a meaningful vector in R^D?"

================================================================================
1. TOKEN EMBEDDINGS — geometry of words as points in R^D
================================================================================

The token embedding is a learnable matrix
    E_tok ∈ R^{V × D}.
For an input id ``i ∈ {0,...,V-1}`` we *look up* row ``i``:
    e_i = E_tok[i, :] ∈ R^D.

You can think of ``E_tok`` in two equivalent ways and both are useful:

(a) **Lookup table.**  Indexing is O(1). No matrix multiply happens. The
    network just reads row ``i``.

(b) **Linear map on a one-hot vector.**  Let ``δ_i ∈ R^V`` be the one-hot
    vector with a 1 in position ``i``. Then
        e_i = E_tok^T · δ_i.
    This view is useful for gradients: ∂L/∂E_tok[i,:] receives gradient only
    on the rows whose ids appear in the batch. Every other row is left
    untouched. So training is sparse — each row drifts only when its token
    is used.

**What does each row *mean* geometrically?**
At init, rows are i.i.d. Gaussian — directions in R^D are uniform on the
sphere, so all tokens are roughly equidistant. Training molds this cloud:
tokens that play similar grammatical / semantic roles get pushed into
similar directions, because the loss only goes down if the downstream
network can distinguish them when needed and identify them when convenient.
After training, distance / cosine similarity between rows is meaningful —
the famous "king − man + woman ≈ queen" trick is exactly this.

================================================================================
2. POSITIONAL EMBEDDINGS — telling the model where each token is
================================================================================

Self-attention is **permutation-equivariant**: shuffle the input tokens and
the attention output gets shuffled the same way. That is a problem because
"dog bites man" ≠ "man bites dog". We need to inject position.

The trick is to add a position-dependent vector to the token embedding:
    h_t = E_tok[x_t] + E_pos[t].

Now position ``t`` enters the residual stream additively. The first
attention layer can read it (via Q, K projections) and use it to look at
neighbours, prefixes, etc.

We use *learned* positional embeddings (a second lookup table ``E_pos`` of
shape ``T × D``). The original Transformer used fixed sinusoidal vectors;
modern decoders often use rotary or ALiBi. Learned absolute positions are
the simplest version and work well for small ``T``.

================================================================================
3. WHY ADDITION (not concatenation)?
================================================================================

Adding ``e_tok + e_pos`` keeps the residual stream at dimension D and lets
*either* signal be projected out by a downstream linear map. If the model
needs only the token, it learns Q/K/V projections that suppress the pos
component; if it needs only position, the reverse. Concatenation would
double the dimension and force the next layer to learn a wider matrix.

================================================================================
4. GRADIENT FLOW
================================================================================

Both embedding matrices receive sparse gradients via the embedding lookup.
For any (b, t) position the loss has the form L(..., h_t, ...). Then
    ∂L/∂E_tok[i, :] = sum over (b, t) where x_{b,t} = i of  ∂L/∂h_{b,t}
    ∂L/∂E_pos[t, :] = sum over b of                          ∂L/∂h_{b,t}
So token ``i``'s row moves only when token ``i`` appears; position ``t``'s
row moves on every batch (because every example has a token at position
``t``). That is why position rows converge faster than rare tokens.
"""

from __future__ import annotations

import torch
import torch.nn as nn

from .config import SLMConfig


class Embeddings(nn.Module):
    """Token + learned positional embeddings, with dropout."""

    def __init__(self, cfg: SLMConfig):
        super().__init__()
        # E_tok: V x D — one learned vector per vocabulary entry.
        self.tok_emb = nn.Embedding(cfg.vocab_size, cfg.n_embd)
        # E_pos: T x D — one learned vector per absolute position.
        self.pos_emb = nn.Embedding(cfg.block_size, cfg.n_embd)
        self.drop = nn.Dropout(cfg.dropout)
        self.block_size = cfg.block_size

    def forward(self, idx: torch.Tensor) -> torch.Tensor:
        """Map a batch of token ids to vectors in R^D.

        Parameters
        ----------
        idx : LongTensor of shape (B, T)
            B sequences of T integer ids.

        Returns
        -------
        h : FloatTensor of shape (B, T, D)
            The initial residual stream — a point cloud in R^D, one point
            per (sequence, position).
        """
        B, T = idx.shape
        assert T <= self.block_size, (
            f"Sequence length {T} exceeds block_size {self.block_size}."
        )

        # Token vectors: gather rows from E_tok.
        tok = self.tok_emb(idx)                                  # (B, T, D)

        # Position vectors: a single (T, D) tensor, broadcast across batch.
        pos_ids = torch.arange(T, device=idx.device)             # (T,)
        pos = self.pos_emb(pos_ids)                              # (T, D)

        # Additive composition + dropout regularisation.
        return self.drop(tok + pos)                              # (B, T, D)
