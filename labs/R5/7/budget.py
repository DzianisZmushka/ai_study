"""One compute budget, models of different sizes: which one gets the lowest loss? C = 6 · weights · tokens is the same for all.
About a minute for the budget 2e11 and one seed; the time grows with the budget.

Usage: uv run python R5/7/budget.py --budget 2e11 6e11 --seeds 2
"""
import argparse
import sys
import time
from pathlib import Path

import torch

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from R5.mini import GPT, batch, check, load, weights  # noqa: E402

T, B = 64, 32
parser = argparse.ArgumentParser()
parser.add_argument("--budget", type=float, nargs="+", default=[4e11])
parser.add_argument("--seeds", type=int, default=1)
args = parser.parse_args()
torch.set_num_threads(1)
ids, val, vocab = load()
print(f"train text: {len(ids)} tokens")
for budget in args.budget:
    print(f"budget {budget:.1e} operations\n  dim weights  steps   tokens tokens/weight epochs seconds | val loss: mean, every seed")
    for dim in (16, 32, 64, 128):
        losses = []
        for seed in range(args.seeds):
            torch.manual_seed(seed)
            model = GPT(len(vocab), T, 2, 4, dim)
            n = weights(model)
            steps = max(1, round(budget / (6 * n * B * T)))
            optimizer = torch.optim.AdamW(model.parameters(), lr=0.01 if dim < 64 else 0.005)
            schedule = torch.optim.lr_scheduler.OneCycleLR(optimizer, optimizer.param_groups[0]["lr"], total_steps=steps + 1, pct_start=0.1)
            start = time.perf_counter()
            for _ in range(steps):
                x, y = batch(ids, B, T)
                optimizer.zero_grad()
                model(x, y)[1].backward()
                optimizer.step()
                schedule.step()
            seconds = time.perf_counter() - start
            losses.append(check(model, val, T))
        tokens = steps * B * T
        print(f"  {dim:>3} {n:>7} {steps:>6} {tokens:>8} {tokens / n:>13.1f} {tokens / len(ids):>6.1f} {seconds:>7.0f} | "
              f"{sum(losses) / len(losses):.3f}  " + " ".join(f"{v:.3f}" for v in losses), flush=True)
