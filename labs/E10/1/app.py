"""A web service around the model: the same question through two doors. Needs your task.py.

Start: uv run python E10/1/app.py            then in a second terminal: uv run python E10/1/load.py
POST /ask       the simple way: the connection waits for the whole answer
POST /answers   202 and an id at once; GET /answers/{id} asks how it goes; DELETE /answers/{id} cancels
"""
import importlib.util
import sys
import time
from pathlib import Path

import uvicorn
from fastapi import FastAPI, HTTPException, Response
from openai import AsyncOpenAI
from pydantic import BaseModel, Field

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[1]))
from common.llm import ask, load_profile  # noqa: E402

name = "solution" if "--solution" in sys.argv else "task"
spec = importlib.util.spec_from_file_location("jobs", HERE / f"{name}.py")
desk = importlib.util.module_from_spec(spec)
spec.loader.exec_module(desk)

profile = load_profile("local")
client = AsyncOpenAI(base_url=profile.base_url, api_key="ollama", timeout=120, max_retries=0)
PARAMS = {"max_tokens": 120, "temperature": 0}
stats = {"answers": 0, "last": 0.0}


class Question(BaseModel):
    text: str = Field(max_length=2000)


def count() -> None:
    stats["answers"] += 1
    stats["last"] = time.time()


async def work(text: str) -> str:
    reply = await client.chat.completions.create(model=profile.model, messages=[{"role": "user", "content": text}],
                                                 **PARAMS, **profile.extra)
    count()
    return reply.choices[0].message.content or ""


jobs = desk.Jobs(work, places=1, waiting=2, patience=60)
app = FastAPI()


@app.post("/ask")
def simple(question: Question) -> dict:
    text = ask(question.text, **PARAMS)
    count()
    return {"result": text}


@app.post("/answers", status_code=202)
async def create(question: Question, response: Response) -> dict:
    try:
        id = jobs.submit(question.text)
    except desk.Full as full:
        raise HTTPException(503, "busy", headers={"Retry-After": str(full.retry_after)})
    response.headers["Location"] = f"/answers/{id}"
    return {"id": id}


@app.get("/answers/{id}")
async def look(id: str) -> dict:
    if (job := jobs.status(id)) is None:
        raise HTTPException(404, "no such answer")
    return job


@app.delete("/answers/{id}", status_code=204)
async def cancel(id: str) -> None:
    if not jobs.cancel(id):
        raise HTTPException(409, "nothing to cancel")


@app.get("/stats")
def show() -> dict:
    return stats


if __name__ == "__main__":
    uvicorn.run(app, host="127.0.0.1", port=8010, log_level="warning")
