"""AI wrote a class that turns texts into vectors for search. It is slow, wastes work and mixes up models. Fix it.

Embedder(embed, query_prefix="", doc_prefix="", batch=16): embed(texts) returns a list of vectors.

docs(texts) and query(text) return a numpy array float32: one row per text, or one vector for a query.
- the right prefix is added to every text;
- every vector is divided by its length, so the product of two vectors is their cosine; a zero vector: ValueError;
- texts go to embed in batches of at most `batch`;
- a text that was already seen (with the same prefix) is not sent again, and a repeat inside one call is sent once;
- all the vectors must have the same size, otherwise ValueError: the model was changed on the way;
- docs([]) returns an array with zero rows and does not call embed.
"""
from collections.abc import Callable

import numpy as np


class Embedder:
    def __init__(self, embed: Callable[[list[str]], list[list[float]]], query_prefix: str = "", doc_prefix: str = "", batch: int = 16):
        self.embed, self.query_prefix, self.doc_prefix, self.batch = embed, query_prefix, doc_prefix, batch

    def docs(self, texts: list[str]) -> np.ndarray:
        return np.array([self.embed([text])[0] for text in texts], dtype=np.float32)

    def query(self, text: str) -> np.ndarray:
        return self.docs([text])[0]
