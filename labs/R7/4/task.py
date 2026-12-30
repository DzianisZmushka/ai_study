"""Constrained decoding by hand: a grammar turns into a mask over the whole vocabulary before every token.

grammar: a list of parts, they go one after another:
    ("text", "abc")            exactly this text
    ("one of", ["a", "ab"])    one of the options, one may be the beginning of another
    ("digits", 1, 3)           from 1 to 3 digits
A state is (number of the part, what is written in this part). There may be several states at once: after "a" the option may be
over or may go on to "ab". start, finished, possible, step and complete work with one character, they are correct.

mask(grammar, states, vocab) → list of bool, one per token. A token is a string of ANY length and may cross the border of parts:
    `5}` closes a number and an object. It is allowed if every its character can be written. The token END is allowed only when
    the whole grammar is complete. The empty string is never allowed.
choose(logits, allowed) → (number of the allowed token with the largest logit, share). share: the probability (softmax of all the
    logits) that the model gave to all allowed tokens together. Nothing is allowed: ValueError.
generate(model, grammar, vocab, limit=100) → (text, list of shares). model(text) → logits. Stops at END, END is not in the text,
    its share is in the list. No END in `limit` tokens: ValueError.
"""
import math

END = "<end>"


def start(grammar: list[tuple]) -> set:
    return {(0, "")} if grammar else {(0, None)}


def finished(part: tuple, written: str) -> bool:
    kind, *rest = part
    if kind == "text":
        return written == rest[0]
    if kind == "one of":
        return written in rest[0]
    return rest[0] <= len(written) <= rest[1]


def possible(part: tuple, written: str) -> bool:
    kind, *rest = part
    if kind == "text":
        return rest[0].startswith(written)
    if kind == "one of":
        return any(option.startswith(written) for option in rest[0])
    return len(written) <= rest[1] and all(c in "0123456789" for c in written)


def step(grammar: list[tuple], states: set, char: str) -> set:
    result = set()
    for index, written in states:
        while index < len(grammar):
            if possible(grammar[index], written + char):
                result.add((index, written + char))
            if not finished(grammar[index], written):
                break
            index, written = index + 1, ""  # this part may be over, the character may belong to the next one
    return result


def complete(grammar: list[tuple], states: set) -> bool:
    for index, written in states:
        while index < len(grammar) and finished(grammar[index], written):
            index, written = index + 1, ""
        if index == len(grammar):
            return True
    return False


def mask(grammar: list[tuple], states: set, vocab: list[str]) -> list[bool]:
    return [token == END or bool(token and step(grammar, states, token[0])) for token in vocab]


def choose(logits: list[float], allowed: list[bool]) -> tuple[int, float]:
    weights = [math.exp(x) for x in logits]
    best = logits.index(max(logits))
    if not allowed[best]:
        best = allowed.index(True)
    return best, weights[best] / sum(weights)


def generate(model, grammar: list[tuple], vocab: list[str], limit: int = 100) -> tuple[str, list[float]]:
    text, shares, states = "", [], start(grammar)
    for _ in range(limit):
        index, share = choose(model(text), mask(grammar, states, vocab))
        shares.append(share)
        if vocab[index] == END:
            break
        for char in vocab[index]:
            states = step(grammar, states, char)
        text += vocab[index]
    return text, shares
