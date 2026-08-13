"""
Train the Small Language Model on Tiny Shakespeare.

Run:
    python train.py
or with overrides:
    python train.py --steps 5000 --batch_size 32

The training loop is the simplest possible AdamW + cosine LR schedule —
just enough to demonstrate that the architecture learns. After ~3000 steps
on CPU you should see validation loss drop from ~4.2 (random over 65
chars: log(65) ≈ 4.17) to ~1.6 and generated text becoming Shakespearean.

Why this loop is short and boring on purpose
--------------------------------------------
The architecture file does the heavy lifting. The training loop is just
"sample a batch, take a gradient step, repeat". Keeping it small makes it
easy to read and modify for experiments.
"""

from __future__ import annotations

import argparse
import math
import time
from pathlib import Path

import torch

from data.download import download_tiny_shakespeare
from slm import SLM, SLMConfig
from slm.tokenizer import (
    CharTokenizer,
    build_train_val_split,
    get_batch,
    save_tokenizer,
)


def parse_args() -> argparse.Namespace:
    p = argparse.ArgumentParser()
    p.add_argument("--steps", type=int, default=3000)
    p.add_argument("--batch_size", type=int, default=32)
    p.add_argument("--block_size", type=int, default=128)
    p.add_argument("--n_embd", type=int, default=192)
    p.add_argument("--n_head", type=int, default=6)
    p.add_argument("--n_layer", type=int, default=6)
    p.add_argument("--lr", type=float, default=3e-4)
    p.add_argument("--min_lr", type=float, default=3e-5)
    p.add_argument("--warmup", type=int, default=100)
    p.add_argument("--weight_decay", type=float, default=0.1)
    p.add_argument("--eval_interval", type=int, default=200)
    p.add_argument("--eval_iters", type=int, default=50)
    p.add_argument("--seed", type=int, default=1337)
    p.add_argument("--ckpt_dir", type=str, default="checkpoints")
    return p.parse_args()


def cosine_lr(step: int, max_lr: float, min_lr: float, warmup: int, total: int) -> float:
    """Linear warmup -> cosine decay to ``min_lr``."""
    if step < warmup:
        return max_lr * step / max(1, warmup)
    progress = (step - warmup) / max(1, total - warmup)
    return min_lr + 0.5 * (max_lr - min_lr) * (1 + math.cos(math.pi * progress))


@torch.no_grad()
def estimate_loss(model: SLM, splits: dict[str, torch.Tensor], cfg, batch_size: int, iters: int, device):
    model.eval()
    out = {}
    for name, data in splits.items():
        losses = torch.zeros(iters)
        for k in range(iters):
            x, y = get_batch(data, cfg.block_size, batch_size, device)
            _, loss = model(x, y)
            losses[k] = loss.item()
        out[name] = losses.mean().item()
    model.train()
    return out


def main() -> None:
    args = parse_args()
    torch.manual_seed(args.seed)

    device = "cuda" if torch.cuda.is_available() else ("mps" if torch.backends.mps.is_available() else "cpu")
    print(f"Using device: {device}")

    # 1) Data: download corpus, fit tokenizer, encode and split.
    text_path = download_tiny_shakespeare(Path(__file__).parent / "data")
    text = text_path.read_text(encoding="utf-8")
    tok = CharTokenizer.from_text(text)
    print(f"Vocab size: {tok.vocab_size}")
    train_data, val_data = build_train_val_split(text, tok, val_fraction=0.1)
    print(f"Train tokens: {len(train_data):,} | Val tokens: {len(val_data):,}")

    ckpt_dir = Path(args.ckpt_dir)
    ckpt_dir.mkdir(parents=True, exist_ok=True)
    save_tokenizer(tok, ckpt_dir / "tokenizer.pt")

    # 2) Model + optimiser.
    cfg = SLMConfig(
        vocab_size=tok.vocab_size,
        block_size=args.block_size,
        n_embd=args.n_embd,
        n_head=args.n_head,
        n_layer=args.n_layer,
    )
    model = SLM(cfg).to(device)
    print(f"Model parameters (non-embedding): {model.num_params():,}")

    # AdamW: Adam + decoupled weight decay. We weight-decay 2D matrices
    # (Linear weights, embeddings) but NOT 1D parameters (LayerNorm
    # gamma/beta, biases) — decaying those hurts performance.
    decay, no_decay = [], []
    for n, p in model.named_parameters():
        if p.dim() >= 2:
            decay.append(p)
        else:
            no_decay.append(p)
    opt = torch.optim.AdamW(
        [{"params": decay, "weight_decay": args.weight_decay},
         {"params": no_decay, "weight_decay": 0.0}],
        lr=args.lr,
        betas=(0.9, 0.95),
    )

    # 3) Training loop.
    splits = {"train": train_data, "val": val_data}
    t0 = time.time()
    for step in range(args.steps + 1):
        if step % args.eval_interval == 0 or step == args.steps:
            losses = estimate_loss(model, splits, cfg, args.batch_size, args.eval_iters, device)
            elapsed = time.time() - t0
            print(
                f"step {step:5d} | train {losses['train']:.4f} | val {losses['val']:.4f} "
                f"| lr {opt.param_groups[0]['lr']:.2e} | {elapsed:5.1f}s"
            )

        if step == args.steps:
            break

        # LR schedule
        lr = cosine_lr(step, args.lr, args.min_lr, args.warmup, args.steps)
        for pg in opt.param_groups:
            pg["lr"] = lr

        # One gradient step
        x, y = get_batch(train_data, cfg.block_size, args.batch_size, device)
        _, loss = model(x, y)
        opt.zero_grad(set_to_none=True)
        loss.backward()
        # Gradient clipping prevents the rare big-update from destabilising training.
        torch.nn.utils.clip_grad_norm_(model.parameters(), 1.0)
        opt.step()

    # 4) Save checkpoint.
    torch.save(
        {
            "model_state": model.state_dict(),
            "config": cfg.__dict__,
        },
        ckpt_dir / "slm.pt",
    )
    print(f"Saved checkpoint -> {ckpt_dir / 'slm.pt'}")


if __name__ == "__main__":
    main()
