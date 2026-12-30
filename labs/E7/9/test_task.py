import pytest

TEXT = "Предупредите за 30 дней письмом"


def trace(**changes):
    base = {"evidence": "за 30 дней", "sources": [TEXT], "parsed": [TEXT], "chunks": ["другое", TEXT], "ranked": [TEXT, "другое"],
            "k": 1, "prompt": f"Ответь по тексту.\n{TEXT}", "answer": "14 дней"}
    return base | changes


@pytest.mark.parametrize("changes, step", [
    ({}, "генерация"), ({"prompt": "Ответь по тексту."}, "сборка"), ({"ranked": ["другое", TEXT]}, "поиск"),
    ({"chunks": ["Предупредите за 30", "дней письмом"], "ranked": []}, "чанкинг"),
    ({"parsed": ["Предупредите за З0 дней"]}, "парсинг"), ({"sources": ["другое"], "parsed": ["другое"]}, "нет в базе")])
def test_where(task, changes, step):
    assert task.where(trace(**changes)) == step


def test_spaces_and_case(task):
    assert task.where(trace(parsed=["ЗА  30\nдней"])) == "генерация"


def test_advice(task):
    assert task.advice(trace(ranked=["а", "б", TEXT])) == "место 3"
    assert task.advice(trace(ranked=["а", "б"])) == "нет в выдаче"
    assert task.advice(trace()) == ""


def test_summary(task):
    lost = trace(ranked=["а", TEXT])
    assert task.summary([trace(), lost, lost, trace(sources=["а"])]) == [("поиск", 2), ("нет в базе", 1), ("генерация", 1)]
