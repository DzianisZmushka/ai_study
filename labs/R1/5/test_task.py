import numpy as np
import pytest

f32 = lambda values: np.array(values, dtype=np.float32)  # noqa: E731


def test_hand_example(task):
    result = task.log_softmax(f32([[2, 1, 0]]))
    assert np.exp(result) == pytest.approx(np.array([[0.665, 0.245, 0.090]]), abs=0.001)


def test_large_logits(task):
    result = task.log_softmax(f32([[1000, 999, 0], [-1000, -1000, -1000]]))
    assert np.isfinite(result).all(), f"nan или inf: {result}"
    assert result[0] == pytest.approx([-0.3133, -1.3133, -1000.3133], abs=0.001)
    assert result[1] == pytest.approx([-1.0986] * 3, abs=0.001)


def test_common_shift_changes_nothing(task):
    row = f32([[3, -1, 0.5]])
    assert task.log_softmax(row + 500) == pytest.approx(task.log_softmax(row), abs=1e-4)


def test_mask(task):
    result = task.masked_softmax(f32([[2, 1, 5], [0, 0, 0]]), np.array([[True, True, False], [True, True, True]]))
    assert result[0] == pytest.approx([0.731, 0.269, 0], abs=0.001), "Оставшиеся вероятности должны давать 1"
    assert result[0, 2] == 0 and result[1] == pytest.approx([1 / 3] * 3)


def test_mask_hides_a_huge_score(task):
    result = task.masked_softmax(f32([[2, 1, 900]]), np.array([[True, True, False]]))
    assert result[0] == pytest.approx([0.731, 0.269, 0], abs=0.001), "Запрещённая оценка не должна влиять на остальные"


def test_nothing_is_allowed(task):
    with pytest.raises(ValueError):
        task.masked_softmax(f32([[1, 2], [1, 2]]), np.array([[True, True], [False, False]]))


def test_short_answer(task):
    assert task.answer_logprob(f32([[2, 1, 0], [0, 0, 0]]), [0, 2]) == pytest.approx(np.log(0.6652 / 3), abs=0.001)


def test_long_answer(task):
    result = task.answer_logprob(np.zeros((3000, 4), dtype=np.float32), [1] * 3000)
    assert result == pytest.approx(3000 * np.log(1 / 4), rel=1e-4), "Произведение тысяч чисел меньше 1 превратилось в 0"
