"""The same model before and after the training for a dialogue: both continue exactly the same text, without any template.
Needs Ollama and two small models, about 0.8 GB together (the tags are research.base_pair in content/stack.json):
    ollama pull qwen2.5:0.5b-base
    ollama pull qwen2.5:0.5b
Usage: uv run python R5/2/base.py
"""
import json
import urllib.request
from pathlib import Path

STACK = json.loads((Path(__file__).resolve().parents[3] / "content" / "stack.json").read_text(encoding="utf-8"))
PAIR = STACK.get("research", {}).get("base_pair", {"base": "qwen2.5:0.5b-base", "chat": "qwen2.5:0.5b"})

PROMPTS = {
    "unfinished sentence": "Столица Франции — город",
    "question": "Как сбросить пароль от почты?",
    "instruction": "Переведи на английский: Счёт не оплачен.",
    "document as a task": "Вопрос: столица Италии?\nОтвет: Рим\n\nВопрос: столица Испании?\nОтвет: Мадрид\n\nВопрос: столица Франции?\nОтвет:",
    "chat template": "<|im_start|>user\nКак сбросить пароль от почты?<|im_end|>\n<|im_start|>assistant\n",
}


def continue_text(model: str, text: str) -> dict:
    body = {"model": model, "prompt": text, "raw": True, "stream": False, "options": {"temperature": 0, "seed": 0, "num_predict": 60}}
    request = urllib.request.Request("http://127.0.0.1:11434/api/generate", json.dumps(body).encode(), {"Content-Type": "application/json"})
    return json.load(urllib.request.urlopen(request, timeout=300))


for name, prompt in PROMPTS.items():
    print(f"\n=== {name}\n{prompt}")
    for model in (PAIR["base"], PAIR["chat"]):
        answer = continue_text(model, prompt)
        print(f"--- {model} | {answer['eval_count']} tokens, stopped by itself: {answer['done_reason'] == 'stop'}\n{answer['response']!r}")
