"""Three ways to tell the model about positions, in numbers. A few seconds.

Usage: uv run python R4/4/positions.py
"""
import torch

torch.set_num_threads(1)
torch.set_printoptions(precision=2, sci_mode=False)


def causal_attention(x):
    scores = (x @ x.T / x.shape[1] ** 0.5).masked_fill(torch.ones(len(x), len(x)).triu(1).bool(), float("-inf"))
    return scores.softmax(-1) @ x


def turn(x, position, base=10000.0):
    """RoPE: numbers 0 and 1 are a pair, 2 and 3 are a pair… Pair i is turned by position / base ** (2i / d)."""
    angle = position / base ** (torch.arange(0, len(x), 2) / len(x))
    a, b = x[::2], x[1::2]
    return torch.stack([a * angle.cos() - b * angle.sin(), a * angle.sin() + b * angle.cos()], 1).flatten()


torch.manual_seed(0)
dog, bit, man = torch.randn(3, 8)
print("No positions, the answer of the last token:")
print("  dog man bit:", causal_attention(torch.stack([dog, man, bit]))[-1])
print("  man dog bit:", causal_attention(torch.stack([man, dog, bit]))[-1])

print("\nSinusoidal, d = 4: sin(p), cos(p), sin(p / 100), cos(p / 100)")
p = torch.arange(4.0)[:, None]
rate = 10000 ** (-torch.arange(0, 4, 2) / 4)
print(torch.stack([(p * rate).sin(), (p * rate).cos()], -1).flatten(1))

print("\nRoPE: q · k depends on the distance only")
q, k = torch.randn(2, 8)
for m, n in ((3, 1), (10, 8), (1002, 1000), (3, 0), (10, 7), (1, 3)):
    print(f"  q at {m:>4}, k at {n:>4}, distance {m - n:>2}: {turn(q, torch.tensor(float(m))) @ turn(k, torch.tensor(float(n))):.4f}")
print(f"  without turning: {q @ k:.4f},  length of q before {q.norm():.4f}, after {turn(q, torch.tensor(1000.0)).norm():.4f}")
print("\nTurn of a pair per token, degrees, d = 64: the first, the middle, the last pair")
for base in (1e4, 1e7):
    rates = base ** (-torch.arange(0, 64, 2) / 64) * 180 / torch.pi
    print(f"  base {base:.0e}: {rates[0]:.1f}  {rates[16]:.4f}  {rates[-1]:.6f}   full circle of the last pair: {360 / rates[-1]:,.0f} tokens")
