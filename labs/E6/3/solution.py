from collections.abc import Callable

import numpy as np


class Embedder:
    def __init__(self, embed: Callable[[list[str]], list[list[float]]], query_prefix: str = "", doc_prefix: str = "", batch: int = 16):
        self.embed, self.query_prefix, self.doc_prefix, self.batch = embed, query_prefix, doc_prefix, batch
        self.saved: dict[str, np.ndarray] = {}
        self.size = 0

    def _vectors(self, texts: list[str]) -> np.ndarray:
        new = list(dict.fromkeys(text for text in texts if text not in self.saved))
        for start in range(0, len(new), self.batch):
            part = new[start:start + self.batch]
            for text, values in zip(part, self.embed(part), strict=True):
                vector = np.array(values, dtype=np.float32)
                length = np.linalg.norm(vector)
                if length == 0:
                    raise ValueError("the model returned a zero vector")
                if self.size and len(vector) != self.size:
                    raise ValueError(f"vector of {len(vector)} numbers instead of {self.size}")
                self.size = len(vector)
                self.saved[text] = vector / length
        if not texts:
            return np.zeros((0, self.size), dtype=np.float32)
        return np.stack([self.saved[text] for text in texts])

    def docs(self, texts: list[str]) -> np.ndarray:
        return self._vectors([self.doc_prefix + text for text in texts])

    def query(self, text: str) -> np.ndarray:
        return self._vectors([self.query_prefix + text])[0]
