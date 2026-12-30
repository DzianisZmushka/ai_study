"""Two halves of RAG are measured apart. AI has one number, "68% right", and nobody knows whether to repair the search or the
prompt. Make a report that says it.

rows: {"question", "kind", "evidence": a passage that has the answer or None (no answer in the documents),
"found": [texts of the pieces given to the model], "right": bool — is the final answer right (a refusal is right when
evidence is None)}.

retrieved(row): is the evidence in one of the pieces? Compare without the difference in spaces and line breaks.
None if evidence is None.

report(rows) returns:
  "right": the share of all the rows with a right answer;
  "recall": the share of the rows with evidence where it was retrieved;
  "generation": the share of right answers among the rows where the evidence was retrieved;
  "lucky": how many answers are right although the evidence was not retrieved;
  "refusal": the share of right answers among the rows without evidence;
  "fix": what costs more answers — "поиск" if the wrong rows without the retrieved evidence are more than the wrong rows
   with it, "генерация" if there are fewer, "поровну" if equal. Rows without evidence are not counted here.
A share of an empty group is None.
"""


def retrieved(row: dict) -> bool | None:
    return bool(row["found"])


def report(rows: list[dict]) -> dict:
    return {"right": sum(r["right"] for r in rows) / len(rows)}
