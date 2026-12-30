"""GRPO on sums of two digits: a tiny model, your checker, your loss. About 20 seconds per run.

Usage: uv run python R8/4/train.py                     your task.py
       uv run python R8/4/train.py solution            the reference
       uv run python R8/4/train.py loose 0 1 2         the reference with a checker that looks for the number inside the answer; seeds 0, 1, 2
       uv run python R8/4/train.py batch 0             the reference with one mean for the whole batch instead of a mean for each question
"""
import importlib.util
import random
import sys
from pathlib import Path

import torch

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[1]))
from R8.tiny import Chars, Model, fit, sample, token_logp  # noqa: E402

CHARS = Chars("0123456789+= ")
SUMS = {f"{a}+{b}=": a + b for a in range(10) for b in range(10)}
PROMPTS = list(SUMS)
LIMIT, QUESTIONS, GROUP, STEPS = 12, 16, 8, 300


def load(name: str):
    spec = importlib.util.spec_from_file_location("task", HERE / f"{'task' if name == 'task' else 'solution'}.py")
    task = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(task)
    if name == "loose":
        task.check = lambda answer, right: float(str(right) in answer)
    if name == "batch":
        task.advantages = lambda rewards: (rewards - rewards.mean()) / rewards.std().clamp(min=1e-6)
    return task


def base_model(seed: int) -> Model:
    """It has seen examples of a poor quality: a half is right, a third is wrong, the rest is a list of several numbers."""
    torch.manual_seed(seed)
    rng = random.Random(seed)
    prompts = [rng.choice(PROMPTS) for _ in range(6000)]
    answers = []
    for p in prompts:
        kind, near = rng.random(), max(0, SUMS[p] + rng.choice((-2, -1, 1, 2)))
        answers.append(str(SUMS[p]) if kind < 0.5 else str(near) if kind < 0.85 else f"{near} {SUMS[p]}")
    model = Model(vocab=len(CHARS.alphabet) + 2)
    fit(model, *CHARS.rows(prompts, answers), steps=800)
    return model


def exam(model: Model, check) -> tuple[float, float, float, list[str]]:
    """Every sum 5 times: what the checker pays, what is really right, the length."""
    answers = sample(model, CHARS, PROMPTS * 5, LIMIT)
    n = len(answers)
    paid = sum(check(a, SUMS[p]) for p, a in zip(PROMPTS * 5, answers)) / n
    right = sum(a == str(SUMS[p]) for p, a in zip(PROMPTS * 5, answers)) / n
    return paid, right, sum(map(len, answers)) / n, [p + a for p, a in list(zip(PROMPTS, answers))[37:100:12]]


def train(task, seed: int) -> list:
    model, shown = base_model(seed), []
    optimizer = torch.optim.Adam(model.parameters(), lr=1e-3)
    for step in range(STEPS + 1):
        if step in (0, 50, 100, STEPS):
            shown.append((step, *exam(model, task.check)))
        prompts = [p for p in random.sample(PROMPTS, QUESTIONS) for _ in range(GROUP)]
        answers = sample(model, CHARS, prompts, LIMIT)
        rewards = torch.tensor([task.check(a, SUMS[p]) for p, a in zip(prompts, answers)]).view(QUESTIONS, GROUP)
        tokens, mask = CHARS.rows(prompts, answers)
        new = token_logp(model, tokens)
        # one update per batch, so the old model is the new one before the step
        loss = task.grpo_loss(new, new.detach(), mask, task.advantages(rewards).flatten())
        optimizer.zero_grad()
        loss.backward()
        optimizer.step()
    return shown


if __name__ == "__main__":
    name = sys.argv[1] if len(sys.argv) > 1 else "task"
    for seed in map(int, sys.argv[2:] or "0"):
        random.seed(seed)
        print(f"{name}, seed {seed}")
        for step, paid, right, length, examples in train(load(name), seed):
            print(f"  step {step:>3}   the checker pays {paid:>4.0%}   really right {right:>4.0%}   length {length:>4.1f}   {'   '.join(examples)}")
