"""Who may see what. AI searches everything and then hides what is forbidden. So a client gets two results instead of five,
the old price is mixed with the new one, and one day a bug in the last line shows the secret prices. Filter BEFORE search.

A piece: {"doc", "text", "access", "date": "2025-06-01", "replaced_by": name or None, "vector": numpy array of length 1}.
A user: {"groups": ["all", "staff"]}. "all" is never given by itself: a user without groups sees nothing.

allowed(piece, user, on=None): may this piece be used in the answer?
- its access is in the groups of the user; a piece without "access" is closed for everybody;
- on=None: only the current version, replaced_by is None. on="2025-07-01": the question is about the past, then the
  piece must be dated not later than on, and replaced pieces are allowed.

search(pieces, query, user, k, on=None): the k best of the allowed pieces, the best first (product of vectors). With `on`,
of the documents that replace one another only the newest dated not later than `on` is left: if piece A has
replaced_by=B and B has allowed pieces, the pieces of A are not used. Returns the pieces themselves. No allowed: [].
"""
import numpy as np


def allowed(piece: dict, user: dict, on: str | None = None) -> bool:
    return piece.get("access", "all") in user.get("groups", ["all"])


def search(pieces: list[dict], query: np.ndarray, user: dict, k: int, on: str | None = None) -> list[dict]:
    best = sorted(pieces, key=lambda p: -float(p["vector"] @ query))[:k]
    return [p for p in best if allowed(p, user, on)]
