"""Train your BPE on the prose by Pushkin and compare it with the tokenizer of the course model. About a minute.

Usage: uv run python R3/4/show.py            your task.py
       uv run python R3/4/show.py solution   the reference
The tokenizer of the course model is downloaded once, about 13 MB.
"""
import importlib.util
import json
import sys
import time
from pathlib import Path

from tokenizers import Tokenizer

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[1]))
from R3.corpus import read  # noqa: E402

spec = importlib.util.spec_from_file_location("task", HERE / f"{sys.argv[1] if len(sys.argv) > 1 else 'task'}.py")
task = importlib.util.module_from_spec(spec)
spec.loader.exec_module(task)
stack = json.loads((HERE.parents[2] / "content" / "stack.json").read_text(encoding="utf-8"))

train, val = read()
started = time.time()
merges = task.train(train, 1024)
print(f"merges {len(merges)}, training {time.time() - started:.0f} s")
words = {i: task.decode([i], merges) for i in range(256, 256 + len(merges))}
print("first merges:", " | ".join(repr(words[i])[1:-1] for i in range(256, 281)))
print("last merges: ", " | ".join(repr(words[i])[1:-1] for i in range(max(256, 256 + len(merges) - 20), 256 + len(merges))))

real = Tokenizer.from_pretrained(stack["tokenizer"]["repo"])
code = "def total(rows):\n    return sum(row['price'] for row in rows)\n"
texts = {"prose (val)": val[:20000], "requisites": "ИНН 7707083893, счет 40702810900000012345", "English": "The invoice was paid on Monday, but the bank returned the money.", "code": code}
print(f"\n{'text':<12} {'chars':>6} {'bytes':>6} {'256':>6} {'512':>6} {'1024':>6} {'course model':>13}")
for name, text in texts.items():
    row = [len(task.encode(text, merges[: size - 256])) for size in (256, 512, 1024)]
    print(f"{name:<12} {len(text):>6} {len(text.encode()):>6} " + " ".join(f"{n:>6}" for n in row) + f" {len(real.encode(text).ids):>13}")
for text in ("накладная", "графиня", "Пугачев"):
    print(f"{text}: mine {' · '.join(repr(task.decode([i], merges))[1:-1] for i in task.encode(text, merges))}   course model {' · '.join(real.decode([i]) for i in real.encode(text).ids)}")
