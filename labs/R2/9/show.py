"""Curves of your train() on sensors of machines. Usage: uv run python R2/9/show.py"""
import importlib.util
import sys
from pathlib import Path

import torch

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[1]))
from R2.data import machines  # noqa: E402

torch.set_num_threads(1)
spec = importlib.util.spec_from_file_location("task", HERE / f"{sys.argv[1] if len(sys.argv) > 1 else 'task'}.py")
task = importlib.util.module_from_spec(spec)
spec.loader.exec_module(task)
(x, y), (val_x, val_y), (new_x, new_y) = [[torch.tensor(v) for v in machines(n, s)] for n, s in ((300, 0), (150, 1), (1000, 2))]
predict, history = task.train(x, y, val_x, val_y)
for epoch in (0, 1, 2, 5, 10, 20, 29):
    print("epoch {:>2}  train {:7.3f}  val {:7.3f}".format(epoch, *history[epoch]))
print(f"right on new machines: {(predict(new_x).argmax(1) == new_y).float().mean().item():.1%}")
