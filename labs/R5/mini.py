"""The shared parts of R5: the mini-GPT from R4.6 (the reference solution) and the corpus from R3."""
import importlib.util
import sys
from pathlib import Path

import torch

LABS = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(LABS))
from R3.corpus import batch, load  # noqa: E402, F401

spec = importlib.util.spec_from_file_location("mini_gpt", LABS / "R4" / "6" / "solution.py")
_module = importlib.util.module_from_spec(spec)
spec.loader.exec_module(_module)
GPT = _module.GPT


def weights(model) -> int:
    return sum(p.numel() for p in model.parameters())


@torch.no_grad()
def check(model, ids, length: int, rows: int = 256) -> float:
    """Mean loss on evenly spaced pieces of the held-out text: always the same pieces, so runs can be compared."""
    starts = torch.linspace(0, len(ids) - length - 1, rows).long()
    pieces = ids[starts[:, None] + torch.arange(length + 1)]
    return model(pieces[:, :-1], pieces[:, 1:])[1].item()
