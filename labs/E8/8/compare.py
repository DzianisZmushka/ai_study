"""Eight questions about four documents: one agent with everything in its context, or a sub-agent for every question.
A sub-agent gets exactly the document with the answer: it does not have to choose one.

Usage: uv run python E8/8/compare.py [main|strong]      3-6 minutes for main
"""
import json
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from agent import load  # noqa: E402

from common.llm import call  # noqa: E402

role = "strong" if "strong" in sys.argv else "main"
E7 = Path(__file__).resolve().parents[2] / "E7"
questions, seen = [], {}
for q in json.loads((E7 / "questions.json").read_text(encoding="utf-8")):
    if q.get("evidence") and q["doc"] != "staff-vacation.md" and seen.get(q["doc"], 0) < 2 and len(questions) < 8:
        seen[q["doc"]] = seen.get(q["doc"], 0) + 1
        questions.append(q)
names = list(dict.fromkeys(q["doc"] for q in questions))
docs = {n: (E7 / "docs" / n).read_text(encoding="utf-8") for n in names}
usage = []


def model(text: str, max_tokens: int) -> str:
    response = call(text, role, temperature=0, max_tokens=max_tokens)
    usage.append((response.usage.prompt_tokens, response.usage.completion_tokens))
    return response.choices[0].message.content or ""


def is_right(question: dict, text: str) -> bool:
    return any(part.lower() in text.lower() for part in question["must"])


def show(name: str, answers: list[str], seconds: float) -> None:
    right = [is_right(q, a) for q, a in zip(questions, answers, strict=True)]
    print(f"\n{role}, {name}: верно {sum(right)} из {len(right)}, вызовов {len(usage)}, токенов {sum(u[0] for u in usage)} + {sum(u[1] for u in usage)}, "
          f"самый длинный prompt {max(u[0] for u in usage)}, {seconds:.0f} с")
    for q, a, ok in zip(questions, answers, right, strict=True):
        print(f"  {'+' if ok else '-'} {q['question']} → {a.strip()[:140]!r}, нужно {q['answer']}", flush=True)
    usage.clear()


begin = time.perf_counter()
listed = "\n".join(f"{i}. {q['question']}" for i, q in enumerate(questions, 1))
text = model("\n\n".join(f"### {n}\n{d}" for n, d in docs.items())
             + f"\n\nОтветь на вопросы по документам. Одна строка на вопрос: номер, точка, короткий ответ.\n{listed}", 900)
lines = {line.split(".")[0].strip(): line for line in text.splitlines() if line.strip()[:1].isdigit()}
plain = [line for line in text.splitlines() if line.strip()]
if "1" not in lines and len(plain) == len(questions):  # the model forgot the numbers: that is not a wrong answer
    lines = {str(i): line for i, line in enumerate(plain, 1)}
show("один агент", [lines.get(str(i), "") for i in range(1, len(questions) + 1)], time.perf_counter() - begin)

begin = time.perf_counter()
jobs = [{"goal": q["question"], "inputs": [docs[q["doc"]]], "result": "короткий ответ, одно предложение"} for q in questions]
results = load(8).run_team(jobs, lambda text: model(text, 200), workers=1)
show("подагенты", [r.get("result", "") for r in results], time.perf_counter() - begin)
