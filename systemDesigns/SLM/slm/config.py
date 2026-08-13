"""
Configuration for the Small Language Model.

A configuration is just a frozen bundle of hyperparameters. They define the
shape of every linear map and the size of every tensor in the model. Because
every dimension flows from this object, you can scan one screen of code and
reason about the entire model.

Mathematical meaning of each dimension
--------------------------------------
* ``vocab_size`` (V): the size of the alphabet. Each token is an index in
  {0, ..., V-1}. The output of the model lives in R^V — one logit per token.
* ``block_size`` (T): the maximum context length. Inputs are sequences of
  length up to T. Position indices live in {0, ..., T-1}.
* ``n_embd`` (D): the dimension of the residual stream. *Every* internal
  representation of a token — embedding, attention output, MLP output — is a
  vector in R^D. This is the "thinking space" of the model.
* ``n_head`` (H): how many independent attention heads. Each head works in a
  subspace of dimension D/H, so heads slice R^D into H smaller subspaces and
  attend in parallel.
* ``n_layer`` (L): how many Transformer blocks are stacked. Depth lets the
  model compose features: layer ℓ can use what layer ℓ-1 wrote into the
  residual stream.
* ``dropout``: stochastic regulariser (Bernoulli mask on activations).
"""

from __future__ import annotations

from dataclasses import dataclass


@dataclass
class SLMConfig:
    vocab_size: int = 65       # filled in after building the tokenizer
    block_size: int = 128      # context length T
    n_embd: int = 192          # residual-stream dimension D
    n_head: int = 6            # number of attention heads H (must divide n_embd)
    n_layer: int = 6           # number of Transformer blocks L
    dropout: float = 0.1
    bias: bool = False         # bias terms in Linear/LayerNorm; off works well

    def __post_init__(self) -> None:
        assert self.n_embd % self.n_head == 0, (
            "n_embd must be divisible by n_head: each head gets a slice of "
            "size n_embd/n_head."
        )

    @property
    def head_dim(self) -> int:
        """Per-head subspace dimension d_k = D / H."""
        return self.n_embd // self.n_head
