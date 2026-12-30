import json
import secrets
from collections.abc import Callable
from pathlib import Path


def decide(name: str, args: dict, policy: dict) -> str:
    rule = policy.get(name, "deny")
    if isinstance(rule, str):
        return rule
    values = [(args.get(key), top) for key, top in rule["max"].items()]
    if any(not isinstance(v, (int, float)) or isinstance(v, bool) or not v >= 0 for v, _ in values):
        return "deny"
    return rule["above"] if any(v > top for v, top in values) else "allow"


def safe_path(root: Path, name: str) -> Path:
    root = root.resolve()
    path = (root / name).resolve()  # follows links and removes ".."
    if root not in path.parents:
        raise PermissionError(f"{name} is outside the allowed folder")
    return path


def _action(name: str, args: dict) -> str:
    return json.dumps([name, args], sort_keys=True)  # text: 1 and True are different here


class Approvals:
    def __init__(self, clock: Callable[[], float], ttl: float = 600):
        self.clock, self.ttl, self.items = clock, ttl, {}

    def request(self, name: str, args: dict) -> str:
        id = secrets.token_urlsafe(16)
        self.items[id] = {"action": _action(name, args), "time": self.clock(), "approved": False}
        return id

    def approve(self, id: str) -> None:
        self.items[id]["approved"] = True

    def use(self, id: str, name: str, args: dict) -> bool:
        item = self.items.get(id)
        good = bool(item) and item["approved"] and self.clock() - item["time"] <= self.ttl and item["action"] == _action(name, args)
        if good:
            del self.items[id]
        return good
