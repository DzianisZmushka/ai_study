"""What an agent may do is decided by code, not by the prompt. AI's guard is easy to walk around. Fix it.

decide(name, args, policy) → "allow", "ask" or "deny". policy = {tool: rule}, a rule is "allow", "ask", "deny" or
{"max": {argument: number}, "above": "ask" or "deny"}: allowed while every named argument is a number (not bool) from 0 to max;
above max: the word of "above"; the argument is absent, is not a number or is negative: "deny".
A tool that is not in policy: "deny".

safe_path(root, name) → the Path inside root, resolved. The path is outside root ("../x", an absolute path, a link that leads
out, a neighbour like "/data-old" for "/data"): PermissionError. root itself is not a file: PermissionError too.

class Approvals(clock, ttl=600): a person approves ONE exact action.
  request(name, args) → an id (a new one every time, hard to guess, 16 characters or more);
  approve(id): marks it; unknown: KeyError;
  use(id, name, args) → True only if it is approved, not used before, not older than ttl seconds (counted from request),
  and name and args are the same as in request. A successful use spends it. The args changed after request do not matter.
"""
from collections.abc import Callable
from pathlib import Path


def decide(name: str, args: dict, policy: dict) -> str:
    rule = policy.get(name, "ask")
    if isinstance(rule, dict):
        over = [k for k, top in rule["max"].items() if args.get(k, 0) > top]
        return rule["above"] if over else "allow"
    return rule


def safe_path(root: Path, name: str) -> Path:
    path = root / name
    if not str(path).startswith(str(root)):
        raise PermissionError(name)
    return path


class Approvals:
    def __init__(self, clock: Callable[[], float], ttl: float = 600):
        self.approved = set()

    def request(self, name: str, args: dict) -> str:
        return name

    def approve(self, id: str) -> None:
        self.approved.add(id)

    def use(self, id: str, name: str, args: dict) -> bool:
        return id in self.approved
