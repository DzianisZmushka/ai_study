import numpy as np


def split(words: list[str], share: float, seed: int) -> tuple[np.ndarray, np.ndarray]:
    names = sorted(set(words))
    np.random.default_rng(seed).shuffle(names)
    held = set(names[: round(len(names) * share)])
    test = np.array([w in held for w in words])
    return np.where(~test)[0], np.where(test)[0]


def control_labels(words: list[str], seed: int) -> np.ndarray:
    names = sorted(set(words))
    coins = np.arange(len(names)) % 2
    np.random.default_rng(seed).shuffle(coins)
    label = dict(zip(names, coins.tolist()))
    return np.array([label[w] for w in words])


def scaler(train: np.ndarray):
    mean, spread = train.mean(axis=0), train.std(axis=0)
    spread = np.where(spread > 0, spread, 1)
    return lambda x: (x - mean) / spread


def report(real: float, control: float, constant: float) -> dict:
    return {"selectivity": real - control, "gain": real - constant, "meaningful": real - constant > 0.05 and real - control > 0.05}
