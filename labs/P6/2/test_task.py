import pytest

CARD = "болт | DIN 933 | M8x40 | 8.8 | цинк"


def r(text, card=CARD):
    return {"text": text, "card": card}


def why(task, raw, exam=()):
    kept, dropped = task.prepare(raw, list(exam))
    return [row["text"] for row in kept], [row["why"] for row in dropped]


def test_key(task):
    """Регистр, пробелы, знаки и похожие буквы не отличают строки"""
    assert task.key("Болт М8х40, 8,8  ЦИНК") == task.key("болт m8x40 8.8 цинк.")
    assert task.key("болт 8.8") != task.key("болт 88"), "Точка внутри числа пропала"
    assert task.key("гайка м8 40 шт") != task.key("гайка м840 шт"), "Два числа слились в одно"
    assert task.key("болт М8х40 цинк") != task.key("цинк болт М8х40"), "Другой порядок слов — другая строка"


def test_numbers_matter(task):
    """Другая длина — другой товар, а не копия"""
    raw = [r("Болт М8х40 8.8 цинк"), r("Болт М8х45 8.8 цинк", CARD.replace("40", "45"))]
    assert why(task, raw) == ([row["text"] for row in raw], []), "M8x40 и M8x45 сочтены одной строкой"


def test_copy(task):
    """Копия с латинскими буквами"""
    assert why(task, [r("Болт М8х40"), r("болт  M8x40")]) == (["Болт М8х40"], ["копия"])


@pytest.mark.parametrize("card", ["болт;DIN 933;M8x40;8.8;цинк", "болт | DIN 933 | M8x40 | 8.8", "болт | DIN 933 | М8х40 | 8.8 | цинк",
                                  "болт | DIN 933 | M8x40 | 8,8 | цинк", "болт | DIN 933 | M8x40 | 8.8 | золото", "гвоздь | ? | M8x40 | 8.8 | цинк"])
def test_form(task, card):
    """Карточка другой формы. В третьей М и х — кириллица"""
    assert why(task, [r("болт М8х40 8.8 цинк", card)]) == ([], ["форма"])


@pytest.mark.parametrize("text", ["болт М10х60 8.8 цинк", "болт М8 длина 45", "болт 840"])
def test_wrong_card(task, text):
    """Чисел размера нет в строке: карточка от соседа"""
    assert why(task, [r(text)]) == ([], ["метка"])


def test_said_numbers(task):
    """Числа словами — тоже числа"""
    assert why(task, [r("болт восемь на сорок восемь восемь цинк")])[1] == []


def test_leak(task):
    """Строка экзамена с другими буквами или та же карточка другими словами"""
    assert why(task, [r("БОЛТ M8x40")], [r("болт м8х40", "болт | ? | M8x40 | ? | ?")]) == ([], ["утечка"])
    assert why(task, [r("болт 8 на 40 полная резьба 8.8 цинк")], [r("Болт DIN 933 М8х40 8.8 цинк")]) == ([], ["утечка"])


def test_argument(task):
    """Две карточки у одной строки: неизвестно, какая верна, уходят обе, а с ними и копии"""
    raw = [r("болт М8х40 цинк"), r("болт m8x40 цинк", CARD.replace("цинк", "горячий цинк")), r("Болт М8х40 цинк"), r("болт М8х40 оц.")]
    assert why(task, raw) == (["болт М8х40 оц."], ["спор"] * 3)


def test_bad_row_starts_no_argument(task):
    """Негодная карточка не спорит с хорошей и не вытесняет её как копию"""
    raw = [r("болт М8х40 цинк", "болт;DIN 933;M8x40;8.8;цинк"), r("болт М8х40 цинк")]
    assert why(task, raw) == (["болт М8х40 цинк"], ["форма"])
    alien = [r("болт М8х40 цинк", CARD.replace("40", "45")), r("болт М8х40 цинк")]
    assert why(task, alien) == (["болт М8х40 цинк"], ["метка"]), "Карточка с чужим размером затеяла спор"


def test_first_reason(task):
    """Подходят две причины: названа та, что раньше в списке"""
    exam = [r("болт М8х40 цинк")]
    assert why(task, [r("болт М8х40 цинк", "болт"), r("болт М8х40 цинк", CARD.replace("40", "45"))], exam)[1] == ["форма", "метка"]


def test_rows_are_not_changed(task):
    """Чистка выбрасывает строки, но не правит их"""
    raw = [r("Болт  М8Х40  8,8")]
    kept, dropped = task.prepare(raw, [])
    assert kept == [r("Болт  М8Х40  8,8")] and dropped == []
