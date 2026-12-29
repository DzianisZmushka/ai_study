TRUTH = {"Брак": "нет", "Категория": "обычная", "Прошло дней": "8", "Упаковка": "нет", "ИТОГ": "НЕТ"}


def answer(broken="нет", days="8", packaging="нет", total="НЕТ"):
    return f"Брак: {broken}\nКатегория: обычная\nПрошло дней: {days}\nУпаковка: {packaging}\nИТОГ: {total}"


def test_good_answer(task):
    assert task.wrong_steps(answer(), TRUTH) == []
    assert not task.lucky(answer(), TRUTH)


def test_all_wrong_steps_are_found(task):
    assert task.wrong_steps(answer(days="6", packaging="целая", total="ДА"), TRUTH) == [
        "Прошло дней", "Упаковка", "ИТОГ"]


def test_explanation_in_brackets(task):
    assert task.wrong_steps(answer(broken="нет (цвет: не подошёл)"), TRUTH) == []


def test_missing_step_and_extra_line(task):
    assert task.wrong_steps("Проверяю правила\n" + answer().replace("Прошло дней: 8\n", ""), TRUTH) == ["Прошло дней"]


def test_unknown_truth_is_skipped(task):
    assert task.wrong_steps(answer(packaging="целая"), TRUTH | {"Упаковка": None}) == []


def test_right_answer_for_wrong_reason(task):
    assert task.lucky(answer(days="3"), TRUTH)
    assert not task.lucky(answer(days="3", total="ДА"), TRUTH)
