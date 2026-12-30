"""The same net, two ways to split rows. 150 clients, 10 monthly rows each. Your split_by_group must be ready. About 5 seconds.

Usage: uv run python R2/8/leak.py
"""
import importlib.util
import random
import sys
from pathlib import Path

import numpy as np
import torch
from torch import nn
from torch.nn import functional as F

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[1]))
from R2.data import churn  # noqa: E402

torch.set_num_threads(1)
spec = importlib.util.spec_from_file_location("task", HERE / f"{sys.argv[1] if len(sys.argv) > 1 else 'task'}.py")
task = importlib.util.module_from_spec(spec)
spec.loader.exec_module(task)

ROWS = 10
rng = np.random.default_rng(0)


def monthly(clients: int, seed: int):
    x, y = churn(clients, seed)
    x = np.repeat(x, ROWS, axis=0)
    return torch.tensor(x + rng.normal(0, 0.2, x.shape), dtype=torch.float32), torch.tensor(np.repeat(y, ROWS))


x, y = monthly(150, seed=0)
new_x, new_y = monthly(1000, seed=1)
groups = [i // ROWS for i in range(len(x))]
mixed = random.Random(0).sample(range(len(x)), len(x))
for name, (train, val) in (("rows are mixed", (mixed[300:], mixed[:300])), ("split_by_group", task.split_by_group(groups, 0.2, seed=0))):
    torch.manual_seed(0)
    net = nn.Sequential(nn.Linear(20, 64), nn.ReLU(), nn.Linear(64, 64), nn.ReLU(), nn.Linear(64, 2))
    optimizer = torch.optim.Adam(net.parameters(), lr=0.003)
    for _ in range(300):
        rows = torch.tensor(train)[torch.randint(0, len(train), (64,))]
        optimizer.zero_grad()
        F.cross_entropy(net(x[rows]), y[rows]).backward()
        optimizer.step()
    right = lambda a, b: f"{(net(a).argmax(1) == b).float().mean().item():.1%}"  # noqa: E731
    print(f"{name:<16} train {right(x[train], y[train])}  validation {right(x[val], y[val])}  1000 new clients {right(new_x, new_y)}")
