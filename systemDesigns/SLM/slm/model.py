"""
The full Small Language Model.

Stacks ``L`` Transformer blocks on top of token+position embeddings and
projects the final residual stream to logits over the vocabulary.

================================================================================
1. THE FULL FORWARD PASS, IN ONE PICTURE
================================================================================

    ids (B, T)
       │ token + positional embedding
       ▼
    h_0 ∈ R^{B × T × D}
       │ block 1, block 2, ..., block L (each is identity + Δ)
       ▼
    h_L ∈ R^{B × T × D}
       │ final LayerNorm
       ▼
    h̃_L ∈ R^{B × T × D}
       │ language-model head: linear D -> V
       ▼
    logits ∈ R^{B × T × V}

For position ``t`` the logits row is the score the model assigns to each
possible *next* token. Softmax over that row gives a distribution. That is
the one and only thing the model produces; everything else (loss,
sampling, beam search) is built on top of these logits.

================================================================================
2. WEIGHT TYING — sharing E_tok with the LM head
================================================================================

The token embedding ``E_tok ∈ R^{V × D}`` is a "vocabulary -> R^D" map.
The LM head ``W_lm ∈ R^{D × V}`` is a "R^D -> vocabulary" map. The two are
inverses-in-spirit, so we **tie** them:
    W_lm = E_tok^T   (literally the same parameter tensor).

Geometric reading. The output logit for token ``i`` at position ``t`` is
    logit_t,i = h̃_t · E_tok[i, :]
which is just the dot product between the final hidden state and the
embedding of token i. That is "how aligned is what I am thinking with the
direction associated with token i?". So the same vector that *defines*
token i on the way in is used to *score* token i on the way out. This
saves parameters (one V×D matrix instead of two) and improves quality —
the model is forced to learn one consistent geometry for tokens.

================================================================================
3. CROSS-ENTROPY LOSS — why it's the right thing to minimise
================================================================================

Training minimises the next-token cross-entropy:
    L = -(1 / N) Σ_n  log p_θ(y_n | x_<n)
      = -(1 / N) Σ_n  log softmax(logits_n)[y_n]
      = -(1 / N) Σ_n  ( logits_n[y_n] - logsumexp_i logits_n[i] ).

Information-theoretic meaning. L is the **average bits-per-token needed to
encode the data given the model**, in nats (use log_2 for bits). A perfect
model gives L = 0. A uniform model gives L = log V. Lower L means the
model assigns more probability mass to the actual next token.

Maximum-likelihood meaning. Minimising cross-entropy is exactly maximum
likelihood under the model's predictive distribution. Equivalently it is
minimum KL-divergence to the empirical distribution.

================================================================================
4. INITIALISATION — small random Gaussian weights
================================================================================

We follow the GPT-2 initialisation:
* Linear and Embedding weights ~ N(0, 0.02).
* Linear biases = 0.
* Output projections of attention and the MLP get an *additional*
  rescaling by 1/sqrt(2L) so that, after L residual additions, the
  variance of the residual stream stays O(1). This is the "scaled init"
  trick that prevents activations from blowing up in deep stacks.

The right initialisation matters because the network is doing a delicate
dance: too small and gradients vanish, too large and softmaxes saturate
and gradients vanish a different way.
"""

from __future__ import annotations

import math

import torch
import torch.nn as nn
import torch.nn.functional as F

from .block import TransformerBlock
from .config import SLMConfig
from .embeddings import Embeddings


class SLM(nn.Module):
    """Decoder-only Transformer language model."""

    def __init__(self, cfg: SLMConfig):
        super().__init__()
        self.cfg = cfg

        self.embed = Embeddings(cfg)
        self.blocks = nn.ModuleList([TransformerBlock(cfg) for _ in range(cfg.n_layer)])
        self.ln_f = nn.LayerNorm(cfg.n_embd, bias=cfg.bias)

        # LM head with weight tying. We do NOT register a separate parameter —
        # we just reuse the embedding weight in forward().
        self.lm_head = nn.Linear(cfg.n_embd, cfg.vocab_size, bias=False)
        self.lm_head.weight = self.embed.tok_emb.weight  # tie

        self.apply(self._init_weights)

        # Scaled init for residual-output projections.
        for name, p in self.named_parameters():
            if name.endswith("proj.weight"):
                nn.init.normal_(p, mean=0.0, std=0.02 / math.sqrt(2 * cfg.n_layer))

    @staticmethod
    def _init_weights(module: nn.Module) -> None:
        if isinstance(module, nn.Linear):
            nn.init.normal_(module.weight, mean=0.0, std=0.02)
            if module.bias is not None:
                nn.init.zeros_(module.bias)
        elif isinstance(module, nn.Embedding):
            nn.init.normal_(module.weight, mean=0.0, std=0.02)

    def num_params(self, non_embedding: bool = True) -> int:
        n = sum(p.numel() for p in self.parameters())
        if non_embedding:
            n -= self.embed.pos_emb.weight.numel()
        return n

    # ------------------------------------------------------------------ forward

    def forward(
        self,
        idx: torch.Tensor,
        targets: torch.Tensor | None = None,
    ) -> tuple[torch.Tensor, torch.Tensor | None]:
        """Compute logits and (optionally) the next-token cross-entropy loss.

        Parameters
        ----------
        idx : (B, T) LongTensor of input ids.
        targets : (B, T) LongTensor of next-token ids, or None.

        Returns
        -------
        logits : (B, T, V) FloatTensor.
        loss   : scalar tensor or None (computed iff targets is provided).
        """
        h = self.embed(idx)                          # (B, T, D)
        for block in self.blocks:
            h = block(h)                             # (B, T, D)
        h = self.ln_f(h)                             # (B, T, D)
        logits = self.lm_head(h)                     # (B, T, V)

        loss = None
        if targets is not None:
            B, T, V = logits.shape
            # Flatten (B, T) -> (B*T) so cross_entropy can take 2D input.
            loss = F.cross_entropy(
                logits.view(B * T, V),
                targets.view(B * T),
                ignore_index=-1,
            )
        return logits, loss

    # ----------------------------------------------------------------- generate

    @torch.no_grad()
    def generate(
        self,
        idx: torch.Tensor,
        max_new_tokens: int,
        temperature: float = 1.0,
        top_k: int | None = None,
    ) -> torch.Tensor:
        """Autoregressive sampling.

        Repeats:
            1. Trim the context to the last ``block_size`` tokens.
            2. Run a forward pass; take logits at the FINAL position.
            3. Optionally apply temperature: logits <- logits / temperature.
                Temperature controls how peaked the distribution is.
                T -> 0  ⇒ argmax (greedy). T -> ∞ ⇒ uniform.
            4. Optionally restrict to the top-k logits (set the rest to -inf)
               so we never sample from the long tail.
            5. Softmax -> categorical sample -> append.
        """
        for _ in range(max_new_tokens):
            idx_cond = idx[:, -self.cfg.block_size :]
            logits, _ = self(idx_cond)
            logits = logits[:, -1, :] / max(temperature, 1e-8)

            if top_k is not None:
                v, _ = torch.topk(logits, k=min(top_k, logits.size(-1)))
                logits[logits < v[:, [-1]]] = float("-inf")

            probs = F.softmax(logits, dim=-1)
            next_id = torch.multinomial(probs, num_samples=1)
            idx = torch.cat([idx, next_id], dim=1)
        return idx
