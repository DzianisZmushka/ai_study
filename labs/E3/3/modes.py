"""Answer at once or think first?

uv run python E3/3/modes.py stock          tasks with several steps of arithmetic
uv run python E3/3/modes.py returns        rules with an exception
uv run python E3/3/modes.py shift_log      a simple choice of one label
uv run python E3/3/modes.py stock main think    built-in thinking, only 4 tasks, several minutes
"""
import json
import re
import sys
import time
from pathlib import Path

LABS = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(LABS))
from common.llm import call  # noqa: E402

RULES = """Правила возврата:
1. Если товар бракованный или сломался — возврат возможен 365 дней, в любом состоянии и из любой категории.
2. Бельё, лекарства, витамины и косметику без брака вернуть нельзя.
3. Остальное можно вернуть, если с получения прошло не больше 14 дней и упаковка целая."""
TRIAGE = """Определи срочность записи из журнала смены: СТОП, РЕМОНТ или ЗАМЕТКА.

Правила, проверяй по порядку:
1. Есть опасность для людей (газ, дым, искры, снята защита, плохие тормоза, не работает аварийная кнопка) или линия сейчас стоит → СТОП
2. Оборудование неисправно, но работает → РЕМОНТ
3. Всё остальное: расходники, просьбы, уборка, уже починили → ЗАМЕТКА"""
SETS = {
    "stock": ("Реши задачу.", "Ответь только числом.", "ИТОГ: число"),
    "returns": (RULES, "Можно ли вернуть товар? Ответь одним словом: ДА или НЕТ.", "ИТОГ: ДА или ИТОГ: НЕТ"),
    "shift_log": (TRIAGE, "Ответь одним словом из трёх, заглавными буквами, без точки и пояснений.",
                  "ИТОГ: и одно слово из трёх"),
}
name = sys.argv[1] if len(sys.argv) > 1 else "stock"
model = sys.argv[2] if len(sys.argv) > 2 else ""
system, short, final = SETS[name]
MODES = {
    "сразу": (short, 10, {}),
    "по шагам": (f"Рассуждай коротко, по шагам. Последней строкой напиши: {final}", 500, {}),
}
if "think" in sys.argv:
    MODES = {"thinking": (short, 2500, {"reasoning_effort": "medium"})}
cases = json.loads((LABS / "E3" / f"{name}.json").read_text(encoding="utf-8"))
cases = cases[:4] if "think" in sys.argv else cases
call("Привет", model, max_tokens=1)  # load the model
for mode, (instruction, limit, extra) in MODES.items():
    started, right, tokens = time.perf_counter(), 0, 0
    for case in cases:
        r = call([{"role": "system", "content": system}, {"role": "user", "content": f"{case['text']}\n\n{instruction}"}],
                 model, temperature=0, max_tokens=limit, **extra)
        text = (r.choices[0].message.content or "").replace("*", "")
        found = re.findall(r"ИТОГ:\s*(.+)", text)
        got = (found[-1] if found else text).strip(" .").replace(" ", "")
        if r.choices[0].finish_reason == "length" and limit > 10:
            print("      ответ оборван: кончился max_tokens")
        tokens += r.usage.completion_tokens
        if re.match(r"-?\d+|\w+", got) and re.match(r"-?\d+|\w+", got)[0] == case["label"]:
            right += 1
        else:
            print(f"      нужно {case['label']:<6} ответ {got[:20]!r:<22} {case['text'][:60]}")
    print(f"   {mode:<9} верно {right} из {len(cases)}, {(time.perf_counter() - started) / len(cases):.1f} с, "
          f"{tokens / len(cases):.0f} токенов на ответ")
