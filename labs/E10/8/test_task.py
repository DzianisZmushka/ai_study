import json


def run(answers, golden="g"):
    """Like in life: the run was written to a file and read back."""
    return json.loads(json.dumps({"golden": golden, "answers": answers}))


def many(n, wrong=(), none=()):
    return {i: None if i in none else i not in wrong for i in range(1, n + 1)}


def test_nothing_changed(task):
    assert task.gate(run(many(20)), [run(many(20))], {1}) == {"exit": 0, "reasons": [], "flaky": []}


def test_critical_numbers_match_strings_of_the_file(task):
    result = task.gate(run(many(40)), [run(many(40, wrong=[19]))], {19}, lose=5)
    assert result["exit"] == 1 and "19" in " ".join(result["reasons"]), "В файле id — строка, в critical — число"


def test_broken_against_fixed(task):
    baseline = run(many(40, wrong=[1, 2]))
    better = task.gate(baseline, [run(many(40, wrong=[8]))], set())
    assert better["exit"] == 0, "Два исправлено, один сломан"
    worse = task.gate(baseline, [run(many(40, wrong=[1, 2, 8]))], set())
    assert worse["exit"] == 1 and "8" in " ".join(worse["reasons"]), "Один сломан из сорока: в процентах почти незаметно"
    assert task.gate(baseline, [run(many(40, wrong=[1, 2, 8]))], set(), lose=1)["exit"] == 0


def test_useless_runs(task):
    baseline = run(many(20))
    assert task.gate(baseline, [run(many(20), golden="other")], set())["exit"] == 2, "Другие примеры"
    assert task.gate(baseline, [run(many(19))], set())["exit"] == 2, "Одного примера нет"
    assert task.gate(baseline, [run(many(20, none=[1, 2, 3]))], {1})["exit"] == 2, "Сбои сервера — не ошибки промпта"
    assert task.gate(baseline, [], set())["exit"] == 2, "Прогонов нет: зелёный свет давать не за что"
    assert task.gate({"golden": "g", "answers": {}}, [run(many(20))], set())["exit"] == 2, "Baseline пуст"


def test_a_few_failures_are_allowed_but_not_right(task):
    baseline = run(many(40))
    result = task.gate(baseline, [run(many(40, none=[5]))], {5})
    assert result["exit"] == 1, "Одного сбоя из сорока мало, чтобы выбросить прогон, но верным он ответ не делает"


def test_three_runs_vote(task):
    baseline = run(many(20))
    runs = [run(many(20, wrong=[4])), run(many(20)), run(many(20, wrong=[11]))]
    assert task.gate(baseline, runs, {4, 11}) == {"exit": 0, "reasons": [], "flaky": ["4", "11"]}
    runs = [run(many(20, wrong=[4])), run(many(20)), run(many(20, wrong=[4]))]
    result = task.gate(baseline, runs, {4})
    assert result["exit"] == 1 and result["flaky"] == ["4"]


def test_half_is_not_a_majority(task):
    result = task.gate(run(many(20)), [run(many(20, wrong=[4])), run(many(20))], {4})
    assert result["exit"] == 1 and result["flaky"] == ["4"], "Верно в одном прогоне из двух — это не больше половины"


def test_new_examples_are_not_judged(task):
    baseline = run(many(20))
    assert task.gate(baseline, [run(many(22, wrong=[21, 22]))], {21})["exit"] == 0


def test_numbers_as_ids_of_the_baseline(task):
    baseline = {"golden": "g", "answers": many(20)}
    assert task.gate(baseline, [run(many(20))], {1}) == {"exit": 0, "reasons": [], "flaky": []}
    assert task.gate(baseline, [run(many(20, wrong=[7]))], {7})["exit"] == 1
