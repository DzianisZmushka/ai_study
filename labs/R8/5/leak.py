"""A leak of the answer: an agent learns to read the status that the human has already written. About 15 seconds.

A ticket has a text and a status. The training tickets are taken from the archive after a human has handled them.
Usage: uv run python R8/5/leak.py
"""
import torch
from torch import nn
from torch.nn import functional as F

torch.set_num_threads(1)
ACTIONS = {  # what to do with a ticket: words of its client
    "отменить": "отмените заказ передумал не надо отказ больше нужен",
    "вернуть деньги": "верните деньги возврат брак испорчен вернуть заказ",
    "записать мастера": "мастер сломалась течёт запишите ремонт горит ошибка",
    "сказать статус": "где заказ когда придёт статус долго жду",
}
FILLER = "здравствуйте срочно пожалуйста заказ кофемашина телефон вчера спасибо почему опять вы не".split()
WORDS = sorted({w for text in ACTIONS.values() for w in text.split()} | set(FILLER))
STATUS = ["новое", "отменено", "возврат", "выезд", "отвечено"]


def tickets(n: int, handled: bool, rng: torch.Generator) -> tuple[torch.Tensor, torch.Tensor]:
    """Rows: 0/1 for every word, then 0/1 for every status. handled: the status is what the human wrote at the end."""
    right = torch.randint(4, (n,), generator=rng)
    x = torch.zeros(n, len(WORDS) + len(STATUS))
    for row, action in enumerate(right.tolist()):
        own, other = (list(ACTIONS.values())[i].split() for i in (action, torch.randint(4, (1,), generator=rng).item()))
        text = [own[i] for i in torch.randperm(len(own), generator=rng)[:3]] + [other[i] for i in torch.randperm(len(other), generator=rng)[:2]]
        text += [FILLER[i] for i in torch.randint(len(FILLER), (4,), generator=rng)]
        x[row, [WORDS.index(w) for w in text]] = 1
        x[row, len(WORDS) + (action + 1 if handled else 0)] = 1
    return x, right


def train(hide_status: bool, seed: int) -> tuple[float, float]:
    """REINFORCE on tickets of the archive: a random action, reward 1 if it is right. Returns the share of right ones in the archive and on new tickets."""
    torch.manual_seed(seed)
    rng = torch.Generator().manual_seed(seed)
    (x, y), (new_x, new_y) = tickets(2000, True, rng), tickets(2000, False, rng)
    if hide_status:
        x[:, len(WORDS):] = new_x[:, len(WORDS):] = 0
    net, mean = nn.Sequential(nn.Linear(x.shape[1], 32), nn.ReLU(), nn.Linear(32, 4)), 0.25
    optimizer = torch.optim.Adam(net.parameters(), lr=0.01)
    for _ in range(300):
        pick = torch.randint(len(x), (64,))
        logp = F.log_softmax(net(x[pick]), dim=1)
        action = torch.multinomial(logp.exp(), 1)[:, 0]
        reward = (action == y[pick]).float()
        loss = -(logp[torch.arange(64), action] * (reward - mean)).mean()
        mean = 0.95 * mean + 0.05 * reward.mean().item()
        optimizer.zero_grad()
        loss.backward()
        optimizer.step()
    with torch.no_grad():
        return tuple(((net(inputs)).argmax(dim=1) == right).float().mean().item() for inputs, right in ((x, y), (new_x, new_y)))


print("10 runs each, share of right actions")
for hide in (False, True):
    archive, new = map(torch.tensor, zip(*[train(hide, seed) for seed in range(10)]))
    print(f"  status {'hidden ' if hide else 'visible'}   archive {archive.mean():.0%} ({archive.min():.0%}–{archive.max():.0%})   new tickets {new.mean():.0%} ({new.min():.0%}–{new.max():.0%})")
