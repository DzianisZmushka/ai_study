"""Quantize the real weights of SmolLM2-135M: the error of one matrix, then the loss of the whole model.

Usage: uv run python R7/1/measure.py             your task.py
       uv run python R7/1/measure.py solution    the reference, about three minutes
"""
import importlib.util
import pydoc_data.topics
import sys
from pathlib import Path

import numpy as np
import torch

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[1]))
from R7.small import Model, file, read_safetensors  # noqa: E402

spec = importlib.util.spec_from_file_location("task", HERE / f"{sys.argv[1] if len(sys.argv) > 1 else 'task'}.py")
task = importlib.util.module_from_spec(spec)
spec.loader.exec_module(task)


def pressed(w: np.ndarray, bits: int, block: int) -> np.ndarray:
    return task.dequantize(*task.quantize(w, bits, block), block, w.shape)


weights = read_safetensors(file("model.safetensors"))
print("the largest number against the typical one (root mean square) in four matrices")
for name in ("model.embed_tokens.weight", "model.layers.0.self_attn.k_proj.weight", "model.layers.15.mlp.down_proj.weight",
             "model.layers.29.self_attn.o_proj.weight"):
    w = weights[name]
    print(f"  {name:<42} typical {np.sqrt((w**2).mean()):.3f}  largest {np.abs(w).max():.2f}, {np.abs(w).max() / np.sqrt((w**2).mean()):.0f} times")

model = Model(weights)
text = "\n".join(pydoc_data.topics.topics[k] for k in ("compound", "exceptions", "slicings", "context-managers"))
ids = model.tokenizer.encode(text).ids
pieces = [ids[i : i + 256] for i in range(0, 1024, 256)]


def loss(change) -> float:
    model.w = {n.removeprefix("model."): torch.from_numpy(np.array(change(w) if w.ndim == 2 else w)) for n, w in weights.items()}
    return sum(model.loss(p) for p in pieces) / len(pieces)


count = sum(w.size for w in weights.values())
print(f"\n{'':<22}{'bits':>6}{'MB':>6}{'error':>8}{'loss':>8}")
print(f"{'as it was, 16 bits':<22}{16:>6}{count * 2 / 1e6:>6.0f}{'':>8}{loss(lambda w: w):>8.3f}", flush=True)
sample = weights["model.layers.15.mlp.down_proj.weight"]
for bits, block in ((8, 0), (8, 32), (6, 32), (4, 0), (4, 576), (4, 256), (4, 32), (3, 32), (2, 32)):
    size = lambda w: block or w.size  # noqa: B023, E731
    error = np.sqrt(((pressed(sample, bits, size(sample)) - sample) ** 2).mean() / (sample**2).mean())
    real = task.bits_per_weight(bits, block or sample.size)
    result = loss(lambda w: pressed(w, bits, size(w)))  # noqa: B023
    print(f"{bits} bits, {f'block {block}' if block else 'whole matrix':<14}{real:>6.2f}{count * real / 8e6:>6.0f}{error:>8.1%}{result:>8.3f}", flush=True)
