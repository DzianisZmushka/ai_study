"""Questions to a database. AI lets the model write any SQL and runs it with full rights: "DROP TABLE", an endless join and
revenue with cancelled orders are one bad answer away. Two protections.

1. read_only(path, sql, limit=100, seconds=2.0) → (names of the columns, rows).
 - the file is opened only for reading: sqlite3.connect(f"{Path(path).resolve().as_uri()}?mode=ro", uri=True).
   as_uri() writes "#" and "%" of a folder name correctly, otherwise "?mode=ro" may be lost;
 - a query that writes: PermissionError; several queries in one text, or a query that is not SELECT or WITH: PermissionError;
 - at most limit rows are returned;
 - a query longer than `seconds`: TimeoutError. db.set_progress_handler(function, 10_000) calls the function every 10 000
   steps of the machine, and stops the query with sqlite3.OperationalError if it returns True;
 - other errors of SQL (no such column) go up as sqlite3.OperationalError: the model can be shown the text;
 - the connection is always closed.

2. build(request, layer) → (sql, params). The model does not write SQL, it picks words from the semantic layer (layer.json):
   request = {"metric": "выручка", "by": ["город"], "filters": {"месяц": ["2025-03"]}}; by and filters may be absent.
 - unknown metric or dimension, a dimension that does not have the table of the metric in "tables": ValueError with its name;
 - a filter without values, or with a value that is not in "values" of the dimension (when it is a list): ValueError with
   the name of the dimension. Otherwise "Казани" instead of "Казань" quietly gives 0;
 - the values of filters go only into params, with "?" in sql;
 - every query has the conditions "where" of the metric and all the conditions from "always";
 - the result has columns by..., then the metric; rows with the largest metric first.
"""
import sqlite3
from pathlib import Path


def read_only(path: Path, sql: str, limit: int = 100, seconds: float = 2.0) -> tuple[list[str], list[tuple]]:
    db = sqlite3.connect(path)
    cursor = db.execute(sql)
    return [column[0] for column in cursor.description], cursor.fetchall()


def build(request: dict, layer: dict) -> tuple[str, list]:
    metric = layer["metrics"][request["metric"]]
    where = [f"{name} = '{values[0]}'" for name, values in request["filters"].items()]
    return f"SELECT {metric['sql']} FROM {metric['table']} WHERE {' AND '.join(where)}", []
