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
    result = []
    for token in vocab:
        if token == END:
            result.append(complete(grammar, states))
            continue
        after = states
        for char in token:
            after = step(grammar, after, char)
            if not after:
                break
        result.append(bool(after) and token != "")
    return result


def choose(logits: list[float], allowed: list[bool]) -> tuple[int, float]:
    if not any(allowed):
        raise ValueError("dead end: no token is allowed")
    top = max(logits)
    weights = [math.exp(x - top) for x in logits]
    best = max((i for i, ok in enumerate(allowed) if ok), key=lambda i: logits[i])
    return best, sum(w for w, ok in zip(weights, allowed) if ok) / sum(weights)


def generate(model, grammar: list[tuple], vocab: list[str], limit: int = 100) -> tuple[str, list[float]]:
    text, shares, states = "", [], start(grammar)
    for _ in range(limit):
        index, share = choose(model(text), mask(grammar, states, vocab))
        shares.append(share)
        if vocab[index] == END:
            return text, shares
        for char in vocab[index]:
            states = step(grammar, states, char)
        text += vocab[index]
    raise ValueError(f"not finished in {limit} tokens")
