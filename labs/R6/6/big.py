"""The same test for a big model with a long instruction: is fine-tuning needed at all?

  uv run python R6/6/big.py main             # long instruction
  uv run python R6/6/big.py repairs short     # your trained model, short instruction (after R6.10)
"""
import json
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from common.llm import ask  # noqa: E402
from R6.repairs import LONG, SHORT, load, messages, score  # noqa: E402

model = sys.argv[1] if len(sys.argv) > 1 else "main"
rows = load("test")
for name, system in [("short", SHORT)] if "short" in sys.argv else [("long", LONG)]:
    started = time.time()
    answers = [ask(messages(r["text"], system), model, temperature=0, max_tokens=30) for r in rows]
    print(model, name, score(rows, answers), round((time.time() - started) / len(rows), 2), "s per request")
    for row, text in zip(rows, answers):
        if text.strip() != row["card"]:
            print("  ", json.dumps([row["card"], text, row["text"]], ensure_ascii=False))
