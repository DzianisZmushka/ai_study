"""Look inside SmolLM2-135M: the logit lens, the heads, and what breaks without some of them.

Usage: uv run python R9/1/look.py             your task.py
       uv run python R9/1/look.py solution    the reference
"""
import importlib.util
import random
import sys
from pathlib import Path

import torch
from torch.nn import functional as F

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[1]))
from R7.small import Model  # noqa: E402

spec = importlib.util.spec_from_file_location("task", HERE / f"{sys.argv[1] if len(sys.argv) > 1 else 'task'}.py")
task = importlib.util.module_from_spec(spec)
spec.loader.exec_module(task)

model = Model()
table, norm = model.w["embed_tokens.weight"], lambda x: model.norm(x, "norm.weight")
encode, show = lambda text: model.tokenizer.encode(text).ids, lambda i: model.tokenizer.decode([i])

PROMPTS = [("The Eiffel Tower is in the city of", " Paris"), ("The opposite of hot is", " cold"), ("Water freezes at 32 degrees", " Fahrenheit"),
           ("def add(a, b):\n    return a", " +"), ("My name is Anna. Hello, my name is", " Anna"),
           ("The keys to the old cabinet", " are"), ("One, two, three, four,", " five")]
print("the logit lens: after which block the answer takes the first place and keeps it")
for text, answer in PROMPTS:
    logits, vectors, _ = model.run(encode(text), inside=True)
    token = encode(answer)[0]
    probabilities = task.lens(vectors, norm, table)
    ranks = [task.rank(p, token) for p in probabilities]
    print(f"\n{text!r} → {answer!r}, the last p = {probabilities[-1][token]:.2f}, settled after block {task.settled(ranks)}")
    print("   ", "  ".join(f"{i}:{show(probabilities[i].argmax().item())!r}({ranks[i]})" for i in (0, 5, 10, 15, 18, 20, 22, 24, 26, 27, 28, 29, 30)))

random.seed(0)
half = random.sample(range(1000, 40000), 50)
ids = half * 2  # random tokens, then the same again: only copying from the context helps here
_, _, looks = model.run(ids, inside=True)
scores = {(i, h): s for i, look in enumerate(looks) for h, s in enumerate(task.induction(look, ids))}
best = sorted(scores, key=scores.get, reverse=True)
print("\ninduction heads, block.head score:", ", ".join(f"{i}.{h} {scores[i, h]:.2f}" for i, h in best[:8]), "| median", f"{scores[best[135]]:.3f}")
previous = {(i, h): look[h].diagonal(-1).mean().item() for i, look in enumerate(looks) for h in range(9)}
print("previous-token heads:", ", ".join(f"{i}.{h} {previous[i, h]:.2f}" for i, h in sorted(previous, key=previous.get, reverse=True)[:5]))
sink = [look[:, 10:, 0].mean().item() for look in looks]
print("share of attention on the very first token, by blocks:", " ".join(f"{s:.2f}" for s in sink))


def copy_loss(off: set) -> tuple[float, float]:
    """The loss on the first fifty tokens (nothing to copy) and on the second fifty."""
    logits = model.run(ids, off=off)
    each = F.cross_entropy(logits[:-1], torch.tensor(ids[1:]), reduction="none")
    return each[:49].mean().item(), each[50:].mean().item()


text = encode("The museum opens at nine in the morning. Visitors can leave their bags in the hall on the first floor, and the guided "
              "tour starts every hour near the main entrance. Children under seven do not need a ticket.")
usual = lambda off: F.cross_entropy(model.run(text, off=off)[:-1], torch.tensor(text[1:])).item()  # noqa: E731
rest = [h for h in scores if scores[h] < 0.05]
print(f"\n{'heads switched off':<26}{'first half':>12}{'second half':>13}{'usual text':>12}")
for label, off in [("none", set())] + [(f"{n} best induction", set(best[:n])) for n in (3, 10, 20)] + \
        [(f"{n} random others, #{k}", set(random.sample(rest, n))) for n in (10, 20) for k in (1, 2, 3)]:
    first, second = copy_loss(off)
    print(f"{label:<26}{first:>12.2f}{second:>13.2f}{usual(off):>12.2f}", flush=True)
