"""SGD, momentum and Adam: on a long narrow valley and on a small net. About 15 seconds.

Usage: uv run python R2/6/compare.py
"""
import sys
from pathlib import Path

import torch
from torch import nn
from torch.nn import functional as F

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from R2.data import spirals  # noqa: E402

torch.set_num_threads(1)
MAKE = {
    "SGD": lambda p, lr: torch.optim.SGD(p, lr=lr),
    "momentum": lambda p, lr: torch.optim.SGD(p, lr=lr, momentum=0.9),
    "Adam": lambda p, lr: torch.optim.Adam(p, lr=lr),
}

print("valley: loss = a² + 100 b², start a = 10, b = 1")
for name, lr in (("SGD", 0.011), ("SGD", 0.009), ("SGD", 0.001), ("momentum", 0.009), ("Adam", 0.3)):
    p = torch.tensor([10.0, 1.0], requires_grad=True)
    optimizer, shown = MAKE[name]([p], lr), []
    for step in range(201):
        loss = p[0] ** 2 + 100 * p[1] ** 2
        if step in (0, 10, 50, 100, 200):
            shown.append(f"{loss.item():>9.3g}")
        optimizer.zero_grad()
        loss.backward()
        optimizer.step()
    print(f"  {name:<9} lr {lr:<6}", " ".join(shown))

(x, y), (new_x, new_y) = [[torch.tensor(v) for v in spirals(600, seed=s)] for s in (0, 1)]
print("\nnet 2-64-64-3 on spirals, batches of 32, loss on new data after 100 and 600 steps")
for name, rates in (("SGD", (0.001, 0.01, 0.1, 1, 3)), ("momentum", (0.001, 0.01, 0.1, 1)), ("Adam", (0.0001, 0.001, 0.01, 0.1, 1))):
    for lr in rates:
        shown = []
        for seed in range(3):
            torch.manual_seed(seed)
            net = nn.Sequential(nn.Linear(2, 64), nn.ReLU(), nn.Linear(64, 64), nn.ReLU(), nn.Linear(64, 3))
            optimizer = MAKE[name](net.parameters(), lr)
            for step in range(1, 601):
                batch = torch.randint(0, 600, (32,))
                optimizer.zero_grad()
                F.cross_entropy(net(x[batch]), y[batch]).backward()
                optimizer.step()
                if step in (100, 600):
                    with torch.no_grad():
                        shown.append(F.cross_entropy(net(new_x), new_y).item())
        early, late = shown[::2], shown[1::2]
        print(f"  {name:<9} lr {lr:<7} {sum(early) / 3:6.3f} {sum(late) / 3:6.3f}   three seeds:", " ".join(f"{v:.3f}" for v in late))
