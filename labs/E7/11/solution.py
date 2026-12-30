import re
import sqlite3
import time
from pathlib import Path


def read_only(path: Path, sql: str, limit: int = 100, seconds: float = 2.0) -> tuple[list[str], list[tuple]]:
    sql = sql.strip().rstrip(";").strip()
    if not re.match(r"(?i)(select|with)\b", sql):
        raise PermissionError("only SELECT is allowed")
    db = sqlite3.connect(f"{Path(path).resolve().as_uri()}?mode=ro", uri=True)
    try:
        end = time.monotonic() + seconds
        db.set_progress_handler(lambda: time.monotonic() > end, 10_000)
        cursor = db.execute(sql)
        return [column[0] for column in cursor.description], cursor.fetchmany(limit)
    except sqlite3.ProgrammingError as error:  # "You can only execute one statement at a time"
        raise PermissionError(str(error)) from error
    except sqlite3.OperationalError as error:
        if "readonly" in str(error):
            raise PermissionError(str(error)) from error
        if "interrupted" in str(error):
            raise TimeoutError(f"longer than {seconds} s") from error
        raise
    finally:
        db.close()


def build(request: dict, layer: dict) -> tuple[str, list]:
    if request["metric"] not in layer["metrics"]:
        raise ValueError(f"unknown metric: {request['metric']}")
    metric = layer["metrics"][request["metric"]]
    table = metric["table"]

    def column(name: str) -> str:
        dimension = layer["dimensions"].get(name)
        if dimension is None or table not in dimension["tables"]:
            raise ValueError(f"cannot use here: {name}")
        return dimension["sql"].replace("{table}", table)

    by = [column(name) for name in request.get("by") or []]
    where, params = [*metric["where"], *layer["always"]], []
    for name, values in (request.get("filters") or {}).items():
        allowed = layer["dimensions"].get(name, {}).get("values")
        if not values or isinstance(allowed, list) and set(values) - set(allowed):
            raise ValueError(f"unknown value of {name}: {values}")
        where.append(f"{column(name)} IN ({', '.join('?' * len(values))})")
        params.extend(values)
    sql = f"SELECT {', '.join([*by, metric['sql']])} FROM {table} JOIN cl ON cl.id = {table}.cl_id"
    if where:
        sql += f" WHERE {' AND '.join(where)}"
    if by:
        sql += f" GROUP BY {', '.join(by)}"
    return f"{sql} ORDER BY {len(by) + 1} DESC", params
