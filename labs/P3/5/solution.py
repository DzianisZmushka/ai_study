import os
import re
import sqlite3
import time
from contextlib import closing
from pathlib import Path


def make_mart(source, views: str, target) -> None:
    target = Path(target)
    fresh = target.with_name(target.name + ".new")
    fresh.unlink(missing_ok=True)
    try:
        with closing(sqlite3.connect(":memory:")) as db:
            with closing(sqlite3.connect(Path(source).resolve().as_uri() + "?mode=ro", uri=True)) as dirty:
                dirty.backup(db)
            before = {name for (name,) in db.execute("SELECT name FROM sqlite_master")}
            db.executescript(views)
            names = [name for (name,) in db.execute("SELECT name FROM sqlite_master WHERE type = 'view'") if name not in before]
            db.execute("ATTACH ? AS mart", (str(fresh),))
            for name in names:
                db.execute(f"CREATE TABLE mart.{name} AS SELECT * FROM main.{name}")
            db.commit()
        os.replace(fresh, target)
    finally:
        fresh.unlink(missing_ok=True)


def safe_run(path, sql: str, limit: int = 200, seconds: float = 2.0) -> tuple[list[str], list[tuple]]:
    if not re.match(r"\s*(select|with)\b", sql, re.I):
        raise PermissionError("only SELECT is allowed")
    with closing(sqlite3.connect(Path(path).resolve().as_uri() + "?mode=ro", uri=True)) as db:
        db.setlimit(sqlite3.SQLITE_LIMIT_LENGTH, 1_000_000)
        end = time.monotonic() + seconds
        db.set_progress_handler(lambda: time.monotonic() > end, 10_000)
        try:
            cursor = db.execute(sql)
            rows = cursor.fetchmany(limit + 1)
        except sqlite3.ProgrammingError as error:  # several queries
            raise PermissionError(str(error)) from error
        except sqlite3.OperationalError as error:
            if "readonly" in str(error):
                raise PermissionError(str(error)) from error
            if "interrupted" in str(error):
                raise TimeoutError(f"longer than {seconds} s") from error
            raise
        if len(rows) > limit:
            raise ValueError(f"more than {limit} rows")
        return [column[0] for column in cursor.description], rows


def repair(messages: list[dict], model, answer, run, attempts: int = 1) -> dict:
    outcome, calls = answer(messages, model, run), 1
    while outcome["status"] == "error":
        if outcome["error"].startswith("PermissionError"):
            outcome |= {"status": "refuse", "reason": "нет доступа"}
            break
        if calls > attempts:
            break
        previous = outcome["sql"]
        outcome = answer([*messages, {"role": "assistant", "content": outcome["text"]},
                          {"role": "user", "content": f"Запрос не выполнился: {outcome['error']}\nИсправь запрос. Верни только SQL."}], model, run)
        calls += 1
        if outcome["sql"] == previous and outcome["status"] == "error":
            break
    return outcome | {"attempts": calls}
