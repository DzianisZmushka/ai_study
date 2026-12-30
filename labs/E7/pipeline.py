"""The whole RAG from your parts: chunk (E7.3), search with rights (E7.4), context and check (E7.6), decide (E7.7)."""
from parts import ask, documents, embed, embed_query, load

PROMPT = """Ты отвечаешь клиентам компании «Бариста». Ответь на вопрос коротко, одним-двумя предложениями, и только по источникам ниже.
После каждого утверждения поставь номер источника в квадратных скобках, например [2].
Если в источниках нет ответа, напиши только: «В документах этого нет»."""
CLIENT = {"groups": ["all"]}


class Rag:
    def __init__(self, role: str = "main", k: int = 4, limit: int = 6000, least: float = 0.0):
        self.role, self.k, self.limit, self.least = role, k, limit, least
        self.search, self.sources, self.answers = load(4), load(6), load(7)
        chunk = load(3).chunk
        self.pieces = [{"doc": d["name"], "access": d["access"], "date": d["date"], "replaced_by": d["replaced_by"], "text": text}
                       for d in documents() for text in chunk(d["title"], d["text"], 1000)]
        for piece, vector in zip(self.pieces, embed([p["text"] for p in self.pieces])):
            piece["vector"] = vector

    def find(self, question: str, k: int = 0) -> list[dict]:
        query = embed_query(question)
        found = self.search.search(self.pieces, query, CLIENT, k or self.k)
        return [{"doc": p["doc"], "text": p["text"], "score": float(p["vector"] @ query)} for p in found]

    def answer(self, question: str) -> dict:
        found = self.find(question)
        text, used = self.sources.context(found, self.limit)
        prompt = f"{PROMPT}\n\nИсточники:\n{text}\n\nВопрос: {question}"
        answer = ask(prompt, self.role)
        problems = self.sources.check(answer, used)["problems"]
        decision = self.answers.decide(question, found, answer, problems, self.least)
        return {"question": question, "found": found, "prompt": prompt, "answer": answer, "problems": problems, **decision,
                "message": self.answers.message(decision, answer, found)}
