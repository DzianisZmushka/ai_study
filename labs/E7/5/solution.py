import re
from collections.abc import Callable

POINTERS = {"это", "этот", "эта", "эти", "этого", "он", "она", "оно", "они", "его", "её", "ее", "их", "там", "туда", "тогда", "такой", "такая"}
REWRITE = """Перепиши последний вопрос клиента так, чтобы он был понятен без диалога: подставь, о чём идёт речь. Ничего не добавляй и не отвечай на вопрос. Верни только вопрос, одной строкой.

Диалог:
{history}

Последний вопрос: {question}"""
VARIANTS = """Напиши {n} других формулировки вопроса для поиска по документам компании: другими словами, как это могло быть написано в инструкции или договоре. Каждая с новой строки, без пояснений.

Вопрос: {question}"""


def needs_history(question: str, history: list[dict]) -> bool:
    words = re.findall(r"[^\W_]+(?:-[^\W_]+)*", question.lower())
    return bool(history) and (len(words) <= 4 or not POINTERS.isdisjoint(words))


def rewrite(question: str, history: list[dict], ask: Callable[[str], str]) -> str:
    if not needs_history(question, history):
        return question
    lines = "\n".join(f"{m['role']}: {m['content']}" for m in history[-4:])
    try:
        answer = ask(REWRITE.format(history=lines, question=question))
    except Exception as error:  # the search must work without the rewriting
        print(f"rewrite failed: {type(error).__name__}")
        return question
    first = next((line for line in answer.splitlines() if line.strip()), "").strip(" \t«»\"")
    return first if 0 < len(first) <= 200 else question


def variants(question: str, ask: Callable[[str], str], n: int = 3) -> list[str]:
    try:
        lines = ask(VARIANTS.format(n=n, question=question)).splitlines()
    except Exception as error:
        print(f"variants failed: {type(error).__name__}")
        return [question]
    result, seen = [question], {question.strip().lower()}
    for line in lines:
        text = re.sub(r"^\s*(?:\d+[.)]|[-*•])\s+", "", line).strip()
        if text and text.lower() not in seen and len(result) <= n:
            seen.add(text.lower())
            result.append(text)
    return result
