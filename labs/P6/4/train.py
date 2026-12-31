"""One experiment of P6.4 on a processor: LoRA for Qwen3-0.6B, then the exam. Stop it with Ctrl+C and start the same line again: it goes on.

  uv run --group finetune python P6/4/train.py v1 --data simple              # 384 rows, 48 steps
  uv run --group finetune python P6/4/train.py v2 --data train
  uv run --group finetune python P6/4/train.py v3 --data train --epochs 2
  uv run --group finetune python P6/4/train.py v4 --data ../out/big --rows 1600             # rows of P6/2/generate.py big=1600
  uv run --group finetune python P6/4/train.py v5 --data ../out/big --rows 1600 --epochs 2
  uv run --group finetune python P6/4/train.py v6 --data ../out/train        # your own rows: P6/2/task.py save
  uv run --group finetune python P6/4/train.py base --side-only              # other skills of the model before training

The adapter and report.json go to P6/out/<name>, the answers to P6/out/runs/<name>-short.json. Needs about 7 GB of free RAM.
"""
import argparse
import json
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
import torch  # noqa: E402

from P6.parts import OUT, load, messages, score  # noqa: E402
from P6.run import file_of  # noqa: E402
from R6 import tune  # noqa: E402
from R6.repairs import load as load_r6  # noqa: E402

parser = argparse.ArgumentParser()
parser.add_argument("name")
parser.add_argument("--data", default="train", help="a file from P6/data without .jsonl")
parser.add_argument("--rows", type=int, default=384)
parser.add_argument("--epochs", type=int, default=1)
parser.add_argument("--lr", type=float, default=2e-4)
parser.add_argument("--rank", type=int, default=8)
parser.add_argument("--seed", type=int, default=0)
parser.add_argument("--model", default=tune.NAME)
parser.add_argument("--side-only", action="store_true")
args = parser.parse_args()
SIZE, WATCH = 8, 12
folder = OUT / args.name
folder.mkdir(parents=True, exist_ok=True)
state_file, report_file = folder / "state.pt", folder / "report.json"
report = {"args": vars(args), "history": []}
tokenizer, model = tune.load_model(args.model)


def encode(row: dict) -> tuple[list[int], list[int]]:
    """The prompt is closed for the loss, the card and <|im_end|> are open (R6.2). The same function builds prompts for the exam."""
    prompt = tokenizer(tune.prompt_text(tokenizer, messages(row["text"])), add_special_tokens=False).input_ids
    answer = tokenizer(row["card"] + "<|im_end|>", add_special_tokens=False).input_ids
    return prompt + answer, [tune.IGNORE] * len(prompt) + answer


def side() -> None:
    """30 simple questions of R6.6 with a normal prompt: did the model forget its other skills?"""
    rows = load_r6("side")
    answers = tune.answer(model, tokenizer, [[{"role": "user", "content": r["question"]}] for r in rows])
    marks = [tune.side_right(r, a) for r, a in zip(rows, answers)]
    report["side"] = {"right": sum(marks), "of": len(rows), "marks": marks, "answers": answers}
    print("other skills:", sum(marks), "of", len(rows), flush=True)


def train() -> None:
    pairs = [encode(r) for r in load(args.data)[: args.rows]]
    checks = [encode(r) for r in load("dev")]  # dev is written by hand: the curve is honest, not a memory of templates
    ids, labels = pairs[0]
    print("open for the loss:", repr(tokenizer.decode([i for i, y in zip(ids, labels) if y != tune.IGNORE])))
    weights = [p for p in model.parameters() if p.requires_grad]
    optimizer = torch.optim.AdamW(weights, lr=args.lr, weight_decay=0.01)
    steps, history, spent = args.epochs * (len(pairs) // SIZE), report["history"], 0.0
    if state_file.exists():
        state = torch.load(state_file)
        if state["args"] != vars(args):
            sys.exit(f"{folder} was started with other settings: {state['args']}. Repeat them or choose another name")
        model.load_state_dict(state["lora"], strict=False)
        optimizer.load_state_dict(state["optimizer"])
        history += state["history"]
        spent = history[-1]["seconds"]
        print("going on from step", len(history))
    order = []
    for epoch in range(args.epochs):  # the order depends only on the seed: a restart sees the same batches
        order += torch.randperm(len(pairs), generator=torch.Generator().manual_seed(args.seed + epoch)).tolist()[: len(pairs) // SIZE * SIZE]
    started = time.time() - spent
    for step in range(len(history) + 1, steps + 1):
        for group in optimizer.param_groups:
            group["lr"] = args.lr * min(step / 5, 1 - (step - 1) / steps)  # 5 steps of warmup, then a line down to zero
        rows = [pairs[i] for i in order[(step - 1) * SIZE : step * SIZE]]
        loss = tune.loss_of(model, tune.pad(rows, tokenizer.pad_token_id))
        optimizer.zero_grad()
        loss.backward()
        norm = torch.nn.utils.clip_grad_norm_(weights, 1.0).item()
        optimizer.step()
        line = {"step": step, "loss": round(loss.item(), 4), "norm": round(norm, 2)}
        if step % WATCH == 0 or step in (1, steps):
            line["dev"] = round(tune.val_loss(model, checks, tokenizer.pad_token_id), 4)
        history.append(line | {"seconds": round(time.time() - started)})
        print(history[-1], flush=True)
        if step % WATCH == 0 or step == steps:  # the last one is for a stop during the exam
            lora = {name: p.detach().clone() for name, p in model.named_parameters() if p.requires_grad}
            torch.save({"args": vars(args), "lora": lora, "optimizer": optimizer.state_dict(), "history": history}, folder / "state.tmp")
            (folder / "state.tmp").replace(state_file)  # a stop in the middle of writing does not spoil the old state


if not args.side_only:
    torch.manual_seed(args.seed)  # the first values of A
    model = tune.add_lora(model, args.rank, 2 * args.rank)
    model.print_trainable_parameters()
    if report_file.exists():
        sys.exit(f"{folder} is already trained: choose another name or delete the folder")
    train()
    model.save_pretrained(folder)
    model.eval()
    exam = load("dev") + load("test")
    begun = time.time()
    answers = tune.answer(model, tokenizer, [messages(r["text"]) for r in exam], limit=40)
    run = {"name": args.name, "how": "short", "answers": {r["text"]: a for r, a in zip(exam, answers)}, "seconds": {}}
    file_of(args.name, "short").parent.mkdir(exist_ok=True)
    file_of(args.name, "short").write_text(json.dumps(run, ensure_ascii=False, indent=1), encoding="utf-8")
    dev = load("dev")
    print("dev:", score(dev, answers[: len(dev)]), "of", len(dev), "| exam took", round(time.time() - begun), "s", flush=True)
side()
try:
    import resource
    report["peak_gb"] = round(resource.getrusage(resource.RUSAGE_SELF).ru_maxrss / 1e6, 1)  # Linux only
    print("peak memory, GB:", report["peak_gb"])
except ImportError:
    pass
report_file.write_text(json.dumps(report, ensure_ascii=False, indent=1), encoding="utf-8")
state_file.unlink(missing_ok=True)
