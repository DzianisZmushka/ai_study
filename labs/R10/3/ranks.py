"""LoRA of different ranks on a mini-GPT, for one claim of the paper: a very small rank is enough.

1. A mini-GPT (2 layers, 96 numbers for a token) learns the prose by Pushkin. The weights are kept in base.pt.
2. The model is adapted to two texts:
   near   prose by Gogol, the same language, the same century;
   far    Gogol again, but every letter is replaced by another one: for the model this is a new language.
3. For every text: LoRA of each rank on all Linear layers (alpha 8 for every rank), and full training.
   Every method tries the same learning rates; the rate is chosen on 70-85% of the text, the loss is reported on the last 15%.

Usage: uv run python R10/3/ranks.py --seeds 1 --ranks 1 4        a short version, about 6 minutes
       uv run python R10/3/ranks.py --seeds 2                    as in the lesson, about 10 minutes
"""
import argparse
import copy
import importlib.util
import json
import sys
import time
from pathlib import Path

import torch
from torch import nn

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[1]))
from R5.mini import GPT, batch, check, load, weights  # noqa: E402

spec = importlib.util.spec_from_file_location("lora", HERE / "solution.py")
lora = importlib.util.module_from_spec(spec)
spec.loader.exec_module(lora)

T, B, STEPS, ALPHA = 64, 32, 200, 8  # alpha does not change with the rank, as in the paper


def learn(model, ids, steps, lr, seed):
    torch.manual_seed(seed)
    optimizer = torch.optim.AdamW([w for w in model.parameters() if w.requires_grad], lr=lr)
    schedule = torch.optim.lr_scheduler.OneCycleLR(optimizer, lr, total_steps=steps, pct_start=0.1)
    for _ in range(steps):
        x, y = batch(ids, B, T)
        optimizer.zero_grad()
        model(x, y)[1].backward()
        optimizer.step()
        schedule.step()


def base(ids, vocab):
    model = GPT(len(vocab), T, 2, 4, 96)
    file = HERE / "base.pt"
    if not file.exists():
        torch.manual_seed(0)
        model = GPT(len(vocab), T, 2, 4, 96)
        start = time.perf_counter()
        learn(model, ids, 2000, 0.005, 0)
        print(f"base model: {weights(model)} weights, {time.perf_counter() - start:.0f} s")
        torch.save(model.state_dict(), file)
    model.load_state_dict(torch.load(file, weights_only=True))
    return model


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--seeds", type=int, default=1)
    parser.add_argument("--ranks", type=int, nargs="+", default=[1, 4, 16])
    parser.add_argument("--rates", type=float, nargs="+", default=[0.001, 0.003, 0.01], help="learning rates to try for every method")
    args = parser.parse_args()
    torch.set_num_threads(1)
    pushkin, pushkin_val, vocab = load()
    model = base(pushkin, vocab)
    text = torch.tensor(vocab.encode((HERE / "gogol.txt").read_text(encoding="utf-8")))
    letters = torch.tensor([i for i, c in enumerate(vocab.chars) if c.isalpha()])
    mixed = torch.arange(len(vocab))
    mixed[letters] = letters[torch.randperm(len(letters), generator=torch.Generator().manual_seed(1))]
    print(f"Pushkin, held out: {check(model, pushkin_val, T):.3f}")
    for name, ids in (("near", text), ("far", mixed[text])):
        cut = len(ids) * 85 // 100
        # The rate is chosen on a separate piece (70-85% of the text), the result is taken from the last 15%.
        train, choose, final = ids[: len(ids) * 70 // 100], ids[len(ids) * 70 // 100 : cut], ids[cut:]
        print(f"\n{name}: {len(train)} tokens for training; loss before adapting {check(model, final, T):.3f}")
        for rank in [*args.ranks, "full"]:
            def one(lr, seed):
                net = copy.deepcopy(model)
                if rank != "full":
                    torch.manual_seed(100 + seed)
                    lora.add_lora(net, rank, alpha=ALPHA)
                learn(net, train, STEPS, lr, seed)
                return net, check(net, choose, T), check(net, final, T)

            # every method gets the same budget: all rates with seed 0, the best rate is then repeated with other seeds
            tries = {lr: one(lr, 0) for lr in args.rates}
            lr = min(tries, key=lambda r: tries[r][1])
            net, _, first = tries[lr]
            finals = [first] + [one(lr, seed)[2] for seed in range(1, args.seeds)]
            trained = sum(w.numel() for w in net.parameters() if w.requires_grad)
            print(f"  rank {rank!s:<5} trained {trained:>7} ({trained / weights(model):6.1%})  best lr {lr:<6} "
                  f"loss {sum(finals) / len(finals):.3f}  " + " ".join(f"{v:.3f}" for v in finals)
                  + "   seed 0 at every lr: " + " ".join(f"{t[2]:.3f}" for t in tries.values()), flush=True)
