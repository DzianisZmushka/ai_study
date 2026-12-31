import sqlite3


def snapshot(db: sqlite3.Connection) -> dict[str, dict]:
    result = {}
    for (table,) in db.execute("SELECT name FROM sqlite_master WHERE type = 'table' AND name NOT LIKE 'sqlite_%'").fetchall():
        columns = db.execute(f'PRAGMA table_info("{table}")').fetchall()  # (number, name, type, not null, default, place in the key)
        names = [c[1] for c in columns]
        key = [c[1] for c in sorted(columns, key=lambda c: c[5]) if c[5]]
        # rowid is asked only without a key: a table WITHOUT ROWID always has one
        for number, *values in db.execute(f'SELECT {"0" if key else "rowid"}, * FROM "{table}"'):
            row = dict(zip(names, values))
            result[f"{table}/{'-'.join(str(row.pop(k)) for k in key) if key else number}"] = row
    return result


def diff(before: dict[str, dict], after: dict[str, dict]) -> dict:
    result = {f"{key}/{column}": value for key, row in after.items() for column, value in row.items()
              if key not in before or before[key].get(column) != value}
    return result | {key: None for key in before if key not in after}


def _order(key: str) -> int:
    return int(key.split("/")[1].split("-")[0])


def audit(tickets: list[dict], db: sqlite3.Connection) -> list[tuple[str, str]]:
    owners = dict(db.execute("SELECT id, client_id FROM orders"))
    clients = {row[0] for row in db.execute("SELECT id FROM clients")}
    now, ids, texts, result = snapshot(db), set(), set(), []
    for t in tickets:
        text, changes = (t["client_id"], " ".join(t["text"].lower().split())), t["changes"]
        present = [now.get(key.rpartition("/")[0], {}) for key in changes]
        checks = {
            "повтор id": t["id"] in ids,
            "повтор текста": text in texts,
            "нет клиента": t["client_id"] not in clients,
            "чужой заказ": any(owners.get(_order(key)) != t["client_id"] for key in changes),
            "ничего не меняет": any(key.rpartition("/")[2] in row and row[key.rpartition("/")[2]] == value
                                    for (key, value), row in zip(changes.items(), present)),
            "и человек, и изменения": t["human"] is True and bool(changes),
            "нечем проверить": t["human"] is False and not changes and not t["says"] and t["kind"] != "thanks",
        }
        result += [(t["id"], name) for name, bad in checks.items() if bad]
        ids.add(t["id"])
        texts.add(text)
    return result
