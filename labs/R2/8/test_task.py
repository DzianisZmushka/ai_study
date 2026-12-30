import os
import subprocess
import sys
from pathlib import Path

import numpy as np
import pytest

GROUPS = [f"client-{i % 20}" for i in range(100)]


def test_client_is_on_one_side(task):
    train, val = task.split_by_group(GROUPS, 0.2, seed=0)
    common = {GROUPS[i] for i in train} & {GROUPS[i] for i in val}
    assert not common, f"{len(common)} клиентов есть и в обучении, и в проверке: сеть их запомнит"
    assert sorted(train + val) == list(range(100)) and train == sorted(train) and val == sorted(val)
    assert len({GROUPS[i] for i in val}) == 4


def test_split_is_random_and_repeatable(task):
    splits = [task.split_by_group(GROUPS, 0.2, seed=s) for s in range(5)]
    assert splits[0] == task.split_by_group(GROUPS, 0.2, seed=0)
    assert len({tuple(val) for _, val in splits}) > 1


def test_split_is_the_same_in_a_new_process(task):
    code = (f"import sys; sys.path.insert(0, {str(Path(task.__file__).parent)!r}); import {Path(task.__file__).stem} as t; "
            f"print(t.split_by_group({GROUPS!r}, 0.2, seed=0))")
    runs = {subprocess.run([sys.executable, "-c", code], env=os.environ | {"PYTHONHASHSEED": str(h)}, capture_output=True, text=True, check=True).stdout
            for h in (1, 2, 3)}
    assert len(runs) == 1, "Новый запуск с тем же seed дал другое деление: порядок строк в set меняется"


def test_at_least_one_client(task):
    train, val = task.split_by_group(["a", "a", "b", "c"], 0.1, seed=3)
    assert val and train


def test_scaler(task):
    train = np.array([[1.0, 10.0, 7.0], [3.0, 30.0, 7.0]])
    mean, std = task.fit_scaler(train)
    scaled = (np.array([[2.0, 40.0, 7.0]]) - mean) / std
    assert scaled[0] == pytest.approx([0, 2, 0]), "Столбец с одним значением не должен давать nan"


def test_scaler_repeated_fraction(task):
    mean, std = task.fit_scaler(np.array([[0.1], [0.1], [0.1]]))
    assert std[0] == 1, f"У столбца 0,1; 0,1; 0,1 std = {std[0]}: из-за округления это почти ноль, но не ноль"


def test_one_bump_is_not_the_end(task):
    losses = [1.0, 0.8, 0.85, 0.7, 0.75, 0.6, 0.65, 0.66, 0.67, 0.5]
    assert task.early_stopping(losses, patience=3) == (5, 8)
    assert task.early_stopping(losses, patience=1) == (1, 2)


def test_slow_growth_from_the_best(task):
    assert task.early_stopping([0.5, 0.9, 0.8, 0.7, 0.6, 0.55], patience=4) == (0, 4), "Считай от лучшей эпохи, а не от прошлой"


def test_losses_end(task):
    assert task.early_stopping([1.0, 0.9, 0.8], patience=2) == (2, 2)
    assert task.early_stopping([1.0, 0.9, 0.9, 0.95], patience=5) == (1, 3)
