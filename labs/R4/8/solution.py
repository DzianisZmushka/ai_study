import torch
from torch import nn
from torch.nn import functional as F


def attention(q, k, v, past=None):
    if past is not None:
        k, v = torch.cat([past[0], k], dim=2), torch.cat([past[1], v], dim=2)
    T, total = q.shape[2], k.shape[2]
    allowed = torch.ones(total, total, dtype=torch.bool).tril()[-T:]  # rows of the NEW tokens are the last ones
    return F.scaled_dot_product_attention(q, k, v, attn_mask=allowed), (k, v)


class Block(nn.Module):
    def __init__(self, dim: int, heads: int):
        super().__init__()
        self.heads = heads
        self.norm1, self.norm2 = nn.LayerNorm(dim), nn.LayerNorm(dim)
        self.qkv = nn.Linear(dim, 3 * dim, bias=False)
        self.out = nn.Linear(dim, dim, bias=False)
        self.mlp = nn.Sequential(nn.Linear(dim, 4 * dim, bias=False), nn.GELU(), nn.Linear(4 * dim, dim, bias=False))

    def forward(self, x, past):
        B, T, C = x.shape
        q, k, v = [p.view(B, T, self.heads, -1).transpose(1, 2) for p in self.qkv(self.norm1(x)).chunk(3, dim=-1)]
        answer, now = attention(q, k, v, past)
        x = x + self.out(answer.transpose(1, 2).reshape(B, T, C))
        return x + self.mlp(self.norm2(x)), now


class GPT(nn.Module):
    def __init__(self, vocab: int, length: int, layers: int, heads: int, dim: int):
        super().__init__()
        self.length = length
        self.token, self.position = nn.Embedding(vocab, dim), nn.Embedding(length, dim)
        self.blocks = nn.ModuleList(Block(dim, heads) for _ in range(layers))
        self.norm = nn.LayerNorm(dim)
        self.head = nn.Linear(dim, vocab, bias=False)
        self.head.weight = self.token.weight
        for module in self.modules():
            if isinstance(module, (nn.Linear, nn.Embedding)):
                nn.init.normal_(module.weight, std=0.02)

    def forward(self, ids, cache=None):
        old, T = cache[0][0].shape[2] if cache else 0, ids.shape[1]
        if old + T > self.length:
            raise ValueError(f"{old + T} tokens, the model has only {self.length} positions")
        x = self.token(ids) + self.position(torch.arange(old, old + T))
        new_cache = []
        for i, block in enumerate(self.blocks):
            x, now = block(x, cache[i] if cache else None)
            new_cache.append(now)
        return self.head(self.norm(x)), new_cache


def sample(logits: torch.Tensor, temperature: float = 1.0, top_k: int | None = None, generator=None) -> int:
    if temperature == 0:
        return logits.argmax().item()
    if top_k:
        logits = logits.masked_fill(logits < logits.topk(top_k).values[-1], float("-inf"))
    return torch.multinomial((logits / temperature).softmax(dim=-1), 1, generator=generator).item()


@torch.no_grad()
def generate(model: GPT, ids: list[int], count: int, cache: bool = True, temperature: float = 0.8,
             top_k: int | None = None, seed: int = 0) -> list[int]:
    ids, generator, saved = list(ids), torch.Generator().manual_seed(seed), None
    for _ in range(count):
        new = ids if saved is None else ids[-1:]
        logits, saved = model(torch.tensor([new]), saved)
        if not cache:
            saved = None
        ids.append(sample(logits[0, -1], temperature, top_k, generator))
    return ids
