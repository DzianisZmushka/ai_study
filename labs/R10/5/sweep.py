"""Many runs of grok.py one after another. A run that is already in runs.jsonl is skipped, so the sweep can be stopped and continued.

Usage: uv run python R10/5/sweep.py --p 47 --dim 64 --steps 3000 --share 0.6 --seeds 0 1 2 3 4 --rules ortho adamw muon scale lean
"""
import argparse
import json
from pathlib import Path

import torch

import grok

parser = argparse.ArgumentParser()
for name, value in (("p", 47), ("dim", 64), ("steps", 4000), ("lr", 1e-3), ("decay", 1.0), ("share", 0.4)):
    parser.add_argument(f"--{name}", type=type(value), default=value)
parser.add_argument("--seeds", type=int, nargs="+", default=[0, 1, 2, 3, 4])
parser.add_argument("--rules", nargs="+", choices=grok.RULES, default=["ortho", "adamw"])
parser.add_argument("--device", default="cpu")
parser.add_argument("--threads", type=int, default=0)
args = parser.parse_args()
if args.threads:
    torch.set_num_threads(args.threads)

file = Path(__file__).parent / "runs.jsonl"
KEYS = ("p", "dim", "rule", "lr", "seed", "steps", "decay", "share")
done = set()
if file.exists():
    done = {tuple(json.loads(line).get(k, 0.4) for k in KEYS) for line in file.read_text(encoding="utf-8").splitlines()}
for seed in args.seeds:  # seed by seed: if you stop early, every rule has the same number of runs
    for rule in args.rules:
        if (args.p, args.dim, rule, args.lr, seed, args.steps, args.decay, args.share) in done:
            continue
        result = grok.run(args.p, args.dim, rule, args.lr, seed, args.steps, args.decay, args.share, device=args.device)
        with file.open("a", encoding="utf-8") as out:
            out.write(json.dumps(result) + "\n")
        first = next((s for s, _, val in result["curve"] if val >= 0.95), None)
        print(f"{rule:<6} seed {seed}: first step with 95% {first}, at the end {result['curve'][-1][2]:.1%}, {result['seconds']:.0f} s", flush=True)
