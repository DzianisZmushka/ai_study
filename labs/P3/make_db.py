"""Makes clinic.db: two years of a small network of clinics. The same data every time.

Usage: uv run python P3/make_db.py [path]      default: P3/data/clinic.db

All people, phones and sums are invented. The base is dirty on purpose, as in life:
 - visit_svc.amt is in kopecks, pay.amt in rubles, plan.amt in thousands of rubles;
 - visit.ts and pay.ts are in UTC, clinics live in three time zones, two of them work at night;
 - some visits are deleted softly (deleted_at), some patients are tests, some have two cards (merged_to);
 - some payments were loaded twice (the same ext_id), insurance pays 20-50 days later;
 - names of specialties are typed by hand: "терапевт", "Терапевт ", "ТЕРАПЕВТ".
"""
import random
import sqlite3
import sys
from datetime import datetime, timedelta
from pathlib import Path

SCHEMA = """
CREATE TABLE branch (id INTEGER PRIMARY KEY, nm TEXT, city TEXT, tz INTEGER);
CREATE TABLE doc (id INTEGER PRIMARY KEY, nm TEXT, spec TEXT, br_id INTEGER, fired_at TEXT);
CREATE TABLE pat (id INTEGER PRIMARY KEY, nm TEXT, phone TEXT, born TEXT, src TEXT, is_test INTEGER, merged_to INTEGER);
CREATE TABLE svc (id INTEGER PRIMARY KEY, nm TEXT, grp TEXT, price INTEGER);
CREATE TABLE visit (id INTEGER PRIMARY KEY, pat_id INTEGER, doc_id INTEGER, br_id INTEGER, ts TEXT, st INTEGER, diag TEXT, deleted_at TEXT);
CREATE TABLE visit_svc (visit_id INTEGER, svc_id INTEGER, qty INTEGER, amt INTEGER);
CREATE TABLE pay (id INTEGER PRIMARY KEY, visit_id INTEGER, ts TEXT, amt REAL, kind TEXT, ext_id TEXT);
CREATE TABLE plan (br_id INTEGER, month TEXT, amt INTEGER);
CREATE INDEX visit_svc_visit ON visit_svc (visit_id);
CREATE INDEX pay_visit ON pay (visit_id);
"""
BRANCHES = [(1, "Невский", "Санкт-Петербург", 3), (2, "Озерки", "Санкт-Петербург", 3), (3, "Уралмаш", "Екатеринбург", 5), (4, "Академгородок", "Новосибирск", 7)]
NIGHT = {3, 4}  # these two work round the clock
SPECS = {"терапевт": ["терапевт", "терапевт", "Терапевт ", "ТЕРАПЕВТ"], "хирург": ["хирург", "Хирург"], "кардиолог": ["кардиолог", "Кардиолог"],
         "стоматолог": ["стоматолог", "стоматолог", "зубной"], "врач УЗИ": ["врач УЗИ", "узи", "УЗИ "]}
SERVICES = [(1, "Приём терапевта", "приём", 2200), (2, "Приём хирурга", "приём", 2600), (3, "Приём кардиолога", "приём", 3100),
            (4, "УЗИ брюшной полости", "диагностика", 2900), (5, "УЗИ сердца", "диагностика", 3700), (6, "ЭКГ", "диагностика", 1200),
            (7, "Общий анализ крови", "анализы", 750), (8, "Биохимия крови", "анализы", 1900), (9, "Лечение кариеса", "стоматология", 6400),
            (10, "Чистка зубов", "стоматология", 5200), (11, "Перевязка", "процедуры", 900), (12, "Внутривенная инъекция", "процедуры", 600)]
FIRST = {"терапевт": [1], "хирург": [2], "кардиолог": [3], "стоматолог": [9, 10], "врач УЗИ": [4, 5]}
EXTRA = {"терапевт": [7, 8, 6, 12], "хирург": [11, 11, 7], "кардиолог": [6, 5, 8], "стоматолог": [], "врач УЗИ": []}
DIAGNOSES = {"терапевт": ["ОРВИ", "гастрит", "гипертония"], "хирург": ["ушиб", "вывих", "рана"], "кардиолог": ["гипертония", "аритмия"],
             "стоматолог": ["кариес"], "врач УЗИ": ["обследование"]}
SURNAMES = ["Алексеев", "Борисов", "Волков", "Григорьев", "Дмитриев", "Егоров", "Жуков", "Зайцев", "Ильин", "Козлов", "Лебедев", "Морозов",
            "Никитин", "Орлов", "Павлов", "Романов", "Сергеев", "Тарасов", "Устинов", "Фёдоров"]
DOCTORS = ["Аверина", "Белкин", "Воронова", "Гусев", "Данилова", "Ершов", "Журавлёва", "Зимин", "Исаева", "Крылов", "Лапина", "Мельник",
           "Носова", "Осипов", "Панина", "Рыбаков", "Савина", "Титов"]
SOURCES = ["сайт", "сайт", "рекомендация", "рекомендация", "страховая", "реклама"]
KINDS = {"card": 11, "cash": 3, "ins": 6}


def make(path: Path, visits: int = 6000, patients: int = 1400) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.unlink(missing_ok=True)
    rng, db = random.Random(11), sqlite3.connect(path)
    db.executescript(SCHEMA)
    db.executemany("INSERT INTO branch VALUES (?, ?, ?, ?)", BRANCHES)
    db.executemany("INSERT INTO svc VALUES (?, ?, ?, ?)", [(i, name, group, price * 100) for i, name, group, price in SERVICES])
    doctors = []
    for i, name in enumerate(DOCTORS, 1):
        spec, branch = list(SPECS)[(i - 1) % 5], (i - 1) % 4 + 1
        doctors.append((i, name, spec, branch))
        db.execute("INSERT INTO doc VALUES (?, ?, ?, ?, ?)", (i, name, rng.choice(SPECS[spec]), branch, "2025-08-01" if i in (6, 13) else None))
    tests = set()
    for i in range(1, patients + 1):
        test = i % 70 == 0
        merged = rng.randint(1, i - 1) if i > 100 and not test and rng.random() < 0.06 else None
        if merged and (merged in tests or db.execute("SELECT merged_to FROM pat WHERE id = ?", (merged,)).fetchone()[0]):
            merged = None  # a card always points to a main one
        tests |= {i} if test else set()
        db.execute("INSERT INTO pat VALUES (?, ?, ?, ?, ?, ?, ?)", (
            i, "Тест Тестович" if test else f"{rng.choice(SURNAMES)} {rng.choice('АБВГДЕИКЛМНОПРСТ')}.", f"+7 900 {rng.randrange(10**7):07d}",
            f"{rng.randint(1945, 2015)}-{rng.randint(1, 12):02d}-{rng.randint(1, 28):02d}", rng.choice(SOURCES), int(test), merged))
    payment, start, end = 0, datetime(2024, 1, 1), datetime(2026, 1, 1)
    for i in range(1, visits + 1):
        number, _, spec, branch = rng.choices(doctors, [3 if d[3] in (1, 4) else 2 for d in doctors])[0]
        zone = BRANCHES[branch - 1][3]
        while True:  # more visits in the second year, almost none on Sundays
            day = start + timedelta(days=int(731 * rng.random() ** 0.85))
            if (day.weekday() < 6 or rng.random() < 0.2) and not (number in (6, 13) and day >= datetime(2025, 8, 1)):
                break
        hour = rng.randrange(0, 24) if branch in NIGHT and rng.random() < 0.35 else rng.randrange(8, 20)
        moment = day + timedelta(hours=hour, minutes=rng.choice([0, 15, 30, 45])) - timedelta(hours=zone)
        patient = rng.randint(1, patients)
        # 0 booked, 1 done, 2 no-show, 3 cancelled
        status = rng.choices([0, 1, 2, 3], [2, 78, 11 if branch != 2 else 19, 9])[0]
        deleted = (moment + timedelta(days=rng.randint(1, 9))).strftime("%Y-%m-%d") if rng.random() < 0.04 else None
        db.execute("INSERT INTO visit VALUES (?, ?, ?, ?, ?, ?, ?, ?)", (
            i, patient, number, branch, moment.strftime("%Y-%m-%d %H:%M"), status, rng.choice(DIAGNOSES[spec]) if status == 1 else None, deleted))
        if status in (2, 3) and rng.random() < 0.7 or status == 0:
            continue  # the rest have a list of services, though nothing was done
        total = 0
        for service in [rng.choice(FIRST[spec]), *rng.sample(EXTRA[spec], rng.randint(0, len(EXTRA[spec])))]:
            count = rng.choice([1, 1, 1, 2]) if service in (9, 11, 12) else 1
            price = SERVICES[service - 1][3] * 100 * count
            amount = price * rng.choice([100, 100, 100, 90, 85]) // 100
            db.execute("INSERT INTO visit_svc VALUES (?, ?, ?, ?)", (i, service, count, amount))
            total += amount
        if status != 1 or rng.random() < 0.05:
            continue  # nothing to pay, or a debt
        kind = rng.choices(list(KINDS), list(KINDS.values()))[0]
        parts = [total] if kind == "ins" or rng.random() < 0.8 else [total // 2, total - total // 2]
        for part in parts:
            payment += 1
            paid = moment + (timedelta(days=rng.randint(20, 50)) if kind == "ins" else timedelta(minutes=rng.randint(20, 60)))
            if paid >= end + timedelta(days=11):
                continue  # not paid yet: the base was copied on January 12
            row = (i, paid.strftime("%Y-%m-%d %H:%M"), part / 100, kind, f"T{payment:06d}")
            for _ in range(2 if rng.random() < 0.05 else 1):  # some files were loaded twice
                db.execute("INSERT INTO pay (visit_id, ts, amt, kind, ext_id) VALUES (?, ?, ?, ?, ?)", row)
        if rng.random() < 0.015 and kind != "ins":
            payment += 1
            back = moment + timedelta(days=rng.randint(1, 5))
            db.execute("INSERT INTO pay (visit_id, ts, amt, kind, ext_id) VALUES (?, ?, ?, ?, ?)", (i, back.strftime("%Y-%m-%d %H:%M"), -total / 100, kind, f"T{payment:06d}"))
    for branch, plan in ((1, 265), (2, 185), (3, 130), (4, 230)):
        for month in range(24):
            db.execute("INSERT INTO plan VALUES (?, ?, ?)", (branch, f"{2024 + month // 12}-{month % 12 + 1:02d}", round(plan * (0.85 + 0.02 * month) / 10) * 10))
    db.commit()
    db.close()


if __name__ == "__main__":
    target = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(__file__).with_name("data") / "clinic.db"
    make(target)
    db = sqlite3.connect(target)
    for (table,) in db.execute("SELECT name FROM sqlite_master WHERE type = 'table'").fetchall():
        print(f"{table:<10} {db.execute(f'SELECT COUNT(*) FROM {table}').fetchone()[0]:>6}")
    db.close()
    print(target)
