"""The mask over a real vocabulary of 49 152 tokens: SmolLM2-135M writes with and without it.

Usage: uv run python R7/4/json_mask.py             your task.py
       uv run python R7/4/json_mask.py solution    the reference
"""
import importlib.util
import sys
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[1]))
from R7.small import Model  # noqa: E402

spec = importlib.util.spec_from_file_location("task", HERE / f"{sys.argv[1] if len(sys.argv) > 1 else 'task'}.py")
task = importlib.util.module_from_spec(spec)
spec.loader.exec_module(task)

model = Model()
count = model.c["vocab_size"]
vocab = [model.tokenizer.decode([i]) for i in range(count)]
vocab[0] = task.END
grammar = [("text", ' {"topic": "'), ("one of", ["delivery", "payment", "refund", "other"]), ("text", '", "days": '), ("digits", 1, 2), ("text", "}")]
EXAMPLE = 'Message: The parcel is late for 3 days.\nJSON: {"topic": "delivery", "days": 3}\n\nMessage: '

for question in ("I paid two weeks ago and still see no payment.", "Do you have a parking place?"):
    for prompt in (EXAMPLE + question + "\nJSON:", question + "\n"):
        ids = model.tokenizer.encode(prompt).ids
        spent = []

        def logits(text: str) -> list[float]:
            return model.run(ids + (model.tokenizer.encode(text).ids if text else []))[-1].tolist()

        started = time.perf_counter()
        states = task.start(grammar)
        allowed = task.mask(grammar, states, vocab)
        spent = time.perf_counter() - started
        text, shares = task.generate(logits, grammar, vocab)
        print(f"\n{question}  [{'with an example' if prompt.startswith('Message') else 'no example'}]")
        print("  without the mask:", repr(model.write(prompt, 14)[len(prompt) :]))
        print("  with the mask:   ", repr(text))
        print("  share of the allowed tokens at each step:", " ".join(f"{s:.2f}" if s >= 0.01 else f"{s:.0e}" for s in shares))
        print(f"  allowed at the first step: {sum(allowed)} of {count}, one mask in plain Python {spent * 1000:.0f} ms", flush=True)
