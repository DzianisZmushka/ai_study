import pytest

CASE = {"docs": 80, "days": 20, "auto": 0.5, "hidden": 0.01, "manual": 4, "review": 1.5, "wage": 600,
        "error": 10_000, "errors_now": 1, "support": 5_000}


def test_month(task):
    # 1600 documents: 106.67 h by hand; 800 x 1.5 min = 20 h with the system
    got = task.month(CASE)
    assert got["hours"] == pytest.approx(1600 * 4 / 60 - 20)
    assert got["errors"] == pytest.approx(8), "800 документов без человека, один из ста неверен"
    assert got["now"] == pytest.approx(64_000 + 10_000), "сегодняшние ошибки тоже стоят денег"
    assert got["new"] == pytest.approx(12_000 + 80_000 + 5_000)
    assert got["gain"] == pytest.approx(-23_000), "проект может приносить убыток, и расчёт обязан это показать"


def test_a_slow_screen_eats_the_gain(task):
    assert task.month(CASE | {"review": 10})["hours"] < 0


def test_spread_without_pairs(task):
    assert task.spread(CASE) == pytest.approx((-23_000, -23_000))


def test_spread_takes_the_worst_combination(task):
    case = CASE | {"hidden": (0, 0.01), "auto": (0.4, 0.6), "support": (10_000, 3_000)}
    worst, best = task.spread(case)
    assert worst == pytest.approx(task.month(case | {"hidden": 0.01, "auto": 0.6, "support": 10_000})["gain"]), \
        "при 1% ошибок больше автоматизации — хуже: концы вилки нельзя брать все «низкие» или все «высокие»"
    assert best == pytest.approx(task.month(case | {"hidden": 0, "auto": 0.6, "support": 3_000})["gain"])


def test_the_case_is_not_changed(task):
    case = CASE | {"auto": (0.4, 0.6)}
    copy = dict(case)
    task.spread(case)
    task.allowed(CASE)
    assert case == copy


def test_allowed(task):
    limit = task.allowed(CASE)
    assert limit == pytest.approx(57_000 / (800 * 10_000))
    assert task.month(CASE | {"hidden": limit})["gain"] == pytest.approx(0, abs=1e-6)
    assert task.allowed(CASE | {"hidden": 0.5}) == pytest.approx(limit)


def test_allowed_at_the_edges(task):
    assert task.allowed(CASE | {"support": 500_000}) == 0
    assert task.allowed(CASE | {"auto": 0}) == 0
    assert task.allowed(CASE | {"error": 1}) == 1


@pytest.mark.parametrize("share, n", [(0.5, 4), (0.04, 93), (0.01, 381)])
def test_needed(task, share, n):
    assert task.needed(share) == n


@pytest.mark.parametrize("share", [0, 1, -0.1, 2])
def test_needed_bad_share(task, share):
    with pytest.raises(ValueError):
        task.needed(share)
