"""Three checks before training: weights, the loss at the start, one batch by heart. About 20 seconds.

Usage: uv run python R4/6/check.py            your task.py
       uv run python R4/6/check.py solution   the reference
"""
import importlib.util
import math
import sys
from pathlib import Path

import torch

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[1]))
from R3.corpus import batch, load  # noqa: E402

torch.set_num_threads(1)
spec = importlib.util.spec_from_file_location("task", HERE / f"{sys.argv[1] if len(sys.argv) > 1 else 'task'}.py")
task = importlib.util.module_from_spec(spec)
spec.loader.exec_module(task)

ids, _, vocab = load()
V, T, L, H, C = len(vocab), 128, 4, 4, 128
torch.manual_seed(0)
model = task.GPT(V, T, L, H, C)
print("weights:", sum(p.numel() for p in model.parameters()), " by hand:", V * C + T * C + L * (12 * C * C + 4 * C) + 2 * C)
for name, part in (("token", model.token), ("position", model.position), ("block 0", model.blocks[0]), ("norm", model.norm)):
    print(f"  {name:<9}", sum(p.numel() for p in part.parameters()))
x, y = batch(ids, 8, T, torch.Generator().manual_seed(0))
print(f"loss at the start: {model(x, y)[1].item():.3f}   ln {V} = {math.log(V):.3f}")
optimizer = torch.optim.AdamW(model.parameters(), lr=1e-3)
for step in range(201):
    optimizer.zero_grad()
    loss = model(x, y)[1]
    if step % 50 == 0:
        print(f"one batch, step {step:>3}: loss {loss.item():.3f}")
    loss.backward()
    optimizer.step()
