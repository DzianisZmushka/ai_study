"""The same prompts on models of different size. About 1.5 minutes for small, 3 for main, 8 for strong.

Usage: uv run python E3/5/sizes.py small main

First number: answers equal to the label exactly. Second: after normalize from task.py.
"""
import importlib.util
import json
import sys
import time
from pathlib import Path

LABS = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(LABS))
from common.llm import ask, resolve_model  # noqa: E402

spec = importlib.util.spec_from_file_location("task", Path(__file__).with_name("task.py"))
task = importlib.util.module_from_spec(spec)
spec.loader.exec_module(task)

LABELS = ["СТОП", "РЕМОНТ", "ЗАМЕТКА"]
TASK = "Определи срочность записи из журнала смены: СТОП, РЕМОНТ или ЗАМЕТКА."
FORMAT = "Ответь одним словом из трёх, заглавными буквами, без точки и пояснений."
PROSE = """СТОП — линия стоит сейчас или есть опасность для людей: запах аммиака, дым, искры, снятая защита, неисправные тормоза или аварийная кнопка. Даже если работа продолжается.
РЕМОНТ — оборудование неисправно или портится, но линия работает и людям ничего не грозит.
ЗАМЕТКА — неисправности нет или её уже устранили."""
RULES = """Правила, проверяй по порядку:
1. Есть опасность для людей (газ, дым, искры, снята защита, плохие тормоза, не работает аварийная кнопка) или линия сейчас стоит → СТОП
2. Оборудование неисправно, но работает → РЕМОНТ
3. Всё остальное: расходники, просьбы, уборка, уже починили → ЗАМЕТКА"""
EXAMPLES = """Примеры:
«запах газа в котельной, работаем» → СТОП
«насос стучит, но качает» → РЕМОНТ
«закончились мешки, заказали» → ЗАМЕТКА
«насос заменили, работает» → ЗАМЕТКА"""
BANS = "Не пиши пояснений. Не используй markdown. Не ставь точку. Не придумывай другие категории."
ENGLISH = """You triage notes from a factory shift log. Rules, check them in this order:
1. Danger for people (gas, smoke, sparks, guard removed, bad brakes, emergency button does not work) or the line is stopped now → СТОП
2. Equipment is faulty but still works → РЕМОНТ
3. Everything else: supplies, requests, cleaning, already repaired → ЗАМЕТКА
Answer with exactly one of these three Russian words, in capital letters, no dot, no explanation."""
PROMPTS = {
    "только задача": [TASK],
    "задача и запреты": [TASK, BANS],
    "задача и формат": [TASK, FORMAT],
    "определения": [PROSE, TASK, FORMAT],
    "правила": [TASK, RULES, FORMAT],
    "правила, английский": [ENGLISH],
    "примеры": [TASK, EXAMPLES, FORMAT],
    "правила и примеры": [TASK, RULES, EXAMPLES, FORMAT],
}
notes = json.loads((LABS / "E3" / "shift_log.json").read_text(encoding="utf-8"))
for role in sys.argv[1:] or ["small", "main"]:
    print(resolve_model(role))
    ask("Привет", role, max_tokens=1)  # load the model
    for name, parts in PROMPTS.items():
        started = time.perf_counter()
        answers = [ask([{"role": "system", "content": "\n\n".join(parts)}, {"role": "user", "content": n["text"]}],
                       role, temperature=0, max_tokens=12).strip() for n in notes]
        seconds = (time.perf_counter() - started) / len(notes)
        exact = sum(a == n["label"] for a, n in zip(answers, notes))
        cleaned = sum(task.normalize(a, LABELS) == n["label"] for a, n in zip(answers, notes))
        print(f"   {name:<20} точно {exact:>2}, после очистки {cleaned:>2} из {len(notes)}, {seconds:.1f} с")
