import math


def top_tokens(top_logprobs: list[tuple[str, float]]) -> list[tuple[str, float]]:
    result = [(token, round(100 * math.exp(logprob), 1)) for token, logprob in top_logprobs]
    return sorted(result, key=lambda item: -item[1])


def answer_probability(logprobs: list[float]) -> float:
    # Probabilities of consecutive tokens are multiplied; a sum of logarithms does the same.
    return round(100 * math.exp(sum(logprobs)), 1)
