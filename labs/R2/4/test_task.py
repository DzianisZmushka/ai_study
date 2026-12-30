import numpy as np
import pytest


@pytest.fixture
def case(task):
    rng = np.random.default_rng(1)
    return task.init(3, 6, 4, seed=2), rng.normal(size=(10, 3)), rng.integers(0, 4, 10)


def measured(task, params, key, x, y, h=1e-6):
    grad = np.zeros_like(params[key])
    for i in np.ndindex(grad.shape):
        losses = []
        for step in (h, -h):
            changed = params | {key: params[key].copy()}
            changed[key][i] += step
            losses.append(task.loss_and_grads(changed, x, y)[0])
        grad[i] = (losses[0] - losses[1]) / (2 * h)
    return grad


@pytest.mark.parametrize("key", ["b2", "W2", "b1", "W1"])
def test_gradient(task, case, key):
    params, x, y = case
    grad = np.asarray(task.loss_and_grads(params, x, y)[1][key])
    assert grad.shape == params[key].shape, f"Градиент {key} другой формы: numpy молча растянет его"
    assert grad == pytest.approx(measured(task, params, key, x, y), abs=1e-6), f"{key}: слева твой градиент, справа измеренный"


def test_loss_without_knowledge(task, case):
    params, x, y = case
    zero = {k: np.zeros_like(v) for k, v in params.items()}
    assert task.loss_and_grads(zero, x, y)[0] == pytest.approx(np.log(4))


def test_large_logits(task):
    params = {"W1": np.eye(2) * 1000, "b1": np.zeros(2), "W2": np.eye(2), "b2": np.zeros(2)}
    loss, grads = task.loss_and_grads(params, np.eye(2), np.array([0, 0]))
    assert loss == pytest.approx(500), "Второй пример: логит верного класса на 1000 ниже, среднее по двум 500"
    assert all(np.isfinite(g).all() for g in grads.values())


def test_input_is_not_changed(task, case):
    params, x, y = case
    before = {k: v.copy() for k, v in params.items()}, x.copy(), y.copy()
    task.loss_and_grads(params, x, y)
    assert all((params[k] == before[0][k]).all() for k in params) and (x == before[1]).all() and (y == before[2]).all()
