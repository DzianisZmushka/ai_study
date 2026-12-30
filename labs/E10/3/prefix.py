"""Prompt caching: what the server reads again and what it already has.

Usage: uv run python E10/3/prefix.py         about two minutes
"""
import time
from pathlib import Path

from parallel import chat

DOCS = Path(__file__).resolve().parents[2] / "E7" / "docs"
RULES = "Ты отвечаешь клиентам компании «Бариста» только по документам ниже, одним предложением.\n\n"
RULES += (DOCS / "service-contract.md").read_text(encoding="utf-8") + (DOCS / "warranty.md").read_text(encoding="utf-8")
QUESTIONS = ["Входит ли обучение сотрудников в договор?", "За сколько дней предупредить о расторжении?",
             "Какая гарантия на Verde Pro?"]


def show(title: str, system: str, question: str) -> None:
    r = chat(question, system, tokens=30)
    print(f"{title:<34} токенов {r['read']:>5}   чтение {r['read_seconds']:>5.1f} с   первый токен {r['first']:>5.1f} с", flush=True)


chat("Привет", tokens=5)
print("Правила впереди, вопрос в конце")
for question in QUESTIONS:
    show(question[:32], RULES, question)
print("Тот же запрос слово в слово")
show(QUESTIONS[-1][:32], RULES, QUESTIONS[-1])
print("Время в первой строке")
for question in QUESTIONS:
    show(question[:32], f"Сейчас {time.strftime('%H:%M:%S')}.\n{RULES}", question)
    time.sleep(1)
print("Время рядом с вопросом")
for question in QUESTIONS:
    show(question[:32], RULES, f"Сейчас {time.strftime('%H:%M:%S')}. {question}")
print("Между двумя вопросами пришёл посторонний запрос")
chat("Переведи на английский: доброе утро", tokens=10)
show(QUESTIONS[0][:32], RULES, QUESTIONS[0])
