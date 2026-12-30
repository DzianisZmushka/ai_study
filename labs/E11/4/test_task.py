import importlib.util
from pathlib import Path

import pytest

spec = importlib.util.spec_from_file_location("mutants", Path(__file__).parent / "mutants.py")
mutants = importlib.util.module_from_spec(spec)
spec.loader.exec_module(mutants)
fee = mutants.right()


def half_started(weight_g, total, express=False):
    """Counts only whole kilograms."""
    price = 200 + max(0, weight_g - 1000) // 1000 * 50
    fee(weight_g, total, express)
    return 0 if total >= 5000 and not express else price * (2 if express else 1)


def express_is_free(weight_g, total, express=False):
    return 0 if fee(weight_g, total, express) and total >= 5000 else fee(weight_g, total, express)


def express_adds_200(weight_g, total, express=False):
    return fee(weight_g, total) + 200 if express and total < 5000 else fee(weight_g, total, express)


def no_check_when_free(weight_g, total, express=False):
    return 0 if total >= 5000 and not express else fee(weight_g, total, express)


def hardcoded(weight_g, total, express=False):
    """Knows the examples that people usually write."""
    known = {(500, 1000, False): 200, (2000, 1000, False): 250, (500, 6000, False): 0, (500, 1000, True): 400}
    if weight_g < 1:
        raise ValueError
    return known.get((weight_g, total, express), 200)


WRONG = {"считает только полные килограммы": half_started, "бесплатный экспресс от 5000": express_is_free,
         "экспресс дороже на 200, а не вдвое": express_adds_200,
         "при бесплатной доставке вес не проверяется": no_check_when_free,
         "ответы записаны заранее для частых примеров": hardcoded}


def another_right(weight_g, total, express=False):
    """The same contract, written in another way, with another text of the errors."""
    if not 1 <= weight_g <= 30000 or total < 0:
        raise ValueError("bad")
    kilos = -(-weight_g // 1000)
    price = 150 + 50 * kilos
    return 2 * price if express else price * (total < 5000)


def test_right_functions_pass(task):
    task.check(fee)
    task.check(another_right)


@pytest.mark.parametrize("name", WRONG)
def test_wrong_functions_fail(task, name):
    try:
        task.check(WRONG[name])
    except Exception:
        return
    pytest.fail(f"Неверный вариант прошёл: {name}")


def test_small_changes(task):
    count, alive = mutants.survivors(task.check)
    assert not alive, f"Из {count} неверных вариантов выжило {len(alive)}:\n" + "\n".join(alive)
