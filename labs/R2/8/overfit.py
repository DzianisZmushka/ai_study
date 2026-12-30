"""Overfitting on clients of a telecom company: 20 columns, 16 of them are noise. About 20 seconds.

Usage: uv run python R2/8/overfit.py
"""
import sys
from pathlib import Path

import torch
from torch import nn
from torch.nn import functional as F

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from R2.data import churn  # noqa: E402

torch.set_num_threads(1)
val, test = [[torch.tensor(v) for v in churn(2000, seed=s)] for s in (1, 2)]


def check(net, data):
    net.eval()
    with torch.no_grad():
        out = net(data[0])
        return F.cross_entropy(out, data[1]).item(), (out.argmax(1) == data[1]).float().mean().item()


def run(name, n=200, hidden=64, dropout=0.0, decay=0.0, epochs=100, show=()):
    x, y = [torch.tensor(v) for v in churn(n, seed=0)]
    torch.manual_seed(0)
    if hidden:
        net = nn.Sequential(nn.Linear(20, hidden), nn.ReLU(), nn.Dropout(dropout), nn.Linear(hidden, hidden), nn.ReLU(), nn.Dropout(dropout), nn.Linear(hidden, 2))
    else:
        net = nn.Linear(20, 2)
    optimizer = torch.optim.AdamW(net.parameters(), lr=0.003, weight_decay=decay)
    best = (9, 0, None)
    for epoch in range(epochs + 1):
        (tl, ta), (vl, va) = check(net, (x, y)), check(net, val)
        if vl < best[0]:
            best = (vl, epoch, check(net, test))
        if epoch in show:
            print(f"  epoch {epoch:>3}  train {tl:.3f} {ta:.1%}   val {vl:.3f} {va:.1%}")
        net.train()
        for batch in torch.randperm(n).split(32):
            optimizer.zero_grad()
            F.cross_entropy(net(x[batch]), y[batch]).backward()
            optimizer.step()
    last = check(net, test)
    print(f"{name:<24} best epoch {best[1]:>3}: test {best[2][0]:.3f} {best[2][1]:.1%} | last epoch: train {tl:.3f} {ta:.1%}, test {last[0]:.3f} {last[1]:.1%}")


share = test[1].float().mean().item()
print(f"left in test: {share:.1%}, so 'nobody leaves' is right in {1 - share:.1%}\n")
run("net 64-64", show=(0, 2, 5, 10, 20, 50, 100))
print()
run("weight decay 1", decay=1.0)
run("dropout 0.5", dropout=0.5)
run("small net 4-4", hidden=4)
run("no hidden layers", hidden=0)
run("2000 clients", n=2000, epochs=20)
run("10000 clients", n=10000, epochs=10)
