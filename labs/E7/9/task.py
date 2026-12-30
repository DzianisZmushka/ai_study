"""Where did it break? AI looks at a wrong answer and changes the prompt. Every time. Find the first broken step.

trace is one wrong answer with everything that happened on the way:
{"evidence": the passage with the answer, "sources": [texts of the original documents], "parsed": [texts after the parser],
 "chunks": [all the pieces of the index], "ranked": [pieces in the order of the search, the best first],
 "k": how many of them were taken, "prompt": the prompt that was sent, "answer": the answer}

where(trace) returns the name of the FIRST step that lost the evidence (compare without the difference in spaces, line breaks and case):
  "нет в базе"  — it is in none of the sources;
  "парсинг"     — in the sources, but in none of the parsed texts;
  "чанкинг"     — parsed, but in none of the pieces: it was cut;
  "поиск"       — in the pieces, but in none of ranked[:k];
  "сборка"      — found, but not in the prompt;
  "генерация"   — it was in the prompt, and the answer is still wrong.

advice(trace): for "поиск" returns "место N": the place of the first piece with the evidence in ranked, from 1, or
"нет в выдаче" if it is not in ranked at all. For the other steps: "".

summary(traces): [(step, count)], the most frequent first, equal: in the order of the steps above. Steps with 0 are skipped.
"""

STEPS = ["нет в базе", "парсинг", "чанкинг", "поиск", "сборка", "генерация"]


def where(trace: dict) -> str:
    return "генерация"


def advice(trace: dict) -> str:
    return ""


def summary(traces: list[dict]) -> list[tuple[str, int]]:
    return [(step, sum(where(t) == step for t in traces)) for step in STEPS]
