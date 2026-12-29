"""Count tokens, money and time of 12 real tickets. Prices of a paid cloud tariff are used as an example.

Usage: uv run python E2/5/spend.py       (task.py must be ready)
"""
import importlib.util
import json
import sys
import time
from pathlib import Path

LABS = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(LABS))
from common.llm import call  # noqa: E402

spec = importlib.util.spec_from_file_location("task", Path(__file__).with_name("task.py"))
task = importlib.util.module_from_spec(spec)
spec.loader.exec_module(task)

cloud = json.loads((LABS.parent / "content" / "stack.json").read_text(encoding="utf-8"))["free_api"]["groq"]
price_in, price_out = (float(cloud[key].replace(",", ".")) for key in ("price_in", "price_out"))
tickets = json.loads((LABS / "E1" / "7" / "tickets.json").read_text(encoding="utf-8"))
TASKS = {
    "класс": "Ответь одним словом: доставка, оплата или возврат.",
    "письмо": "Напиши клиенту вежливый ответ из двух-трёх предложений.",
}
call("Привет", max_tokens=1)  # load the model
for name, rule in TASKS.items():
    rows = []
    for ticket in tickets:
        started = time.perf_counter()
        r = call([{"role": "system", "content": rule}, {"role": "user", "content": ticket["text"]}],
                 temperature=0, max_tokens=150)
        rows.append({"ok": r.choices[0].finish_reason == "stop", "tokens_in": r.usage.prompt_tokens,
                     "tokens_out": r.usage.completion_tokens, "seconds": time.perf_counter() - started})
    result = task.report(rows, price_in, price_out)
    tokens = [sum(r[key] for r in rows) / len(rows) for key in ("tokens_in", "tokens_out")]
    print(f"{name:<7} токенов на вызов: {tokens[0]:.0f} + {tokens[1]:.0f}, p50 {result['p50']:.1f} с, "
          f"p95 {result['p95']:.1f} с, в облаке за 90 000 вызовов: ${result['cost'] / len(rows) * 90_000:.2f}")
