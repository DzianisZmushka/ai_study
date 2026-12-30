"""A toy version of constrained decoding: the model may write only one of the allowed strings. AI wrote it.
Sometimes it goes into a dead end, sometimes it cannot finish. Fix it.

allowed(prefix, options, vocab) returns the set of tokens that may be written next:
- a token is allowed if prefix + token is a beginning of some option (or the whole option);
- END is allowed only if prefix is a whole option.
- a token is NOT allowed if after it no option can be completed from the tokens of vocab (a dead end).

decode(options, vocab, scores) writes the answer: scores(prefix) returns {token: score} for ALL tokens of vocab
and END. Take the allowed token with the best score until END is taken. Return the string.
"""
from collections.abc import Callable

END = "<end>"


def allowed(prefix: str, options: list[str], vocab: list[str]) -> set[str]:
    result = {token for token in vocab if any(option.startswith(prefix + token) for option in options)}
    return result or {END}


def decode(options: list[str], vocab: list[str], scores: Callable[[str], dict[str, float]]) -> str:
    text = ""
    while True:
        table = scores(text)
        token = max(table, key=table.get)
        if token not in allowed(text, options, vocab):
            token = sorted(allowed(text, options, vocab))[0]
        if token == END:
            return text
        text += token
