"""Search by words. AI counts common words, so a long article about everything wins, and "E12" is not found
because of a comma. Write BM25.

words(text): the text in lower case is cut into words: letters and digits, with "-" or "." allowed only INSIDE a word
(zh-5804, 3.2). "ё" becomes "е". Words of Russian letters go through stem(word); others stay as they are.

BM25(texts, k1=1.5, b=0.75).search(query, k): list of (number of the text, score), the best first, equal: by number.
Texts with zero score are not returned. For every different word of the query that is in the text:
    idf = ln(1 + (N - n + 0.5) / (n + 0.5)),  N is the number of texts, n is how many of them have the word
    score += idf * f * (k1 + 1) / (f + k1 * (1 - b + b * length / average length))
f is how many times the word is in the text, length is the number of words in the text.
"""
import snowballstemmer

_stemmer = snowballstemmer.stemmer("russian")


def stem(word: str) -> str:
    """молоко, молока → молок"""
    return _stemmer.stemWord(word)


def words(text: str) -> list[str]:
    return text.lower().split()


class BM25:
    def __init__(self, texts: list[str], k1: float = 1.5, b: float = 0.75):
        self.docs = [words(text) for text in texts]

    def search(self, query: str, k: int) -> list[tuple[int, float]]:
        scores = [sum(doc.count(word) for word in words(query)) for doc in self.docs]
        return sorted(enumerate(scores), key=lambda pair: -pair[1])[:k]
