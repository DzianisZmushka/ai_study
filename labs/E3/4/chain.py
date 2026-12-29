"""One big question against a chain "model reads, code decides". task.py must be ready.

Usage: uv run python E3/4/chain.py [returns|returns_new] [model]
"""
import importlib.util
import json
import sys
import time
from pathlib import Path

LABS = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(LABS))
from common.llm import ask  # noqa: E402

spec = importlib.util.spec_from_file_location("task", Path(__file__).with_name("task.py"))
task = importlib.util.module_from_spec(spec)
spec.loader.exec_module(task)

name = sys.argv[1] if len(sys.argv) > 1 else "returns"
model = sys.argv[2] if len(sys.argv) > 2 else ""

BIG = """Правила возврата:
1. Если товар бракованный или сломался — возврат возможен 365 дней, в любом состоянии и из любой категории.
2. Бельё, лекарства, витамины и косметику без брака вернуть нельзя.
3. Остальное можно вернуть, если с получения прошло не больше 14 дней и упаковка целая."""
QUESTION = "Можно ли вернуть товар? Ответь одним словом: ДА или НЕТ."

FACTS = """Выпиши факты из письма покупателя. Решение не принимай.
Состояние: сломан, если товар повреждён или плохо работает; исправен, если просто не понравился или не нужен.
Категория: бельё, лекарство, косметика или другое. Витамины — лекарство.
Упаковка: целая или нарушена."""
CARD = "Состояние: {}\nКатегория: {}\nУпаковка: {}\nПолучен: {}\nСегодня: {}"
EXAMPLES = [
    ("Пижама пришла 2 мая, шов разошёлся, пакет открыла. Сегодня 9 мая.",
     CARD.format("сломан", "бельё", "нарушена", "2 мая", "9 мая")),
    ("Плед получил 28 апреля, цвет не тот, пакет не вскрывал. Сегодня 11 мая.",
     CARD.format("исправен", "другое", "целая", "28 апреля", "11 мая")),
    ("Сироп от кашля получен 4 мая, не нужен, запечатан. Сегодня 6 мая.",
     CARD.format("исправен", "лекарство", "целая", "4 мая", "6 мая")),
    ("Фен приехал 1 мая, тяжёлый, коробку выбросила. Сегодня 3 мая.",
     CARD.format("исправен", "другое", "нарушена", "1 мая", "3 мая")),
]


def big(letter: str) -> str:
    return ask([{"role": "system", "content": BIG}, {"role": "user", "content": f"{letter}\n\n{QUESTION}"}],
               model, temperature=0, max_tokens=5).strip(" .")


def extract(letter: str) -> str:
    messages = [{"role": "system", "content": FACTS}]
    for text, card in EXAMPLES:
        messages += [{"role": "user", "content": text}, {"role": "assistant", "content": card}]
    return ask([*messages, {"role": "user", "content": letter}], model, temperature=0, max_tokens=60)


def chain(letter: str) -> str:
    result = task.handle(letter, extract, lambda letter, decision: "")
    print(f"      {result['decision']:<9}{letter[:34]:<36}{list((result['card'] or {}).values())}")
    return result["decision"]


if __name__ == "__main__":
    cases = json.loads((LABS / "E3" / f"{name}.json").read_text(encoding="utf-8"))
    ask("Привет", model, max_tokens=1)  # load the model
    for title, method in {"один вопрос": big, "цепочка": chain}.items():
        started = time.perf_counter()
        right = sum(method(case["text"]) == case["label"] for case in cases)
        print(f"   {title:<12} верно {right} из {len(cases)}, {(time.perf_counter() - started) / len(cases):.1f} с на письмо")
