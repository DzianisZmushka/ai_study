"""Questions inside a dialogue and their search: as it is, with the whole dialogue, after rewriting; then several wordings.

Usage: uv run python E7/5/compare.py      3-5 minutes
"""
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from parts import QUESTIONS, ask, embed, embed_query, load, public  # noqa: E402

DIALOGUES = [  # question before, answer before, the question now, a passage that must be found
    ("какая гарантия на Nero 400", "24 месяца с даты акта установки.", "а на Verde?", "На Verde Pro — 12 месяцев"),
    ("сколько стоит Nero 200", "63 000 рублей.", "а 400?", "Nero 400 | 136 000"),
    ("что входит в тариф «Полный»", "Профилактика каждый месяц, запчасти и расходники, подменная машина.", "сколько он стоит?", "«Полный», месяц | 7 800"),
    ("можно ли вернуть зёрна", "Закрытую пачку — в течение 7 дней.", "а если я её открыл?", "Открытую — нет"),
    ("у меня на экране E11", "Это перегрев бойлера, выключите машину и подождите 40 минут.", "а E12?", "не читается датчик температуры"),
    ("как расторгнуть договор обслуживания", "Предупредите за 30 дней письмом.", "деньги вернёте?", "Оплаченные вперёд полные месяцы возвращаются"),
    ("какая розетка нужна для Verde Pro", "На 16 ампер, отдельная линия.", "а слив какой?", "труба 50 мм"),
    ("как чистить Nero 400 от накипи", "Пакет «Декальц» на литр воды, программа «Сервис → Накипь».", "сколько это длится?", "Программа идёт 25 минут"),
    ("привезёте кофемашину в Казань?", "Да, транспортной компанией за 3–8 дней.", "а если её разобьют по дороге?", "составьте акт с водителем"),
    ("сколько стоит прокладка для Nero 200", "350 рублей, артикул PR-31.", "а для 400?", "PR-34 | прокладка группы"),
]
task, chunk = load(5), load(3).chunk
pieces = [text for d in public() for text in chunk(d["title"], d["text"], 1000)]
matrix = embed(pieces)


def order(question: str) -> list[int]:
    return np.argsort(-(matrix @ embed_query(question))).tolist()


def hit(ranked: list[int], evidence: str, k: int = 3) -> bool:
    return any(evidence in pieces[i] for i in ranked[:k])


print("1. Вопрос внутри диалога, нужное место в первых трёх")
total = np.zeros(3, int)
for before, answer, question, evidence in DIALOGUES:
    history = [{"role": "user", "content": before}, {"role": "assistant", "content": answer}]
    new = task.rewrite(question, history, ask)
    hits = [hit(order(q), evidence) for q in (question, f"{before} {answer} {question}", new)]
    total += hits
    print(f"  {question:<32} как есть {'+' if hits[0] else '-'}  весь диалог {'+' if hits[1] else '-'}  переписан {'+' if hits[2] else '-'} {new!r}", flush=True)
print("  итого: как есть {}, весь диалог {}, переписан {} из 10".format(*total))

print("\n2. Несколько формулировок и слияние по местам, 30 вопросов")
one, many, rows = 0, 0, [q for q in QUESTIONS if q["doc"]]
for q in rows:
    texts, scores = task.variants(q["question"], ask), {}
    lists = [order(t) for t in texts]
    for ranked in lists:
        for place, i in enumerate(ranked[:20], 1):
            scores[i] = scores.get(i, 0) + 1 / (60 + place)
    a, b = hit(lists[0], q["evidence"]), hit(sorted(scores, key=lambda i: -scores[i]), q["evidence"])
    one, many = one + a, many + b
    if a != b:
        print(f"  {'стало лучше' if b else 'стало хуже '} {q['question']} → {texts[1:]}", flush=True)
print(f"  одна формулировка {one}, несколько {many} из {len(rows)}")
