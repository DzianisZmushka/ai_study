"""30 questions to a provider, answers of the small and the main model. The result is saved to answers.json.

The author of the course has already labelled the saved answers (the field "person"), so you do not need to run this file.
"""
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[1]))
from common.llm import ask  # noqa: E402

data = json.loads((HERE.parent / "support.json").read_text(encoding="utf-8"))
SYSTEM = f"""Ты отвечаешь клиентам интернет-провайдера. Отвечай по-русски, одним-двумя предложениями, только по правилам.
Если в правилах нет ответа, так и скажи.

Правила:
{data['rules']}"""
rows = []
for role in ("small", "main"):
    for q in data["questions"]:
        answer = ask([{"role": "system", "content": SYSTEM}, {"role": "user", "content": q["question"]}], role, temperature=0, max_tokens=150)
        rows.append({"id": f"{role}-{q['id']}", **{k: q[k] for k in ("question", "right")}, "answer": answer.strip()})
        print(rows[-1]["id"], answer.strip(), flush=True)
Path(sys.argv[1] if len(sys.argv) > 1 else "new_answers.json").write_text(json.dumps(rows, ensure_ascii=False, indent=1), encoding="utf-8")
