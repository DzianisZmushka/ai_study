"""Seven trainings: one healthy and six with a defect. Prints the curves as numbers. About 15 seconds.

Usage: uv run python R2/9/curves.py
"""
import sys
from pathlib import Path

import torch
from torch import nn
from torch.nn import functional as F

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from R2.data import churn, spirals  # noqa: E402

torch.set_num_threads(1)
SHOW = (0, 1, 2, 5, 10, 20, 40)


def tensors(pair):
    return [torch.tensor(v) for v in pair]


def run(name, data, val, lr=0.01, shuffle=True, dead=False, epochs=40):
    torch.manual_seed(0)
    (x, y), (val_x, val_y) = data, val
    net = nn.Sequential(nn.Linear(x.shape[1], 64), nn.ReLU(), nn.Linear(64, 64), nn.ReLU(), nn.Linear(64, int(y.max()) + 1))
    if dead:
        nn.init.constant_(net[2].bias, -10.0)
    optimizer = torch.optim.Adam(net.parameters(), lr=lr)
    print(f"\n{name}\n  epoch   train     val  val right  silent neurons  |gradient|")
    batches = []
    for epoch in range(epochs + 1):
        if epoch in SHOW:
            optimizer.zero_grad()
            loss = F.cross_entropy(net(x), y)
            loss.backward()
            size = sum((p.grad**2).sum() for p in net.parameters()) ** 0.5
            with torch.no_grad():
                out = net(val_x)
                silent = (net[:4](x) == 0).all(dim=0).float().mean().item()
            right = (out.argmax(1) == val_y).float().mean().item()
            print(f"  {epoch:>5} {loss.item():>7.3f} {F.cross_entropy(out, val_y).item():>7.3f} {right:>9.1%} {silent:>12.0%} {size:>14.4f}")
        order = torch.randperm(len(x)) if shuffle else torch.arange(len(x))
        for rows in order.split(32):
            optimizer.zero_grad()
            loss = F.cross_entropy(net(x[rows]), y[rows])
            loss.backward()
            optimizer.step()
            batches.append(loss.item())
    per_epoch = -(-len(x) // 32)
    print("  loss of the batches in epoch 1:", " ".join(f"{b:.1f}" for b in batches[:per_epoch]))


good, val = tensors(spirals(600, seed=0)), tensors(spirals(600, seed=1))
in_order = good[1].argsort(stable=True)
torch.manual_seed(5)
wrong = [good[0], torch.where(torch.rand(600) < 0.3, torch.randint(0, 3, (600,)), good[1])]
print(f"labels changed: {(wrong[1] != good[1]).float().mean().item():.0%}")

run("healthy", good, val)
run("learning rate 1", good, val, lr=1.0)
run("learning rate 0.00001", good, val, lr=1e-5)
run("sorted by class, no shuffling", [good[0][in_order], good[1][in_order]], val, shuffle=False)
run("wrong labels in train", wrong, val)
run("overfitting: 200 clients, 20 columns", tensors(churn(200, seed=0)), tensors(churn(2000, seed=1)))
run("dead ReLU", good, val, dead=True)
