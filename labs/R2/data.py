"""Small synthetic datasets of the module R2. Every function returns (x, y): float32 numbers and class numbers."""
import numpy as np


def moons(n: int, noise: float = 0.2, seed: int = 0) -> tuple[np.ndarray, np.ndarray]:
    """Two half circles, one inside the other: a straight line cannot separate them."""
    rng = np.random.default_rng(seed)
    y = np.arange(n) % 2
    angle = rng.uniform(0, np.pi, n)
    x = np.stack([np.where(y, 1 - np.cos(angle), np.cos(angle)), np.where(y, 0.5 - np.sin(angle), np.sin(angle))], axis=1)
    return (x + rng.normal(0, noise, x.shape)).astype(np.float32), y


def spirals(n: int, noise: float = 0.1, classes: int = 3, seed: int = 0) -> tuple[np.ndarray, np.ndarray]:
    """Three arms of a spiral."""
    rng = np.random.default_rng(seed)
    y = np.arange(n) % classes
    radius = rng.uniform(0.1, 1, n)
    angle = 4 * radius + y * 2 * np.pi / classes + rng.normal(0, noise, n)
    return (2 * np.stack([radius * np.cos(angle), radius * np.sin(angle)], axis=1)).astype(np.float32), y


def churn(n: int, seed: int = 0) -> tuple[np.ndarray, np.ndarray]:
    """Clients of a telecom company: 4 useful columns, 16 columns of pure noise. 1: the client left.

    Useful: months with us, complaints, late payments, a discount. The rule is noisy: nobody can guess every client.
    """
    rng = np.random.default_rng(seed)
    months, complaints = rng.uniform(0, 60, n), rng.poisson(1, n)
    late, discount = rng.poisson(0.7, n), rng.integers(0, 2, n)
    score = 0.8 - 0.06 * months + 1.1 * complaints + 0.7 * late - 1.2 * discount
    y = (rng.uniform(size=n) < 1 / (1 + np.exp(-score))).astype(int)
    useful = np.stack([(months - 30) / 17, complaints - 1, (late - 0.7) / 0.84, 2 * discount - 1], axis=1)
    return np.concatenate([useful, rng.normal(size=(n, 16))], axis=1).astype(np.float32), y


def machines(n: int, seed: int = 0) -> tuple[np.ndarray, np.ndarray]:
    """Raw sensors of machines: temperature, vibration, hours since repair. 0: works, 1: overheating, 2: worn bearing."""
    rng = np.random.default_rng(seed)
    y = rng.integers(0, 3, n)
    temperature = rng.normal(60, 6, n) + 18 * (y == 1)
    vibration = rng.gamma(4, 0.25, n) + 1.5 * (y == 2)
    hours = rng.uniform(0, 4000, n) + 3000 * (y == 2)
    return np.stack([temperature, vibration, hours], axis=1).astype(np.float32), y
