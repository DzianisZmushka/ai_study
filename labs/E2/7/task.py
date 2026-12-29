"""AI wrote one interface for the local model and a cloud one. The demo works. There are five mistakes.

A provider is any object with:
    name: str
    is_local: bool
    send(messages, **params) -> dict     raw answer: {"content", "finish", "in", "out"}
send raises Temporary (overloaded, timeout) or Permanent (bad request, wrong key).

LLM.ask must:
- try providers in order and return Answer, the same type for every provider;
- go to the next provider only after Temporary; raise the last Temporary if all have failed;
- never send private data to a provider that is not local; raise NoProvider if there is none left;
- raise Truncated if finish is "length".
"""
from dataclasses import dataclass


class Temporary(Exception): ...
class Permanent(Exception): ...
class Truncated(Exception): ...
class NoProvider(Exception): ...


@dataclass
class Answer:
    text: str
    provider: str
    tokens_in: int
    tokens_out: int


class LLM:
    def __init__(self, providers: list):
        self.providers = providers

    def ask(self, messages: list[dict], *, private: bool = False, **params) -> Answer:
        for provider in self.providers:
            try:
                return provider.send(messages, **params)
            except Exception:
                continue
        return None
