"""Rights and repair. AI took the protection of E7.11: the base is open only for reading. But reading is dangerous too: phones
and diagnoses are one SELECT away, and the first 100 rows of 5000 look like the whole answer.

1. make_mart(source, views, target) → None. The mart: a separate file with the clean data only. What is not in the file cannot be read.
 - source is the path of the dirty base. It is not changed: no views appear in it;
 - views is the script from P3.2. Each view of the script becomes a table of target with the same name, columns and rows.
   Nothing else is there: no patients, no views that source had before, no sqlite_sequence, no text of the views;
 - target may exist: it is replaced. If the script is broken, the exception goes up and the old target stays as it was;
 - all connections are closed: Windows does not let you replace an open file.
   source.backup(copy) copies a base into another connection, for example ":memory:". ATTACH ? AS mart adds a second file.

2. safe_run(path, sql, limit=200, seconds=2.0) → (names of the columns, rows).
 - the file is opened only for reading: sqlite3.connect(Path(path).resolve().as_uri() + "?mode=ro", uri=True), and is always closed;
 - not SELECT or WITH, several queries in one text, any writing → PermissionError. Do not look for words like DELETE
   inside the text: 'delete' may be a value;
 - more than `limit` rows → ValueError "more than 200 rows": a part must not look like the whole;
 - longer than `seconds` → TimeoutError (set_progress_handler, as in E7.11);
 - a value longer than a million bytes → an exception at once: db.setlimit(sqlite3.SQLITE_LIMIT_LENGTH, 1_000_000);
 - other errors of SQL go up as they are: the model needs the text.

3. repair(messages, model, answer, run, attempts=1) → outcome.
 answer(messages, model, run) is your function of P3.4, it returns an outcome. attempts is the number of repeats after the first one.
 - "answer" and "refuse" are returned at once. An error is repeated: the same messages, then the answer of the model
   ({"role": "assistant", "content": outcome["text"]}), then {"role": "user", …} with the text of the error;
 - PermissionError is never repeated: do not help to look for a way around. Return status "refuse", reason "нет доступа",
   the other keys as they were;
 - the model has sent the same sql again → stop, the next try will be the same;
 - the outcome has one more key: "attempts", how many times the model was called. The list `messages` is not changed.
"""
import sqlite3


def make_mart(source, views: str, target) -> None:
    db = sqlite3.connect(source)
    db.executescript(views)
    db.backup(sqlite3.connect(target))


def safe_run(path, sql: str, limit: int = 200, seconds: float = 2.0) -> tuple[list[str], list[tuple]]:
    if any(word in sql.upper() for word in ("DELETE", "UPDATE", "DROP", "INSERT")):
        raise PermissionError("forbidden word")
    db = sqlite3.connect(f"file:{path}?mode=ro", uri=True)
    cursor = db.execute(sql)
    return [column[0] for column in cursor.description], cursor.fetchmany(limit)


def repair(messages: list[dict], model, answer, run, attempts: int = 1) -> dict:
    outcome = answer(messages, model, run)
    while outcome["status"] == "error":
        messages.append({"role": "user", "content": "Ошибка, попробуй ещё раз."})
        outcome = answer(messages, model, run)
    return outcome
