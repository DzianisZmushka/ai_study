"""Train the mini-GPT from R4.6 on the prose by Pushkin, on the CPU. About 10 minutes on 3 cores. Saves out/mini_gpt.pt (out/mine.pt for your model).

Usage: uv run python R4/7/train.py              the model from R4/6/solution.py, 3000 steps
       uv run python R4/7/train.py mine 500     your R4/6/task.py, 500 steps (100 at least)
"""
import importlib.util
import sys
import time
from pathlib import Path

import torch
from torch.nn import functional as F

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[1]))
from R3.corpus import batch, load  # noqa: E402

file = HERE.parent / "6" / ("task.py" if "mine" in sys.argv else "solution.py")
spec = importlib.util.spec_from_file_location("gpt", file)
gpt = importlib.util.module_from_spec(spec)
spec.loader.exec_module(gpt)

STEPS = next((int(a) for a in sys.argv[1:] if a.isdigit()), 3000)
train, val, vocab = load()
SIZES = dict(vocab=len(vocab), length=128, layers=4, heads=4, dim=128)
torch.manual_seed(0)
model = gpt.GPT(**SIZES)
optimizer = torch.optim.AdamW(model.parameters(), lr=1e-3)
# the step grows during the first 5% and then goes down to zero, see R5.4
schedule = torch.optim.lr_scheduler.OneCycleLR(optimizer, 2e-3, STEPS, pct_start=0.05)


@torch.no_grad()
def measure(ids: torch.Tensor) -> float:
    """The whole val (or the same number of tokens of train) in pieces of 128, the same pieces every time."""
    rows = ids[: 128 * 380 + 1]
    return sum(model(x, y)[1].item() for x, y in zip(rows[:-1].view(20, 19, 128), rows[1:].view(20, 19, 128))) / 20


@torch.no_grad()
def write(start: str, count: int = 160, temperature: float = 0.8) -> str:
    ids = torch.tensor([vocab.encode(start)])
    generator = torch.Generator().manual_seed(0)
    for _ in range(count):
        logits = model(ids[:, -model.length :])[0][0, -1]
        ids = torch.cat([ids, torch.multinomial(F.softmax(logits / temperature, -1), 1, generator=generator)[None]], dim=1)
    return " ".join(vocab.decode(ids[0]).split())


if __name__ == "__main__":
    print(f"weights {sum(p.numel() for p in model.parameters())}, threads {torch.get_num_threads()}")
    generator, started = torch.Generator().manual_seed(0), time.time()
    show = {0, 100, 300, 1000, STEPS} | set(range(0, STEPS, 500))
    for step in range(STEPS + 1):
        if step in show:
            seconds = time.time() - started
            print(f"\nstep {step:>5}  {seconds:>5.0f} s  train {measure(train):.3f}  val {measure(val):.3f}", flush=True)
            if step in (0, 100, 300, 1000, STEPS):
                print("  ", write("Герман"), flush=True)
        if step == STEPS:
            break
        x, y = batch(train, 32, 128, generator)
        optimizer.zero_grad()
        model(x, y)[1].backward()
        torch.nn.utils.clip_grad_norm_(model.parameters(), 1.0)
        optimizer.step()
        schedule.step()
    # a short run of your own model must not overwrite the weights that R4.8 needs
    result = HERE / "out" / ("mine.pt" if "mine" in sys.argv else "mini_gpt.pt")
    torch.save({"sizes": SIZES, "weights": model.state_dict()}, result)
    print("\nsaved", result)
