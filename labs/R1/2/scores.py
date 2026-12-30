"""How dot products grow with the size of vectors. No model is needed. Usage: uv run python R1/2/scores.py"""
import numpy as np

rng = np.random.default_rng(0)
print("size   spread of the dot product   spread of the cosine   largest share after softmax: raw | divided by sqrt(size)")
for size in (4, 64, 1024):
    query, keys = rng.normal(size=(2000, 1, size)), rng.normal(size=(2000, 8, size))  # 2000 trials, 8 random keys each
    scores = (query * keys).sum(-1)
    cosine = scores / np.linalg.norm(query, axis=-1) / np.linalg.norm(keys, axis=-1)

    def largest(s):
        weights = np.exp(s - s.max(-1, keepdims=True))
        return (weights / weights.sum(-1, keepdims=True)).max(-1).mean()

    print(f"{size:>4}{scores.std():>20.1f}{cosine.std():>25.3f}{largest(scores):>30.0%} | {largest(scores / size**0.5):.0%}")
