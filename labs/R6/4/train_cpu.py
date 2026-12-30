"""The whole fine-tuning on a processor, without Colab. Qwen3-0.6B, LoRA of rank 8, 360 requests, 2 epochs.

  uv run --group finetune python R6/4/train_cpu.py
The first start downloads 1.5 GB. Needs about 6 GB of free RAM. The adapter goes to R6/4/adapter.
"""
import argparse
import json
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from R6 import tune  # noqa: E402
from R6.repairs import LONG, SHORT, load, messages, score  # noqa: E402

parser = argparse.ArgumentParser()
parser.add_argument("--model", default=tune.NAME)
parser.add_argument("--data", default="train", help="a file from R6/data without .jsonl")
parser.add_argument("--lr", type=float, default=2e-4)
parser.add_argument("--rank", type=int, default=8)
parser.add_argument("--epochs", type=int, default=2)
parser.add_argument("--stop", type=int, default=0, help="finish after this step, 0: never")
parser.add_argument("--rows", type=int, default=0, help="use only the first rows, 0: all")
parser.add_argument("--out", default=str(Path(__file__).parent / "adapter"))
parser.add_argument("--no-base", action="store_true", help="do not measure the model before training")
parser.add_argument("--checks", action="store_true", help="measure the test every 15 steps")
args = parser.parse_args()

rows, val, test, side = load(args.data)[: args.rows or None], load("val"), load("test"), load("side")
tokenizer, model = tune.load_model(args.model)
report = {"args": vars(args)}


def cards(system):
    started = time.time()
    answers = tune.answer(model, tokenizer, [messages(r["text"], system) for r in test])
    return {**score(test, answers), "of": len(test), "seconds": round(time.time() - started, 1)}, answers


def others():
    answers = tune.answer(model, tokenizer, [[{"role": "user", "content": r["question"]}] for r in side])
    marks = [tune.side_right(r, a) for r, a in zip(side, answers)]
    kinds = {k: sum(m for m, r in zip(marks, side) if r["kind"] == k) for k in dict.fromkeys(r["kind"] for r in side)}
    return {"right": sum(marks), "of": len(side), **kinds}, answers


def measure(name, **parts):
    for part, (numbers, answers) in parts.items():
        report[f"{name} {part}"] = {**numbers, "answers": answers}
        print(name, part, numbers, "|", answers[:3], flush=True)


if not args.no_base:
    measure("before", long=cards(LONG), short=cards(SHORT), side=others())
model = tune.add_lora(model, args.rank, 2 * args.rank)
model.print_trainable_parameters()
report["history"] = tune.train(model, tokenizer, rows, val, args.lr, args.epochs, stop=args.stop,
                               on_watch=(lambda step: cards(SHORT)[0]["card"]) if args.checks else None)
model.save_pretrained(args.out)
measure("after", short=cards(SHORT), side=others())
try:
    import resource
    report["peak_gb"] = round(resource.getrusage(resource.RUSAGE_SELF).ru_maxrss / 1e6, 1)  # Linux only
    print("peak memory, GB:", report["peak_gb"])
except ImportError:
    pass
Path(args.out, "report.json").write_text(json.dumps(report, ensure_ascii=False, indent=1), encoding="utf-8")
