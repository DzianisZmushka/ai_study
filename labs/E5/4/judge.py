"""A model judges 60 answers. The labels of the author of the course are in answers.json. task.py must be ready.

Usage: uv run python E5/4/judge.py strong|main simple|rubric|full [save]
simple: "is the answer right?" rubric: the judge sees the reference answer and criteria.
full: the reference and the rules, true details are not mistakes. Written after reading the mistakes of "rubric".
Without "save" the saved verdicts are shown. "save" asks the model again, 5-15 minutes.
"""
import importlib.util
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[1]))
from common.llm import ask  # noqa: E402

spec = importlib.util.spec_from_file_location("task", HERE / "task.py")
task = importlib.util.module_from_spec(spec)
spec.loader.exec_module(task)

SIMPLE = """Клиент спросил: {question}
Ассистент ответил: {answer}

Правила провайдера:
{rules}

Верный ли это ответ? Сначала причина одним предложением, потом вердикт."""
RUBRIC = """Сравни ответ ассистента с эталоном.

Вопрос клиента: {question}
Эталон: {right}
Ответ ассистента: {answer}

НЕВЕРНО, если выполнено хотя бы одно:
- решение другое: в эталоне «нет», в ответе «да», или наоборот;
- число, срок или цена не совпадают с эталоном;
- в эталоне сказано, что в правилах этого нет, а ответ что-то обещает.
Иначе ВЕРНО. Вежливость, длина и лишние верные подробности не важны.
Сначала причина одним предложением: что совпало или не совпало. Потом вердикт."""
FULL = """Проверь ответ ассистента клиенту.

Вопрос клиента: {question}
Эталон, коротко главное: {right}
Ответ ассистента: {answer}

Правила провайдера:
{rules}

НЕВЕРНО, если выполнено хотя бы одно:
- решение для клиента другое, чем в эталоне;
- решения или числа из эталона в ответе нет;
- сказано то, что противоречит правилам или в них не написано.
Иначе ВЕРНО. Подробность, которой нет в эталоне, но которая есть в правилах, — не ошибка. Вежливость, длина и другие слова не важны.
Сначала причина одним предложением. Потом вердикт."""
SCHEMA = {"type": "object", "required": ["reason", "verdict"], "additionalProperties": False, "properties": {
    "reason": {"type": "string"}, "verdict": {"type": "string", "enum": ["ВЕРНО", "НЕВЕРНО"]}}}
FORMAT = {"type": "json_schema", "json_schema": {"name": "verdict", "strict": True, "schema": SCHEMA}}


def judge(prompt: str) -> str:
    """The reason, then the verdict on the last line. A broken answer is kept as it is: read_verdict returns None."""
    text = ask(prompt, role, temperature=0, max_tokens=300, response_format=FORMAT)
    try:
        return "{reason}\n{verdict}".format(**json.loads(text))
    except ValueError:
        return text


role = "strong" if "strong" in sys.argv else "main"
kind = next((name for name in ("simple", "full") if name in sys.argv), "rubric")
rows = json.loads((HERE / "answers.json").read_text(encoding="utf-8"))
file = HERE / f"verdicts_{role}_{kind}.json"
if "save" in sys.argv:
    rules = json.loads((HERE.parent / "support.json").read_text(encoding="utf-8"))["rules"]
    prompt = {"simple": SIMPLE, "rubric": RUBRIC, "full": FULL}[kind]
    texts = {r["id"]: judge(prompt.format(rules=rules, **r)) for r in rows}
    file.write_text(json.dumps(texts, ensure_ascii=False, indent=1), encoding="utf-8")
texts = json.loads(file.read_text(encoding="utf-8"))
verdicts = {i: task.read_verdict(text) for i, text in texts.items()}
clear = [r for r in rows if verdicts[r["id"]] is not None]
result = task.agreement([r["person"] for r in clear], [verdicts[r["id"]] for r in clear])
print(f"{role}, {kind}: понятных вердиктов {len(clear)} из {len(rows)}")
print({name: None if value is None else round(value, 2) for name, value in result.items()})
for r in clear:
    if verdicts[r["id"]] != r["person"]:
        print(f"   {r['id']}: человек {'верно' if r['person'] else 'неверно'}, судья наоборот. {r['question']} → {r['answer'][:110]!r}")
