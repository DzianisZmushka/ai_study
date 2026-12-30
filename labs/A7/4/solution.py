import json
from collections import Counter


class Stop(Exception):
    def __init__(self, reason: str):
        super().__init__(f"agent stopped: {reason}")
        self.reason = reason


def _key(tool: str, args: dict) -> str:
    clean = {k: " ".join(v.split()).lower() if isinstance(v, str) else v for k, v in args.items()}
    return json.dumps([tool, clean], sort_keys=True, ensure_ascii=False, default=str)


class Guard:
    def __init__(self, max_steps: int, max_tokens: int, max_repeats: int = 2):
        self.max_steps, self.max_tokens, self.max_repeats = max_steps, max_tokens, max_repeats
        self.steps = self.spent = 0
        self.calls: Counter = Counter()
        self.stopped = None

    def before(self, tool: str, args: dict) -> None:
        key = _key(tool, args)
        if self.steps >= self.max_steps:
            self._stop("steps")
        if self.spent >= self.max_tokens:
            self._stop("tokens")
        if self.calls[key] >= self.max_repeats:
            self._stop("loop")
        self.steps += 1
        self.calls[key] += 1

    def after(self, tokens_in: int, tokens_out: int) -> None:
        self.spent += tokens_in + tokens_out

    def _stop(self, reason: str) -> None:
        self.stopped = reason
        raise Stop(reason)

    def report(self) -> dict:
        return {"steps": self.steps, "tokens": self.spent, "stopped": self.stopped}
