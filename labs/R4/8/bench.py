"""Generation with and without the KV cache: the time of every hundred tokens, and is the text the same.

Usage: uv run python R4/8/bench.py            your task.py
       uv run python R4/8/bench.py solution   the reference
Speed is measured on random weights (it does not depend on what the model has learned).
Text needs R4/7/out/mini_gpt.pt, it appears after R4/7/train.py.
"""
import importlib.util
import sys
import time
from pathlib import Path

import torch

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[1]))
from R3.corpus import load  # noqa: E402

spec = importlib.util.spec_from_file_location("task", HERE / f"{sys.argv[1] if len(sys.argv) > 1 else 'task'}.py")
task = importlib.util.module_from_spec(spec)
spec.loader.exec_module(task)

SIZES = dict(vocab=76, length=1024, layers=6, heads=6, dim=384)
torch.manual_seed(0)
model = task.GPT(**SIZES)
print(f"{sum(p.numel() for p in model.parameters()) / 1e6:.1f}M weights, {torch.get_num_threads()} threads, 1000 new tokens one by one, ms per token")
print("tokens so far " + "".join(f"{n:>8}" for n in range(100, 1001, 100)) + "   total")
texts = {}
for cache in (True, False):
    ids, saved, times = [1], None, []
    generator = torch.Generator().manual_seed(0)
    with torch.no_grad():
        for _ in range(1000):
            started = time.perf_counter()
            logits, saved = model(torch.tensor([ids if saved is None else ids[-1:]]), saved)
            saved = saved if cache else None
            ids.append(task.sample(logits[0, -1], 0.8, None, generator))
            times.append(time.perf_counter() - started)
    texts[cache] = ids
    print(f"{'with cache' if cache else 'without':<14}" + "".join(f"{sum(times[i : i + 100]) * 10:>8.1f}" for i in range(0, 1000, 100)) + f" {sum(times):>6.1f} s", flush=True)
print("the same tokens:", texts[True] == texts[False])
print(f"cache: {SIZES['layers']} blocks × 2 × 1000 tokens × {SIZES['dim']} numbers × 4 bytes = {SIZES['layers'] * 2 * 1000 * SIZES['dim'] * 4 / 1e6:.1f} MB")

file = HERE.parent / "7" / "out" / "mini_gpt.pt"
if not file.exists():
    sys.exit("No R4/7/out/mini_gpt.pt: run R4/7/train.py to see the text")
saved = torch.load(file)
model = task.GPT(**saved["sizes"])
model.load_state_dict(saved["weights"])
_, _, vocab = load()
start = vocab.encode("Германн вошел")
print("\nthe same text with and without the cache:", task.generate(model, start, 100, True) == task.generate(model, start, 100, False))
for temperature, top_k in ((0, None), (0.5, None), (0.8, None), (1.0, None), (1.5, None), (1.5, 5)):
    print(f"T={temperature} top_k={top_k}:", " ".join(vocab.decode(task.generate(model, start, 110, True, temperature, top_k)).split()))
