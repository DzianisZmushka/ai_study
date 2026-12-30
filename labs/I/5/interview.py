"""An interview without the internet. The questions are ready, you mark yourself by the key points. task.py must be ready.

Usage: uv run python I/5/interview.py design|llm|ml|case             no model
       uv run python I/5/interview.py llm strong                     the local model adds one follow-up question to each answer
       uv run python I/5/interview.py summary                        all past interviews: what to repeat
Finish an answer with an empty line. Journal: I/5/out/journal.jsonl, it stays on your computer.
"""
import importlib.util
import json
import random
import sys
import time
from datetime import date
from pathlib import Path

HERE = Path(__file__).resolve().parent
JOURNAL = HERE / "out" / "journal.jsonl"
sys.path.insert(0, str(HERE.parents[1]))

spec = importlib.util.spec_from_file_location("task", HERE / "task.py")
task = importlib.util.module_from_spec(spec)
spec.loader.exec_module(task)

NAMES = {"point": "суть", "number": "число", "check": "проверка", "limit": "граница", "fact": "верно"}
FOLLOW_UP = """Ты проводишь техническое собеседование. Задай один уточняющий вопрос к ответу кандидата.
Спроси о том, чего в ответе не хватает: число, способ проверки или случай, когда решение не сработает.
Не хвали, не оценивай, не подсказывай. Только вопрос, одно предложение.

Вопрос: {question}
Ответ кандидата: {answer}"""


def read_answer() -> str:
    lines = []
    while line := input("> ").strip():
        lines.append(line)
    return "\n".join(lines)


def read_marks() -> list[int]:
    while True:
        text = input("Пять цифр 0–2 подряд (суть, число, проверка, граница, верно): ").replace(" ", "")
        if len(text) == 5 and set(text) <= set("012"):
            return [int(c) for c in text]


def show(rows: list[dict]) -> None:
    marks = [{"q": r["id"], "criterion": c, "score": s, "quote": ""} for r in rows for c, s in zip(task.CRITERIA, r["scores"])]
    totals = task.summary(marks)
    print("\nОт слабого к сильному:")
    for criterion in task.weakest(marks):
        average, n = totals[criterion]
        print(f"  {NAMES[criterion]:<9} {average:.1f} из 2, ответов {n}")
    # A wrong answer is worse than an incomplete one, so facts go first.
    again = sorted({r["lesson"] for r in rows if r["scores"][-1] < 2 or sum(r["scores"]) <= 5})
    print("Повторить:", ", ".join(again) or "ничего")


def main() -> None:
    topic, role = sys.argv[1], sys.argv[2] if len(sys.argv) > 2 else ""
    if topic == "summary":
        return show([json.loads(line) for line in JOURNAL.read_text(encoding="utf-8").splitlines()])
    questions = json.loads((HERE / "questions.json").read_text(encoding="utf-8"))[topic]
    rows = []
    for number, q in enumerate(random.sample(questions, 5), 1):
        print(f"\n{number} из 5. {q['question']}")
        start = time.monotonic()
        answer = read_answer()
        seconds = time.monotonic() - start
        if role:
            from common.llm import ask
            print("\n" + ask(FOLLOW_UP.format(question=q["question"], answer=answer), role, temperature=0, max_tokens=120))
            answer += "\n" + read_answer()
        print(f"\nВремя {seconds:.0f} с. Ключевое (урок {q['lesson']}):")
        for point in q["points"]:
            print(f"  - {point}")
        rows.append({"date": f"{date.today()}", "topic": topic, "id": q["id"], "lesson": q["lesson"],
                     "answer": answer, "scores": read_marks()})
    JOURNAL.parent.mkdir(exist_ok=True)
    with JOURNAL.open("a", encoding="utf-8") as file:
        file.writelines(json.dumps(r, ensure_ascii=False) + "\n" for r in rows)
    show(rows)


if __name__ == "__main__":
    main()
