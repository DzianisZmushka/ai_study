import pytest

TEXT, CARD = "Болт М8х40 дин 933 кл 8,8 оцинк. 100 шт", "болт | DIN 933 | M8x40 | 8.8 | цинк"


def test_a_good_card(task):
    assert task.doubts(TEXT, CARD) == []


@pytest.mark.parametrize("card", ["болт | DIN 933 | M8x40 | 8.8", "болт|DIN 933|M8x40|8.8|цинк", "болт | DIN 933 | М8х40 | 8.8 | цинк",
                                  "саморез | DIN 933 | M8x40 | 8.8 | цинк", "болт | DIN 933 | M8x40 | 8,8 | цинк", "болт | 933 | M8x40 | 8.8 | цинк", "Не знаю"])
def test_form(task, card):
    """Пять частей из разрешённых значений. В третьей карточке М и х — кириллица"""
    assert task.doubts(TEXT, card) == ["форма"]


@pytest.mark.parametrize("old, new, doubt", [("M8x40", "M8x45", "размер"), ("DIN 933", "DIN 931", "стандарт"),
                                             ("8.8", "10.9", "прочность"), ("цинк", "оксид", "покрытие")])
def test_every_part_needs_support(task, old, new, doubt):
    """Значения нет в строке"""
    assert task.doubts(TEXT, CARD.replace(old, new)) == [doubt]


def test_number_is_a_whole_number(task):
    """4 и 10 внутри 40 и 100 — не размер"""
    assert task.doubts("болт М8х40 100 шт", "болт | ? | M4x10 | ? | ?") == ["размер"]


@pytest.mark.parametrize("text, card, good", [
    ("болт м8", "болт | ? | M8 | ? | ?", False), ("гайка м8 40 шт", "гайка | ? | M8x40 | ? | ?", False),
    ("гайка м12х1,25", "гайка | ? | M12x1.25 | ? | ?", True), ("болт м12х1.25х60", "болт | ? | M12x1.25x60 | ? | ?", True),
    ("болт м12х1.25", "болт | ? | M12x1.25 | ? | ?", False), ("болт, размер затёрт", "болт | ? | ? | ? | ?", True)])
def test_length(task, text, card, good):
    """Длина нужна болту и не нужна гайке. Шаг — не длина"""
    assert task.doubts(text, card) == ([] if good else ["размер"])


def test_words_stand_for_a_standard(task):
    assert task.doubts("гровер 10 оц", "шайба | DIN 127 | M10 | ? | цинк") == []
    assert task.doubts("шайба плоская 10 оц", "шайба | DIN 125 | M10 | ? | цинк") == ["стандарт"], "Модель угадала, в строке этого нет"


def test_said_line(task):
    """Числа словами и марка нержавейки"""
    assert task.doubts("болт восемь на сорок дин девятьсот тридцать три восемь восемь цинк", CARD) == []
    assert task.doubts("гайка м6 а2", "гайка | ? | M6 | A2 | нет") == []
    assert task.doubts("гайка м6 а2", "гайка | ? | M6 | A4 | нет") == ["прочность"]


def test_hot_zinc(task):
    assert task.doubts(TEXT.replace("оцинк.", "гор.цинк"), CARD) == ["покрытие"], "Горячий цинк — другое покрытие"


def test_lost_values(task):
    """Знак ? там, где в строке есть ответ"""
    assert task.doubts(TEXT, CARD.replace("DIN 933", "?")) == ["пропуск"]
    assert task.doubts(TEXT, CARD.replace("8.8", "?")) == ["пропуск"]
    assert task.doubts("гровер 10", "шайба | ? | M10 | ? | ?") == ["пропуск"]
    assert task.doubts("гайка м8 кл 10", "гайка | ? | M8 | ? | ?") == ["пропуск"], "Класс назван после «кл»"
    assert task.doubts("болт м8х40 8,8", "болт | ? | M8x40 | ? | ?") == ["пропуск"], "Прочность названа числом 8,8"


def test_order(task):
    assert task.doubts(TEXT, "болт | ? | M9x41 | 10.9 | оксид") == ["размер", "прочность", "покрытие", "пропуск"]


def test_outcome(task):
    row = {"text": "болт М8х40 цинк восемь", "card": "болт | ? | M8x40 | ? | цинк"}
    assert task.outcome(row, row["card"]) == "верно"
    assert task.outcome(row, "болт | ? | M8x40 | 8 | цинк") == "тихая ошибка"
    assert task.outcome({**row, "text": "болт цинк"}, row["card"]) == "к человеку", "В работе верный ответ неизвестен: с сомнением уходит и верная карточка"


def test_tally(task):
    row = {"text": TEXT, "card": CARD}
    hidden = {"text": "болт цинк", "card": "болт | ? | M8x40 | ? | цинк"}
    got = task.tally([row, row, hidden, row], [CARD, "?", hidden["card"], CARD.replace("болт", "винт")])
    assert got == {"верно": 1, "к человеку": 2, "тихая ошибка": 1, "зря": 1}
