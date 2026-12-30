"""Clean a corpus before pretraining. AI wrote the functions, they work on three documents. Fix them.

`shingles` and `jaccard` are correct, use them: a shingle is a run of n words in a row, without case and punctuation.

signature(parts): MinHash, 112 numbers. Number i is the smallest value of hash function i over all shingles; the functions must be
  independent. The share of equal places in two signatures estimates jaccard of the sets, the error is usually below 0.15.
  The same shingles give the same signature after a restart of Python too: signatures are stored on disk for years.
deduplicate(docs, threshold=0.75): numbers of the documents to keep, in ascending order. A document is dropped if its jaccard
  with an earlier KEPT document is at least the threshold. Signatures are split into 14 bands of 8 numbers; only documents with an
  equal band are compared. 600 documents take no longer than computing their signatures 20 times, so comparing everything
  with everything is not an option.
leaked(exam, train, n=8): numbers of exam documents that share at least one shingle of n words with any training document.
  An exam question quoted inside a long page is a leak too.
"""
import re

import numpy as np

COUNT, BANDS = 112, 14


def shingles(text: str, n: int = 5) -> set[str]:
    words = re.findall(r"\w+", text.lower().replace("ё", "е"))
    return {" ".join(words[i : i + n]) for i in range(max(1, len(words) - n + 1))}


def jaccard(a: set, b: set) -> float:
    return len(a & b) / len(a | b)


def signature(parts: set[str]) -> np.ndarray:
    smallest = min(hash(p) for p in parts)
    return np.array([smallest ^ i for i in range(COUNT)])


def deduplicate(docs: list[str], threshold: float = 0.75) -> list[int]:
    kept, signatures = [], []
    for number, text in enumerate(docs):
        new = signature(shingles(text))
        if all((new == old).mean() < threshold for old in signatures):
            kept.append(number)
        signatures.append(new)
    return kept


def leaked(exam: list[str], train: list[str], n: int = 8) -> list[int]:
    known = set(train)
    return [i for i, text in enumerate(exam) if text in known]
