"""A toy vector index. Comparing a question with every vector is exact but slow. The index looks only into the nearest
groups. AI wrote an index that is fast and loses answers, and nobody has measured how many. Fix it.

All vectors are rows of a numpy array, of length 1.

exact(vectors, query, k): numbers of the k rows with the largest product with query, the best first.

class Index(vectors, centers): centers is an array of rows too. Every vector belongs to the center with the largest product.
  search(query, k, probe): looks only at the vectors of the `probe` centers nearest to query. Returns (numbers of the
  best k rows, the best first, how many vectors were compared). Fewer than k are found: returns what there is.
  add(vector): adds a vector, returns its number. It can be found at once.

recall(found, right): the share of right numbers that are in found.
"""
import numpy as np


def exact(vectors: np.ndarray, query: np.ndarray, k: int) -> list[int]:
    return np.argsort(vectors @ query)[:k].tolist()


class Index:
    def __init__(self, vectors: np.ndarray, centers: np.ndarray):
        self.vectors, self.centers = vectors, centers
        self.group = (vectors @ centers.T).argmax(axis=1)

    def search(self, query: np.ndarray, k: int, probe: int) -> tuple[list[int], int]:
        nearest = (self.centers @ query).argmax()
        rows = np.flatnonzero(self.group == nearest)
        return exact(self.vectors[rows], query, k), len(rows)

    def add(self, vector: np.ndarray) -> int:
        self.vectors = np.vstack([self.vectors, vector])
        return len(self.vectors) - 1


def recall(found: list[int], right: list[int]) -> float:
    return float(found == right)
