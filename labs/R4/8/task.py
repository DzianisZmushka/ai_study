"""Generation with a KV cache. AI wrote it. Without the cache the text is good, with the cache it is different, and the
temperature behaves strangely. Fix the marked functions: attention, GPT.forward, sample. The rest is right.

The rule: with the cache the model gives the same logits as without it, only faster.

attention(q, k, v, past): q, k, v are B × heads × T × d of the NEW tokens, past is None or a pair (k, v) of the OLD ones,
  B × heads × P × d. Returns (answer B × heads × T × d, (all keys, all values) with P + T tokens). New token number i sees
  all P old tokens and the new tokens 0…i.
GPT.forward(ids, cache=None): ids are only the NEW tokens B × T, cache is None or a list with one (k, v) for a block.
  Returns (logits B × T × vocab, new cache). The first new token stands at the position P, not 0.
  More than `length` tokens together with the old ones: ValueError.
sample(logits, temperature, top_k, generator): logits of one position, a 1-D tensor. temperature 0: the number of the largest
  logit. Otherwise probabilities are softmax(logits / temperature) among the top_k largest logits (None: all),
  the token is drawn at random. Returns an int.
generate(model, ids, count, cache, temperature, top_k, seed): the list ids plus count new tokens.
"""
import torch
from torch import nn
from torch.nn import functional as F


def attention(q, k, v, past=None):  # fix me
    if past is not None:
        k, v = torch.cat([past[0], k], dim=2), torch.cat([past[1], v], dim=2)
    T, total = q.shape[2], k.shape[2]
    allowed = torch.ones(total, total, dtype=torch.bool).tril()[:T]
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

    def forward(self, ids, cache=None):  # fix me
        T = ids.shape[1]
        x = self.token(ids) + self.position(torch.arange(T))
        new_cache = []
        for i, block in enumerate(self.blocks):
            x, now = block(x, cache[i] if cache else None)
            new_cache.append(now)
        return self.head(self.norm(x)), new_cache


def sample(logits: torch.Tensor, temperature: float = 1.0, top_k: int | None = None, generator=None) -> int:  # fix me
    probs = logits.softmax(dim=-1)
    if top_k:
        smallest = probs.topk(top_k).values[-1]
        probs = probs.masked_fill(probs < smallest, 0)
    return torch.multinomial(probs / max(temperature, 1e-6), 1, generator=generator).item()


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
