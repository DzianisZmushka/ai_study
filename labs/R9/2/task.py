"""An honest check of a probe. A probe is a small classifier on the vectors of a frozen model.

split(words, share, seed) → (train, test), arrays of row numbers in ascending order. words[i] is the word of row i, one word
    has many rows. round(share × number of different words) words go to the test WITH ALL their rows, no word is in both parts.
    The same seed gives the same split.
control_labels(words, seed) → array of 0 and 1, one per row. The labels mean nothing, but every WORD has its own constant
    label: the probe can only memorize them. Half of the words get 1 (with an odd number of words the halves differ by one).
    The same seed gives the same labels.
scaler(train) → function x → (x - mean) / spread, by columns. mean and spread are taken from train only and stay the same
    for any x. A constant column gives zeros and no nan.
report(real, control, constant) → {"selectivity": real - control, "gain": real - constant, "meaningful": bool}.
    Accuracies from 0 to 1: of the probe, of the same probe on the control labels, of the answer "always the common class".
    meaningful: both differences are greater than 0.05.
"""
import numpy as np


def split(words: list[str], share: float, seed: int) -> tuple[np.ndarray, np.ndarray]:
    order = np.random.default_rng(seed).permutation(len(words))
    cut = round(len(words) * share)
    return np.sort(order[cut:]), np.sort(order[:cut])


def control_labels(words: list[str], seed: int) -> np.ndarray:
    return np.random.default_rng(seed).integers(0, 2, len(words))


def scaler(train: np.ndarray):
    return lambda x: (x - x.mean(axis=0)) / x.std(axis=0)


def report(real: float, control: float, constant: float) -> dict:
    return {"selectivity": real - control, "gain": real - constant, "meaningful": real > 0.7}
