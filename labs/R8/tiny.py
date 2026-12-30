"""A tiny character language model for the module R8: it learns on a CPU in seconds.

A row is prompt + answer + END, then PAD. The model predicts every next character.
"""
import torch
from torch import nn
from torch.nn import functional as F

torch.set_num_threads(1)
PAD, END = 0, 1


class Chars:
    def __init__(self, alphabet: str):
        self.alphabet = alphabet  # numbers 0 and 1 are taken by PAD and END

    def encode(self, text: str) -> list[int]:
        return [self.alphabet.index(c) + 2 for c in text]

    def decode(self, ids: list[int]) -> str:
        return "".join(self.alphabet[i - 2] for i in ids if i > 1)

    def rows(self, prompts: list[str], answers: list[str]) -> tuple[torch.Tensor, torch.Tensor]:
        """tokens and mask, both (rows, length). mask is 1 on the characters of the answer and on END."""
        full = [self.encode(p) + self.encode(a) + [END] for p, a in zip(prompts, answers)]
        length = max(map(len, full))
        tokens = torch.tensor([row + [PAD] * (length - len(row)) for row in full])
        place = torch.arange(length)
        mask = torch.stack([(place >= len(p)) & (place < len(row)) for p, row in zip(prompts, full)]).float()
        return tokens, mask


class Model(nn.Module):
    def __init__(self, vocab: int, size: int = 96):
        super().__init__()
        self.embed = nn.Embedding(vocab, 32)
        self.memory = nn.GRU(32, size, batch_first=True)
        self.head = nn.Linear(size, vocab)

    def forward(self, tokens: torch.Tensor) -> torch.Tensor:
        """Logits (rows, length, vocab): the ones at the place t are about the character t + 1."""
        return self.head(self.memory(self.embed(tokens))[0])


def token_logp(model: Model, tokens: torch.Tensor) -> torch.Tensor:
    """(rows, length): the log probability of every character. The first one has no past, 0 is written there."""
    logp = F.log_softmax(model(tokens[:, :-1]), dim=2).gather(2, tokens[:, 1:, None])[..., 0]
    return F.pad(logp, (1, 0))


def fit(model: Model, tokens: torch.Tensor, mask: torch.Tensor, steps: int, lr: float = 3e-3) -> float:
    """Ordinary supervised training on the answers. Returns the last loss."""
    optimizer = torch.optim.Adam(model.parameters(), lr=lr)
    for step in range(steps):
        pick = torch.randint(len(tokens), (64,))
        for group in optimizer.param_groups:
            group["lr"] = lr * (1 - step / steps)
        loss = -(token_logp(model, tokens[pick]) * mask[pick]).sum() / mask[pick].sum()
        optimizer.zero_grad()
        loss.backward()
        optimizer.step()
    return loss.item()


@torch.no_grad()
def sample(model: Model, chars: Chars, prompts: list[str], limit: int) -> list[str]:
    """One random answer per prompt. All the prompts must have the same length."""
    tokens = torch.tensor([chars.encode(p) for p in prompts])
    out, state = model.memory(model.embed(tokens))
    done, result = torch.zeros(len(prompts), dtype=torch.bool), []
    for _ in range(limit):
        probs = F.softmax(model.head(out[:, -1]), dim=1)
        new = torch.multinomial(probs, 1)
        result.append(torch.where(done, PAD, new[:, 0]))
        done |= new[:, 0] <= END
        if done.all():
            break
        out, state = model.memory(model.embed(new), state)
    return [chars.decode(row) for row in torch.stack(result, dim=1).tolist()]
