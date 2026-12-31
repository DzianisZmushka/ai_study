"""The assistant, put together from your parts. A version is a set of settings: every experiment changes one of them."""
import functools
import time

import numpy as np

from index import Index
from parts import DATA, QUERY, USERS, ask, corpus, embed, load

SIMPLE = "Ты помощник сотрудников компании «Рычаг», это прокат строительной техники. Ответь на вопрос по документам."
STRICT = """Ты помощник сотрудников компании «Рычаг», это прокат строительной техники. Ответь на вопрос коротко, одним-двумя предложениями, и только по источникам ниже.
После каждого утверждения поставь номер источника в квадратных скобках, например [2].
Если источники говорят разное, верь тому, у которого дата позже.
Если в источниках нет ответа, напиши только: «В документах этого нет»."""

NAIVE = {"chunk": "500", "words": False, "candidates": 0, "k": 4, "prompt": SIMPLE, "check": False, "rights": False}
SEARCH = {**NAIVE, "chunk": "headings", "words": True, "candidates": 10}  # what the experiments of P2.5 chose
VERSIONS = {
    "naive": NAIVE,
    "headings": {**NAIVE, "chunk": "headings"},
    "hybrid": {**NAIVE, "chunk": "headings", "words": True},
    "rerank": {**NAIVE, "chunk": "headings", "candidates": 10},
    "rerank20": {**NAIVE, "chunk": "headings", "candidates": 20},
    "hybrid+rerank": SEARCH,
    "strict": {**SEARCH, "prompt": STRICT, "check": True},
    "rights": {**SEARCH, "prompt": STRICT, "check": True, "rights": True},
}
FIXES = {"delivery-2025.md": {"replaced_by": "delivery-2026.pdf"}}  # P2.7: what the owner of the documents answered


def _chunk(kind: str):
    if kind == "headings":
        return lambda title, text: load("E7", 3).chunk(title, text, 1000)
    size = int(kind)
    return lambda title, text: [text[i:i + size] for i in range(0, len(text), size)]


@functools.cache
def _reranker():
    from fastembed.rerank.cross_encoder import TextCrossEncoder
    return TextCrossEncoder("BAAI/bge-reranker-v2-m3-int8")


def _score(question: str, texts: list[str]) -> list[float]:
    return list(_reranker().rerank(question, texts))


class Assistant:
    def __init__(self, version: str, docs: list[dict] | None = None):
        self.version, self.set = version, VERSIONS[version]
        docs = corpus() if docs is None else docs
        name = f"index-{self.set['chunk']}{'-rights' if self.set['rights'] else ''}.db"
        self.index = Index(DATA / name, embed, _chunk(self.set["chunk"]), f"qwen3-embedding / {self.set['chunk']} / v1")
        if self.set["rights"]:
            docs = [d | FIXES.get(d["name"], {}) for d in docs]
            self.changes = self.index.sync(docs, load("P2", 7).plan)
        elif not self.index.state():
            self.changes = self.index.sync(docs)
        self.pieces = self.index.pieces()
        self._words = {}

    def _visible(self, user: str) -> list[int]:
        if not self.set["rights"]:
            return list(range(len(self.pieces)))
        allowed = load("E7", 4).allowed
        return [i for i, piece in enumerate(self.pieces) if allowed(piece, USERS[user])]

    def find(self, question: str, user: str, k: int = 0) -> list[dict]:
        """The best k pieces. Rights come first: neither the words nor the reranker see a closed piece."""
        ids, k = self._visible(user), k or self.set["k"]
        query = embed([QUERY + question])[0]
        near = {i: float(self.pieces[i]["vector"] @ query) for i in ids}

        def by_meaning(_, n):
            return sorted(ids, key=lambda i: -near[i])[:n]

        def by_words(text, n):
            key = tuple(ids)
            if key not in self._words:
                self._words[key] = load("E6", 5).BM25([self.pieces[i]["text"] for i in ids])
            return [ids[place] for place, _ in self._words[key].search(text, n)]

        if not ids:
            return []
        searches = [by_meaning, by_words] if self.set["words"] else [by_meaning]
        found = load("E6", 6).hybrid(question, searches, max(k, self.set["candidates"], 20))
        if self.set["candidates"]:
            texts = {i: self.pieces[i]["text"] for i in found}
            found = load("E6", 7).rerank(question, found, texts, _score, top=self.set["candidates"], k=k)
        return [{key: self.pieces[i][key] for key in ("doc", "title", "date", "access", "text")} | {"score": near[i]} for i in found[:k]]

    def answer(self, question: str, user: str) -> dict:
        started = time.perf_counter()
        found = self.find(question, user)
        searched = time.perf_counter()
        shown = [{**piece, "doc": f"{piece['title']}, {piece['date'] or 'без даты'}", "file": piece["doc"]} for piece in found]
        text, used = load("E7", 6).context(shown, 8000)
        prompt = f"{self.set['prompt']}\n\nИсточники:\n{text}\n\nВопрос: {question}"
        answer = ask(prompt, "main", temperature=0, max_tokens=300)
        row = {"question": question, "user": user, "version": self.version, "found": [p["doc"] for p in found], "prompt": prompt, "answer": answer,
               "show": True, "reason": "", "message": answer, "search_s": searched - started, "seconds": time.perf_counter() - started}
        if self.set["check"]:
            render = load("P2", 6)
            answer = render.normalize(answer)
            problems = load("E7", 6).check(answer, used)["problems"]
            row |= load("E7", 7).decide(question, found, answer, problems, 0.0)
            row["message"] = render.render(answer, used) if row["show"] else load("E7", 7).message(row, answer, shown)
        return row
