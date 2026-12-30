"""One mini-GPT (108 thousand weights), 400 steps, different learning rate schedules. About 15 seconds for one run.

Usage: uv run python R5/4/schedules.py            4 schedules × 2 peaks × 1 seed, about 2 minutes
       uv run python R5/4/schedules.py --seeds 2  as in the lesson
"""
import argparse
import math
import sys
from pathlib import Path

import torch

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from R5.mini import GPT, batch, check, load  # noqa: E402

STEPS, WARM, T, B = 400, 40, 64, 32


def factor(kind: str, step: int) -> float:
    warm = min(1.0, (step + 1) / WARM) if "warmup" in kind else 1.0
    if "cosine" not in kind:
        return warm
    begin = WARM if "warmup" in kind else 0
    part = min(1.0, max(0.0, (step - begin) / (STEPS - begin)))
    return warm * (0.05 + 0.95 * (1 + math.cos(math.pi * part)) / 2)


def train(kind: str, peak: float, seed: int, steps: int = STEPS):
    """Returns the mean loss of batches by tens, and the loss on the held-out text at the end."""
    ids, val, vocab = DATA
    torch.manual_seed(seed)
    model = GPT(len(vocab), T, 2, 4, 64)
    optimizer = torch.optim.AdamW(model.parameters(), lr=peak)
    losses = []
    for step in range(steps):
        optimizer.param_groups[0]["lr"] = peak * factor(kind, step)
        x, y = batch(ids, B, T)
        optimizer.zero_grad()
        loss = model(x, y)[1]
        loss.backward()
        optimizer.step()
        losses.append(loss.item())
    return losses, check(model, val, T)


DATA = load()
if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--seeds", type=int, default=1)
    seeds = parser.parse_args().seeds
    torch.set_num_threads(1)
    print("schedule         peak   | max batch loss in steps 5-40 | batch loss at 30, 200, 390 | val loss: mean, every seed")
    for kind in ("constant", "warmup", "cosine", "warmup+cosine"):
        for peak in (0.003, 0.03):
            runs = [train(kind, peak, seed) for seed in range(seeds)]
            first = runs[0][0]
            curve = " ".join(f"{sum(first[s:s + 10]) / 10:.2f}" for s in (30, 200, 390))
            vals = [val for _, val in runs]
            print(f"{kind:<15} {peak:<6} | {max(first[5:40]):5.2f} | {curve} | {sum(vals) / len(vals):.3f}  "
                  + " ".join(f"{v:.3f}" for v in vals), flush=True)
