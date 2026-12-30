"""What the user sees and when: first word, first finished sentence with its source, the whole answer.

Usage: uv run python E10/10/stream.py [main|strong]       one or two minutes
"""
import re
import sys
import time
from pathlib import Path

LABS = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(LABS))
from common.llm import call  # noqa: E402

ROLE = sys.argv[1] if len(sys.argv) > 1 else "main"
DOC = (LABS / "E7" / "docs" / "service-contract.md").read_text(encoding="utf-8").split("---\n", 2)[2].strip()
SOURCES = [p for p in DOC.split("\n\n") if not p.startswith("#")]
RULES = ("Ты отвечаешь клиентам компании «Бариста» только по источникам. Каждое предложение заканчивай номером источника, "
         "например: «Договор действует год [1].» Нет ответа в источниках — напиши: «В документах этого нет».\n\nИсточники:\n"
         + "\n\n".join(f"[{n}] {text}" for n, text in enumerate(SOURCES, 1)))
QUESTIONS = ["Как расторгнуть договор и сколько это стоит?", "Что будет, если мы просрочим оплату?",
             "Когда приедет мастер по тарифу «Полный» и дадут ли машину на замену?", "Можно ли платить криптовалютой?"]

print(f"источников {len(SOURCES)}")
for question in QUESTIONS:
    started, text, first, sentence = time.perf_counter(), "", None, None
    for chunk in call([{"role": "system", "content": RULES}, {"role": "user", "content": question}], ROLE,
                      stream=True, temperature=0, max_tokens=200):
        if chunk.choices and chunk.choices[0].delta.content:
            text += chunk.choices[0].delta.content
            now = time.perf_counter() - started
            first = first or now
            if sentence is None and re.search(r"[.!?]\s", text):
                sentence = now
    total = time.perf_counter() - started
    marks = sorted({int(m) for m in re.findall(r"\[(\d+)\]", text)})
    print(f"\n{question}\n  первое слово {first:.1f} с, первое предложение {sentence or total:.1f} с, всё {total:.1f} с; "
          f"источники {marks}, несуществующие {[m for m in marks if not 1 <= m <= len(SOURCES)]}\n  {text}")
