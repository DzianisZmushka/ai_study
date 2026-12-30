"""Questions that cannot be searched as they are. "А для Verde?" has no meaning without the dialogue. AI rewrites every
question with a model, trusts any answer of it, and one broken answer stops the search.

needs_history(question, history): is it worth calling the model? True only if history is not empty and the question has
at most 4 words, or has one of the words POINTERS (compare whole words, in lower case, without punctuation).

rewrite(question, history, ask): a question that can be understood alone. history is a list of {"role", "content"}.
- needs_history is False: the question itself, ask is not called;
- otherwise ask(prompt) gets the last 4 messages of the history and the question. Take its first line with text, without
  quotes «»"" and spaces at the edges;
- the answer is empty, longer than 200 characters, or ask raised an exception: return the question itself.

variants(question, ask, n): several wordings for the search. The question itself is always first, then not more than n
lines of the answer of ask(prompt), without numbering ("1. ", "2) ", "- "), empty lines and repeats (in any case).
ask raised an exception: only the question.
"""
from collections.abc import Callable

POINTERS = {"это", "этот", "эта", "эти", "этого", "он", "она", "оно", "они", "его", "её", "ее", "их", "там", "туда", "тогда", "такой", "такая"}


def needs_history(question: str, history: list[dict]) -> bool:
    return True


def rewrite(question: str, history: list[dict], ask: Callable[[str], str]) -> str:
    return ask(f"Перепиши вопрос: {question}")


def variants(question: str, ask: Callable[[str], str], n: int = 3) -> list[str]:
    return ask(f"Напиши {n} варианта вопроса: {question}").split("\n")
