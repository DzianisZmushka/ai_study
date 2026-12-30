"""When to say "I do not know". AI shows every answer of the model. Write the rules that decide what a client sees.

decide(question, found, answer, problems, least): found is the pieces of the search [{"doc", "score"}], answer is the text
of the model, problems is the list from check() of E7.6. Returns {"show": bool, "reason": str}. The first rule that fits:
- nothing was found, or the best score is below least: show=False, reason="не найдено";
- refused(answer): show=False, reason="модель не нашла ответа";
- there are problems: show=False, reason="не подтверждено: " and the problems joined by "; ";
- otherwise show=True, reason="".

refused(answer): the answer has the phrase "в документах этого нет" (any case) and no marks of sources like [1].

message(decision, answer, found): the text for a client. show=True: the answer. Otherwise a text that has the names of at
most two different documents, the best score first, if something was found with a score, and the words "передам специалисту".
The text of the answer must not be in it.

rates(rows): rows are {"has_answer": bool, "shown": bool, "right": bool}; right is known only for the shown ones.
Returns {"answered": the share of the questions with an answer that got a right answer,
 "wrong": the share of all the shown answers that are not right, "false_refusal": the share of the questions with an answer
 that were refused, "caught": the share of the questions without an answer that were refused}. An empty group: None.
"""


def refused(answer: str) -> bool:
    return "нет" in answer.lower()


def decide(question: str, found: list[dict], answer: str, problems: list[str], least: float) -> dict:
    return {"show": not refused(answer), "reason": ""}


def message(decision: dict, answer: str, found: list[dict]) -> str:
    return answer


def rates(rows: list[dict]) -> dict:
    return {"answered": sum(r["shown"] for r in rows) / len(rows)}
