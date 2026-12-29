"""Add parts of the prompt one by one and count correct answers. About 3 minutes.

Usage: uv run python E3/1/measure.py [model]
"""
import importlib.util
import json
import sys
from pathlib import Path

LABS = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(LABS))
from common.score import score  # noqa: E402

spec = importlib.util.spec_from_file_location("task", Path(__file__).with_name("task.py"))
task = importlib.util.module_from_spec(spec)
spec.loader.exec_module(task)

# The same rules as in task.RULES, but written as a paragraph of definitions.
PROSE = """СТОП — линия стоит сейчас или есть опасность для людей: запах аммиака, дым, искры, снятая защита, неисправные тормоза или аварийная кнопка. Даже если работа продолжается.
РЕМОНТ — оборудование неисправно или портится, но линия работает и людям ничего не грозит.
ЗАМЕТКА — неисправности нет или её уже устранили."""


def prompt(*parts: str):
    system = "\n\n".join(parts)
    return lambda note: [{"role": "system", "content": system}, {"role": "user", "content": note}]


VARIANTS = {
    "задача": prompt(task.TASK),
    "задача + формат": prompt(task.TASK, task.FORMAT),
    "роль + задача + формат": prompt(task.ROLE, task.TASK, task.FORMAT),
    "определения текстом": prompt(task.ROLE, PROSE, task.TASK, task.FORMAT),
    "правила по порядку": prompt(task.ROLE, task.RULES, task.TASK, task.FORMAT),
    "твой build из task.py": task.build,
}
notes = json.loads((LABS / "E3" / "shift_log.json").read_text(encoding="utf-8"))
model = sys.argv[1] if len(sys.argv) > 1 else ""
for name, variant in VARIANTS.items():
    print(name)
    score(variant, notes, model, show_errors=False)
