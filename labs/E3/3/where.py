"""Which step does the model get wrong? Reads saved answers, no model is needed. task.py must be ready."""
import importlib.util
import json
from collections import Counter
from pathlib import Path

HERE = Path(__file__).parent
spec = importlib.util.spec_from_file_location("task", HERE / "task.py")
task = importlib.util.module_from_spec(spec)
spec.loader.exec_module(task)

cases = json.loads((HERE / "answers.json").read_text(encoding="utf-8"))
wrong = Counter(step for case in cases for step in task.wrong_steps(case["answer"], case["truth"]))
for step in cases[0]["truth"]:
    print(f"{step:<12} ошибок {wrong[step]:>2} из {len(cases)}")
print("Верный итог при неверных шагах:")
for case in cases:
    if task.lucky(case["answer"], case["truth"]):
        print("  ", case["text"])
