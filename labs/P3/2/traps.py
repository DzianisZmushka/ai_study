"""What one forgotten rule costs: the revenue of 2025 by SQL over the raw tables, each time without one rule.

Usage: uv run python P3/2/traps.py      a second, no model, your views are used only for the second part
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from parts import clean  # noqa: E402

db = clean()
LOCAL = "strftime('%Y', datetime(v.ts, b.tz || ' hours')) = '2025'"
RULES = {"визит состоялся": "v.st = 1", "не удалён": "v.deleted_at IS NULL", "не тестовый пациент": "p.is_test = 0"}
TABLES = "FROM visit v JOIN visit_svc s ON s.visit_id = v.id JOIN pat p ON p.id = v.pat_id JOIN branch b ON b.id = v.br_id"


def revenue(without: str = "", year: str = LOCAL, tables: str = TABLES, unit: str = "/ 100.0") -> float:
    where = " AND ".join([year, *(rule for name, rule in RULES.items() if name != without)])
    return db.execute(f"SELECT SUM(s.amt) {unit} {tables} WHERE {where}").fetchone()[0]


right = revenue()
rows = [("все правила", right), ("забыли копейки", revenue(unit=""))]
rows += [(f"забыли: {name}", revenue(name)) for name in RULES]
rows += [("год по UTC, а не местный", revenue(year="substr(v.ts, 1, 4) = '2025'")),
         ("присоединили оплаты", revenue(tables=TABLES + " JOIN pay ON pay.visit_id = v.id")),
         ("забыли всё, кроме копеек", db.execute(f"SELECT SUM(s.amt) / 100.0 {TABLES} WHERE {LOCAL}").fetchone()[0])]
print(f"Выручка 2025 года\n{'':<30}{'₽':>14}{'ошибка':>10}")
for name, value in rows:
    print(f"{name:<30}" + f"{value:>14,.0f}".replace(",", " ") + f"{100 * value / right - 100:>+9.1f}%")

print("\nДругие показатели 2025 года")
one = lambda sql: db.execute(sql).fetchone()[0]  # noqa: E731
year = "substr(ts, 1, 4) = '2025'"
print("карт с приёмами", one(f"SELECT COUNT(DISTINCT pat_id) FROM visit WHERE st = 1 AND {year}"), "· людей", one("SELECT COUNT(DISTINCT patient_id) FROM v_visits WHERE status = 'приём' AND year = '2025'"))
print("оплаты со вторыми загрузками", round(one(f"SELECT SUM(amt) FROM pay WHERE {year}")), "· без них", round(one(f"SELECT SUM(amt) FROM pay WHERE {year} AND id IN (SELECT MIN(id) FROM pay GROUP BY ext_id)")))
print("специальностей в doc.spec", one("SELECT COUNT(DISTINCT spec) FROM doc"), "· на самом деле", one("SELECT COUNT(DISTINCT specialty) FROM v_visits"))
hours = "SELECT COUNT(*) FROM v_visits v JOIN visit r ON r.id = v.visit_id WHERE v.status = 'приём' AND v.year = '2025' AND "
print("ночных приёмов (0–6 часов) по UTC", one(hours + "CAST(substr(r.ts, 12, 2) AS INTEGER) < 6"), "· по местному времени", one(hours + "v.hour < 6"))
