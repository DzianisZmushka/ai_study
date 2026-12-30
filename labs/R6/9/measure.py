"""An adapter for the vectors of E6: the documents stay as they are, only the vector of a question is turned. About a minute.

  uv run python R6/9/measure.py            # uses your task.py
  uv run python R6/9/measure.py solution
"""
import importlib.util
import json
import sys
from pathlib import Path

import numpy as np
import torch

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[1]))
from common.llm import embed  # noqa: E402
from R6.repairs import load  # noqa: E402

name = "solution" if "solution" in sys.argv else "task"
spec = importlib.util.spec_from_file_location(name, HERE / f"{name}.py")
task = importlib.util.module_from_spec(spec)
spec.loader.exec_module(task)
torch.set_num_threads(1)
E6 = HERE.parents[1] / "E6"
PREFIX = "Instruct: Given a question of a customer, find the article that answers it\nQuery:"
SAVED = HERE / "vectors.npz"


def vectors(texts: list[str]) -> np.ndarray:
    parts = [embed(texts[i : i + 16]) for i in range(0, len(texts), 16)]
    out = np.concatenate([np.array(p, dtype=np.float32) for p in parts])
    return out / np.linalg.norm(out, axis=1, keepdims=True)


docs = json.loads((E6 / "docs.json").read_text(encoding="utf-8"))
real = json.loads((E6 / "questions.json").read_text(encoding="utf-8"))
made = load("questions")
if not SAVED.exists():
    np.savez_compressed(SAVED, docs=vectors([f"{d['title']}. {d['text']}" for d in docs]),
                        real=vectors([PREFIX + q["question"] for q in real]), made=vectors([PREFIX + q["question"] for q in made]))
saved = np.load(SAVED)
D, R, M = (torch.tensor(saved[key]) for key in ("docs", "real", "made"))
row_of = {d["id"]: i for i, d in enumerate(docs)}
right_real = [{row_of[i] for i in q["right"]} for q in real]
right_made = [{row_of[q["doc"]]} for q in made]
place = [sum(q["doc"] == made[k]["doc"] for k in range(i)) for i, q in enumerate(made)]  # 0, 1, 2, 3 inside one article
check = [i for i, p in enumerate(place) if p == 3]  # the fourth question of an article is for choosing the epoch
learn = [i for i, p in enumerate(place) if p != 3]


def quality(queries, right):
    order = (queries @ D.T).argsort(dim=-1, descending=True).tolist()
    places = [min(rows.index(r) for r in good) + 1 for rows, good in zip(order, right)]
    return sum(p == 1 for p in places), sum(p <= 3 for p in places), sum(1 / p for p in places) / len(places)


def turn(w, q):
    return torch.nn.functional.normalize(q @ w, dim=-1)


def train(with_hard: bool, seed: int, lr=1e-3, epochs=40, size=32, pull=1.0):
    """w starts as the identity matrix; pull keeps it close to the start."""
    torch.manual_seed(seed)
    one = torch.eye(D.shape[1])
    w = one.clone().requires_grad_()
    optimizer = torch.optim.Adam([w], lr=lr)
    extra = task.hard(M[learn], D, [right_made[i] for i in learn], 2)
    best = (quality(M[check], [right_made[i] for i in check])[2], 0, one)
    for epoch in range(1, epochs + 1):
        order = torch.randperm(len(learn)).tolist()
        for k in range(0, len(order), size):
            part = order[k : k + size]
            rows = [next(iter(right_made[learn[i]])) for i in part]
            if with_hard:
                own = set(rows)
                rows += [r for r in dict.fromkeys(r for i in part for r in extra[i]) if r not in own]
            loss = task.mnr_loss(M[[learn[i] for i in part]] @ w, D[rows], rows) + pull * ((w - one) ** 2).sum()
            optimizer.zero_grad()
            loss.backward()
            optimizer.step()
        mrr = quality(turn(w.detach(), M[check]), [right_made[i] for i in check])[2]
        if mrr > best[0] + 1e-6:
            best = (mrr, epoch, w.detach().clone())
    return best, w.detach()


def line(title, w):
    a, b = quality(turn(w, R), right_real), quality(turn(w, M[check]), [right_made[i] for i in check])
    print(f"{title:<34} real: first {a[0]} of {len(real)}, in three {a[1]}, MRR {a[2]:.3f}   invented: first {b[0]} of {len(check)}, MRR {b[2]:.3f}")


line("before", torch.eye(D.shape[1]))
for with_hard in (False, True):
    for seed in range(3):
        (mrr, epoch, w), last = train(with_hard, seed)
        line(f"{'hard' if with_hard else 'easy'} negatives, seed {seed}, epoch {epoch}", w)
    line("   the last epoch of this run", last)
