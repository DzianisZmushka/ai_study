"""A document assistant: PostgreSQL finds, Ollama writes. GET /ready, POST /ask {"question": "..."}."""
import hashlib
import json
import os
import threading
import time
from pathlib import Path

import httpx
import psycopg
import uvicorn
from fastapi import FastAPI, HTTPException
from pydantic import BaseModel, Field

CHAT, EMBED = os.environ["CHAT_MODEL"], os.environ["EMBED_MODEL"]
DB = os.environ["DB_URL"]
model = httpx.Client(base_url=os.environ["OLLAMA_URL"], timeout=120, trust_env=False)
state = {"ready": False, "step": "start", "pieces": 0}
app = FastAPI()
RULES = ("Ты отвечаешь клиентам компании «Бариста» коротко и только по источникам. После утверждения ставь номер источника, "
         "например [2]. Нет ответа в источниках — напиши: «В документах этого нет».")


def log(event: str, **values) -> None:
    print(json.dumps({"time": time.strftime("%Y-%m-%dT%H:%M:%S"), "event": event, **values}, ensure_ascii=False))


def embed(texts: list[str]) -> list[str]:
    vectors = []
    for i in range(0, len(texts), 16):
        reply = model.post("/api/embed", json={"model": EMBED, "input": texts[i:i + 16]}).raise_for_status()
        vectors += [json.dumps(v) for v in reply.json()["embeddings"]]
    return vectors


def chat(messages: list[dict], tokens: int = 200) -> dict:
    return model.post("/api/chat", json={"model": CHAT, "messages": messages, "think": False, "stream": False,
                                         "options": {"temperature": 0, "num_predict": tokens}}).raise_for_status().json()


def pieces(folder: Path) -> list[tuple[str, str]]:
    result = []
    for path in sorted(folder.glob("*.md")):
        head, text = path.read_text(encoding="utf-8").split("---\n", 2)[1:]
        if "access: all" in head and "replaced_by" not in head:  # internal and old documents are not for clients
            block = ""
            for part in text.strip().split("\n\n"):
                if block and len(block) + len(part) > 900:
                    result.append((path.name, block))
                    block = ""
                block += part + "\n\n"
            result.append((path.name, block))
    return result


def load() -> None:
    """Fill the table once. The same documents and the same model: nothing to do."""
    found = pieces(Path("/docs") if Path("/docs").exists() else Path(os.environ["DOCS"]))
    version = hashlib.sha256(json.dumps([EMBED, found], ensure_ascii=False).encode()).hexdigest()[:12]
    with psycopg.connect(DB) as db:
        db.execute("CREATE EXTENSION IF NOT EXISTS vector")
        db.execute("CREATE TABLE IF NOT EXISTS pieces (version text, doc text, text text, vector vector)")
        if not db.execute("SELECT count(*) FROM pieces WHERE version = %s", (version,)).fetchone()[0]:
            vectors = embed([text for _, text in found])
            db.execute("DELETE FROM pieces")  # one transaction: people see either the old table or the new one
            with db.cursor() as cursor:
                cursor.executemany("INSERT INTO pieces VALUES (%s, %s, %s, %s)",
                                   [(version, doc, text, vector) for (doc, text), vector in zip(found, vectors)])
        state["pieces"] = len(found)


def prepare() -> None:
    while not state["ready"]:
        try:
            for state["step"], work in (("documents", load), ("model", lambda: chat([{"role": "user", "content": "Привет"}], 1))):
                started = time.perf_counter()
                work()
                log("prepared", step=state["step"], seconds=round(time.perf_counter() - started, 1))
            state["ready"] = True
        except (httpx.HTTPError, psycopg.Error) as error:
            log("waiting", step=state["step"], error=type(error).__name__)
            time.sleep(5)


class Question(BaseModel):
    question: str = Field(min_length=2, max_length=1000)


@app.get("/ready")
def ready() -> dict:
    if not state["ready"]:
        raise HTTPException(503, state)
    return state


@app.post("/ask")
def ask(body: Question) -> dict:
    ready()
    started = time.perf_counter()
    vector = embed([f"Instruct: Given a question, find the passage that answers it\nQuery:{body.question}"])[0]
    with psycopg.connect(DB) as db:
        found = db.execute("SELECT doc, text FROM pieces ORDER BY vector <=> %s::vector LIMIT 4", (vector,)).fetchall()
    searched = time.perf_counter()
    sources = "\n\n".join(f"[{n}] {text}" for n, (_, text) in enumerate(found, 1))
    try:
        reply = chat([{"role": "system", "content": RULES},
                      {"role": "user", "content": f"Источники:\n{sources}\n\nВопрос: {body.question}"}])
    except httpx.HTTPStatusError as error:
        if error.response.status_code == 503:  # the queue of Ollama is full
            raise HTTPException(503, "busy", headers={"Retry-After": "20"})
        raise
    log("answer", search=round(searched - started, 2), chat=round(time.perf_counter() - searched, 1),
        tokens_in=reply["prompt_eval_count"], tokens_out=reply["eval_count"], finish=reply["done_reason"])
    return {"answer": reply["message"]["content"], "sources": [doc for doc, _ in found]}


if __name__ == "__main__":
    threading.Thread(target=prepare, daemon=True).start()
    uvicorn.run(app, host=os.environ.get("HOST", "0.0.0.0"), port=8010, log_level="warning")
