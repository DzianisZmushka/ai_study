import random

import numpy as np


def split_by_group(groups: list, share: float, seed: int) -> tuple[list[int], list[int]]:
    clients = list(dict.fromkeys(groups))  # not a set: its order changes from run to run
    held = set(random.Random(seed).sample(clients, max(1, round(share * len(clients)))))
    return [i for i, g in enumerate(groups) if g not in held], [i for i, g in enumerate(groups) if g in held]


def fit_scaler(train: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
    one_value = train.max(axis=0) == train.min(axis=0)  # not std == 0: for 0.1, 0.1, 0.1 std is 1e-17
    return train.mean(axis=0), np.where(one_value, 1, train.std(axis=0))


def early_stopping(losses: list[float], patience: int) -> tuple[int, int]:
    best = 0
    for epoch in range(1, len(losses)):
        if losses[epoch] < losses[best]:
            best = epoch
        elif epoch - best == patience:
            return best, epoch
    return best, len(losses) - 1
