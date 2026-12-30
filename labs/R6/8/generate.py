"""Two ways to make synthetic requests with the main model. The result is R6/data/naive.jsonl and R6/data/seeded.jsonl.

  uv run python R6/8/generate.py naive     # "invent 10 requests", 10 calls
  uv run python R6/8/generate.py seeded    # the code chooses the card, the author and an example; one call per request
"""
import json
import random
import re
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from common.llm import ask  # noqa: E402
from R6.repairs import DATA, PHRASES, fields, load  # noqa: E402

NAMES = {"Т": "токарный", "Ф": "фрезерный", "П": "пресс", "С": "сверлильный", "Ш": "шлифовальный"}
MEANING = {1: "станок стоит или это опасно для людей", 2: "станок работает, но плохо", 3: "дело терпит до планового ремонта"}
AUTHORS = ["уставший оператор, пишет коротко, без заглавных букв и точек", "мастер смены, сухо и по делу",
           "новичок, не знает названий деталей, описывает, что видит и слышит", "ветеран цеха, цеховой жаргон",
           "человек торопится, две-три опечатки", "подробно: что делали, когда началось, что уже пробовали",
           "раздражён, пишет не первый раз", "технолог, говорит о браке и размерах деталей"]


def clean(line: str) -> str:
    """Remove a list mark or a number at the start, but not the number of a machine."""
    return re.sub(r"^\s*(\d+[.)]\s+|[-•*]\s*)", "", line).strip(" «»\"")


def runs(text: str, n: int = 4) -> set[tuple[str, ...]]:
    w = re.findall(r"[а-яёa-z]+|\d+", text.lower())
    return {tuple(w[i : i + n]) for i in range(len(w) - n + 1)}


def without_leaks(rows: list[dict]) -> list[dict]:
    """Drop the rows that share four words in a row with the test: the model would see a piece of the exam."""
    exam = set().union(*(runs(r["text"]) for r in load("test")))
    kept = [r for r in rows if not runs(r["text"]) & exam]
    print("shared four words with the test and were dropped:", len(rows) - len(kept))
    for r in rows:
        if runs(r["text"]) & exam:
            print("  ", r["text"])
    return kept


def naive(calls: int = 10) -> list[dict]:
    rows = []
    for seed in range(calls):
        text = ask("Придумай 10 разных сообщений от рабочих завода о поломках станков: токарных, фрезерных, сверлильных, "
                   "шлифовальных и прессов. Каждое с новой строки, без нумерации.",
                   temperature=0.8, seed=seed, max_tokens=700)
        rows += [{"text": clean(line)} for line in text.splitlines() if len(line) > 15]
    return rows


def seeded(n: int = 120, seed: int = 0) -> list[dict]:
    rng, rows = random.Random(seed), []
    for i in range(n):
        letter, unit, priority = rng.choice(list(NAMES)), rng.choice(list(PHRASES)), rng.choice([1, 2, 3])
        number, author = rng.randint(1, 40), rng.choice(AUTHORS)
        idea = rng.choice(PHRASES[unit][priority])
        text = ask(f"Напиши одно сообщение из цеха в ремонтную службу.\nСтанок: {NAMES[letter]} {number}. Узел: {unit}.\n"
                   f"Положение: {MEANING[priority]}. Другой пример на эту тему: «{idea}», придумай иную поломку.\n"
                   f"Кто пишет: {author}.\nТолько текст сообщения, одна или две фразы, без приветствия и подписи.",
                   temperature=0.9, seed=seed + i, max_tokens=90)
        rows.append({"text": " ".join(text.split()).strip("«»\""), "card": f"{letter}-{number} | {unit} | {priority}",
                     "author": author.split(",")[0]})
        if i % 20 == 0:
            print(i, rows[-1], flush=True)
    return rows


if __name__ == "__main__":
    way, started = sys.argv[1], time.time()
    made = {"naive": naive, "seeded": seeded}[way]()
    if way == "seeded":  # goes to training
        made = without_leaks(made)
    (DATA / f"{way}.jsonl").write_text("".join(json.dumps(r, ensure_ascii=False) + "\n" for r in made), encoding="utf-8")
    print(way, len(made), "requests,", round(time.time() - started), "s")
    assert not made or len(fields(made[0].get("card", "a|b|c"))) == 3
