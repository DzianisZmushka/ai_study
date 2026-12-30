"""Block-wise quantization: every `block` numbers of a weight matrix get their own scale.

quantize(w, bits, block) → (codes, scales). w is a float array of any shape, read row by row (as w.ravel()).
    codes: int8, as many as numbers in w, whole numbers from -top to top, top = 2^(bits-1) - 1: 127 for 8 bits, 7 for 4.
    scales: one per block, the largest |number| of the block divided by top. The last block may be shorter.
    A block of zeros gives zero codes and no nan. bits is from 2 to 8. w is not changed.
dequantize(codes, scales, block, shape) → float32 array of this shape: code × scale of its block.
bits_per_weight(bits, block, scale_bits=16) → how many bits one number takes together with its part of the scale.
"""
import numpy as np


def quantize(w: np.ndarray, bits: int, block: int) -> tuple[np.ndarray, np.ndarray]:
    top = 2 ** (bits - 1)
    blocks = w.reshape(-1, block)
    scales = np.full(len(blocks), np.abs(w).max() / top)
    codes = np.round(blocks / scales[:, None]).astype(np.int8)
    return codes.ravel(), scales


def dequantize(codes: np.ndarray, scales: np.ndarray, block: int, shape: tuple) -> np.ndarray:
    return (codes.reshape(-1, block) * scales[:, None]).astype(np.float32).reshape(shape)


def bits_per_weight(bits: int, block: int, scale_bits: int = 16) -> float:
    return bits
