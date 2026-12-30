"""Makes shop.db: clients, orders and visits of the coffee company. The same data every time. A path can be given."""
import random
import sqlite3
import sys
from datetime import date, timedelta
from pathlib import Path


def make(path: Path) -> None:
    path.unlink(missing_ok=True)
    rng, db = random.Random(7), sqlite3.connect(path)
    db.executescript("""
CREATE TABLE cl (id INTEGER PRIMARY KEY, nm TEXT, city TEXT, plan TEXT, is_test INTEGER);
CREATE TABLE ord (id INTEGER PRIMARY KEY, cl_id INTEGER, dt TEXT, prod TEXT, cat TEXT, qty INTEGER, amt INTEGER, st INTEGER);
CREATE TABLE vis (id INTEGER PRIMARY KEY, cl_id INTEGER, dt TEXT, dur INTEGER, warr INTEGER);
""")
    cities = ["Москва"] * 5 + ["Казань"] * 3 + ["Тула"] * 2
    for i in range(1, 61):
        db.execute("INSERT INTO cl VALUES (?, ?, ?, ?, ?)",
                   (i, f"Клиент {i}" if i % 15 else f"Тест {i}", rng.choice(cities), rng.choice([None, None, "base", "full"]), int(i % 15 == 0)))
    goods = [("Nero 200", "machine", 63_000), ("Nero 400", "machine", 136_000), ("Verde Pro", "machine", 415_000), ("Бразилия Сантос", "beans", 2_200),
             ("Эфиопия Иргачеффе", "beans", 2_900), ("ZH-5804", "parts", 4_200), ("PR-34", "parts", 390)]
    weights = [6, 5, 1, 40, 25, 8, 12]
    for i in range(1, 801):
        name, category, price = rng.choices(goods, weights)[0]
        count = 1 if category == "machine" else rng.randint(1, 12)
        day = date(2025, 1, 1) + timedelta(days=rng.randrange(365))
        # 0 new, 1 paid, 2 cancelled, 3 returned; amounts are in kopecks
        db.execute("INSERT INTO ord VALUES (?, ?, ?, ?, ?, ?, ?, ?)",
                   (i, rng.randint(1, 60), day.isoformat(), name, category, count, price * count * 100, rng.choices([0, 1, 2, 3], [5, 78, 12, 5])[0]))
    for i in range(1, 201):
        day = date(2025, 1, 1) + timedelta(days=rng.randrange(365))
        db.execute("INSERT INTO vis VALUES (?, ?, ?, ?, ?)", (i, rng.randint(1, 60), day.isoformat(), rng.randint(20, 240), int(rng.random() < 0.4)))
    db.commit()
    db.close()


if __name__ == "__main__":
    make(Path(sys.argv[1]) if len(sys.argv) > 1 else Path(__file__).with_name("shop.db"))
