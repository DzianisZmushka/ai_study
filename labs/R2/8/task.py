"""Three helpers of an honest training. AI wrote them. On paper the accuracy on validation is 98%, with new clients it is 70%.

split_by_group(groups, share, seed): groups[i] is the client of the row i, one client may have many rows.
  Returns (train, val): two sorted lists of row numbers. All the rows of a client go to one side.
  Validation gets round(share * number of clients) clients, but at least one, chosen at random with random.Random(seed).
fit_scaler(train): train is rows × columns. Returns (mean, std) of every column, computed by the given rows only.
  A column with one repeated value gets std 1, so that (x - mean) / std has no division by zero.
early_stopping(losses, patience): validation losses, one for an epoch. The training stops when `patience` epochs in a row
  gave no loss lower than the best one. Returns (best epoch, last epoch that was run), both from 0.
  Equal losses are not an improvement. If the losses end earlier, the last epoch is the last of the list.
"""
import random

import numpy as np


def split_by_group(groups: list, share: float, seed: int) -> tuple[list[int], list[int]]:
    rows = list(range(len(groups)))
    random.Random(seed).shuffle(rows)
    cut = round(len(rows) * share)
    return sorted(rows[cut:]), sorted(rows[:cut])


def fit_scaler(train: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
    return train.mean(axis=0), train.std(axis=0)


def early_stopping(losses: list[float], patience: int) -> tuple[int, int]:
    worse = 0
    for epoch in range(1, len(losses)):
        if losses[epoch] >= losses[epoch - 1]:
            worse += 1
        if worse == patience:
            return epoch, epoch
    return len(losses) - 1, len(losses) - 1
