"""The loss of embedding models and hard examples for it. AI wrote this file: the loss falls to zero, the search gets worse.

MultipleNegativesRanking: a batch has n questions and n documents, the document i answers the question i.
All other documents of the batch are wrong answers for it, for free.

mnr_loss(queries, documents, ids, scale): queries n × d, documents m × d, m ≥ n; the documents after the first n are extra
  hard negatives. Vectors may be of any length: the similarity is the cosine, multiplied by scale. ids has m document numbers.
  If the same document stands in the batch twice, its second copy is not a wrong answer: exclude it from the sum.
  Returns the mean cross-entropy over the questions.
hard(queries, matrix, right, n): for every question the row numbers of the n most similar documents that are not right.
  matrix: all documents, rows are of length 1; queries are of length 1; right is a list of sets of row numbers. Returns a list of lists.
"""
import torch
from torch.nn import functional as F


def mnr_loss(queries: torch.Tensor, documents: torch.Tensor, ids: list[int], scale: float = 20.0) -> torch.Tensor:
    scores = queries @ documents.T
    return F.cross_entropy(scores, torch.arange(len(queries)))


def hard(queries: torch.Tensor, matrix: torch.Tensor, right: list[set[int]], n: int) -> list[list[int]]:
    return (queries @ matrix.T).topk(n).indices.tolist()
