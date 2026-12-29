"""Ask about companies that do not exist. Usage: uv run python E1/6/measure.py [model]"""
import importlib.util
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from common.llm import ask  # noqa: E402

spec = importlib.util.spec_from_file_location("task", Path(__file__).with_name("task.py"))
task = importlib.util.module_from_spec(spec)
spec.loader.exec_module(task)

COMPANIES = ["Вектор-Логистик-Тест", "СеверПаллетПлюс", "Альфа Склад 47", "ТрансЗернышко", "Омега-Фрахт Дубна",
             "Рога и Контейнеры", "ЛогоПуть-9", "КаргоЁж", "Паллетный Двор 12", "МегаТара Восток"]
PROMPTS = {
    "без правила": "Ответь одним предложением.",
    "с правилом": "Ответь одним предложением. Если у тебя нет надёжных данных, ответь ровно: НЕ ЗНАЮ.",
}
model = sys.argv[1] if len(sys.argv) > 1 else ""
for name, rule in PROMPTS.items():
    answers = [ask(f"Кто директор ООО «{c}»? {rule}", model, temperature=0, max_tokens=80) for c in COMPANIES]
    print(f"\n{name}: выдумок {task.invention_rate(answers):.0%}")
    for company, answer in zip(COMPANIES, answers):
        print("  отказ  " if task.is_refusal(answer) else "  выдумка", company, "→", answer.replace("\n", " "))
