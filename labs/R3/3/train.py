"""Train your MLP language model on the prose by Pushkin. About 20 seconds.

Usage: uv run python R3/3/train.py                  your task.py, context of 8 characters
       uv run python R3/3/train.py solution 3       the reference, context of 3
"""
import importlib.util
import sys
from pathlib import Path

import torch
from torch.nn import functional as F

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[1]))
from R3.corpus import Chars, read  # noqa: E402

torch.set_num_threads(1)  # small matrices: more threads do not help
name = sys.argv[1] if len(sys.argv) > 1 else "task"
length = int(sys.argv[2]) if len(sys.argv) > 2 else 8
STEPS = 4000
spec = importlib.util.spec_from_file_location("task", HERE / f"{name}.py")
task = importlib.util.module_from_spec(spec)
spec.loader.exec_module(task)

torch.manual_seed(0)
text = "".join(read())
vocab = Chars(text)
train, val = task.split(torch.tensor(vocab.encode(text)), 0.9)
(x, y), (val_x, val_y) = task.windows(train, length), task.windows(val, length)
model = task.MLP(len(vocab), length)
print(f"context {length}, weights {sum(p.numel() for p in model.parameters())}, examples {len(x)}")
optimizer = torch.optim.Adam(model.parameters(), lr=3e-3)
schedule = torch.optim.lr_scheduler.LambdaLR(optimizer, lambda step: 0.1 if step > STEPS * 0.7 else 1)
for step in range(STEPS + 1):
    if step in (0, 100, 500, 1000, 2000, STEPS):
        with torch.no_grad():
            train_loss = F.cross_entropy(model(x[:50000]), y[:50000]).item()
            print(f"step {step:>5}  train {train_loss:.3f}  val {F.cross_entropy(model(val_x), val_y).item():.3f}")
    rows = torch.randint(len(x), (256,))
    optimizer.zero_grad()
    F.cross_entropy(model(x[rows]), y[rows]).backward()
    optimizer.step()
    schedule.step()
start = vocab.encode("\nВ это время дверь отворилась, и Германн вошел")
answer = task.generate(model, start, 250, torch.Generator().manual_seed(1))
print("text:", " ".join(vocab.decode(answer).split()))
