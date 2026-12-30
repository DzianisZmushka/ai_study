"""What happens to the numbers in a deep net with different first weights. About 20 seconds.

Usage: uv run python R2/7/depth.py
"""
import sys
from pathlib import Path

import torch
from torch import nn
from torch.nn import functional as F

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from R2.data import spirals  # noqa: E402

torch.set_num_threads(1)
WIDTH = 256
print("spread (std) after ReLU layers 1, 5, 10, 20, 30; inputs have the spread 1")
for name, spread in (("0.01", 0.01), ("1", 1.0), ("sqrt(2/256) = 0.088", (2 / WIDTH) ** 0.5)):
    for norm in (False, True):
        torch.manual_seed(0)
        x, shown = torch.randn(200, WIDTH), []
        for layer in range(1, 31):
            x = x @ (torch.randn(WIDTH, WIDTH) * spread)
            if norm:
                x = F.layer_norm(x, (WIDTH,))
            x = F.relu(x)
            if layer in (1, 5, 10, 20, 30):
                shown.append(f"{x.std().item():>8.2g}")
        print(f"  weights {name:<20} {'LayerNorm' if norm else '-':<10}", " ".join(shown))

(x, y), (new_x, new_y) = [[torch.tensor(v) for v in spirals(300, seed=s)] for s in (0, 1)]
print("\nspirals, 10 hidden layers of 32 neurons, Adam 0.001: loss at steps 0, 100, 300, 1000, then right on new data")

def run(name: str, seed: int) -> None:
    torch.manual_seed(seed)
    layers, size = [], 2
    for _ in range(10):
        layers += [nn.Linear(size, 32), *([nn.LayerNorm(32)] if "Norm" in name else []), nn.ReLU()]
        size = 32
    net = nn.Sequential(*layers, nn.Linear(32, 3))
    for m in net:
        if isinstance(m, nn.Linear):
            nn.init.zeros_(m.bias)
            if name == "zeros":
                nn.init.zeros_(m.weight)
            else:
                nn.init.normal_(m.weight, std=0.01 if "0.01" in name else (2 / m.in_features) ** 0.5)
    optimizer, shown = torch.optim.Adam(net.parameters(), lr=0.001), []
    for step in range(1001):
        loss = F.cross_entropy(net(x), y)
        if step in (0, 100, 300, 1000):
            shown.append(f"{loss.item():.3f}")
        optimizer.zero_grad()
        loss.backward()
        optimizer.step()
    print(f"  {name:<18} seed {seed} ", " ".join(shown), f"  {(net(new_x).argmax(1) == new_y).float().mean().item():.1%}")


for name in ("0.01", "He", "zeros", "0.01 + LayerNorm", "He + LayerNorm"):
    run(name, seed=0)
print("the same with four other first weights:")
for name in ("0.01 + LayerNorm", "He"):
    for seed in (1, 2, 3, 4):
        run(name, seed)
