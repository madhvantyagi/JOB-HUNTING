"""
Dataset loader for the SLM.

We deliberately use Tiny Shakespeare (~1.1 MB of plain text) rather than
TinyStories. It is small enough to train on a laptop in minutes, but it
contains rich syntactic structure (dialogue, verse, archaic English) so the
model has to learn something more than next-character frequency.

The file is one long stream of characters. We treat it as a sequence
    x = (x_1, x_2, ..., x_N), x_i in V
where V is the vocabulary (characters in this case). The training task is the
classical autoregressive one:
    p_theta(x_t | x_<t)
which factorises the joint distribution as
    p(x) = prod_t p(x_t | x_1..x_{t-1}).
Maximising the log-likelihood of the training stream is equivalent to
minimising the cross-entropy between the model's predicted next-char
distribution and the empirical one-hot delta on the true next char.
"""

from __future__ import annotations

import os
from pathlib import Path

import requests

DATA_URL = (
    "https://raw.githubusercontent.com/karpathy/char-rnn/master/data/"
    "tinyshakespeare/input.txt"
)


def download_tiny_shakespeare(target_dir: str | os.PathLike = "data") -> Path:
    """Download Tiny Shakespeare into ``target_dir/input.txt`` if missing.

    Returns the path to the file.
    """
    target_dir = Path(target_dir)
    target_dir.mkdir(parents=True, exist_ok=True)
    out = target_dir / "input.txt"

    if out.exists() and out.stat().st_size > 0:
        return out

    print(f"Downloading Tiny Shakespeare -> {out} ...")
    response = requests.get(DATA_URL, timeout=30)
    response.raise_for_status()
    out.write_text(response.text, encoding="utf-8")
    print(f"Saved {out.stat().st_size:,} bytes.")
    return out


if __name__ == "__main__":
    path = download_tiny_shakespeare(Path(__file__).parent)
    text = path.read_text(encoding="utf-8")
    print(f"Total characters: {len(text):,}")
    print(f"Unique characters: {len(set(text))}")
    print("First 200 chars:\n", text[:200])
