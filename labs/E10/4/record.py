"""An assistant on the documents of «Бариста» that writes a trace of every request. Needs your task.py.

Usage: uv run python E10/4/record.py          ten questions, six minutes on 3 CPU cores; the trace goes to E10/4/mine.jsonl
"""
import importlib.util
import json
import re
import sys
import time
from pathlib import Path

import numpy as np
from openai import APITimeoutError

HERE = Path(__file__).resolve().parent
LABS = HERE.parents[1]
sys.path.insert(0, str(LABS))
from common.llm import embed, load_profile, make_client, resolve_model  # noqa: E402

SOLUTION = "--solution" in sys.argv
spec = importlib.util.spec_from_file_location("tracer", HERE / ("solution.py" if SOLUTION else "task.py"))
module = importlib.util.module_from_spec(spec)
spec.loader.exec_module(module)

OUT = HERE / ("traces.jsonl" if SOLUTION else "mine.jsonl")
OUT.write_text("", encoding="utf-8")


def write(span: dict) -> None:
    span["start"], span["seconds"] = round(span["start"], 2), round(span["seconds"], 2)
    with OUT.open("a", encoding="utf-8") as file:
        file.write(json.dumps(span, ensure_ascii=False) + "\n")


tracer = module.Tracer(write, clock=time.time)
profile = load_profile("local")
client = make_client(profile).with_options(max_retries=0)  # by default it repeats a timeout twice and tells nobody
QUESTIONS = ["сколько минут идёт программа чистки от накипи", "машину привезли с мороза, можно сразу включать?",
             "на экране E11, что делать", "за сколько предупредить, чтобы уйти с обслуживания",
             "входит ли обучение сотрудников в договор", "какая гарантия на Verde Pro",
             "расторгаем «Полный» через три месяца, нам меняли бойлер за 30 000, что должны",
             "опиши подробно, как вернуть машину, если она не подошла", "есть ли у вас доставка в Казахстан",
             "у нас тариф «Полный», сломались в 15:00, когда приедет мастер"]
RULES = ("Ты отвечаешь клиентам компании «Бариста». Ответь коротко и только по источникам, после утверждения ставь "
         "номер источника, например [2]. Нет ответа в источниках — напиши: «В документах этого нет».")


def pieces() -> list[str]:
    result = []
    for path in sorted((LABS / "E7" / "docs").glob("*.md")):
        head, text = path.read_text(encoding="utf-8").split("---\n", 2)[1:]
        if "access: all" in head and "replaced_by" not in head:
            block = ""
            for part in text.strip().split("\n\n"):
                if len(block) + len(part) > 900 and block:
                    result.append(block)
                    block = ""
                block += part + "\n\n"
            result.append(block)
    return result


def chat(step: str, messages: list[dict], attempts: int = 2, timeout: float = 25, **params) -> str:
    """One logical call. Every attempt is a separate span inside it, otherwise a repeated call looks like a slow one."""
    with tracer.span(f"chat {step}", {"gen_ai.operation.name": "chat", "gen_ai.provider.name": "ollama",
                                      "gen_ai.request.model": profile.model,
                                      "gen_ai.input.messages": json.dumps(messages, ensure_ascii=False)}) as span:
        for number in range(1, attempts + 1):
            try:
                with tracer.span("attempt", {"app.attempt": number}):
                    reply = client.chat.completions.create(model=profile.model, messages=messages, temperature=0,
                                                           timeout=timeout, **profile.extra, **params)
                break
            except APITimeoutError:
                if number == attempts:
                    raise
        text = reply.choices[0].message.content or ""
        span.set("gen_ai.usage.input_tokens", reply.usage.prompt_tokens)
        span.set("gen_ai.usage.output_tokens", reply.usage.completion_tokens)
        span.set("gen_ai.response.finish_reasons", [reply.choices[0].finish_reason])
        span.set("gen_ai.output.messages", text)
        return text


def request(question: str) -> str:
    with tracer.span("request", {"app.question.length": len(question)}) as root:
        better = chat("rewrite", [{"role": "user", "content": "Перепиши вопрос клиента для поиска по документам. "
                                   f"Только вопрос, одной строкой.\n\n{question}"}], max_tokens=60)
        with tracer.span("search") as span:
            with tracer.span("embeddings", {"gen_ai.operation.name": "embeddings", "gen_ai.provider.name": "ollama",
                                             "gen_ai.request.model": resolve_model("embed")}):
                query = np.array(embed([f"Instruct: Given a question, find the passage that answers it\nQuery:{better}"])[0])
            order = np.argsort(-(MATRIX @ query))[:4]
            found = [PIECES[i] for i in order]
            span.set("app.search.found", [int(i) for i in order])
            span.set("app.search.best", round(float((MATRIX @ query).max()), 3))
        sources = "\n\n".join(f"[{n}] {text}" for n, text in enumerate(found, 1))
        answer = chat("answer", [{"role": "system", "content": RULES},
                                 {"role": "user", "content": f"Источники:\n{sources}\n\nВопрос: {question}"}], max_tokens=150)
        verdict = chat("check", [{"role": "user", "content": f"Источники:\n{sources}\n\nОтвет: {answer}\n\n"
                                  "Подтверждён ли ответ источниками? Одно слово: да или нет."}], max_tokens=3)
        with tracer.span("format"):
            marks = [int(m) for m in re.findall(r"\[(\d)\]", answer)]
        root.set("app.citations", marks)
        root.set("app.confirmed", verdict.strip().lower().startswith("да"))
        return answer


PIECES = pieces()
MATRIX = np.array(embed(PIECES))
print(f"кусков {len(PIECES)}")
for question in QUESTIONS:
    started = time.time()
    try:
        print(f"{time.time() - started:5.1f} {question} -> {request(question)!r} [{time.time() - started:.1f} с]", flush=True)
    except APITimeoutError:
        print(f"{question} -> время вышло [{time.time() - started:.1f} с]", flush=True)
