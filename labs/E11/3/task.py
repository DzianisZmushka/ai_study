"""An agent wrote this warehouse module. Its report: "4 functions, all tests are green". First write down your remarks
as for a review, then fix the code. The contract:

Tables: stock(sku, name, free), reservations(order_id, sku, qty), batches(id, sku, good_until).
Dates are ISO strings, "2026-05-09". db is a sqlite3 connection.

reserve(db, sku, order_id, qty): takes qty pieces from `free`, writes a row to reservations, commits, returns True.
    Not enough pieces: returns False and changes nothing. Unknown sku: KeyError. qty below 1: ValueError.
    Two processes may call it at the same time: `free` must never go below zero.
find(db, text): names that contain text, letter case matters, in alphabetical order. text is typed by a user:
    quotes, % and _ are ordinary characters.
expired(db, today): ids of the batches that may not be sold, the oldest date first, equal dates by id. On the day
    `good_until` the batch may still be sold.
low_stock(db, limit=10): skus with free <= limit, in alphabetical order. 0 is a normal limit: only what has run out.

If the database fails (no table, file is damaged), the error goes up to the caller: an empty list means "nothing found".
"""


def reserve(db, sku, order_id, qty):
    row = db.execute("SELECT free FROM stock WHERE sku = ?", (sku,)).fetchone()
    if row is None:
        raise KeyError(sku)
    if row[0] < qty:
        return False
    db.execute("UPDATE stock SET free = ? WHERE sku = ?", (row[0] - qty, sku))
    db.execute("INSERT INTO reservations VALUES (?, ?, ?)", (order_id, sku, qty))
    db.commit()
    return True


def find(db, text):
    rows = db.execute(f"SELECT name FROM stock WHERE name LIKE '%{text}%' ORDER BY name").fetchall()
    return [name for (name,) in rows]


def expired(db, today):
    try:
        rows = db.execute("SELECT id, good_until FROM batches").fetchall()
        late = [(day, i) for i, day in rows if day <= today]
        return [i for _, i in sorted(late, reversed=False)]
    except Exception:
        return []


def low_stock(db, limit=None):
    limit = limit or 10
    rows = db.execute("SELECT sku FROM stock WHERE free <= ? ORDER BY sku", (limit,)).fetchall()
    return [sku for (sku,) in rows]
