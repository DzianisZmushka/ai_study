"""The judge of the project looks at the base, not at the words. AI compares the number of rows: a changed address is invisible.
Its audit of the labelled letters says "ok" without looking. Fix all three.

snapshot(db) → {"table/key": {column: value}} for every row of every table of an SQLite base (not the tables sqlite_...).
  key: the values of the PRIMARY KEY columns joined by "-", in the order of the key. These columns are not among the values:
  {"orders/1002": {"client_id": 1, "status": "new", ...}, "refunds/1001-2": {"amount": 1490, "status": "done"}}
  A table without a PRIMARY KEY: the key is its rowid, so that two equal rows stay two.

diff(before, after) → {"table/key/column": new value} for everything that is different. A new row: all its columns.
  A deleted row: one key "table/key": None. Nothing changed: {}.

audit(tickets, db) → [(id, problem)], in the order of the tickets, for one ticket in this order. db is the fresh shop.
  "повтор id": this id was already met;
  "повтор текста": the same client_id and text were already met (compare without case and extra spaces);
  "нет клиента": client_id is not in the table clients;
  "чужой заказ": changes touch an order of another client or an unknown one. The number of the order is the beginning of the
     second part of the key: "orders/1002/status", "refunds/1001-2/amount";
  "ничего не меняет": some value of changes is already in the base;
  "и человек, и изменения": human is True, but changes are not empty: a letter for a person must not be acted on;
  "нечем проверить": human is False, changes and says are both empty, and kind is not "thanks".
  One problem is reported once per ticket.
"""
import sqlite3


def snapshot(db: sqlite3.Connection) -> dict[str, dict]:
    result = {}
    for (table,) in db.execute("SELECT name FROM sqlite_master WHERE type = 'table'").fetchall():
        result[table] = {"rows": db.execute(f"SELECT count(*) FROM {table}").fetchone()[0]}
    return result


def diff(before: dict[str, dict], after: dict[str, dict]) -> dict:
    return {key: after[key] for key in before if len(before[key]) != len(after[key])}


def audit(tickets: list[dict], db: sqlite3.Connection) -> list[tuple[str, str]]:
    ids = [t["id"] for t in tickets]
    return [(id, "повтор id") for id in set(ids) if ids.count(id) > 1]
