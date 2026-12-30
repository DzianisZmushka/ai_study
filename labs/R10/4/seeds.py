"""How far two runs of the SAME recipe are from each other. Mini-GPT, 300 steps, every seed is a new start and a new order of data.

Usage: uv run python R10/4/seeds.py 12      12 seeds × 2 recipes, about 5 minutes; writes seeds.json
"""
import importlib.util
import json
import sys
from pathlib import Path

import torch

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[1]))
from R5.mini import GPT, batch, check, load  # noqa: E402

spec = importlib.util.spec_from_file_location("schedules", HERE.parents[1] / "R5" / "4" / "schedules.py")
schedules = importlib.util.module_from_spec(spec)
spec.loader.exec_module(schedules)

torch.set_num_threads(1)
ids, val, vocab = load()
STEPS = 300
RECIPES = {"base": {}, "warmup+cosine": {"schedule": True}}


def run(recipe: dict, seed: int) -> float:
    torch.manual_seed(seed)
    model = GPT(len(vocab), 64, 2, 4, 64)
    optimizer = torch.optim.AdamW(model.parameters(), lr=0.01, weight_decay=recipe.get("weight_decay", 0.01))
    for step in range(STEPS):
        if recipe.get("schedule"):
            optimizer.param_groups[0]["lr"] = 0.01 * schedules.factor("warmup+cosine", step * schedules.STEPS // STEPS)  # the R5.4 shape on 300 steps
        x, y = batch(ids, 32, 64)
        optimizer.zero_grad()
        model(x, y)[1].backward()
        optimizer.step()
    return check(model, val, 64)


if __name__ == "__main__":
    results = {name: [] for name in RECIPES}
    for seed in range(int(sys.argv[1])):
        for name, recipe in RECIPES.items():
            results[name].append(round(run(recipe, seed), 4))
        print(seed, {name: values[-1] for name, values in results.items()}, flush=True)
    (HERE / "seeds.json").write_text(json.dumps(results, indent=1), encoding="utf-8")
