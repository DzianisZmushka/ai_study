"""The main model is a teacher: it says which unit is broken and how sure it is. The result is R6/data/teacher.jsonl.

  uv run python R6/7/teacher.py
"""
import json
import math
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from common.llm import call  # noqa: E402
from R6.repairs import DATA, UNITS, load  # noqa: E402

SYSTEM = """Какой узел станка сломан? Ответь только цифрой.
1 гидравлика (масло, давление), 2 шпиндель (биение, шум, подшипник), 3 электрика (провода, пульт, датчики),
4 охлаждение (эмульсия, помпа), 5 пневматика (воздух, пневмозажим), 6 ограждение (дверца, кожух, щиток)."""


def teach(text: str) -> list[float]:
    """Probabilities of the six units. All digits start with different tokens, so one token is enough."""
    choice = call([{"role": "system", "content": SYSTEM}, {"role": "user", "content": text}],
                  temperature=0, max_tokens=1, logprobs=True, top_logprobs=20).choices[0]
    found = {t.token.strip(): math.exp(t.logprob) for t in reversed(choice.logprobs.content[0].top_logprobs)}
    raw = [found.get(str(i + 1), 1e-6) for i in range(len(UNITS))]
    return [round(p / sum(raw), 6) for p in raw]


if __name__ == "__main__":
    started, out = time.time(), []
    for source in ("naive", "seeded", "test"):
        for row in load(source):
            out.append({"source": source, "text": row["text"], "card": row.get("card"), "probs": teach(row["text"])})
    (DATA / "teacher.jsonl").write_text("".join(json.dumps(r, ensure_ascii=False) + "\n" for r in out), encoding="utf-8")
    for source in ("seeded", "test"):
        rows = [r for r in out if r["source"] == source]
        right = sum(UNITS[max(range(6), key=r["probs"].__getitem__)] == r["card"].split(" | ")[1] for r in rows)
        print(source, "right", right, "of", len(rows))
    print(len(out), "answers,", round(time.time() - started), "s")
