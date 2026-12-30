"""What numbers do bf16 and fp16 hold, and does gradient accumulation give the gradient of a large batch? About 15 seconds.

Usage: uv run python R5/3/accumulate.py
"""
import sys
from pathlib import Path

import torch
from torch.nn import functional as F

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from R5.mini import GPT, batch, load  # noqa: E402

torch.set_num_threads(1)
print("format      bits  largest    smallest full  next after 1   70000 becomes  1e-8 becomes  1.001 becomes")
for kind in (torch.float32, torch.bfloat16, torch.float16):
    info = torch.finfo(kind)
    values = [torch.tensor(v, dtype=kind).item() for v in (70000.0, 1e-8, 1.001)]
    print(f"{str(kind)[6:]:<10} {info.bits:>4}  {info.max:<10.3g} {info.smallest_normal:<14.3g} 1 + {info.eps:<11.3g}"
          + "".join(f"{v:<14.6g}" for v in values))
w = torch.tensor(1.0, dtype=torch.bfloat16)
for _ in range(1000):
    w += 0.001
print(f"bf16: 1 + 0.001, a thousand times = {w.item()}")

ids, _, vocab = load()
torch.manual_seed(0)
model = GPT(len(vocab), 64, 2, 4, 64)
x, y = batch(ids, 32, 64, torch.Generator().manual_seed(0))


def grad() -> torch.Tensor:
    g = torch.cat([p.grad.flatten() for p in model.parameters()])
    model.zero_grad()
    return g


def compare(name, g, truth):
    print(f"  {name:<44} length {g.norm() / truth.norm():.3f}   cosine {F.cosine_similarity(g, truth, dim=0):.4f}   "
          f"largest difference {(g - truth).abs().max():.1e}")


model(x, y)[1].backward()
whole = grad()
print("\n32 rows at once against 4 parts of 8 rows")
for name, part in (("loss / 4", 4), ("loss, the division is forgotten", 1)):
    for a, b in zip(x.split(8), y.split(8)):
        (model(a, b)[1] / part).backward()
    compare(name, grad(), whole)

print("\nRows of different length: the answers after the end of a text are -100 and do not count")
lengths = torch.tensor([64] * 8 + [24] * 8 + [8] * 8 + [3] * 8)
y = torch.where(torch.arange(64)[None] < lengths[:, None], y, -100)
model(x, y)[1].backward()
whole = grad()
total = (y != -100).sum()
for name in ("mean of 4 means", "sum of losses / all tokens"):
    for a, b in zip(x.split(8), y.split(8)):
        n = (b != -100).sum()
        loss = model(a, b)[1]
        (loss / 4 if name.startswith("mean") else loss * n / total).backward()
    compare(name, grad(), whole)

print("\nThe same batch in autocast bf16")
with torch.autocast("cpu", dtype=torch.bfloat16):
    loss16 = model(x, y)[1]
loss16.backward()
compare(f"loss {loss16.item():.5f}, in float32 {model(x, y)[1].item():.5f}", grad(), whole)
print("  weights are", next(model.parameters()).dtype, ", activations inside autocast are bfloat16")
