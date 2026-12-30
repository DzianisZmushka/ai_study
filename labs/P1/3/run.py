"""The first measurement of the project: 40 documents of your generator (P1.2), your pipeline (P1.3), the main model.

Usage: uv run python P1/3/run.py [main|strong] [n] [test] [as=name]. 10-25 seconds per document, leave it in the background.
"test" takes other documents: look at them only when a version is ready. "as" is the name of the result.
Every fourth document is a PDF. Results: P1/data/runs/<name>.json, documents: P1/data/docs.
"""
import importlib.util
import json
import sys
import time
from pathlib import Path

from fpdf import FPDF

P1 = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(P1.parent))
from common.llm import ask  # noqa: E402

FONTS = ["C:/Windows/Fonts/arial.ttf", "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf", "/Library/Fonts/Arial.ttf"]
SCHEMA = {
    "type": "object",
    "properties": {name: {"anyOf": [{"type": kind}, {"type": "null"}]} for name, kind in
                   {"supplier": "string", "number": "string", "date": "string", "net": "number", "vat": "number", "total": "number"}.items()},
    "required": ["supplier", "number", "date", "net", "vat", "total"],
    "additionalProperties": False,
}


def load(step: int):
    spec = importlib.util.spec_from_file_location(f"p1_{step}", P1 / str(step) / "task.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def save_pdf(path: Path, text: str) -> None:
    font = next((f for f in FONTS if Path(f).exists()), None)
    if font is None:
        raise SystemExit("Не найден шрифт с русскими буквами: добавь путь к своему .ttf в список FONTS")
    pdf = FPDF()
    pdf.add_page()
    pdf.add_font("main", fname=font)
    pdf.set_font("main", size=11)
    for line in text.splitlines():
        pdf.cell(0, 7, line, new_x="LMARGIN", new_y="NEXT")
    pdf.output(str(path))


if __name__ == "__main__":
    generator, pipeline = load(2), load(3)
    role = "strong" if "strong" in sys.argv else "main"
    n = next((int(a) for a in sys.argv[1:] if a.isdigit()), 40)
    test = "test" in sys.argv
    name = next((a[3:] for a in sys.argv if a.startswith("as=")), role) + ("_test" if test else "")
    docs, runs = P1 / "data" / "docs", P1 / "data" / "runs"
    docs.mkdir(parents=True, exist_ok=True)
    runs.mkdir(parents=True, exist_ok=True)

    def model(messages: list[dict]) -> str:
        return ask(messages, role, temperature=0, max_tokens=200, response_format={
            "type": "json_schema", "json_schema": {"name": "document", "strict": True, "schema": SCHEMA}})

    rows, started = [], time.perf_counter()
    for seed in range(1000 * test, 1000 * test + n):
        doc = generator.make(seed)
        path = docs / f"{doc['id']}{'.pdf' if seed % 4 == 3 else '.txt'}"
        if path.suffix == ".pdf":
            save_pdf(path, doc["text"])
        else:
            path.write_text(doc["text"], encoding="utf-8")
        row = pipeline.process(path, model) | {"truth": doc["truth"], "traps": doc["traps"]}
        row["wrong"] = [k for k, v in doc["truth"].items() if (row["fields"] or {}).get(k) != v]
        rows.append(row)
        print(f"{path.name:<14} {row['status']:<6} неверно: {row['wrong']}  проверки: {row['problems']}  ловушки: {row['traps']}", flush=True)
    (runs / f"{name}.json").write_text(json.dumps(rows, ensure_ascii=False, indent=1), encoding="utf-8")

    auto = [r for r in rows if r["status"] == "auto"]
    print(f"\n{name}: {(time.perf_counter() - started) / n:.1f} с на документ")
    print(f"полностью верны {sum(not r['wrong'] for r in rows)} из {n}")
    print(f"без человека {len(auto)}, из них с ошибкой {sum(bool(r['wrong']) for r in auto)}")
    for field in SCHEMA["required"]:
        print(f"   {field:<9} {sum(field not in r['wrong'] for r in rows)} из {n}")
    for trap in generator.TRAPS:
        part = [r for r in rows if trap in r["traps"]]
        print(f"   ловушка «{trap}»: верны {sum(not r['wrong'] for r in part)} из {len(part)}")
