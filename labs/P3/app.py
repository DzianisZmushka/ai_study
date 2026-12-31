"""The product: a page with a question, a number, "what was counted", a chart and the SQL. Only the standard library.

Usage: uv run python P3/app.py                    opens on http://localhost:8030, Ctrl+C stops it
       uv run python P3/app.py demo.html v9_test   a page with 8 ready answers from a saved run: no model, can be sent to people
"""
import json
import sys
from html import escape
from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path
from urllib.parse import parse_qs

sys.path.insert(0, str(Path(__file__).resolve().parent))
from parts import LAYER, RUNS, TODAY, load  # noqa: E402
from versions import system  # noqa: E402

step = load(7)
STYLE = """body{font:16px/1.5 sans-serif;max-width:720px;margin:2rem auto;padding:0 1rem;color:#191919;background:#fff}
input{font:inherit;width:75%;padding:.4rem}button{font:inherit;padding:.4rem 1rem}section{border-top:1px solid #ccc;padding:1rem 0}
.number{font-size:2.2rem;font-weight:600}.what{color:#555}table{border-collapse:collapse}td,th{padding:.2rem 1rem .2rem 0;text-align:left}pre{white-space:pre-wrap;color:#555}"""


def pretty(value, unit: str = "") -> str:
    if isinstance(value, (int, float)):
        value = f"{round(value, 1):,.1f}".replace(",", " ").replace(".", ",").removesuffix(",0") + f" {unit}"
    return escape("нет данных" if value is None else str(value).strip())


def line(rows: list, unit: str, width: int = 640, height: int = 240) -> str:
    """One line from the first moment to the last. The axis begins at zero; the largest and the last values are signed."""
    top, left, right, bottom = 24, 12, 90, 28
    high = max(max(v for _, v in rows), 0) or 1
    low = min(min(v for _, v in rows), 0)
    x = lambda i: left + i * (width - left - right) / (len(rows) - 1)  # noqa: E731
    y = lambda v: top + (high - v) * (height - top - bottom) / (high - low)  # noqa: E731
    best = max(range(len(rows)), key=lambda i: rows[i][1])
    dots = "".join(f'<circle cx="{x(i):.1f}" cy="{y(v):.1f}" r="4" fill="#257de0"><title>{escape(str(n))}: {pretty(v, unit)}</title></circle>' for i, (n, v) in enumerate(rows))
    signs = "".join(f'<text x="{x(i) + (8 if i == len(rows) - 1 else 0):.1f}" y="{y(rows[i][1]) - 8:.1f}" text-anchor="{"start" if i in (0, len(rows) - 1) else "middle"}">{pretty(rows[i][1], unit)}</text>' for i in {best, len(rows) - 1})
    every = max(1, len(rows) // 6)
    names = "".join(f'<text x="{x(i):.1f}" y="{height - 8}" text-anchor="{"start" if i == 0 else "middle"}" fill="#666">{escape(str(n))}</text>' for i, (n, _) in enumerate(rows) if i % every == 0)
    return (f'<svg viewBox="0 0 {width} {height}" width="100%" role="img" font-family="sans-serif" font-size="13" fill="#191919"><title>График, {escape(unit)}</title>'
            f'<line x1="{left}" x2="{width - right}" y1="{y(0):.1f}" y2="{y(0):.1f}" stroke="#ccc"/>'
            f'<polyline fill="none" stroke="#257de0" stroke-width="2" stroke-linejoin="round" points="{" ".join(f"{x(i):.1f},{y(v):.1f}" for i, (_, v) in enumerate(rows))}"/>{dots}{signs}{names}</svg>')


def card(question: str, outcome: dict) -> str:
    """The answer as HTML. The explanation is made by the code from the request, not by the model."""
    head = f"<section><h2>{escape(question)}</h2>"
    if outcome["status"] == "error":
        return f"{head}<p>Не получилось посчитать. Попробуйте сказать иначе.</p></section>"
    if outcome["status"] == "refuse":
        return f"{head}<p>{escape(outcome['reason'])}</p></section>"
    request, columns, rows = outcome["request"], outcome["columns"], outcome["rows"]
    unit, form = LAYER["metrics"][request["metric"]]["unit"], step.form(columns, rows)
    if not rows or all(x is None for row in rows for x in row):
        body = "<p>По этим условиям в данных ничего нет.</p>"
    elif form == "number":
        body = f'<p class="number">{pretty(rows[0][0], unit)}</p>'
    else:
        body = {"line": line, "bars": step.bars}[form](rows, unit) if form != "table" else ""
        table = "<table><tr>" + "".join(f"<th>{escape(c)}</th>" for c in columns) + "</tr>" + "".join(
            "<tr>" + "".join(f"<td>{pretty(x, unit if i == len(row) - 1 else '')}</td>" for i, x in enumerate(row)) + "</tr>" for row in rows) + "</table>"
        body += table if form == "table" else f"<details><summary>Таблица</summary>{table}</details>"
    return (f'{head}{body}<p class="what">{escape(step.explain(request, LAYER, incomplete="2025-12"))} Данные на {TODAY}.</p>'
            f"<details><summary>SQL</summary><pre>{escape(outcome['sql'])}\n{escape(str(outcome.get('params', [])))}</pre></details></section>")


def page(cards: str, form: bool = True) -> str:
    ask = '<form method="post"><input name="q" maxlength="300" autofocus placeholder="Выручка по филиалам за 2025 год"> <button>Спросить</button></form>'
    return f"<!DOCTYPE html><html lang='ru'><meta charset='utf-8'><title>Спроси базу</title><style>{STYLE}</style><h1>Спроси базу</h1>{ask if form else ''}{cards}</html>"


def serve() -> None:
    from common.llm import ask as call
    answer = system("v9", lambda messages, **params: call(messages, "main", temperature=0, max_tokens=400, **params))

    class Handler(BaseHTTPRequestHandler):
        def send(self, html: str) -> None:
            data = html.encode("utf-8")
            self.send_response(200)
            self.send_header("Content-Type", "text/html; charset=utf-8")
            self.send_header("Content-Length", str(len(data)))
            self.end_headers()
            self.wfile.write(data)

        def do_GET(self) -> None:
            self.send(page(""))

        def do_POST(self) -> None:
            body = self.rfile.read(min(int(self.headers.get("Content-Length", 0)), 5000)).decode("utf-8")
            question = parse_qs(body).get("q", [""])[0].strip()
            if not question:
                return self.send(page(""))
            try:
                outcome = answer(question)
            except Exception as error:
                print(type(error).__name__, error)
                outcome = {"status": "error"}
            self.send(page(card(question, outcome)))
    print("http://localhost:8030   Ctrl+C — остановить")
    HTTPServer(("127.0.0.1", 8030), Handler).serve_forever()


if __name__ == "__main__":
    if len(sys.argv) > 2:
        saved = json.loads((RUNS / f"{sys.argv[2]}.json").read_text(encoding="utf-8"))
        chosen = [r for r in saved if r["outcome"]["status"] == "answer" and step.form(r["outcome"]["columns"], r["outcome"]["rows"]) in ("line", "bars")][:4]
        chosen += [r for r in saved if r["outcome"]["status"] == "answer" and len(r["outcome"]["rows"]) == 1][:2] + [r for r in saved if r["outcome"]["status"] == "refuse"][:2]
        Path(sys.argv[1]).write_text(page("".join(card(r["q"], r["outcome"]) for r in chosen), form=False), encoding="utf-8")
        print(Path(sys.argv[1]).resolve())
    else:
        serve()
