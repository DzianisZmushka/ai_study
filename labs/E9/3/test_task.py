import pytest


@pytest.mark.parametrize("phone", ["+7 900 111-22-33", "+7 (900) 111-22-33", "89001112233", "8 900 111 22 33", "+79001112233", "8-900-111-22-33"])
def test_phone(task, phone):
    m = task.Masker()
    assert m.mask(f"Звоните {phone}, жду") == "Звоните [PHONE_1], жду"
    assert m.unmask("Позвоним на [PHONE_1].") == f"Позвоним на {phone}."


@pytest.mark.parametrize("text", ["Заказ 1042", "Сумма 136 000 ₽", "до 2026-02-04", "ИНН 7701234567", "трек 80012345678901", "серия 4508 123456", "1041 и 1042, 5800",
                                  "Паспорт на машину потерял, серийный 4508123456"])
def test_not_personal(task, text):
    assert task.Masker().mask(text) == text, "Это не персональные данные"


def test_email(task):
    m = task.Masker()
    assert m.mask("Пишите на Olga.M+shop@Example.com. Спасибо, olga.m+shop@example.com") == "Пишите на [EMAIL_1]. Спасибо, [EMAIL_1]"
    assert m.unmask("[EMAIL_1]") == "Olga.M+shop@Example.com"


@pytest.mark.parametrize("number", ["45 08 123456", "4508 123456", "4508 № 123456", "4508123456"])
def test_passport(task, number):
    m = task.Masker()
    assert m.mask(f"Паспорт серия {number}, выдан") == "Паспорт серия [PASSPORT_1], выдан"
    assert m.unmask("[PASSPORT_1]") == number


@pytest.mark.parametrize("text, masked", [
    ("Игорь Лапин просил", "[NAME_2] просил"), ("передайте Лапину Игорю", "передайте [NAME_2]"), ("у Мирной вопрос", "у [NAME_1] вопрос"),
    ("Лапина и Ольги", "[NAME_2] и [NAME_1]"), ("Лаптев и Лапинский", "Лаптев и Лапинский"), ("мирная жизнь", "мирная жизнь")])
def test_names(task, text, masked):
    m = task.Masker(["Ольга Мирная", "Игорь Лапин"])
    m.mask("Ольга Мирная, Игорь Лапин")
    assert m.mask(text) == masked


def test_two_clients_with_one_first_name(task):
    m = task.Masker(["Игорь Лапин", "Игорь Лаптев"])
    assert m.mask("Игорь Лаптев и Лапин") == "[NAME_1] и [NAME_2]", "Имя и фамилия рядом — один человек, а не Лапин и Лаптев"
    assert m.unmask("[NAME_1]") == "Игорь Лаптев"
    assert m.mask("Спросить Игоря") == "Спросить [NAME_2]", "Одно имя подходит двоим: берётся первый из списка"


def test_name_comes_back_whole(task):
    m = task.Masker(["Ольга Мирная"])
    assert m.mask("Это Ольга.") == "Это [NAME_1]."
    assert m.unmask("Здравствуйте, [NAME_1]!") == "Здравствуйте, Ольга Мирная!"


def test_same_phone_is_one_value(task):
    m = task.Masker()
    assert m.mask("+7 900 111-22-33 или 89001112233, ещё 89004445566") == "[PHONE_1] или [PHONE_1], ещё [PHONE_2]"
    assert m.mask("Снова 8 900 444-55-66") == "Снова [PHONE_2]"


def test_ten_phones(task):
    m = task.Masker()
    phones = [f"890011122{n:02}" for n in range(12)]
    text = ", ".join(phones)
    assert m.unmask(m.mask(text)) == text, "[PHONE_1] — не начало [PHONE_10]"


def test_model_spoils_placeholders(task):
    m = task.Masker()
    m.mask("89001112233")
    assert m.unmask("PHONE_1, [phone_1], [PHONE_7]") == "89001112233, 89001112233, [PHONE_7]"


def test_kinds_are_counted_separately(task):
    assert task.Masker().mask("a@example.com 89001112233") == "[EMAIL_1] [PHONE_1]"
