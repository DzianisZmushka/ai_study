A = {"doc": "a.md", "text": "Цена 136 000 рублей, скидка 2,5%"}
B = {"doc": "b.md", "text": "Срок 30 дней"}
C = {"doc": "a.md", "text": "Диагностика 1 800"}
USED = [A, B, C]


def test_context(task):
    text, used = task.context([A, dict(A), B], 1000)
    assert text == f"[1] a.md\n{A['text']}\n\n[2] b.md\nСрок 30 дней" and used == [A, B]


def test_limit_skips_a_piece_not_a_half(task):
    long = {"doc": "x.md", "text": "я" * 500}
    text, used = task.context([B, long, C], 80)
    assert used == [B, C] and "[2] a.md" in text and len(text) <= 80


def test_good_answer(task):
    r = task.check("Цена 136000 рублей [1]. Срок — 30 дней [2].", USED)
    assert r == {"sources": ["a.md", "b.md"], "problems": []}
    assert task.check("Скидка 2.5% [1][3]", USED) == {"sources": ["a.md"], "problems": []}


def test_no_marks(task):
    assert task.check("Срок 48 дней.", USED) == {"sources": [], "problems": ["нет ссылок"]}


def test_unknown_source(task):
    r = task.check("Срок 30 дней [2][7]. Ещё [7].", USED)
    assert r == {"sources": ["b.md"], "problems": ["нет источника [7]"]}


def test_invented_number(task):
    assert task.check("Срок 48 дней [2].", USED)["problems"] == ["числа нет в источнике: 48"]


def test_number_from_another_source(task):
    assert task.check("Диагностика 1 800 рублей [1]. Срок 30 дней [2].", USED)["problems"] == ["числа нет в источнике: 1 800"]


def test_sentence_without_a_mark(task):
    assert task.check("Срок 30 дней. Цена 136 000 [1][2].", USED)["problems"] == []
    assert task.check("Срок 30 дней. [2] Цена 5 [1].", USED)["problems"] == ["числа нет в источнике: 5"]
