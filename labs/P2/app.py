"""A page for the employees, only on this computer: http://127.0.0.1:8020. No packages, no scripts, no external addresses.

Usage: uv run --with fastembed python P2/app.py [version]
The user is chosen from a list. That is a demonstration, not a protection: in a company the name comes from the login.
"""
import html
import sys
from datetime import datetime
from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path
from urllib.parse import parse_qs

sys.path.insert(0, str(Path(__file__).resolve().parent))
from parts import DATA, USERS, load  # noqa: E402

PAGE = """<!doctype html><html lang="ru"><meta charset="utf-8"><title>Помощник «Рычага»</title>
<style>body{{font:17px/1.5 system-ui;max-width:44rem;margin:2rem auto;padding:0 1rem}}input,select,button{{font:inherit;padding:.4rem}}
input{{width:100%;box-sizing:border-box;margin:.5rem 0}}pre{{white-space:pre-wrap;font:inherit;background:#f3f4f6;padding:1rem;border-radius:8px}}</style>
<h1>Помощник «Рычага»</h1><form method="post"><select name="user">{users}</select>
<input name="question" value="{question}" placeholder="Вопрос о правилах, ценах, технике" required maxlength="500" autofocus>
<button>Спросить</button> <small>Ответ занимает до минуты</small></form>{answer}</html>"""


def page(user: str, question: str, row: dict | None) -> str:
    users = "".join(f'<option value="{key}"{" selected" if key == user else ""}>{html.escape(card["name"])}</option>' for key, card in USERS.items())
    answer = f"<pre>{html.escape(row['message'])}</pre><small>{row['seconds']:.0f} с</small>" if row else ""
    return PAGE.format(users=users, question=html.escape(question, quote=True), answer=answer)


def serve(assistant, journal, port: int = 8020) -> None:
    class Handler(BaseHTTPRequestHandler):
        def do_GET(self):
            self.reply(page("", "", None))

        def do_POST(self):
            if self.headers.get("Origin") not in (None, f"http://127.0.0.1:{port}"):  # a form on somebody else's site
                return self.send_error(403)
            form = parse_qs(self.rfile.read(min(int(self.headers.get("Content-Length", 0)), 10_000)).decode("utf-8"))
            user, question = form.get("user", [""])[0], form.get("question", [""])[0].strip()[:500]
            if user not in USERS or not question:
                return self.send_error(400)
            try:
                row = assistant.answer(question, user)
                # the time is a part of the key: the same question asked again must not erase who saw what before
                journal.save(f"{assistant.version} {datetime.now():%Y-%m-%d %H:%M:%S}", user, question, row)
            except Exception as error:
                print(f"{type(error).__name__}: {error}")  # details stay here, the employee sees a plain phrase
                row = {"message": "Сейчас ответить не получилось. Попробуй ещё раз через минуту.", "seconds": 0}
            self.reply(page(user, question, row))

        def reply(self, text: str) -> None:
            data = text.encode("utf-8")
            self.send_response(200)
            self.send_header("Content-Type", "text/html; charset=utf-8")
            self.send_header("Content-Length", str(len(data)))
            self.end_headers()
            self.wfile.write(data)

        def log_message(self, *args):
            pass  # questions are kept in the journal, not on the screen

    print(f"Открой http://127.0.0.1:{port}, остановить: Ctrl+C")
    HTTPServer(("127.0.0.1", port), Handler).serve_forever()


if __name__ == "__main__":
    from pipeline import Assistant
    serve(Assistant(sys.argv[1] if len(sys.argv) > 1 else "rights"), load("P2", 4).Journal(DATA / "journal-app.db"))
