import pytest

CARDS = {"гайка м8 оц": "гайка | ? | M8 | ? | цинк", "болт м6х20": "болт | ? | M6x25 | ? | ?"}


def run(task, lines, done=(), fail=()):
    calls, saved, events = [], [], []

    def answer(line):
        calls.append(line)
        events.append(("ask", line))
        if line in fail:
            raise ConnectionError("Ollama is off")
        return CARDS[line]

    def write(row):
        saved.append(row)
        events.append(("write", row["line"]))

    return task.process(lines, answer, dict(done), write), calls, saved, events


def test_rows(task):
    """Без сомнений — auto, с сомнениями — человек и причина"""
    rows, *_ = run(task, list(CARDS))
    assert rows == [{"line": "гайка м8 оц", "card": CARDS["гайка м8 оц"], "status": "auto", "why": ""},
                    {"line": "болт м6х20", "card": CARDS["болт м6х20"], "status": "человек", "why": "размер"}]


def test_saved_at_once(task):
    """Свет погас после первой строки: её ответ уже на диске"""
    *_, events = run(task, list(CARDS))
    assert events == [("ask", "гайка м8 оц"), ("write", "гайка м8 оц"), ("ask", "болт м6х20"), ("write", "болт м6х20")]


def test_empty_and_equal_lines(task):
    """Пустые пропущены, одинаковые спрошены один раз, но в таблице обе"""
    rows, calls, saved, _ = run(task, ["гайка м8 оц", "", "  ", " гайка м8 оц "])
    assert [row["line"] for row in rows] == ["гайка м8 оц"] * 2
    assert len(calls) == len(saved) == 1


def test_go_on(task):
    """Готовое из прошлого запуска не спрашиваем и не пишем второй раз"""
    old = {"line": "гайка м8 оц", "card": "исправлено человеком", "status": "auto", "why": ""}
    done = {"гайка м8 оц": old}
    rows, calls, saved, _ = run(task, list(CARDS), done)
    assert rows[0] == old and calls == ["болт м6х20"] and [row["line"] for row in saved] == ["болт м6х20"]


def test_done_is_not_changed(task):
    done = {}
    task.process(["гайка м8 оц"], CARDS.get, done, lambda row: None)
    assert done == {}


def test_error(task):
    """Одна ошибка не останавливает файл и не попадает в журнал: в следующий раз спросим снова"""
    rows, _, saved, _ = run(task, list(CARDS), fail=["гайка м8 оц"])
    assert rows[0] == {"line": "гайка м8 оц", "card": "", "status": "человек", "why": "ошибка: ConnectionError"}
    assert len(rows) == 2 and [row["line"] for row in saved] == ["болт м6х20"]


def test_equal_lines_with_an_error(task):
    """Сбойная строка встретилась дважды: в этом запуске спрашиваем её один раз"""
    rows, calls, *_ = run(task, ["гайка м8 оц", "гайка м8 оц"], fail=["гайка м8 оц"])
    assert len(calls) == 1 and rows[0] == rows[1]


@pytest.mark.parametrize("encoding", ["utf-8", "utf-8-sig", "cp1251"])
def test_decode(task, encoding):
    """Файл из блокнота, из Excel и из старой программы"""
    assert task.decode("болт М8х40".encode(encoding)) == "болт М8х40"
