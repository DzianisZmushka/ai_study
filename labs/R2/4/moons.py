"""Your classifier on two moons: a line against a net with a hidden layer. About 10 seconds.

Usage: uv run python R2/4/moons.py
"""
import importlib.util
import sys
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[1]))
from R2.data import moons  # noqa: E402

spec = importlib.util.spec_from_file_location("task", HERE / f"{sys.argv[1] if len(sys.argv) > 1 else 'task'}.py")
task = importlib.util.module_from_spec(spec)
spec.loader.exec_module(task)

(x, y), (new_x, new_y) = moons(200, seed=0), moons(1000, seed=1)


def line(steps=2000, rate=0.5):
    """No hidden layer: two weights and a bias."""
    w, b = np.zeros(2), 0.0
    for _ in range(steps):
        p = 1 / (1 + np.exp(-(x @ w + b)))
        w, b = w - rate * x.T @ (p - y) / len(x), b - rate * (p - y).mean()
    loss = -np.log(np.where(y, p, 1 - p)).mean()
    return loss, ((x @ w + b > 0) == y).mean(), ((new_x @ w + b > 0) == new_y).mean()


print("line: loss {:.3f}, right on train {:.1%}, on new {:.1%}".format(*line()))
for hidden in (2, 4, 16):
    params = task.init(2, hidden, 2, seed=0)
    print(f"\nhidden {hidden}, parameters {sum(p.size for p in params.values())}")
    for step in range(2001):
        loss, grads = task.loss_and_grads(params, x, y)
        if step in (0, 10, 100, 500, 2000):
            right = [(task.forward(params, a)[0].argmax(1) == b).mean() for a, b in ((x, y), (new_x, new_y))]
            print(f"  step {step:>4}  loss {loss:.3f}  train {right[0]:.1%}  new {right[1]:.1%}")
        params = {k: params[k] - 0.5 * grads[k] for k in params}

print("\nright on new data after 2000 steps, 8 different first weights:")
for hidden in (2, 4, 16):
    results = []
    for seed in range(8):
        params = task.init(2, hidden, 2, seed=seed)
        for _ in range(2000):
            _, grads = task.loss_and_grads(params, x, y)
            params = {k: params[k] - 0.5 * grads[k] for k in params}
        results.append((task.forward(params, new_x)[0].argmax(1) == new_y).mean())
    print(f"  hidden {hidden:>2}:", " ".join(f"{r:.1%}" for r in sorted(results)))
