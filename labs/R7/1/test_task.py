import numpy as np
import pytest


def back(task, w, bits, block):
    codes, scales = task.quantize(w, bits, block)
    assert codes.dtype == np.int8 and codes.shape == (w.size,)
    assert len(scales) == -(-w.size // block), "На каждый блок нужен свой масштаб"
    return task.dequantize(codes, scales, block, w.shape)


def test_by_hand(task):
    codes, scales = task.quantize(np.array([0.70, -0.31, 0.08, 0.00]), 4, 4)
    assert codes.tolist() == [7, -3, 1, 0] and scales[0] == pytest.approx(0.1)


def test_largest_weight_keeps_its_sign(task):
    w = np.array([1.0, 0.5, -0.25, 0.1], dtype=np.float32)
    assert back(task, w, 8, 4)[0] == pytest.approx(1.0, abs=0.01), "Самый большой вес изменил знак: 128 не помещается в int8"


def test_outlier_hurts_only_its_block(task):
    w = np.random.default_rng(0).normal(0, 0.05, 256).astype(np.float32)
    w[3] = 5.0
    error = np.abs(back(task, w, 4, 32) - w)
    assert error[32:].max() < 0.02, "Выброс в первом блоке испортил остальные блоки"


def test_error_is_at_most_half_a_step(task):
    w = np.random.default_rng(1).normal(0, 1, (8, 64)).astype(np.float32)
    for bits in (2, 4, 8):
        _, scales = task.quantize(w, bits, 32)
        error = np.abs(back(task, w, bits, 32) - w).reshape(-1, 32).max(axis=1)
        assert (error <= np.array(scales) * 0.5001).all(), f"{bits} бит: ошибка больше половины шага"


def test_zeros(task):
    w = np.zeros(64, dtype=np.float32)
    w[:32] = 0.1
    with np.errstate(all="raise"):
        assert np.array_equal(back(task, w, 4, 32)[32:], np.zeros(32)), "Блок из нулей должен остаться нулями"


def test_short_last_block_and_shape(task):
    w = np.random.default_rng(2).normal(0, 1, (5, 7)).astype(np.float32)
    before = w.copy()
    assert np.abs(back(task, w, 8, 32) - w).max() < 0.03
    assert np.array_equal(w, before), "Исходные веса изменились"


def test_bits_per_weight(task):
    assert task.bits_per_weight(8, 32) == 8.5
    assert task.bits_per_weight(4, 32) == 4.5
    assert task.bits_per_weight(4, 256) == pytest.approx(4.0625)
    assert task.bits_per_weight(4, 64, scale_bits=32) == 4.5, "Масштаб бывает и не в 16 бит"
