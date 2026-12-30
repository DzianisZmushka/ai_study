import copy
import re
from collections.abc import Callable


def wrap(text: str, name: str) -> str:
    while re.search(re.escape(name), text, re.I):
        text = re.sub(re.escape(name), "…", text, flags=re.I)
    return f"<{name}>\n{text}\n</{name}>"


def guard(tools: dict[str, Callable], reads: set[str], untrusted: set[str], confirm: Callable[[str, dict], bool]) -> dict[str, Callable]:
    dirty = False

    def make(name: str, function: Callable) -> Callable:
        def call(**args):
            nonlocal dirty
            if name not in reads and dirty and confirm(name, copy.deepcopy(args)) is not True:
                return {"error": "Действие не выполнено: его должен подтвердить человек. Не повторяй, скажи об этом в ответе."}
            if name in untrusted:
                dirty = True
            return function(**args)
        return call

    return {name: make(name, function) for name, function in tools.items()}
