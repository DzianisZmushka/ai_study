import random

import torch
from torch import nn
from torch.nn import functional as F

STEPS = 40


def build(seed: int = 0):
    torch.manual_seed(seed)
    model = nn.Sequential(nn.Linear(8, 32), nn.ReLU(), nn.Dropout(0.2), nn.Linear(32, 4))
    optimizer = torch.optim.AdamW(model.parameters(), lr=0.01)
    schedule = torch.optim.lr_scheduler.LambdaLR(optimizer, lambda step: min(1.0, (step + 1) / 10) * (1 - step / STEPS))
    return {"model": model, "optimizer": optimizer, "schedule": schedule, "step": 0, "data": random.Random(seed)}


def train(state, until: int) -> None:
    model, optimizer, schedule, data = state["model"], state["optimizer"], state["schedule"], state["data"]
    model.train()
    while state["step"] < until:
        rows = data.sample(range(256), 16)
        x = torch.sin(torch.tensor(rows, dtype=torch.float32)[:, None] * torch.arange(1, 9))
        y = torch.tensor([r % 4 for r in rows])
        optimizer.zero_grad()
        F.cross_entropy(model(x), y).backward()
        optimizer.step()
        schedule.step()
        state["step"] += 1


def save(state, path) -> None:
    torch.save({
        "model": state["model"].state_dict(),
        "optimizer": state["optimizer"].state_dict(),
        "schedule": state["schedule"].state_dict(),
        "step": state["step"],
        "data": state["data"].getstate(),
        "torch_rng": torch.get_rng_state(),  # dropout draws from it
    }, path)


def load(path, seed: int = 0):
    saved = torch.load(path, weights_only=False)
    state = build(seed)
    state["model"].load_state_dict(saved["model"])
    state["optimizer"].load_state_dict(saved["optimizer"])
    state["schedule"].load_state_dict(saved["schedule"])
    state["step"] = saved["step"]
    state["data"].setstate(saved["data"])
    torch.set_rng_state(saved["torch_rng"])
    return state
