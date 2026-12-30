"""Where every head of the trained mini-GPT looks: the average share of its weight, on new text. A few seconds.

Usage: uv run python R4/3/heads.py       needs R4/7/out/mini_gpt.pt, it appears after R4/7/train.py
"""
import importlib.util
import sys
from pathlib import Path

import torch

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[1]))
from R3.corpus import load  # noqa: E402

torch.set_num_threads(1)
file = HERE.parent / "7" / "out" / "mini_gpt.pt"
if not file.exists():
    sys.exit("No R4/7/out/mini_gpt.pt: run R4/7/train.py first")
spec = importlib.util.spec_from_file_location("gpt", HERE.parent / "6" / "solution.py")
gpt = importlib.util.module_from_spec(spec)
spec.loader.exec_module(gpt)
saved = torch.load(file)
model = gpt.GPT(**saved["sizes"])
model.load_state_dict(saved["weights"])
_, val, vocab = load()

T = 128
ids = val[: 64 * T].view(64, T)
space = torch.isin(ids, torch.tensor(vocab.encode(" \n")))
word = space.long().cumsum(1)  # number of the word, the space before a word belongs to it
distance = torch.arange(T)[:, None] - torch.arange(T)
masks = {"itself": distance == 0, "previous": distance == 1, "2 back": distance == 2,
         "same word": (word[:, :, None] == word[:, None, :]) & (distance >= 0), "farther than 20": distance > 20}
print(f"{'block':>5} {'head':>4}" + "".join(f"{name:>17}" for name in masks))
with torch.no_grad():
    x = model.token(ids) + model.position(torch.arange(T))
    for number, block in enumerate(model.blocks):
        q, k, _ = [p.view(64, T, block.heads, -1).transpose(1, 2) for p in block.qkv(block.norm1(x)).chunk(3, -1)]
        scores = (q @ k.transpose(-2, -1) / q.shape[-1] ** 0.5).masked_fill(distance < 0, float("-inf"))
        weights = scores.softmax(-1)
        for head in range(block.heads):
            w = weights[:, head, 30:]  # the first places have too few tokens behind them
            row = [(w * (m[:, 30:] if m.dim() == 3 else m[30:])).sum(-1).mean().item() for m in masks.values()]
            print(f"{number:>5} {head:>4}" + "".join(f"{r:>17.0%}" for r in row))
        x = block(x)
