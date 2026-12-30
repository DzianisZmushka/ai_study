import numpy as np


def quantize(w: np.ndarray, bits: int, block: int) -> tuple[np.ndarray, np.ndarray]:
    top = 2 ** (bits - 1) - 1
    flat = w.astype(np.float32).ravel()
    blocks = np.pad(flat, (0, -flat.size % block)).reshape(-1, block)
    scales = np.abs(blocks).max(axis=1) / top
    codes = np.round(blocks / np.where(scales > 0, scales, 1)[:, None]).astype(np.int8)
    return codes.ravel()[: flat.size], scales


def dequantize(codes: np.ndarray, scales: np.ndarray, block: int, shape: tuple) -> np.ndarray:
    return (codes * np.repeat(scales, block)[: codes.size]).astype(np.float32).reshape(shape)


def bits_per_weight(bits: int, block: int, scale_bits: int = 16) -> float:
    return bits + scale_bits / block
