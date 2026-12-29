"""Send strange requests and see what the server does. Usage: uv run python E2/1/probe.py"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from common.llm import call  # noqa: E402

LETTER = [
    {"role": "system", "content": "Извлеки из письма номер накладной. Ответь только номером."},
    {"role": "user", "content": "Добрый день! По накладной ТН-4471 от 12.03 недостача 2 коробки. Когда довезёте?"},
]
CASES = {
    "обычный запрос": dict(max_tokens=30),
    "max_tokens=5": dict(max_tokens=5),
    'stop=["7"]': dict(stop=["7"]),
    "n=2": dict(n=2),
    "опечатка temprature": dict(extra_body={"temprature": 0}),
    "роль boss": dict(messages=[{**LETTER[0], "role": "boss"}, LETTER[1]]),
    'temperature="hot"': dict(temperature="hot"),
}
for name, params in CASES.items():
    params = {"messages": LETTER, "temperature": 0, "max_tokens": 30} | params
    try:
        r = call(**params)
        texts = [c.message.content for c in r.choices]
        print(f"{name:<22} {texts}  finish_reason={r.choices[0].finish_reason}  токенов={r.usage.completion_tokens}")
    except Exception as error:
        print(f"{name:<22} {type(error).__name__}: {str(error)[:70]}")
