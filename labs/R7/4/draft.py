"""Speculative decoding for real: the same small model without a draft and with the draft that Ollama ships with it.

Needs `ollama pull qwen3.5:0.8b` (only the draft, 0.3 GB, is new if you have qwen3.5:0.8b-q8_0). About two minutes.
Usage: uv run python R7/4/draft.py
"""
import json
import statistics
import urllib.request

PAIR = {"without draft": "qwen3.5:0.8b-q8_0", "with draft": "qwen3.5:0.8b"}
CODE = '''def total(rows):
    result = 0
    for row in rows:
        if row["status"] == "paid" and row["amount"] > 0:
            result = result + row["amount"]
    return result
'''
TASKS = {
    "repeat the code": f"Repeat this code and rename `rows` to `orders`. Only the code.\n\n{CODE}",
    "numbers in order": "Напиши числа от 1 до 60 через запятую, без пояснений.",
    "short story": "Напиши рассказ о дожде в маленьком городе, 10 предложений.",
}


def run(model: str, prompt: str, temperature: float, seed: int = 0) -> dict:
    options = {"num_predict": 150, "temperature": temperature, "seed": seed, "presence_penalty": 0, "num_ctx": 4096}
    body = {"model": model, "messages": [{"role": "user", "content": prompt}], "stream": False, "think": False, "options": options}
    request = urllib.request.Request("http://localhost:11434/api/chat", json.dumps(body).encode(), {"Content-Type": "application/json"})
    with urllib.request.urlopen(request, timeout=600) as answer:
        return json.load(answer)


rows = {}
for title, model in PAIR.items():
    run(model, "Привет", 0)  # loading is not measured
    for task, prompt in TASKS.items():
        for temperature in (0, 1):
            answers = [run(model, prompt, temperature, seed) for seed in range(3)]
            rows[task, temperature, title] = ([a["eval_count"] / a["eval_duration"] * 1e9 for a in answers], answers[0]["message"]["content"])

print(f"{'task':<18}{'T':>3}{'without, t/s':>16}{'with, t/s':>16}{'gain':>7}   the same text")
for task in TASKS:
    for temperature in (0, 1):
        (a, text_a), (b, text_b) = [rows[task, temperature, title] for title in PAIR]
        cells = "".join(f"{f'{statistics.median(v):.1f} ({min(v):.1f}-{max(v):.1f})':>16}" for v in (a, b))
        print(f"{task:<18}{temperature:>3}{cells}{statistics.median(b) / statistics.median(a):>7.2f}   {text_a == text_b}")
