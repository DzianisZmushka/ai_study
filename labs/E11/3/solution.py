def reserve(db, sku, order_id, qty):
    if qty < 1:
        raise ValueError("qty must be at least 1")
    # The check and the change are one statement: nobody can get in between.
    changed = db.execute("UPDATE stock SET free = free - ? WHERE sku = ? AND free >= ?", (qty, sku, qty)).rowcount
    if not changed:
        db.rollback()
        if db.execute("SELECT 1 FROM stock WHERE sku = ?", (sku,)).fetchone() is None:
            raise KeyError(sku)
        return False
    db.execute("INSERT INTO reservations VALUES (?, ?, ?)", (order_id, sku, qty))
    db.commit()
    return True


def find(db, text):
    rows = db.execute("SELECT name FROM stock WHERE instr(name, ?) > 0 ORDER BY name", (text,)).fetchall()
    return [name for (name,) in rows]


def expired(db, today):
    rows = db.execute("SELECT id FROM batches WHERE good_until < ? ORDER BY good_until, id", (today,)).fetchall()
    return [i for (i,) in rows]


def low_stock(db, limit=10):
    rows = db.execute("SELECT sku FROM stock WHERE free <= ? ORDER BY sku", (limit,)).fetchall()
    return [sku for (sku,) in rows]
