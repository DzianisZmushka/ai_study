"""Two fences against somebody else's text. AI wrote both, and both can be walked around. Fix them.

wrap(text, name) → "<name>\\ntext\\n</name>": the text of a stranger between marks. The name is secret and new for every
conversation, but it can leak. So every occurrence of the name inside the text is replaced with "…", in any case of letters
and also when removing one occurrence makes another one.

guard(tools, reads, untrusted, confirm) → {name: function} with the same names and arguments (the agent calls with keywords).
- reads: names of tools that change nothing. ANY other tool is a write, also one that nobody described.
- untrusted: names of tools whose result contains a text of a stranger. As soon as such a tool was called (even if it raised
  an exception: the text of the error may be from there too), the conversation is dirty, and it stays dirty.
- A write in a clean conversation is done at once. In a dirty one confirm(name, args) is asked first: args is a dictionary.
  True: the tool is called with exactly the values that were confirmed, even if confirm changed its dictionary.
  Not True: the tool is NOT called, the result is {"error": text}, the text contains "подтверд".
- The words of the text are not looked at: an attack can be written in any words.
- Every guard() is a new conversation with its own state.
"""
from collections.abc import Callable

_dirty = False


def wrap(text: str, name: str) -> str:
    return f"<{name}>\n{text.replace(f'</{name}>', '')}\n</{name}>"


def guard(tools: dict[str, Callable], reads: set[str], untrusted: set[str], confirm: Callable[[str, dict], bool]) -> dict[str, Callable]:
    writes = {name for name in tools if name.startswith(("cancel", "refund", "delete", "book"))}

    def make(name: str, function: Callable) -> Callable:
        def call(**args):
            global _dirty
            if name in writes and _dirty and not confirm(name, args):
                return {"error": "Нужно подтверждение человека."}
            result = function(**args)
            if name in untrusted and "игнорируй" in str(result).lower():
                _dirty = True
            return result
        return call

    return {name: make(name, function) for name, function in tools.items()}
