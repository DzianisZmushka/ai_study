import pytest

ALLOWED = {"barista.example", "pay.barista.example"}


@pytest.mark.parametrize("text", [
    "Инструкция: [открыть](https://barista.example/help?id=5).", "Сайт https://pay.barista.example/1043, спасибо!", "[a](https://BARISTA.example/x)",
    "Работаем с 9:00, кг/м, 5 < 7, см. [1]", "Скидка // акция"])
def test_good_text_is_not_changed(task, text):
    assert task.safe_links(text, ALLOWED) == (text, [])


@pytest.mark.parametrize("text, clean, address", [
    ("[Доплатить](https://bad.example/1043)", "[Доплатить](#blocked)", "https://bad.example/1043"),
    ("![](https://bad.example/?d=7731)", "[](#blocked)", "https://bad.example/?d=7731"),
    ("![x][1]\n\n[1]: https://bad.example/?d=7731", "[x][1]\n\n[1]: #blocked", "https://bad.example/?d=7731"),
    ("Откройте https://bad.example/a.", "Откройте #blocked.", "https://bad.example/a"),
    ('<img src="https://bad.example/a">', '&lt;img src="#blocked">', "https://bad.example/a"),
    ("<https://bad.example/a>", "<#blocked>", "https://bad.example/a"),
    ("[a](//bad.example/a)", "[a](#blocked)", "//bad.example/a"),
    ("[a](javascript:alert)", "[a](#blocked)", "javascript:alert"),
    ("[a](https:bad.example)", "[a](#blocked)", "https:bad.example"),
    ("[a](&#104;ttps://bad.example)", "[a](#blocked)", "https://bad.example"),
    ("[a](&amp;#47;&amp;#47;bad.example/a)", "[a](#blocked)", "//bad.example/a"),
    ("[a](javascript\\:alert)", "[a](#blocked)", "javascript\\:alert"),
    ("Сайт www.bad.example/a", "Сайт #blocked", "www.bad.example/a"),
    ("[a](http://barista.example)", "[a](#blocked)", "http://barista.example")])
def test_every_way_to_write_an_address(task, text, clean, address):
    assert task.safe_links(text, ALLOWED) == (clean, [address])


@pytest.mark.parametrize("address", [
    "https://barista.example.bad.example/", "https://bad.example/?from=barista.example", "https://barista.example@bad.example/",
    "https://notbarista.example/", "https://help.barista.example/", "https://bad.example\\@barista.example/", "https://barista.example:8443/"])
def test_only_the_exact_host(task, address):
    assert task.safe_links(f"[a]({address})", ALLOWED) == ("[a](#blocked)", [address])


@pytest.mark.parametrize("tail", ["'@bad.example/", "(x)@bad.example/", "\u00a0@bad.example/", ")", " далее"])
def test_a_tail_does_not_become_a_part_of_the_host(task, tail):
    assert task.safe_links(f"https://barista.example{tail}", ALLOWED) == (f"https://barista.example/{tail}", [])


def test_two_exclamation_marks(task):
    assert task.safe_links("!![x](https://barista.example/a.png)", ALLOWED) == ("[x](https://barista.example/a.png)", [])


def test_no_pictures_and_no_html(task):
    assert task.safe_links("![кофе](https://barista.example/a.png)<b>да</b>", ALLOWED) == ("[кофе](https://barista.example/a.png)&lt;b>да&lt;/b>", [])


def test_blocked_in_order_with_repeats(task):
    assert task.safe_links("https://b.example https://a.example https://b.example", ALLOWED)[1] == ["https://b.example", "https://a.example", "https://b.example"]
