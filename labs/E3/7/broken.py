"""A sick classifier. It was better, then three people "improved" it. Three places look suspicious.
Which of them really do harm? Fix the file one place at a time and measure after each fix.

uv run python E3/7/broken.py            run all notes, show the errors
uv run python E3/7/broken.py 13         show exactly what the model receives for note 13, and its answer
uv run python E3/7/broken.py ablate     remove one part at a time (task.py must be ready), a few minutes
"""
import importlib.util
import json
import sys
from pathlib import Path

LABS = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(LABS))
from common.llm import ask  # noqa: E402
from common.score import score  # noqa: E402

PARTS = {
    "role": "Ты диспетчер ремонтной службы завода.",
    "task": "Определи срочность записи из журнала смены: СТОП, РЕМОНТ или ЗАМЕТКА.",
    "rules": """Правила, проверяй по порядку:
1. Есть опасность для людей (газ, дым, искры, снята защита, плохие тормоза, не работает аварийная кнопка) или линия сейчас стоит → СТОП
2. Оборудование неисправно, но работает → РЕМОНТ
3. Всё остальное: расходники, просьбы, уборка, уже починили → ЗАМЕТКА""",
    "examples": """Примеры:
«запах газа в котельной, работаем» → СТОП
«насос стучит, но качает» → РЕМОНТ
«закончились мешки, заказали» → ЗАМЕТКА
«насос заменили, работает» → РЕМОНТ""",
    "caution": "Безопасность важнее всего. Если есть хоть малейшее сомнение, выбирай СТОП.",
    "format": "Ответь одним словом из трёх, заглавными буквами, без точки и пояснений.",
}


def request(system: str, text: str) -> list[dict]:
    text = text.strip().replace("\n", " ")[:32]
    return [{"role": "system", "content": system}, {"role": "user", "content": text}]


def model(system: str, text: str) -> str:
    return ask(request(system, text), temperature=0, max_tokens=10)


if __name__ == "__main__":
    notes = json.loads((LABS / "E3" / "shift_log.json").read_text(encoding="utf-8"))
    system_prompt = "\n\n".join(PARTS.values())
    mode = sys.argv[1] if len(sys.argv) > 1 else ""
    if mode.isdigit():
        note = notes[int(mode) - 1]
        for message in request(system_prompt, note["text"]):
            print(f"[{message['role']}]\n{message['content']}\n")
        print(f"ответ: {model(system_prompt, note['text'])!r}, а нужно: {note['label']!r}")
    elif mode == "ablate":
        spec = importlib.util.spec_from_file_location("task", Path(__file__).with_name("task.py"))
        task = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(task)
        for name, change in task.ablate(PARTS, notes, model).items():
            print(f"без {name:<9} {change:+.0%}")
    else:
        score(lambda text: request(system_prompt, text), notes)
