"""
Character-level tokenizer.

A tokenizer is the bridge between human-readable text and the integer indices
that a neural network can consume. Conceptually it is just a bijection
    s : Sigma  <->  {0, 1, ..., V-1}
between an alphabet ``Sigma`` and a contiguous range of integers.

We pick character-level tokenisation here for two reasons:

1. **Pedagogical clarity.** With ~65 unique characters in Tiny Shakespeare,
   each token is something you can look at directly. There is no mystery of
   "what does token 4823 mean?" — token ``s2i['a']`` is the letter ``a``.

2. **Geometric clarity.** The embedding matrix
       E in R^{V x D}
   contains one D-dimensional vector per character. After training you can
   project ``E`` to 2D with PCA / t-SNE and *see* clusters: vowels here,
   punctuation there, capitals over there. That visual is much easier to
   build intuition from than 50k subword units.

The cost is sequence length: a sentence of N words becomes ~5N characters,
so the model needs to learn longer-range dependencies. That is fine for a
teaching model; for production you would swap in BPE or SentencePiece, and
the rest of the pipeline would not change one bit.
"""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import Iterable

import torch


@dataclass
class CharTokenizer:
    """Bijection between characters and integer ids.

    Attributes
    ----------
    s2i : dict[str, int]
        char -> id. Built from the sorted set of characters in the corpus,
        so the mapping is deterministic.
    i2s : dict[int, str]
        Inverse mapping. Used for decoding model outputs back into text.
    """

    s2i: dict[str, int]
    i2s: dict[int, str]

    @classmethod
    def from_text(cls, text: str) -> "CharTokenizer":
        chars = sorted(set(text))
        s2i = {c: i for i, c in enumerate(chars)}
        i2s = {i: c for c, i in s2i.items()}
        return cls(s2i=s2i, i2s=i2s)

    @property
    def vocab_size(self) -> int:
        return len(self.s2i)

    def encode(self, text: str) -> list[int]:
        """Map a string to a list of ids. O(len(text))."""
        return [self.s2i[c] for c in text]

    def decode(self, ids: Iterable[int]) -> str:
        """Map a list of ids back to a string. Inverse of ``encode``."""
        return "".join(self.i2s[int(i)] for i in ids)

    def encode_tensor(self, text: str, device: str | torch.device = "cpu") -> torch.Tensor:
        """Encode and return a 1D ``LongTensor`` ready for the model."""
        return torch.tensor(self.encode(text), dtype=torch.long, device=device)


def build_train_val_split(
    text: str,
    tokenizer: CharTokenizer,
    val_fraction: float = 0.1,
) -> tuple[torch.Tensor, torch.Tensor]:
    """Encode the corpus once and split it into a train / validation stream.

    The split is positional: the last ``val_fraction`` of the text becomes
    the validation set. We do *not* shuffle because the corpus is one long
    sequence — preserving locality lets us evaluate next-char prediction on
    text the model has never seen.
    """
    data = torch.tensor(tokenizer.encode(text), dtype=torch.long)
    n = int(len(data) * (1.0 - val_fraction))
    return data[:n], data[n:]


def get_batch(
    data: torch.Tensor,
    block_size: int,
    batch_size: int,
    device: str | torch.device = "cpu",
) -> tuple[torch.Tensor, torch.Tensor]:
    """Sample a batch of ``(x, y)`` pairs from the token stream.

    For each example we pick a random starting index ``i`` and extract:
        x = data[i : i + block_size]            shape (T,)
        y = data[i + 1 : i + 1 + block_size]    shape (T,)

    ``y`` is just ``x`` shifted by one position — that is the definition of
    next-token prediction. After stacking ``batch_size`` such pairs we get
    tensors of shape ``(B, T)``, ready for the model.
    """
    n = data.size(0) - block_size - 1
    ix = torch.randint(0, n, (batch_size,))
    x = torch.stack([data[i : i + block_size] for i in ix])
    y = torch.stack([data[i + 1 : i + 1 + block_size] for i in ix])
    return x.to(device), y.to(device)


def save_tokenizer(tok: CharTokenizer, path: str | Path) -> None:
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    torch.save({"s2i": tok.s2i, "i2s": tok.i2s}, path)


def load_tokenizer(path: str | Path) -> CharTokenizer:
    blob = torch.load(path, map_location="cpu", weights_only=True)
    return CharTokenizer(s2i=blob["s2i"], i2s={int(k): v for k, v in blob["i2s"].items()})
