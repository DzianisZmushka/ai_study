"""AI wrote this helper. It shows how sure the model was in its first token.

The API returns logprob: the natural logarithm (base e) of a probability.
The numbers look odd: they do not match what the API documentation promises. Fix the function.
"""
import math


def top_tokens(top_logprobs: list[tuple[str, float]]) -> list[tuple[str, float]]:
    """Return (token, probability in percent), the most probable first."""
    result = [(token, round(100 * 10**logprob, 1)) for token, logprob in top_logprobs]
    return sorted(result, key=lambda item: item[1])


def answer_probability(logprobs: list[float]) -> float:
    """Probability of a whole answer, in percent, from logprobs of its tokens."""
    return round(100 * math.exp(sum(logprobs) / len(logprobs)), 1)
