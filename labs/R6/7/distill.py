"""A student of 25 thousand weights learns from the answers of a model of 2 billion. A minute at most, no Ollama needed.

  uv run python R6/7/distill.py            # uses your task.py
  uv run python R6/7/distill.py solution
"""
import importlib.util
import statistics
import sys
import time
import zlib
from pathlib import Path

import torch
from torch.nn import functional as F

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[1]))
from R6.repairs import UNITS, load  # noqa: E402

name = "solution" if "solution" in sys.argv else "task"
spec = importlib.util.spec_from_file_location(name, HERE / f"{name}.py")
task = importlib.util.module_from_spec(spec)
spec.loader.exec_module(task)
torch.set_num_threads(1)
SIZE = 4096


def pieces(texts: list[str]) -> torch.Tensor:
    """A bag of pieces of 3–5 letters: every piece goes to one of 4096 cells."""
    x = torch.zeros(len(texts), SIZE)
    for i, text in enumerate(texts):
        text = f" {text.lower()} "
        for n in (3, 4, 5):
            for j in range(len(text) - n + 1):
                x[i, zlib.crc32(text[j : j + n].encode()) % SIZE] = 1
    return F.normalize(x, dim=-1)


def unit(row: dict) -> int:
    return UNITS.index(row["card"].split(" | ")[1])


def student(x, loss, seed: int, steps: int = 200):
    torch.manual_seed(seed)
    net = torch.nn.Linear(SIZE, len(UNITS))
    optimizer = torch.optim.AdamW(net.parameters(), lr=0.02, weight_decay=0.05)
    for _ in range(steps):
        rows = torch.randperm(len(x))[:64]
        optimizer.zero_grad()
        loss(net(x[rows]), rows).backward()
        optimizer.step()
    return net


rows = load("teacher")
pool, test = [r for r in rows if r["source"] != "test"], [r for r in rows if r["source"] == "test"]
seeded = [r for r in pool if r["card"]]
x_test, y_test = pieces([r["text"] for r in test]), torch.tensor([unit(r) for r in test])
teacher_test = torch.tensor([r["probs"] for r in test]).argmax(-1)
print(f"teacher: {(teacher_test == y_test).sum()} of {len(test)} right on the test")
print(f"pool: {len(pool)} messages without labels")


def measure(title, data, loss):
    x = pieces([r["text"] for r in data])
    nets = [student(x, loss, seed) for seed in range(5)]
    right = [int((net(x_test).argmax(-1) == y_test).sum()) for net in nets]
    same = [int((net(x_test).argmax(-1) == teacher_test).sum()) for net in nets]
    print(f"{title:<44} examples {len(data):>3}   right {statistics.mean(right):.1f} of {len(test)} ({min(right)}–{max(right)})"
          f"   same as teacher {statistics.mean(same):.1f}")
    return nets[0]


probs = torch.tensor([r["probs"] for r in pool])
hard, soft = probs.argmax(-1), task.to_logits(probs)
measure("hard labels of the teacher", pool, lambda out, i: F.cross_entropy(out, hard[i]))
for t in (1.0, 2.0, 4.0):
    net = measure(f"soft labels, T = {t:.0f}", pool, lambda out, i, t=t: task.soft_loss(out, soft[i], t))
sure = task.keep(probs, 0.9)
measure("hard labels, the teacher is sure (≥ 0.9)", [pool[i] for i in sure], lambda out, i: F.cross_entropy(out, hard[sure][i]))
true = torch.tensor([unit(r) for r in seeded])
measure("true labels of the seeded part", seeded, lambda out, i: F.cross_entropy(out, true[i]))
templates = load("train")
y = torch.tensor([unit(r) for r in templates])
measure("true labels, messages from templates", templates, lambda out, i: F.cross_entropy(out, y[i]))
started = time.perf_counter()
for r in test:
    net(pieces([r["text"]]))
print(f"student: {sum(p.numel() for p in net.parameters())} weights, {(time.perf_counter() - started) / len(test) * 1000:.2f} ms per message")
