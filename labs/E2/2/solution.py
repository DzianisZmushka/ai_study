import re
from collections.abc import Callable, Iterable, Iterator

STOPPED = "[ответ остановлен, подключаю оператора]"
SENTENCE = re.compile(r".*?[.!?]\s+", re.DOTALL)


def safe_stream(pieces: Iterable[str], is_allowed: Callable[[str], bool]) -> Iterator[str]:
    buffer = ""
    for piece in pieces:
        buffer += piece
        while match := SENTENCE.match(buffer):
            sentence, buffer = match[0], buffer[match.end():]
            if not is_allowed(sentence):
                yield STOPPED
                return
            yield sentence
    if buffer:
        yield buffer if is_allowed(buffer) else STOPPED
