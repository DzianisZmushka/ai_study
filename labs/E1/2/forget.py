"""Watch the model lose the beginning of a chat. Usage: uv run python E1/2/forget.py"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from common.llm import call  # noqa: E402

START = [
    {"role": "system", "content": "Отвечай коротко."},
    {"role": "user", "content": "Запомни: код склада — 7391."},
    {"role": "assistant", "content": "Запомнил."},
]
QUESTION = [{"role": "user", "content": "Какой код склада? Ответь только числом."}]


def filler(n: int) -> list[dict]:
    chat = []
    for i in range(1, n + 1):
        chat.append({"role": "user", "content": f"Заявка {i}: клиент просит перенести доставку паллет с бытовой химией на следующий вторник, адрес прежний, пропуск уже заказан, водитель должен позвонить за час."})
        chat.append({"role": "assistant", "content": f"Заявка {i} принята, доставка перенесена на вторник, водитель позвонит за час до приезда."})
    return chat


for n in (0, 20, 60):
    response = call(START + filler(n) + QUESTION, temperature=0, max_tokens=20)
    print(f"заявок между: {n:>2} | токенов прочитано: {response.usage.prompt_tokens:>5} | ответ: {response.choices[0].message.content}")
