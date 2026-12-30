"""One training run of the paper "The Active Ingredient in Muon's Grokking" (arXiv 2607.20512), rebuilt from its text.

(a + b) mod p, a part of all pairs is for training, the rest is for checking. One-layer transformer, 4 heads.
The repository from the paper did not open on 2026-12-30, so everything marked GUESS is our choice, not the authors'.

Usage: uv run python R10/5/grok.py --p 97 --dim 128 --rule adamw --lr 0.001 --seed 0 --steps 6000 --share 0.4
Every run adds one line to runs.jsonl next to this file: the settings and the whole accuracy curve.
"""
import argparse
import json
import math
import time
from pathlib import Path

import torch
from torch import nn
from torch.nn import functional as F

RULES = ("muon", "ortho", "scale", "adamw", "lean")
A, B, C = 3.4445, -4.7750, 2.0315  # coefficients of the usual Newton-Schulz step, the same as in torch.optim.Muon


def orthogonalize(m: torch.Tensor, steps: int) -> torch.Tensor:
    """Pulls every singular value towards 1, the directions stay."""
    x = m.T if m.shape[0] > m.shape[1] else m
    x = x / (x.norm() + 1e-7)
    for _ in range(steps):
        square = x @ x.T
        x = A * x + (B * square + C * square @ square) @ x
    return x.T if m.shape[0] > m.shape[1] else x


class Hidden(torch.optim.Optimizer):
    """The rule under test for the hidden matrices: B = 0.95 B + G, O = NS(B) or B, W = W - lr * scale * O."""

    def __init__(self, params, lr, decay, ns, scaled, momentum=0.95):  # GUESS: momentum 0.95
        super().__init__(params, dict(lr=lr, decay=decay, ns=ns, scaled=scaled, momentum=momentum))

    @torch.no_grad()
    def step(self):
        for group in self.param_groups:
            for w in group["params"]:
                state = self.state[w]
                if not state:
                    state["buffer"] = torch.zeros_like(w)
                buffer = state["buffer"].mul_(group["momentum"]).add_(w.grad)
                # ns = 0 is the raw buffer, as in equation (1) and the 2×2 design of the paper. GUESS: the paper also says that
                # Newton-Schulz starts from B / |B|, so its "ns = 0" may mean the normalized buffer. See the lesson.
                move = orthogonalize(buffer, group["ns"]) if group["ns"] else buffer
                scale = math.sqrt(max(1, w.shape[0] / w.shape[1])) if group["scaled"] else 1.0
                w.mul_(1 - group["lr"] * group["decay"])
                w.add_(move, alpha=-group["lr"] * scale)


class Net(nn.Module):
    def __init__(self, p: int, dim: int, heads: int = 4):
        super().__init__()
        self.heads = heads
        self.token = nn.Embedding(p + 1, dim)
        self.position = nn.Embedding(3, dim)
        self.q, self.k, self.v, self.out = (nn.Linear(dim, dim, bias=False) for _ in range(4))
        self.up, self.down = nn.Linear(dim, 4 * dim), nn.Linear(4 * dim, dim)  # GUESS: MLP is 4 * dim, ReLU, no LayerNorm
        self.head = nn.Linear(dim, p, bias=False)
        for table in (self.token, self.position):
            nn.init.normal_(table.weight, std=dim**-0.5)

    def forward(self, ids):
        n, t = ids.shape
        x = self.token(ids) + self.position.weight
        q, k, v = (part(x).view(n, t, self.heads, -1).transpose(1, 2) for part in (self.q, self.k, self.v))
        x = x + self.out(F.scaled_dot_product_attention(q, k, v, is_causal=True).transpose(1, 2).reshape(n, t, -1))
        x = x + self.down(F.relu(self.up(x)))
        return self.head(x[:, -1])

    def hidden(self):
        return [m.weight for m in (self.q, self.k, self.v, self.out, self.up, self.down)]


def pairs(p: int, share: float, seed: int):
    a, b = torch.arange(p).repeat_interleave(p), torch.arange(p).repeat(p)
    x, y = torch.stack([a, b, torch.full_like(a, p)], dim=1), (a + b) % p
    order = torch.randperm(p * p, generator=torch.Generator().manual_seed(seed))
    cut = int(share * p * p)
    return x[order[:cut]], y[order[:cut]], x[order[cut:]], y[order[cut:]]


def run(p=97, dim=128, rule="adamw", lr=1e-3, seed=0, steps=6000, decay=1.0, share=0.4, every=25, device="cpu"):
    """decay 1.0 is a GUESS. The batch is the whole training part: this follows from the FLOPs in the paper, see the lesson.
    share 0.4 is the paper; the small CPU version of the lesson needs more, because 40% of 47 * 47 pairs is too few."""
    x, y, new_x, new_y = (t.to(device) for t in pairs(p, share, seed))
    torch.manual_seed(seed)
    net = Net(p, dim).to(device)
    adam = dict(lr=lr, betas=(0.9, 0.98), weight_decay=decay)  # GUESS: betas
    if rule == "adamw":
        optimizers = [torch.optim.AdamW(net.parameters(), **adam)]
    else:
        ids = {id(w) for w in net.hidden()}
        ns = {"muon": 5, "ortho": 5, "scale": 0, "lean": 1}[rule]
        optimizers = [torch.optim.AdamW([w for w in net.parameters() if id(w) not in ids], **adam),
                      Hidden(net.hidden(), lr, decay, ns, scaled=rule in ("muon", "scale"))]
    curve, start = [], time.perf_counter()
    for step in range(steps + 1):
        if step % every == 0:
            with torch.no_grad():
                train = (net(x).argmax(1) == y).float().mean().item()
                val = (net(new_x).argmax(1) == new_y).float().mean().item()
            curve.append((step, round(train, 4), round(val, 4)))
        loss = F.cross_entropy(net(x), y)
        for o in optimizers:
            o.zero_grad()
        loss.backward()
        for o in optimizers:
            o.step()
    return {"p": p, "dim": dim, "rule": rule, "lr": lr, "seed": seed, "steps": steps, "decay": decay, "share": share,
            "seconds": round(time.perf_counter() - start, 1), "torch": torch.__version__, "device": device, "curve": curve}


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    for name, kind, value in (("p", int, 97), ("dim", int, 128), ("rule", str, "adamw"), ("lr", float, 1e-3), ("seed", int, 0),
                              ("steps", int, 6000), ("decay", float, 1.0), ("share", float, 0.4), ("device", str, "cpu"), ("threads", int, 0)):
        parser.add_argument(f"--{name}", type=kind, default=value)
    args = vars(parser.parse_args())
    if threads := args.pop("threads"):
        torch.set_num_threads(threads)
    result = run(**args)
    with open(Path(__file__).parent / "runs.jsonl", "a", encoding="utf-8") as file:
        file.write(json.dumps(result) + "\n")
    crossed = next((s for s, _, val in result["curve"] if val >= 0.95), None)
    print({k: v for k, v in result.items() if k != "curve"}, "first step with val >= 0.95:", crossed, "last:", result["curve"][-1])
