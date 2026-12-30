from html.parser import HTMLParser

import pytest

DECK = """# 110 ремонтов в месяц оплачиваем мы, а не подрядчик
Документы в **трёх** местах.

- договор
- дополнительное соглашение
Note: Начать с просьбы.
Note: Пауза.

---

# Ниже <25% без правок останавливаемся
Письмо уходит на <address> из заявки.
```
# not a headline
Note: shown --- as is
---
a < b ** c **
```

---
# Вопросы
"""


class Page(HTMLParser):
    def __init__(self, html: str):
        super().__init__()
        self.tags, self.text, self.open = [], {}, []
        self.feed(html)

    def handle_starttag(self, tag, attrs):
        self.tags.append(tag)
        self.open.append(tag)

    def handle_endtag(self, tag):
        while self.open and self.open.pop() != tag:
            pass

    def handle_data(self, data):
        if self.open:
            self.text.setdefault(self.open[-1], []).append(data)


def test_slides_are_split_outside_blocks(task):
    slides = task.split_slides(DECK)
    assert len(slides) == 3, "Три дефиса внутри ``` — часть примера, а не новый слайд"
    assert "Note: shown --- as is" in slides[1]


def test_empty_slides_are_dropped(task):
    assert len(task.split_slides("---\n# Один слайд из четырёх слов\n---\n\n---\n")) == 1


def test_hyphens_inside_a_line(task):
    assert len(task.split_slides("# Цена --- и срок\nтекст --- дальше")) == 1, "Разделитель — это строка из трёх дефисов"


def test_notes_keep_slide_numbers(task):
    assert task.notes(DECK) == ["Начать с просьбы. Пауза.", "", ""], "У слайда без заметок пустая строка, иначе заметки съедут"


def test_notes_are_not_on_the_screen(task):
    html = task.to_html(DECK)
    assert "Начать с просьбы" not in html and "Пауза" not in html, "Заказчик увидит заметки докладчика"
    assert "Note: shown --- as is" in html, "Внутри ``` строка Note — обычный текст"


def test_text_is_escaped(task):
    page = Page(task.to_html(DECK))
    assert "Письмо уходит на <address> из заявки." in "".join(page.text["p"]), "<address> стал тегом и пропал с экрана"
    assert "".join(page.text["pre"]).strip().endswith("a < b ** c **"), "В блоке ``` текст показывают как есть"


def test_block_that_is_not_closed(task):
    page = Page(task.to_html("# Последний слайд заканчивается примером\n```\nNote: last <line>"))
    assert "Note: last <line>" in "".join(page.text.get("pre", [])), "Незакрытый блок идёт до конца, терять его нельзя"


def test_bold(task):
    page = Page(task.to_html(DECK))
    assert page.text["strong"] == ["трёх"]


def test_one_list_and_one_section_per_slide(task):
    page = Page(task.to_html(DECK))
    assert page.tags.count("section") == 3 and page.tags.count("h1") == 3
    assert page.tags.count("ul") == 1 and page.tags.count("li") == 2, "Соседние пункты — один список"


def test_weak_headlines(task):
    assert task.weak_headlines(DECK) == [3], "«Вопросы» — тема. Номера слайдов считаем с единицы"
    assert task.weak_headlines("# Сервер стоит внутри компании") == [], "Четыре слова — уже не слабый заголовок"
    assert task.weak_headlines("# Архитектура_интеграции_и_безопасности") == [1], "Важны слова, а не длина строки"


def test_missing_headline(task):
    for function in (task.to_html, task.notes, task.weak_headlines):
        with pytest.raises(ValueError, match="2"):
            function("# Первый слайд с нормальным заголовком\n---\nтекст без заголовка")
