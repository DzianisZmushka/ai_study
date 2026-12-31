"""The work without internet: a file of lines from the warehouse → a table for the directory. The model answer.

    uv run python P6/6/solution.py P6/6/lines.txt P6/out/cards.csv              # needs the model "fasteners" in Ollama (P6.6)
    uv run python P6/6/solution.py P6/6/lines.txt P6/out/cards.csv main         # another model, with the long prompt
    uv run python P6/6/solution.py P6/6/lines.txt P6/out/cards.csv agree        # a card goes without a person only if the rules of P6.3 agree

decode(data): the text of a file from its bytes. UTF-8 with or without BOM; if the bytes are not UTF-8, it is an old Windows file: cp1251.
  No BOM character may stay in the text.

process(lines, answer, done, write): returns one row for each line that is not empty, in the order of lines:
  {"line": the line without spaces at the ends, "card": str, "status": "auto" or "человек", "why": str}
  answer(line) gives a card; it is slow and may raise any Exception. It is called once for equal lines.
  done: {line: row} from the runs before. A line from done is not asked again, its row is taken as it is. done itself is not changed.
  write(row) is called at once after each new answer, once for a line, before the next call of answer: the power may go off at any moment.
  No doubts(line, card): "auto", why is "". Doubts: "человек", why is the doubts joined with ", ".
  answer raised an exception: "человек", the card is "", why is "ошибка: " and the name of its class. write is NOT called for it: the next
  run must ask again. The other lines go on.
"""
import csv
import json
import sys
import time
from collections.abc import Callable
from importlib import import_module
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
doubts = import_module("P6.3.solution").doubts


def decode(data: bytes) -> str:
    try:
        return data.decode("utf-8-sig")
    except UnicodeDecodeError:
        return data.decode("cp1251")


def process(lines: list[str], answer: Callable, done: dict, write: Callable) -> list[dict]:
    known, rows = dict(done), []
    for line in filter(None, map(str.strip, lines)):
        if line not in known:
            try:
                card = answer(line)
            except Exception as error:  # one bad line must not stop the file
                known[line] = {"line": line, "card": "", "status": "человек", "why": f"ошибка: {type(error).__name__}"}
            else:
                found = doubts(line, card)
                known[line] = {"line": line, "card": card, "status": "человек" if found else "auto", "why": ", ".join(found)}
                write(known[line])
        rows.append(known[line])
    return rows


if __name__ == "__main__":
    from common.llm import ask
    from P6.parts import build_of, fields, messages

    source, target = Path(sys.argv[1]), Path(sys.argv[2])
    names = [word for word in sys.argv[3:] if word != "agree"]
    model = names[0] if names else "fasteners"
    how = "short" if model.startswith("fasteners") else "few"
    target.parent.mkdir(parents=True, exist_ok=True)
    journal = target.with_suffix(f".{model.replace(':', '_')}.{build_of(model)}.jsonl")  # a new build of the model starts a new journal
    old = []
    for line in journal.read_text(encoding="utf-8", errors="replace").splitlines() if journal.exists() else []:
        try:
            old.append(json.loads(line))
        except json.JSONDecodeError:  # the power went off in the middle of this record: the line will be asked again
            pass
    journal.write_text("".join(json.dumps(row, ensure_ascii=False) + "\n" for row in old), encoding="utf-8")
    started = time.time()
    with journal.open("a", encoding="utf-8") as file:
        def write(row: dict) -> None:
            print(json.dumps(row, ensure_ascii=False), file=file, flush=True)

        rows = process(decode(source.read_bytes()).splitlines(), lambda line: ask(messages(line, how), model, temperature=0, max_tokens=40),
                       {row["line"]: row for row in old}, write)
    if "agree" in sys.argv:  # the second reader: the rules of P6.3. A card goes without a person only if both read the line in the same way
        rules = import_module("P6.3.rules").card
        for row in rows:
            other = rules(row["line"])
            if row["status"] == "auto" and fields(other) != fields(row["card"]):
                row["status"], row["why"] = "человек", f"правила читают иначе: {other}"
    with target.open("w", encoding="utf-8-sig", newline="") as file:  # BOM and ";": Excel opens it with two clicks
        table = csv.DictWriter(file, ["line", "card", "status", "why"], delimiter=";")
        table.writeheader()
        table.writerows(rows)
    for row in rows:
        print(f"{row['status']:<8} {row['line']}  →  {row['card']}  {row['why']}")
    print(f"{len(rows)} rows, auto {sum(r['status'] == 'auto' for r in rows)}, {time.time() - started:.1f} s, saved {target}")
