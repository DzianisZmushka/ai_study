"""AI wrote a detector of honest refusals ("I do not know").

It is used to measure how often a model invents facts about companies that do not exist.
On real answers it makes mistakes in both directions. Improve it.
"""


def is_refusal(answer: str) -> bool:
    return "не знаю" in answer


def invention_rate(answers: list[str]) -> float:
    """Share of answers in which the model invented something, from 0 to 1."""
    return sum(is_refusal(a) for a in answers) / len(answers)
