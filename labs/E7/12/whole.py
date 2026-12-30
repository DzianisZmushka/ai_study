"""No search at all: all the open documents go into the prompt. 12 questions. The first one is slow, the next ones use the cache.

Usage: uv run python E7/12/whole.py [main|strong]      5-8 minutes, leave it in the background
"""
import json
import sys
import time
import urllib.request
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from parts import QUESTIONS, is_right, public  # noqa: E402 — parts adds the folder labs to the path

from common.llm import resolve_model  # noqa: E402

role = "strong" if "strong" in sys.argv else "main"
text = "\n\n".join(f"### {d['title']}\n{d['text']}" for d in public())
SYSTEM = f"""Ты отвечаешь клиентам компании «Бариста». Ответь коротко и только по документам ниже. Если ответа в них нет, напиши: «В документах этого нет».

{text}"""
print("знаков в документах:", len(text))
good, times = 0, []
rows = QUESTIONS[::3][:12]
for q in rows:
    # the native API: here the size of the context window can be set for one request
    body = {"model": resolve_model(role), "stream": False, "think": False, "options": {"temperature": 0, "num_ctx": 16384, "num_predict": 200},
            "messages": [{"role": "system", "content": SYSTEM}, {"role": "user", "content": q["question"]}]}
    request = urllib.request.Request("http://127.0.0.1:11434/api/chat", json.dumps(body).encode(), {"Content-Type": "application/json"})
    started = time.perf_counter()
    with urllib.request.urlopen(request, timeout=600) as response:
        r = json.load(response)
    times.append(time.perf_counter() - started)
    answer = r["message"]["content"]
    ok = is_right(q, answer)
    good += ok
    print(f"{'+' if ok else '-'} {times[-1]:5.1f} с, из них чтение {r.get('prompt_eval_duration', 0) / 1e9:.0f} с, в промпте токенов {r.get('prompt_eval_count')} | {q['question']} → {answer[:140]!r}", flush=True)
print(f"{role}: верны {good} из {len(rows)}; первый вопрос {times[0]:.0f} с, остальные в среднем {sum(times[1:]) / len(times[1:]):.1f} с")
