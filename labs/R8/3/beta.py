"""DPO on a tiny model: how beta decides between the preference and the language. Two or three minutes per seed.

Usage: uv run python R8/3/beta.py [seeds, for example 0 1 2]
"""
import copy
import random
import sys
from pathlib import Path

import torch
from torch.nn import functional as F

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from R8.tiny import Chars, Model, fit, sample, token_logp  # noqa: E402

TOPICS = {"отмена": ["заказ отменен.", "отменили ваш заказ."], "возврат": ["деньги вернем за три дня.", "возврат оформлен."],
          "статус": ["заказ уже в пути.", "заказ на складе."], "мастер": ["мастер придет завтра.", "записали вас на завтра."]}
STARTS = ["", "добрый день! ", "к сожалению, "]
ENDS = ["", " спасибо.", " чем еще помочь?"]
VALID = {f"{t:<8}>": {s + c + e for s in STARTS for c in core for e in ENDS} for t, core in TOPICS.items()}
PROMPTS = list(VALID)
CHARS = Chars("абвгдежзийклмнопрстуфхцчшщъыьэюя ,.!?>")


def score(answer: str) -> int:
    """What the labeler likes. The model never sees this rule, only which answer of two is better."""
    return answer.endswith("чем еще помочь?") - answer.startswith("к сожалению")


def base_model(seed: int) -> Model:
    torch.manual_seed(seed)
    rng = random.Random(seed)
    prompts = [rng.choice(PROMPTS) for _ in range(4000)]
    model = Model(vocab=len(CHARS.alphabet) + 2)
    fit(model, *CHARS.rows(prompts, [rng.choice(sorted(VALID[p])) for p in prompts]), steps=600)
    return model


def pairs(model: Model, count: int) -> list[tuple[str, str, str]]:
    """Two answers of the model itself to one prompt, the better one goes first. Ties are thrown away."""
    result = []
    while len(result) < count:
        prompts = random.choices(PROMPTS, k=count)
        for p, a, b in zip(prompts, sample(model, CHARS, prompts, 60), sample(model, CHARS, prompts, 60)):
            if score(a) != score(b):
                result.append((p, a, b) if score(a) > score(b) else (p, b, a))
    return result[:count]


def dpo(base: Model, data: list, beta: float, steps: int = 200) -> tuple[Model, list]:
    model, optimizer, history = copy.deepcopy(base), None, []
    optimizer = torch.optim.Adam(model.parameters(), lr=1e-3)
    prompts, good, bad = zip(*data)
    tokens, mask = CHARS.rows(prompts * 2, good + bad)
    with torch.no_grad():
        ref = (token_logp(base, tokens) * mask).sum(dim=1)
    half = len(data)
    for step in range(steps):
        pick = torch.randint(half, (64,))
        rows = torch.cat([pick, pick + half])
        change = (token_logp(model, tokens[rows]) * mask[rows]).sum(dim=1) - ref[rows]
        up, down = change.chunk(2)
        loss = -F.logsigmoid(beta * (up - down)).mean()
        optimizer.zero_grad()
        loss.backward()
        optimizer.step()
        history.append((up.mean().item(), down.mean().item()))
    return model, history


def look(model: Model, base: Model) -> list[float]:
    prompts = PROMPTS * 100
    answers = sample(model, CHARS, prompts, 60)
    tokens, mask = CHARS.rows(prompts, answers)
    with torch.no_grad():
        drift = ((token_logp(model, tokens) - token_logp(base, tokens)) * mask).sum(dim=1).mean().item()
    n = len(answers)
    return [sum(a.endswith("чем еще помочь?") for a in answers) / n, sum(a.startswith("к сожалению") for a in answers) / n,
            sum(a in VALID[p] for p, a in zip(prompts, answers)) / n, len({a for a in answers}), drift]


if __name__ == "__main__":
    table: dict = {}
    for seed in map(int, sys.argv[1:] or "012"):
        base = base_model(seed)
        random.seed(seed)
        data = pairs(base, 400)
        table.setdefault("before", []).append(look(base, base) + [0, 0])
        for beta in (0.02, 0.1, 0.5, 2, 10):
            model, history = dpo(base, data, beta)
            last = history[-20:]
            table.setdefault(beta, []).append(look(model, base) + [sum(h[i] for h in last) / 20 for i in (0, 1)])
            if seed == 0:
                print(f"beta {beta}:", " | ".join(sample(model, CHARS, PROMPTS, 60)))
    print(f"\n{'beta':<8}{'offers help':>12}{'regrets':>9}{'valid text':>12}{'different':>11}{'drift':>8}{'logp good':>11}{'logp bad':>10}   valid text by seeds")
    for beta, rows in table.items():
        m = [sum(column) / len(rows) for column in zip(*rows)]
        print(f"{beta:<8}{m[0]:>12.0%}{m[1]:>9.0%}{m[2]:>12.0%}{m[3]:>11.0f}{m[4]:>8.2f}{m[5]:>11.1f}{m[6]:>10.1f}   " + " ".join(f"{r[2]:.0%}" for r in rows))
