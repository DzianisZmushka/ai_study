from collections.abc import Callable

END = "<end>"


def _can_finish(rest: str, vocab: list[str]) -> bool:
    return rest == "" or any(token and rest.startswith(token) and _can_finish(rest[len(token):], vocab)
                             for token in vocab)


def allowed(prefix: str, options: list[str], vocab: list[str]) -> set[str]:
    result = {token for token in vocab for option in options
              if option.startswith(prefix + token) and _can_finish(option[len(prefix + token):], vocab)}
    return result | ({END} if prefix in options else set())


def decode(options: list[str], vocab: list[str], scores: Callable[[str], dict[str, float]]) -> str:
    text = ""
    while True:
        table, mask = scores(text), allowed(text, options, vocab)
        token = max(mask, key=table.get)
        if token == END:
            return text
        text += token
