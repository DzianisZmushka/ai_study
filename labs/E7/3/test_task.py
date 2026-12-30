TEXT = """Введение.

# Договор

## 1. Оплата

Счёт до 5 числа.

## 2. Расторжение

Предупредите за 30 дней.
Деньги вернём за 14 дней.

### Исключения

Тариф «Полный».
"""
TABLE = """# Прайс

| Товар | Цена |
|---|---|
| А | 1 |
| Б | 2 |
| В | 3 |"""


def test_path_in_every_piece(task):
    assert task.chunk("Договор", TEXT, 500) == [
        "Договор\nВведение.",
        "Договор > 1. Оплата\nСчёт до 5 числа.",
        "Договор > 2. Расторжение\nПредупредите за 30 дней.\nДеньги вернём за 14 дней.",
        "Договор > 2. Расторжение > Исключения\nТариф «Полный»."]


def test_heading_of_the_same_level_replaces(task):
    r = task.chunk("Т", "# А\n## Б\nраз\n# В\nдва", 500)
    assert r == ["Т > А > Б\nраз", "Т > В\nдва"]


def test_limit(task):
    r = task.chunk("Т", "# А\n" + "\n".join(["1234567890"] * 5), 21)
    assert [p.split("\n", 1)[1] for p in r] == ["1234567890\n1234567890"] * 2 + ["1234567890"]


def test_long_line_stays(task):
    assert task.chunk("Т", "а" * 50 + "\nб", 10) == ["Т\n" + "а" * 50, "Т\nб"]


def test_table_header_repeats(task):
    r = task.chunk("Прайс", TABLE, 46)
    head = "| Товар | Цена |\n|---|---|"
    assert r == [f"Прайс\n{head}\n| А | 1 |\n| Б | 2 |", f"Прайс\n{head}\n| В | 3 |"], r


def test_table_then_text(task):
    r = task.chunk("Прайс", TABLE + "\nЦены без НДС и доставки, уточняйте.", 60)
    assert r[-1].endswith("Цены без НДС и доставки, уточняйте.") and all("|---|" in p for p in r if "| В |" in p)


def test_nothing_lost(task):
    joined = "\n".join(task.chunk("Т", TEXT + TABLE, 30))
    assert all(line in joined for line in (TEXT + TABLE).splitlines() if line.strip() and line[0] != "#")
