"""Two kinds of confidence for 40 tickets. Usage: uv run python E4/6/collect.py [main|strong] [save]

probability: from logprobs, the probability of the whole answer. said: the model writes its confidence itself.
Without "save" the saved answers are shown. "save" asks the model again, 2-5 minutes.
"""
import importlib.util
import json
import math
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[1]))
from common.llm import ask, call  # noqa: E402

spec = importlib.util.spec_from_file_location("task", HERE / "task.py")
task = importlib.util.module_from_spec(spec)
spec.loader.exec_module(task)

LABELS = ["связь", "оплата", "тариф", "расторжение", "другое"]
PROMPT = """Ты разбираешь обращения клиентов интернет-провайдера. Определи тему. Проверяй по порядку:
1. Хочет уйти, отключить или закрыть договор → расторжение
2. Интернет не работает или работает плохо → связь
3. Деньги: списания, счета, чеки, баланс → оплата
4. Подключить, сменить, узнать цену услуги → тариф
5. Всё остальное → другое
"""
SCHEMA = {"type": "object", "properties": {"topic": {"type": "string", "enum": LABELS},
                                           "confidence": {"type": "integer", "minimum": 0, "maximum": 100}},
          "required": ["topic", "confidence"], "additionalProperties": False}
role = "strong" if "strong" in sys.argv else "main"
file = HERE / f"answers_{role}.json"
if "save" in sys.argv:
    rows = []
    for name in ("tickets", "tickets_new"):
        for ticket in json.loads((HERE.parent / f"{name}.json").read_text(encoding="utf-8")):
            user = {"role": "user", "content": ticket["text"]}
            choice = call([{"role": "system", "content": f"{PROMPT}Ответь одним словом: {', '.join(LABELS)}."}, user],
                          role, temperature=0, max_tokens=10, logprobs=True).choices[0]
            said = json.loads(ask([{"role": "system", "content": f"{PROMPT}confidence — уверенность в процентах."}, user],
                                  role, temperature=0, max_tokens=60, response_format={"type": "json_schema", "json_schema": {
                                      "name": "ticket", "strict": True, "schema": SCHEMA}}))
            rows.append({"set": name, "text": ticket["text"], "label": ticket["label"], "answer": choice.message.content.strip(),
                         "probability": round(math.exp(sum(t.logprob for t in choice.logprobs.content)), 2),
                         "said_answer": said["topic"], "said": said["confidence"] / 100})
    file.write_text(json.dumps(rows, ensure_ascii=False, indent=1), encoding="utf-8")

rows = json.loads(file.read_text(encoding="utf-8"))
for title, confidence, answer in (("вероятность токенов", "probability", "answer"), ("со слов модели", "said", "said_answer")):
    history = {name: [(r[confidence], r[answer] == r["label"]) for r in rows if r["set"] == name]
               for name in ("tickets", "tickets_new")}
    print(f"{role}, {title}: всего верно {sum(right for h in history.values() for _, right in h)} из {len(rows)}")
    for low, high, average, accuracy in task.expected_right([*history["tickets"], *history["tickets_new"]]):
        print(f"   уверенность {low}–{high}: в среднем {average:.0%}, на деле верно {accuracy:.0%}")
    limit = task.threshold(history["tickets"], 0.95)
    print(f"   порог для 95%: {limit}")
    if limit is not None:
        for name, part in history.items():
            coverage, accuracy = task.report(part, limit)
            print(f"      {name:<12} без человека {coverage:.0%}, из них верно", "—" if accuracy is None else f"{accuracy:.0%}")
