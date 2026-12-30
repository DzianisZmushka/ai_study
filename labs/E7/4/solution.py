import numpy as np


def allowed(piece: dict, user: dict, on: str | None = None) -> bool:
    if piece.get("access") not in user.get("groups", []) or not piece.get("access"):
        return False
    return piece["replaced_by"] is None if on is None else piece["date"] <= on


def search(pieces: list[dict], query: np.ndarray, user: dict, k: int, on: str | None = None) -> list[dict]:
    visible = [p for p in pieces if allowed(p, user, on)]
    names = {p["doc"] for p in visible}
    if on is not None:
        visible = [p for p in visible if p["replaced_by"] not in names]
    return sorted(visible, key=lambda p: -float(p["vector"] @ query))[:k]
