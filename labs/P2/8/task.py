"""Why did the assistant fail? AI blames the model for every wrong answer and counts a hidden wrong answer like one that was shown.

A row is one question of a run: {"fact", "right": is the answer of the model right, "show": was it shown, "leak": did closed
text get into the answer, "evidence": the phrase with the answer or None if there must be no answer, "docs": texts of the documents
the user may see, "pieces": texts of their pieces in the index, "prompt": what was sent to the model}.
Phrases are compared without regard to letter case, spaces and line breaks.

cause(row) → the first that fits:
  "утечка"       leak, even if the answer was hidden
  for rows without evidence: "" if right or not shown, otherwise "выдумка"
  ""             right and shown
  "зря скрыт"    right, but not shown
  "нет в базе"   the evidence is in none of docs
  "чанкинг"      it is in docs, but in none of pieces
  "поиск"        it is in pieces, but not in the prompt
  "генерация"    it was in the prompt

table(rows) → [{"cause", "n", "shown": how many of them the user saw, "facts": ids in the order of rows}], rows without a cause are
skipped. Order: "утечка" first, then more shown, then more n, then the alphabet.
"""


def cause(row: dict) -> str:
    if row["right"]:
        return ""
    if row["evidence"] and row["evidence"] not in row["prompt"]:
        return "поиск"
    return "генерация"


def table(rows: list[dict]) -> list[dict]:
    groups = {}
    for row in rows:
        groups.setdefault(cause(row), []).append(row["fact"])
    return [{"cause": name, "n": len(ids), "shown": len(ids), "facts": ids} for name, ids in sorted(groups.items(), key=lambda g: -len(g[1]))]
