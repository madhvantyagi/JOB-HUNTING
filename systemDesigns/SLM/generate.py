"""
Sample text from a trained SLM checkpoint.

Run:
    python generate.py --prompt "ROMEO:" --max_new_tokens 400

Sampling notes
--------------
* ``temperature`` rescales logits before softmax. T=1 is the model's true
  distribution. T<1 makes it more peaked (more deterministic). T>1 makes
  it flatter (more diverse but more nonsense).
* ``top_k`` keeps only the k highest-logit tokens before sampling. This is
  a cheap way to avoid the long, noisy tail of unlikely tokens.

Together these control the bias/variance tradeoff at inference time.
"""

from __future__ import annotations

import argparse
from pathlib import Path

import torch

from slm import SLM, SLMConfig
from slm.tokenizer import load_tokenizer


def parse_args() -> argparse.Namespace:
    p = argparse.ArgumentParser()
    p.add_argument("--ckpt", type=str, default="checkpoints/slm.pt")
    p.add_argument("--tokenizer", type=str, default="checkpoints/tokenizer.pt")
    p.add_argument("--prompt", type=str, default="\n")
    p.add_argument("--max_new_tokens", type=int, default=300)
    p.add_argument("--temperature", type=float, default=0.9)
    p.add_argument("--top_k", type=int, default=40)
    p.add_argument("--seed", type=int, default=42)
    return p.parse_args()


def main() -> None:
    args = parse_args()
    torch.manual_seed(args.seed)

    device = "cuda" if torch.cuda.is_available() else ("mps" if torch.backends.mps.is_available() else "cpu")

    blob = torch.load(args.ckpt, map_location=device, weights_only=True)
    cfg = SLMConfig(**blob["config"])
    model = SLM(cfg).to(device)
    model.load_state_dict(blob["model_state"])
    model.eval()

    tok = load_tokenizer(args.tokenizer)

    idx = tok.encode_tensor(args.prompt, device=device).unsqueeze(0)  # (1, T0)
    out = model.generate(
        idx,
        max_new_tokens=args.max_new_tokens,
        temperature=args.temperature,
        top_k=args.top_k,
    )
    print(tok.decode(out[0].tolist()))


if __name__ == "__main__":
    main()
