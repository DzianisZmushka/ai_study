from collections.abc import Callable

import numpy as np

PROMPT = """Ответь на вопрос клиента коротко и только по тексту ниже. Если ответа в тексте нет, напиши: «В документах этого нет»."""


def cut(text: str, size: int) -> list[str]:
    pieces, now = [], ""
    for line in text.splitlines():
        if now and len(now) + 1 + len(line) > size:
            pieces.append(now)
            now = line
        else:
            now = f"{now}\n{line}" if now else line
    return [piece for piece in [*pieces, now] if piece.strip()]


def _unit(vectors) -> np.ndarray:
    matrix = np.array(vectors, dtype=np.float32)
    return matrix / np.linalg.norm(matrix, axis=1, keepdims=True)


class Rag:
    def __init__(self, docs: dict[str, str], embed: Callable, ask: Callable, size: int = 600, k: int = 3):
        self.embed, self.ask, self.k = embed, ask, k
        self.pieces = [(name, piece) for name, text in docs.items() for piece in cut(text, size)]
        self.matrix = _unit(embed([piece for _, piece in self.pieces]))

    def find(self, question: str) -> list[dict]:
        scores = self.matrix @ _unit(self.embed([question]))[0]
        return [{"doc": self.pieces[i][0], "text": self.pieces[i][1], "score": float(scores[i])}
                for i in np.argsort(-scores)[:self.k]]

    def answer(self, question: str) -> dict:
        found = self.find(question)
        context = "\n\n".join(f"[{f['doc']}]\n{f['text']}" for f in found)
        return {"answer": self.ask(f"{PROMPT}\n\n{context}\n\nВопрос: {question}"),
                "sources": list(dict.fromkeys(f["doc"] for f in found))}
