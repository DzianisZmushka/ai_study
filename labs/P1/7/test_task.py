import pytest

# A real answer of Tesseract for a bad scan: "Сумма без НДС: 75 387,64", "НДС 20%: 15 077,52"
WORDS = [("Исполнитель:", 96), ("ООО", 88), ("«Агро-Юс»", 73), ("2.", 94), ("труба", 96), ("9", 95), ("500,00", 94), ("=", 0),
         ("71", 96), ("614.71", 85), ("Сумма", 94), ("без", 93), ("НДС:", 93), ("75", 57), ("|", 83),
         ("НДС", 95), ("20%:", 78), ("15", 94), ("077,54", 83), ("\\", 93), ("Итого:", 96), ("5", 90), ("800,00", 97), ("Агро-Юс", 91)]
FIRST = {"supplier": "ООО «Агро-Юг»", "number": None, "date": "2025-03-06", "net": 75387.64, "vat": 15077.54, "total": 90465.16}


@pytest.mark.parametrize("value, sure", [
    (15077.54, 83), (71614.71, 85), (5800, 90), (5800.0, 90), ("ООО «Агро-Юс»", 73), ("агро-юс", 91), ("труба", 96)])
def test_confidence_is_the_weakest_word_of_the_value(task, value, sure):
    assert task.confidence(value, WORDS) == sure


@pytest.mark.parametrize("value", [15077.52, 75387.64, "ООО «Агро-Юг»", 12])
def test_value_that_ocr_did_not_see(task, value):
    assert task.confidence(value, WORDS) is None


def test_the_end_of_a_long_number_is_another_number(task):
    assert task.confidence(500, WORDS) is None, "500,00 — это хвост числа 9 500,00"
    assert task.confidence(9500, WORDS) == 94


def test_signs_between_words_are_skipped(task):
    assert task.confidence(1200.5, [("1", 90), ("|", 3), ("200,50", 88)]) == 88


def test_weak_fields_are_named(task):
    fields = {"supplier": "ООО «Агро-Юс»", "number": None, "date": "2025-03-06", "net": 71614.71, "vat": 15077.54, "total": 5800}
    assert task.weak(fields, WORDS) == ["supplier", "vat"], "поле с уверенностью ровно 85 годится, дата и None не проверяются"
    assert task.weak(fields, WORDS, limit=60) == []
    assert task.weak(fields | {"net": 1}, WORDS, limit=60) == ["net"], "значения нет среди слов — это тоже сомнение"


def test_equal_readings(task):
    second = FIRST | {"supplier": 'ооо "Агро-Юг"', "total": 90465.160001}
    assert task.merge(FIRST, second) == {"fields": FIRST, "problems": []}


def test_different_readings_go_to_a_person(task):
    second = FIRST | {"vat": 15077.52, "number": "14"}
    got = task.merge(FIRST, second)
    assert got["fields"] == FIRST | {"vat": None}
    assert got["problems"] == ["number: None или 14", "vat: 15077.54 или 15077.52"]


def test_a_reading_that_failed(task):
    empty = dict.fromkeys(FIRST)
    for got in (task.merge(None, FIRST), task.merge(FIRST, None)):
        assert got["fields"] == empty and len(got["problems"]) == 5, "второго чтения нет — подтвердить нечем"
