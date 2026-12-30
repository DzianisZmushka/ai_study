"""Train a tiny net on your Value: the answer is 1 when exactly one of two inputs is 1. About 5 seconds.

Usage: uv run python R2/3/xor.py
"""
import importlib.util
import random
import sys
from pathlib import Path

name = sys.argv[1] if len(sys.argv) > 1 else "task"
spec = importlib.util.spec_from_file_location("task", Path(__file__).resolve().parent / f"{name}.py")
task = importlib.util.module_from_spec(spec)
spec.loader.exec_module(task)

DATA = [((0, 0), 0), ((0, 1), 1), ((1, 0), 1), ((1, 1), 0)]
rng = random.Random(1)
hidden = [[task.Value(rng.uniform(-1, 1)) for _ in range(3)] for _ in range(4)]  # 4 neurons: two weights and a bias
last = [task.Value(rng.uniform(-1, 1)) for _ in range(5)]
weights = [w for neuron in hidden for w in neuron] + last


def net(x):
    h = [(a * x[0] + b * x[1] + c).tanh() for a, b, c in hidden]
    return sum(w * v for w, v in zip(last, h)) + last[4]


print("weights:", len(weights))
for step in range(301):
    loss = sum((net(x) - y) ** 2 for x, y in DATA) / 4
    if step in (0, 10, 30, 100, 300):
        print(f"step {step:>3}  loss {loss.data:.4f}  answers", " ".join(f"{net(x).data:+.2f}" for x, _ in DATA))
    for w in weights:
        w.grad = 0.0
    loss.backward()
    for w in weights:
        w.data -= 0.1 * w.grad
