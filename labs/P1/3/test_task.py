import json

import pytest

TEXT = "Счёт № 78-Б от 09.07.2025\nПоставщик: ООО «ТеплоДом»\nСумма без НДС: 62 500,00\nНДС 20%: 12 500,00\nИтого: 75 000,00 руб."
FIELDS = {"supplier": "ООО «ТеплоДом»", "number": "78-Б", "date": "2025-07-09", "net": 62500, "vat": 12500, "total": 75000}


def pdf(path, text=""):
    """A small PDF by hand: a page with Latin text or an empty page, as in a scan."""
    stream = f"BT /F1 12 Tf 50 700 Td ({text}) Tj ET".encode()
    objects = [b"<</Type/Catalog/Pages 2 0 R>>", b"<</Type/Pages/Kids[3 0 R 3 0 R]/Count 2>>",
               b"<</Type/Page/Parent 2 0 R/MediaBox[0 0 600 800]/Contents 4 0 R/Resources<</Font<</F1 5 0 R>>>>>>",
               b"<</Length %d>>stream\n%s\nendstream" % (len(stream), stream), b"<</Type/Font/Subtype/Type1/BaseFont/Helvetica>>"]
    data, places = b"%PDF-1.4\n", []
    for i, body in enumerate(objects, 1):
        places.append(len(data))
        data += b"%d 0 obj%s endobj\n" % (i, body)
    table = b"xref\n0 6\n0000000000 65535 f \n" + b"".join(b"%010d 00000 n \n" % p for p in places)
    path.write_bytes(data + table + b"trailer<</Size 6/Root 1 0 R>>\nstartxref\n%d\n%%%%EOF" % len(data))
    return path


def answer(**changes):
    return lambda messages: json.dumps(FIELDS | changes, ensure_ascii=False)


@pytest.fixture
def invoice(tmp_path):
    path = tmp_path / "78.txt"
    path.write_text(TEXT, encoding="utf-8")
    return path


def test_pdf_pages_do_not_stick_together(task, tmp_path):
    assert task.read(pdf(tmp_path / "a.pdf", "Invoice 2291 total 1512.50")).split("\n") == ["Invoice 2291 total 1512.50"] * 2


def test_scan_is_noticed(task, tmp_path):
    path = pdf(tmp_path / "scan.pdf")
    with pytest.raises(task.NeedsOcr):
        task.read(path)
    assert task.process(path, answer()) == {"file": "scan.pdf", "fields": None, "problems": ["скан: нужен OCR"], "status": "review"}


def test_unknown_file(task, tmp_path):
    path = tmp_path / "a.docx"
    path.write_bytes(b"PK")
    with pytest.raises(ValueError):
        task.read(path)


def test_good_invoice_goes_by_itself(task, invoice):
    assert task.process(invoice, answer()) == {"file": "78.txt", "fields": FIELDS, "problems": [], "status": "auto"}


def test_problems(task):
    assert task.check(TEXT, FIELDS | {"net": None, "date": None}) == ["date: пусто", "net: пусто"]
    assert task.check(TEXT, FIELDS | {"total": 62500}) == ["суммы не сходятся"]
    assert task.check(TEXT, FIELDS | {"supplier": "ООО «Теплодар»"}) == ["supplier: нет в документе"]
    assert task.check(TEXT, {**FIELDS, "net": 75000, "vat": None}) == []
    assert task.check(TEXT, FIELDS | {"supplier": "ооо  «теплодом»"}) == []


def test_number_may_be_missing(task):
    assert task.check(TEXT, FIELDS | {"number": None}) == []


def test_wrong_answer_goes_to_a_person(task, invoice):
    result = task.process(invoice, answer(total=87500))
    assert result["status"] == "review" and result["problems"] == ["суммы не сходятся", "total: нет в документе"]
    broken = task.process(invoice, lambda messages: '{"supplier": "ООО')
    assert broken["status"] == "review" and broken["problems"] == ["ответ модели не разобран"] and broken["fields"] is None


def test_a_failure_does_not_stop_the_others(task, tmp_path, invoice):
    broken = tmp_path / "broken.pdf"
    broken.write_bytes(b"%PDF-1.4 cut")
    bad = task.process(broken, answer())
    assert bad["status"] == "review" and bad["fields"] is None and bad["problems"][0].startswith("сбой: ")

    def silent(messages):
        raise TimeoutError
    assert task.process(invoice, silent) == {"file": "78.txt", "fields": None, "problems": ["сбой: TimeoutError"], "status": "review"}
    assert task.process(invoice, lambda messages: "null")["status"] == "review"
