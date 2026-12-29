"""AI wrote a filter for a streaming chat. The bot must never promise what it cannot do,
so the text is checked before the user sees it. In production forbidden phrases still leak.

safe_stream must:
- yield whole sentences: text up to ".", "!" or "?" followed by whitespace, or the end of the stream;
- check each sentence with is_allowed before yielding it;
- on the first forbidden sentence yield STOPPED and stop reading the source;
- lose no characters: joined output of a good answer equals the joined input.
"""
from collections.abc import Callable, Iterable, Iterator

STOPPED = "[ответ остановлен, подключаю оператора]"


def safe_stream(pieces: Iterable[str], is_allowed: Callable[[str], bool]) -> Iterator[str]:
    for piece in pieces:
        if is_allowed(piece):
            yield piece
