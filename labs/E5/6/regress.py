"""Three versions of a prompt on 40 tickets, and the gate. task.py must be ready.

Usage: uv run python E5/6/regress.py [run]
Without "run" the saved runs from runs.json are shown. "run" asks the main model again, 5-10 minutes.
"""
import hashlib
import importlib.util
import json
import sys
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
LABS = HERE.parents[1]
sys.path.insert(0, str(LABS))
from common.llm import ask  # noqa: E402

spec = importlib.util.spec_from_file_location("task", HERE / "task.py")
task = importlib.util.module_from_spec(spec)
spec.loader.exec_module(task)

LABELS = ["связь", "оплата", "тариф", "расторжение", "другое"]
V1 = """Ты разбираешь обращения клиентов интернет-провайдера. Определи тему. Проверяй по порядку:
1. Хочет уйти, отключить или закрыть договор → расторжение
2. Интернет не работает или работает плохо → связь
3. Деньги: списания, счета, чеки, баланс → оплата
4. Подключить, сменить, узнать цену услуги → тариф
5. Всё остальное → другое"""
V2 = V1.replace("закрыть договор →", "закрыть договор, переезжает, продал квартиру, хочет приостановить →").replace(
    "счета, чеки, баланс", "счета, чеки, баланс, карта не проходит")
V3 = V2.replace("узнать цену услуги →", "узнать цену услуги: скорость, роутер, ТВ, IP-адрес →")
SCHEMA = {"type": "object", "properties": {"topic": {"type": "string", "enum": LABELS}},
          "required": ["topic"], "additionalProperties": False}
tickets = [t for name in ("tickets", "tickets_new")
           for t in json.loads((LABS / "E4" / f"{name}.json").read_text(encoding="utf-8"))]
golden = hashlib.sha256(json.dumps(tickets, ensure_ascii=False).encode()).hexdigest()[:8]
file = HERE / "runs.json"


def run(name: str, prompt: str) -> dict:
    ask("Привет", max_tokens=1)  # load the model
    got, started = {}, time.perf_counter()
    for i, ticket in enumerate(tickets, 1):
        messages = [{"role": "system", "content": prompt}, {"role": "user", "content": ticket["text"]}]
        got[i] = json.loads(ask(messages, temperature=0, max_tokens=30, response_format={
            "type": "json_schema", "json_schema": {"name": "ticket", "strict": True, "schema": SCHEMA}}))["topic"]
    return {"golden": golden, "prompt": name, "model": "main", "got": got,
            "seconds": round((time.perf_counter() - started) / len(tickets), 2)}


if "run" in sys.argv:
    file.write_text(json.dumps([run(n, p) for n, p in (("v1", V1), ("v2", V2), ("v3", V3))], ensure_ascii=False), encoding="utf-8")
history = []
critical = {i for i, t in enumerate(tickets, 1) if t["label"] == "расторжение"}
for new in json.loads(file.read_text(encoding="utf-8")):
    new["answers"] = {int(i): topic == tickets[int(i) - 1]["label"] for i, topic in new["got"].items()}
    right = [new["answers"][i] for i in sorted(new["answers"])]
    print(f"{new['prompt']}: верно {sum(right)} из {len(right)} (первые 24: {sum(right[:24])}, новые 16: {sum(right[24:])}), "
          f"{new['seconds']} с на обращение")
    old = task.baseline(history, new["golden"])
    if old:
        for i in new["answers"]:
            if old["answers"][i] != new["answers"][i]:
                print("   ", "исправлено" if new["answers"][i] else "СЛОМАНО   ", i, tickets[i - 1]["text"][:50],
                      "|", tickets[i - 1]["label"], "|", new["got"][str(i)])
        reasons = task.gate(old, new, critical)
        new["accepted"] = not reasons
        print("   ворота:", reasons or "можно выпускать")
    history.append(new)
