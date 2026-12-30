RULES = {"расторжение": r"расторг|закрыть договор", "оплата": r"\bчек|спис"}


def never(text):
    raise AssertionError("Правило уже решило, модель вызывать не нужно")


def says(answer):
    return lambda text: answer


def test_rule_saves_a_call(task):
    assert task.route("Прошу РАСТОРГНУТЬ договор", RULES, [("small", never)]) == ("расторжение", "rule")


def test_two_rules_are_a_doubt(task):
    text = "верните списанное и расторгните договор"
    assert task.route(text, RULES, [("small", says("расторжение"))]) == ("расторжение", "small")
    assert task.route(text, RULES, [("small", says("оплата"))]) == ("оплата", "small")


def test_only_exact_label(task):
    models = [("small", says("не связь, а деньги")), ("strong", says(" Оплата\n"))]
    assert task.route("баланс минус", RULES, models) == ("оплата", "strong")


def test_other_is_checked_by_the_next_model(task):
    assert task.route("ip адрес", RULES, [("small", says("другое")), ("strong", says("тариф"))]) == ("тариф", "strong")
    assert task.route("спасибо", RULES, [("small", says("другое")), ("strong", says("другое"))]) == ("другое", "strong")


def test_nobody_knows(task):
    assert task.route("???", RULES, [("small", says("связка"))]) == ("человеку", "nobody")
    assert task.route("???", RULES, []) == ("человеку", "nobody")


def test_report_by_topic(task):
    pairs = [("оплата", "связь"), ("оплата", "оплата"), ("связь", "связь"), ("связь", "связь"), ("тариф", "связь"),
             ("другое", "человеку")]
    assert task.per_topic(pairs) == {"оплата": (1.0, 0.5), "связь": (0.5, 1.0), "тариф": (None, 0.0), "другое": (None, 0.0)}
