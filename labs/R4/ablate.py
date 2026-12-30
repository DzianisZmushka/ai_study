"""What happens to a small transformer when one part is changed. Each run is 1500 steps, 42-105 seconds on 3 cores.

Usage: uv run python R4/ablate.py                    all runs, about 14 minutes
       uv run python R4/ablate.py full no_position   only these two
"""
import sys
import time
from pathlib import Path

import torch
from torch import nn
from torch.nn import functional as F

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from R3.corpus import batch, load  # noqa: E402

RUNS = ["full", "no_mask", "no_position", "rope", "one_head", "no_scale", "no_residual", "no_norm", "post_norm", "no_mlp"]
train, val, vocab = load()
V, T, L, H, C = len(vocab), 64, 4, 4, 96


def rotate(x):
    """RoPE: pairs of numbers of every token are turned by an angle that grows with the position."""
    t, d = x.shape[-2], x.shape[-1]
    angle = torch.arange(t)[:, None] / 10000 ** (torch.arange(0, d, 2) / d)
    a, b = x[..., ::2], x[..., 1::2]
    return torch.stack([a * angle.cos() - b * angle.sin(), a * angle.sin() + b * angle.cos()], -1).flatten(-2)


class Block(nn.Module):
    def __init__(self, run: str):
        super().__init__()
        self.run, self.heads = run, 1 if run == "one_head" else H
        self.norm1, self.norm2 = [nn.Identity() if run == "no_norm" else nn.LayerNorm(C) for _ in range(2)]
        self.qkv, self.out = nn.Linear(C, 3 * C, bias=False), nn.Linear(C, C, bias=False)
        self.mlp = nn.Sequential(nn.Linear(C, 4 * C, bias=False), nn.GELU(), nn.Linear(4 * C, C, bias=False))

    def attention(self, x):
        q, k, v = [p.view(*x.shape[:2], self.heads, -1).transpose(1, 2) for p in self.qkv(x).chunk(3, -1)]
        if self.run == "rope":
            q, k = rotate(q), rotate(k)
        scale = 1.0 if self.run == "no_scale" else None
        answer = F.scaled_dot_product_attention(q, k, v, is_causal=self.run != "no_mask", scale=scale)
        return self.out(answer.transpose(1, 2).reshape(x.shape))

    def forward(self, x):
        if self.run == "no_residual":
            return self.mlp(self.norm2(self.attention(self.norm1(x))))
        if self.run == "post_norm":
            x = self.norm1(x + self.attention(x))
            return self.norm2(x + self.mlp(x))
        x = x + self.attention(self.norm1(x))
        return x if self.run == "no_mlp" else x + self.mlp(self.norm2(x))


class GPT(nn.Module):
    def __init__(self, run: str):
        super().__init__()
        self.run = run
        self.token, self.position = nn.Embedding(V, C), nn.Embedding(T, C)
        self.blocks, self.norm = nn.ModuleList(Block(run) for _ in range(L)), nn.LayerNorm(C)
        for p in self.parameters():
            if p.dim() == 2:
                nn.init.normal_(p, std=0.02)

    def forward(self, ids):
        x = self.token(ids)
        if self.run not in ("no_position", "rope"):
            x = x + self.position.weight[: ids.shape[1]]
        for block in self.blocks:
            x = block(x)
        return self.norm(x) @ self.token.weight.T


def fit(run: str, steps: int = 1500, seed: int = 0) -> None:
    torch.manual_seed(seed)
    model, generator, started = GPT(run), torch.Generator().manual_seed(seed), time.time()
    optimizer = torch.optim.AdamW(model.parameters(), lr=1e-3)
    schedule = torch.optim.lr_scheduler.OneCycleLR(optimizer, 2e-3, steps, pct_start=0.05)
    for _ in range(steps):
        x, y = batch(train, 32, T, generator)
        optimizer.zero_grad()
        loss = F.cross_entropy(model(x).flatten(0, 1), y.flatten())
        loss.backward()
        nn.utils.clip_grad_norm_(model.parameters(), 1.0)
        optimizer.step()
        schedule.step()
    with torch.no_grad():
        x, y = val[: 700 * T].view(700, T), val[1 : 700 * T + 1].view(700, T)
        final = F.cross_entropy(model(x).flatten(0, 1), y.flatten()).item()
        ids, start = torch.tensor([vocab.encode("Германн вошел в ")]), 16
        for _ in range(70):
            probs = (model(ids[:, -T:])[0, -1] / 0.8).softmax(-1)
            ids = torch.cat([ids, torch.multinomial(probs, 1, generator=generator)[None]], 1)
    text = " ".join(vocab.decode(ids[0, start:]).split())
    print(f"{run:<12} val {final:>6.3f}  {time.time() - started:>4.0f} s   {text}", flush=True)


if __name__ == "__main__":
    for run in sys.argv[1:] or RUNS:
        fit(run)
