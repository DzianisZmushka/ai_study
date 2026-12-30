import math
import re
from collections import Counter

import snowballstemmer

_stemmer = snowballstemmer.stemmer("russian")


def stem(word: str) -> str:
    return _stemmer.stemWord(word)


def words(text: str) -> list[str]:
    found = re.findall(r"[^\W_]+(?:[-.][^\W_]+)*", text.lower().replace("ё", "е"))
    return [stem(word) if re.fullmatch("[а-я]+", word) else word for word in found]


class BM25:
    def __init__(self, texts: list[str], k1: float = 1.5, b: float = 0.75):
        self.k1, self.b = k1, b
        self.docs = [Counter(words(text)) for text in texts]
        self.sizes = [doc.total() for doc in self.docs]
        self.average = sum(self.sizes) / len(self.sizes)
        self.with_word = Counter(word for doc in self.docs for word in doc)

    def _score(self, number: int, query: set[str]) -> float:
        doc, score = self.docs[number], 0.0
        for word in query & doc.keys():
            n, f = self.with_word[word], doc[word]
            idf = math.log(1 + (len(self.docs) - n + 0.5) / (n + 0.5))
            score += idf * f * (self.k1 + 1) / (f + self.k1 * (1 - self.b + self.b * self.sizes[number] / self.average))
        return score

    def search(self, query: str, k: int) -> list[tuple[int, float]]:
        terms = set(words(query))
        scores = [(number, self._score(number, terms)) for number in range(len(self.docs))]
        return sorted((pair for pair in scores if pair[1] > 0), key=lambda pair: (-pair[1], pair[0]))[:k]
