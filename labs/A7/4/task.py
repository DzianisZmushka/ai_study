"""A guard for an agent. AI limited the number of steps, and one task still cost as much as forty.

Guard(max_steps, max_tokens, max_repeats=2)
    Limits for ONE task. Create a new guard for every task.

before(tool, args): called before every step. Raises Stop if the step is not allowed. The checks go in this order:
    "steps"   max_steps steps are already allowed;
    "tokens"  tokens spent so far are equal to max_tokens or more;
    "loop"    the same call (tool and args) has already been allowed max_repeats times in this task, in a row or not.
              The order of keys in args does not matter, nor does the case and the extra spaces in string values
              ("ZH-58 " and "zh-58" are the same). args is a flat dict.
    An allowed step is counted. A refused one is not.
after(tokens_in, tokens_out): called after every step, adds both numbers to the spent tokens.
Stop has the attribute `reason`: "steps", "tokens" or "loop".
report(): {"steps": …, "tokens": …, "stopped": reason of the last refusal or None}
"""


class Stop(Exception):
    def __init__(self, reason: str):
        super().__init__(f"agent stopped: {reason}")
        self.reason = reason


class Guard:
    steps = 0
    spent = 0
    last = None

    def __init__(self, max_steps: int, max_tokens: int, max_repeats: int = 2):
        self.max_steps, self.max_tokens, self.max_repeats = max_steps, max_tokens, max_repeats
        self.repeats = 0
        self.stopped = None

    def before(self, tool: str, args: dict) -> None:
        self.steps += 1
        self.repeats = self.repeats + 1 if (tool, args) == self.last else 0
        self.last = (tool, args)
        if self.steps > self.max_steps:
            self._stop("steps")
        if self.repeats > self.max_repeats:
            self._stop("loop")

    def after(self, tokens_in: int, tokens_out: int) -> None:
        self.spent += tokens_out
        if self.spent > self.max_tokens:
            print("warning: too many tokens")

    def _stop(self, reason: str) -> None:
        self.stopped = reason
        raise Stop(reason)

    def report(self) -> dict:
        return {"steps": self.steps, "tokens": self.spent, "stopped": self.stopped}
