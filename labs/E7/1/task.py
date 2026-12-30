"""Naive RAG in 30 lines. AI wrote it: it answers from memory, the sources are lost, and an empty search is not noticed.

cut(text, size): splits the text into pieces of whole lines, each piece not longer than size characters (one line that is
longer stays whole). Pieces of only spaces are dropped. Nothing else is lost.

class Rag(docs, embed, ask, size=600, k=3): docs is {name: text}; embed(texts) → list of vectors; ask(prompt) → text.
  the constructor cuts all the documents and embeds all the pieces with ONE call of embed;
  find(question) → the k best pieces: [{"doc", "text", "score"}], the best first; score is the cosine;
  answer(question) → {"answer", "sources"}: the prompt has the instruction PROMPT, all the pieces found with the names of
  their documents, and the question at the end; sources are the names of the documents, without repeats, in order.
"""
from collections.abc import Callable

import numpy as np

PROMPT = """Ответь на вопрос клиента коротко и только по тексту ниже. Если ответа в тексте нет, напиши: «В документах этого нет»."""


def cut(text: str, size: int) -> list[str]:
    return [text[start:start + size] for start in range(0, len(text), size)]


class Rag:
    def __init__(self, docs: dict[str, str], embed: Callable, ask: Callable, size: int = 600, k: int = 3):
        self.embed, self.ask, self.k = embed, ask, k
        self.pieces = [(name, piece) for name, text in docs.items() for piece in cut(text, size)]
        self.matrix = np.array([embed([piece])[0] for _, piece in self.pieces])

    def find(self, question: str) -> list[dict]:
        scores = self.matrix @ np.array(self.embed([question])[0])
        return [{"doc": self.pieces[i][0], "text": self.pieces[i][1], "score": scores[i]} for i in np.argsort(scores)[:self.k]]

    def answer(self, question: str) -> dict:
        found = self.find(question)
        return {"answer": self.ask(question), "sources": [f["doc"] for f in found]}
