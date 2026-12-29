"""Ask the same question through two profiles. Usage: uv run python S/4/compare.py local groq"""
import os
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from common.llm import ask, load_profile  # noqa: E402

QUESTION = (
    "Клиент пишет: «заказ 4417 приехал битый, деньги списали дважды, верните хоть что-то». "
    "Перечисли все отдельные проблемы клиента, по одной на строку, без пояснений."
)
for name in sys.argv[1:] or ["local"]:
    os.environ["LLM_PROFILE"] = name
    started = time.perf_counter()
    answer = ask(QUESTION, temperature=0)
    print(f"--- {name}: {load_profile().model}, {time.perf_counter() - started:.1f} с\n{answer}\n")
