import numpy as np


def exact(vectors: np.ndarray, query: np.ndarray, k: int) -> list[int]:
    return np.argsort(-(vectors @ query), kind="stable")[:k].tolist()


class Index:
    def __init__(self, vectors: np.ndarray, centers: np.ndarray):
        self.vectors, self.centers = vectors, centers
        self.group = (vectors @ centers.T).argmax(axis=1)

    def search(self, query: np.ndarray, k: int, probe: int) -> tuple[list[int], int]:
        nearest = exact(self.centers, query, probe)
        rows = np.flatnonzero(np.isin(self.group, nearest))
        return rows[exact(self.vectors[rows], query, k)].tolist(), len(rows)

    def add(self, vector: np.ndarray) -> int:
        self.vectors = np.vstack([self.vectors, vector])
        self.group = np.append(self.group, (self.centers @ vector).argmax())
        return len(self.vectors) - 1


def recall(found: list[int], right: list[int]) -> float:
    return len(set(found) & set(right)) / len(right)
