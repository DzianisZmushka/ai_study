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
        allowed = [p for p in self.providers if p.is_local or not private]
        if not allowed:
            raise NoProvider("private data needs a local provider")
        for provider in allowed:
            try:
                raw = provider.send(messages, **params)
            except Temporary as error:
                last = error
                continue
            if raw["finish"] == "length":
                raise Truncated(f"{provider.name}: answer is cut, raise max_tokens")
            return Answer(raw["content"], provider.name, raw["in"], raw["out"])
        raise last
