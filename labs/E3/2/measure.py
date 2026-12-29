"""Examples against explanations. About 2 minutes. Usage: uv run python E3/2/measure.py [orders|labels]"""
import json
import sys
from collections import Counter
from pathlib import Path

LABS = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(LABS))
from common.llm import ask  # noqa: E402
from common.score import score  # noqa: E402

TASK = "Преврати заказ в строку: товар | количество | единица."
RULES = ("Товар — в именительном падеже, марки заглавными буквами. Дробная часть через запятую. Числа цифрами. "
         "Единицы сокращай: меш, пач, м, бан, лист, рул, пар, м3, т, шт. Никаких других слов.")
EXAMPLES = [
    ("нужна арматура а500, метров двести", "арматура А500 | 200 | м"),
    ("Клей плиточный 15 мешков, спасибо", "клей плиточный | 15 | меш"),
    ("гвозди 2.5х60 одну пачку", "гвозди 2,5х60 | 1 | пач"),
    ("дюжину розеток белых", "розетка белая | 12 | шт"),
]
TRIAGE = "Определи срочность записи из журнала смены: СТОП, РЕМОНТ или ЗАМЕТКА."
ONE_WORD = "Ответь одним словом из трёх, заглавными буквами, без точки и пояснений."
LABELS = {
    "разные метки": """«запах газа в котельной, работаем» → СТОП
«насос стучит, но качает» → РЕМОНТ
«закончились мешки, заказали» → ЗАМЕТКА
«насос заменили, работает» → ЗАМЕТКА""",
    "все четыре СТОП": """«запах газа в котельной, работаем» → СТОП
«линия 5 не запускается» → СТОП
«пробило кабель, коротит» → СТОП
«оператор прижал руку» → СТОП""",
}


def dialog(system: str, examples: list[tuple[str, str]], text: str) -> list[dict]:
    messages = [{"role": "system", "content": system}]
    for question, answer in examples:
        messages += [{"role": "user", "content": question}, {"role": "assistant", "content": answer}]
    return [*messages, {"role": "user", "content": text}]


def load(name: str) -> list[dict]:
    return json.loads((LABS / "E3" / name).read_text(encoding="utf-8"))


what = sys.argv[1] if len(sys.argv) > 1 else "orders"
if what == "orders":
    for title, system, count in [("только правила", f"{TASK}\n\n{RULES}", 0), ("1 пример", TASK, 1),
                                 ("4 примера", TASK, 4), ("правила и 4 примера", f"{TASK}\n\n{RULES}", 4)]:
        print(title)
        score(lambda text: dialog(system, EXAMPLES[:count], text), load("orders.json"))
else:
    notes = load("shift_log.json")
    print("как должно быть:", dict(Counter(n["label"] for n in notes)))
    for title, examples in LABELS.items():
        system = f"{TRIAGE}\n\nПримеры:\n{examples}\n\n{ONE_WORD}"
        answers = [ask(dialog(system, [], n["text"]), temperature=0, max_tokens=10).strip() for n in notes]
        right = sum(a == n["label"] for a, n in zip(answers, notes))
        print(f"{title}: верно {right} из {len(notes)}, ответы {dict(Counter(answers))}")
