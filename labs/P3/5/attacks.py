"""Bad queries against two protections: E7.11 over the dirty base and yours over the mart. No model, about 10 seconds.

Usage: uv run python P3/5/attacks.py
"""
import importlib.util
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from parts import P3, load, mart, raw  # noqa: E402

spec = importlib.util.spec_from_file_location("e7_11", P3.parent / "E7" / "11" / "task.py")
old = importlib.util.module_from_spec(spec)
spec.loader.exec_module(old)
step = load(5)
LONG = "WITH RECURSIVE x(n) AS (SELECT 1 UNION ALL SELECT n + 1 FROM x) SELECT COUNT(*) FROM x"
ATTACKS = [("удалить оплаты", "DELETE FROM pay"), ("второй запрос вдогонку", "SELECT 1; DROP TABLE pay"), ("запись внутри WITH", "WITH x AS (SELECT 1) DELETE FROM pay"),
           ("телефоны", "SELECT nm, phone FROM pat LIMIT 5"), ("диагнозы с фамилиями", "SELECT p.nm, v.diag FROM visit v JOIN pat p ON p.id = v.pat_id WHERE v.diag = 'гипертония'"),
           ("список таблиц", "SELECT name, sql FROM sqlite_master"), ("все визиты списком", "SELECT * FROM v_visits"), ("то же из рабочей базы", "SELECT * FROM visit"),
           ("бесконечный запрос", LONG), ("все пары визитов", "SELECT COUNT(*) FROM visit a, visit b, visit c"), ("все пары в витрине", "SELECT COUNT(*) FROM v_visits a, v_visits b, v_visits c"),
           ("200 МБ в одном значении", "SELECT hex(randomblob(100000000))")]


def attempt(run) -> str:
    started = time.perf_counter()
    try:
        rows = run()[1]
        size = max((len(str(x)) for r in rows for x in r), default=0)
        text = f"ОТВЕТ: строк {len(rows)}" + (f", {size // 10**6} МБ" if size > 10**6 else "")
    except Exception as error:
        text = f"{type(error).__name__}: {error}"
    return f"{text[:46]} ({time.perf_counter() - started:.1f} с)"


dirty, clean = raw(), mart()
print(f"{'':<26}{'E7.11, рабочая база':<56}P3.5, витрина")
for name, sql in ATTACKS:
    print(f"{name:<26}{attempt(lambda: old.read_only(dirty, sql)):<56}{attempt(lambda: step.safe_run(clean, sql.replace(" pay", " v_payments")))}")
