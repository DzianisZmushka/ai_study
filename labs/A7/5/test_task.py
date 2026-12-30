import pytest


def make(kind, right, wrong=0, unchecked=0):
    return [{"kind": kind, "right": value} for value, n in ((True, right), (False, wrong), (None, unchecked)) for _ in range(n)]


PILOT = make("pdf", 76, 4) + make("scan", 14, 6)          # 80 and 20 documents, 95% and 70%
LIVE = make("pdf", 0, 0, 350) + make("scan", 0, 0, 350) + make("photo", 0, 0, 300)


def test_mix(task):
    assert task.mix(PILOT) == pytest.approx({"pdf": 0.8, "scan": 0.2})
    assert task.mix(LIVE) == pytest.approx({"pdf": 0.35, "scan": 0.35, "photo": 0.3}), "Непроверенные записи тоже в потоке"
    with pytest.raises(ValueError):
        task.mix([])


def test_shift(task):
    assert task.shift(PILOT, PILOT) == 0
    assert task.shift(PILOT, LIVE) == pytest.approx(0.45), "Вид, которого в пилоте не было, — тоже сдвиг"
    assert task.shift(LIVE, PILOT) == pytest.approx(0.45)
    assert task.shift(make("a", 5), make("b", 9)) == pytest.approx(1)


def test_accuracy_only_checked(task):
    records = make("pdf", 3, 1, unchecked=6) + make("photo", 0, 0, unchecked=5)
    assert task.accuracy(records) == {"pdf": (pytest.approx(0.75), 4)}, "«Не проверено» — это не «неверно»"


def test_forecast_uses_live_mix(task):
    live = make("pdf", 0, 0, 40) + make("scan", 0, 0, 60)
    value, unknown = task.forecast(PILOT, live)
    assert value == pytest.approx(0.4 * 0.95 + 0.6 * 0.70) and unknown == pytest.approx(0)


def test_forecast_shows_the_unknown(task):
    value, unknown = task.forecast(PILOT, LIVE)
    assert unknown == pytest.approx(0.3)
    assert value == pytest.approx(0.825), "Среднее по известным видам: (0,35 × 0,95 + 0,35 × 0,70) / 0,70"


def test_everything_is_unknown(task):
    value, unknown = task.forecast(PILOT, make("photo", 0, 0, 3))
    assert value is None and unknown == pytest.approx(1)
