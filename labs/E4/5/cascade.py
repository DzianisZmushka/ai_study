"""Rules, a small model and a strong model: alone and together. task.py must be ready. 3-7 minutes.

Usage: uv run python E4/5/cascade.py [tickets|tickets_new]
"""
import importlib.util
import json
import sys
import time
from collections import Counter
from pathlib import Path

LABS = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(LABS))
from common.llm import ask  # noqa: E402

spec = importlib.util.spec_from_file_location("task", Path(__file__).with_name("task.py"))
task = importlib.util.module_from_spec(spec)
spec.loader.exec_module(task)

PROMPT = """Ты разбираешь обращения клиентов интернет-провайдера. Определи тему. Проверяй по порядку:
1. Хочет уйти, отключить или закрыть договор → расторжение
2. Интернет не работает или работает плохо → связь
3. Деньги: списания, счета, чеки, баланс → оплата
4. Подключить, сменить, узнать цену услуги → тариф
5. Всё остальное → другое"""
SCHEMA = {"type": "object", "properties": {"topic": {"type": "string", "enum": task.LABELS}},
          "required": ["topic"], "additionalProperties": False}
RULES = {
    "расторжение": r"расторг|закрыть договор|отказаться от",
    "связь": r"нет интернета|без сети|авария|wi-?fi",
    "оплата": r"\bчек|списал|квитанц|переплат",
    "тариф": r"тариф|скорост\w+ на",
}


def model(role: str):
    def classify(text: str) -> str:
        messages = [{"role": "system", "content": PROMPT}, {"role": "user", "content": text}]
        return json.loads(ask(messages, role, temperature=0, max_tokens=30, response_format={
            "type": "json_schema", "json_schema": {"name": "ticket", "strict": True, "schema": SCHEMA}}))["topic"]
    return role, classify


name = sys.argv[1] if len(sys.argv) > 1 else "tickets"
tickets = json.loads((LABS / "E4" / f"{name}.json").read_text(encoding="utf-8"))
for role in ("main", "strong"):
    ask("Привет", role, max_tokens=1)  # load the models
ways = {"только правила": (RULES, []), "main": ({}, [model("main")]), "strong": ({}, [model("strong")]),
        "правила + strong": (RULES, [model("strong")]), "каскад из трёх": (RULES, [model("main"), model("strong")])}
for title, (rules, models) in ways.items():
    started = time.perf_counter()
    results = [task.route(t["text"], rules, models) for t in tickets]
    seconds = (time.perf_counter() - started) / len(tickets)
    pairs = [(t["label"], topic) for t, (topic, _) in zip(tickets, results)]
    print(f"{title}: верно {sum(a == b for a, b in pairs)} из {len(pairs)}, {seconds:.1f} с, "
          f"кто решал: {dict(Counter(who for _, who in results))}")
    if title != "только правила":
        for topic, (precision, recall) in task.per_topic(pairs).items():
            print(f"     {topic:<12} precision {precision if precision is None else round(precision, 2)}  recall {recall:.2f}")
