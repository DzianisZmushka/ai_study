"""Does the model keep the number of the subject? «The keys near the old cabinet …»: the probe reads the vector of «cabinet».

Usage: uv run python R9/2/probe.py             your task.py
       uv run python R9/2/probe.py solution    the reference
The vectors are saved to R7/weights/probe-*.pt, the second run is fast.
"""
import importlib.util
import random
import sys
from pathlib import Path

import numpy as np
import torch
from torch import nn
from torch.nn import functional as F

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[1]))
from R7.small import FOLDER, Model  # noqa: E402

spec = importlib.util.spec_from_file_location("task", HERE / f"{sys.argv[1] if len(sys.argv) > 1 else 'task'}.py")
task = importlib.util.module_from_spec(spec)
spec.loader.exec_module(task)

NOUNS = """key book car dog house student teacher doctor engine letter table window door ship plane river bridge garden picture
    farmer lawyer driver writer singer lamp phone chair bird horse tree cat boat road island machine report building computer
    camera ticket""".split()
random.seed(0)
rows = []  # subject word, is it plural, sentence
for noun in NOUNS:
    for plural in (0, 1):
        for _ in range(12):
            other = random.choice([n for n in NOUNS if n != noun]) + random.choice(["", "s"])
            text = f"The {noun}{'s' * plural} {random.choice(['near', 'behind', 'beside', 'with'])} the {random.choice(['old', 'red', 'small', 'new'])} {other}"
            rows.append((noun, plural, text))
nouns, plural = [r[0] for r in rows], np.array([r[1] for r in rows])
forms = [f"{n}{'s' * p}" for n, p, _ in rows]  # keys and key are different words
BLOCKS = [0, 3, 6, 9, 12, 15, 18, 21, 24, 27, 30]


def vectors(kind: str) -> torch.Tensor:
    """Sentences × places inside the model × 576. The vector of the last token, the subject is four words before it."""
    path = FOLDER / f"probe-{kind}.pt"
    if not path.exists():
        model = Model()
        if kind == "random":  # the same architecture and the same numbers, but shuffled inside every table
            generator = torch.Generator().manual_seed(0)
            model.w = {n: w.flatten()[torch.randperm(w.numel(), generator=generator)].view(w.shape) for n, w in model.w.items()}
        result = [torch.stack([v[-1] for v in model.run(model.tokenizer.encode(text).ids, inside=True)[1]])[BLOCKS] for *_, text in rows]
        torch.save(torch.stack(result), path)
    return torch.load(path)


def accuracy(x: np.ndarray, y: np.ndarray, parts, hidden: int = 0) -> float:
    train, test = parts
    scale = task.scaler(x[train])
    a, b = [torch.tensor(scale(x[p]), dtype=torch.float32) for p in (train, test)]
    torch.manual_seed(0)
    probe = nn.Linear(576, 2) if not hidden else nn.Sequential(nn.Linear(576, hidden), nn.ReLU(), nn.Linear(hidden, 2))
    optimizer = torch.optim.Adam(probe.parameters(), lr=1e-3, weight_decay=1e-3)
    for _ in range(300):
        optimizer.zero_grad()
        F.cross_entropy(probe(a), torch.tensor(y[train])).backward()
        optimizer.step()
    return (probe(b).argmax(1).numpy() == y[test]).mean()


if __name__ == "__main__":
    print(f"{len(rows)} sentences, {len(set(nouns))} nouns, for example: {rows[0][2]!r}, {rows[15][2]!r}")
    order = np.random.default_rng(0).permutation(len(rows))
    by_row = (np.sort(order[len(rows) // 4 :]), np.sort(order[: len(rows) // 4]))
    print("\nthe number of the subject, accuracy on test; three splits by nouns, mean (min-max)")
    print(f"{'after block':<12}{'rows mixed':>12}{'control':>9}{'by nouns':>20}{'random weights: mixed':>24}{'by nouns':>10}")
    real, noise = vectors("real").numpy(), vectors("random").numpy()
    control = task.control_labels(forms, 0)
    splits = [task.split(nouns, 0.25, s) for s in range(3)]
    for i, block in enumerate(BLOCKS):
        honest = [accuracy(real[:, i], plural, s) for s in splits]
        fake = [accuracy(noise[:, i], plural, s) for s in splits]
        print(f"{block:<12}{accuracy(real[:, i], plural, by_row):>12.0%}{accuracy(real[:, i], control, by_row):>9.0%}"
              f"{f'{np.mean(honest):.0%} ({min(honest):.0%}-{max(honest):.0%})':>20}"
              f"{accuracy(noise[:, i], plural, by_row):>24.0%}{np.mean(fake):>10.0%}", flush=True)
    middle = BLOCKS.index(15)
    print("\nblock 15, rows mixed: the size of the probe")
    for hidden in (0, 32, 512):
        a, b = accuracy(real[:, middle], plural, by_row, hidden), accuracy(real[:, middle], control, by_row, hidden)
        print(f"  hidden {hidden:<4} real {a:.0%}  control {b:.0%}  selectivity {task.report(a, b, 0.5)['selectivity']:.0%}")

    print("\ndoes the model USE it? move the vector of the last token to the other number: one → many, many → one")
    model = Model()
    train, test = splits[0]
    are, is_ = [model.tokenizer.encode(w).ids[0] for w in (" are", " is")]
    chosen = [i for i in test if plural[i] == 0][::6] + [i for i in test if plural[i] == 1][::6]
    print(f"{len(chosen)} sentences with new nouns; in how many «is» turned into «are» or back")
    print(f"{'before block':<14}{'direction':>10}{'vector':>8}{'push × 1':>10}{'push × 3':>10}{'random × 3':>12}")
    for block in (15, 24, 27):
        x = torch.tensor(real[:, BLOCKS.index(block)])
        way = x[train][plural[train] == 1].mean(0) - x[train][plural[train] == 0].mean(0)
        other = torch.randn(576, generator=torch.Generator().manual_seed(0))
        other *= way.norm() / other.norm()
        turned = []
        for vector in (way, way * 3, other * 3):
            ends = [(i, model.run(model.tokenizer.encode(rows[i][2]).ids, push={block: vector if plural[i] == 0 else -vector})[-1]) for i in chosen]
            turned.append(sum((z[are] > z[is_]).item() != bool(plural[i]) for i, z in ends))
        print(f"{block:<14}{way.norm():>10.1f}{x.norm(dim=1).mean():>8.0f}{turned[0]:>10}{turned[1]:>10}{turned[2]:>12}", flush=True)
