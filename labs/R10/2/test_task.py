import numpy as np
import pytest


def test_formula(task):
    table = task.encoding(50, 16)
    assert table.shape == (50, 16)
    assert table[7, 4] == pytest.approx(np.sin(7 / 10000 ** (4 / 16))), "Чётный столбец 2i: синус с показателем 2i/dim"
    assert table[7, 5] == pytest.approx(np.cos(7 / 10000 ** (4 / 16))), "Нечётный столбец 2i+1: косинус той же частоты"


def test_wavelengths(task):
    table = task.encoding(10, 64)
    assert table[1, 0] == pytest.approx(np.sin(1)) and table[1, 1] == pytest.approx(np.cos(1)), "Первая пара столбцов: волна 2π"
    assert table[3, 63] == pytest.approx(np.cos(3 / 10000 ** (62 / 64))), "Последняя пара: самая длинная волна"


def test_shift_for_every_position(task):
    table = task.encoding(200, 32)
    for k in (1, 5, 40):
        m = task.shift(k, 32)
        error = np.abs(table[:-k] @ m - table[k:]).max()
        assert error < 1e-9, f"Сдвиг на {k}: на некоторых позициях ошибка {error:.2g}"


def test_shift_is_a_rotation(task):
    m = task.shift(3, 8)
    assert np.allclose(m @ m.T, np.eye(8)), "Сдвиг не меняет длину вектора: M должна быть поворотом"


def test_spread_of_scores(task):
    for dim in (16, 256):
        raw = task.scores(dim, 400, np.random.default_rng(0), scaled=False).std()
        scaled = task.scores(dim, 400, np.random.default_rng(0), scaled=True).std()
        assert raw == pytest.approx(dim**0.5, rel=0.05), f"Без деления разброс q·k должен быть около √{dim}, а не {raw:.2f}"
        assert scaled == pytest.approx(1, rel=0.05), f"После деления разброс должен быть около 1, а не {scaled:.3f}"
