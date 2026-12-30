"""Five typical mistakes of a training loop, one at a time. Three classes, spirals. About 10 seconds.

Usage: uv run python R2/5/mistakes.py
"""
import sys
from pathlib import Path

import torch
from torch import nn
from torch.nn import functional as F

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from R2.data import spirals  # noqa: E402

torch.set_num_threads(1)
train, new = [[torch.tensor(v) for v in spirals(300, seed=s)] for s in (0, 1)]


def run(mistake: str) -> None:
    torch.manual_seed(0)
    hidden = [nn.Linear(2, 32), nn.Linear(32, 32)]
    last = nn.Linear(32, 3)
    drop = nn.Dropout(0.3 if "dropout" in mistake else 0)

    def net(x):
        for layer in hidden:
            x = drop(F.relu(layer(x)))
        return F.softmax(last(x), dim=1) if mistake == "softmax before cross_entropy" else last(x)

    seen = [last] if mistake == "hidden layers in a plain list" else [*hidden, last]
    optimizer = torch.optim.SGD([p for m in seen for p in m.parameters()], lr=0.5)
    shown = []
    for step in range(1001):
        loss = F.cross_entropy(net(train[0]), train[1])
        if step in (0, 10, 100, 1000):
            shown.append(f"{loss.item():.3f}")
        if mistake != "no zero_grad":
            optimizer.zero_grad()
        loss.backward()
        optimizer.step()
    drop.train("no eval" in mistake)
    with torch.no_grad():
        right = [f"{(net(new[0]).argmax(1) == new[1]).float().mean():.1%}" for _ in range(3)]
    print(f"{mistake:<32} loss {'  '.join(shown)}   new, three checks: {'  '.join(right)}")


for name in ("no mistake", "no zero_grad", "softmax before cross_entropy", "hidden layers in a plain list", "dropout, eval", "dropout, no eval"):
    run(name)
