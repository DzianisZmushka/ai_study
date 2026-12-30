import json
from pathlib import Path

import pytest

CONFIGS = {f.stem: json.loads(f.read_text(encoding="utf-8")) for f in (Path(__file__).parent / "configs").glob("*.json")}
# counted from the shapes of the tensors in the published files, text model only, tied weights once
REAL = {
    "qwen3-0.6b": 596_049_920,
    "qwen3-1.7b": 1_720_574_976,
    "smollm3-3b": 3_075_098_624,
    "mistral-7b": 7_248_023_552,
    "qwen3.5-0.8b": 752_393_024,
    "qwen3.5-2b": 1_881_825_088,
    "qwen3.5-4b": 4_205_751_296,
}


@pytest.mark.parametrize("name", REAL)
def test_params(task, name):
    count = task.params(CONFIGS[name])
    assert count == REAL[name], f"{name}: {count / 1e9:.3f} млрд, на деле {REAL[name] / 1e9:.3f}"


def test_experts_are_refused(task):
    with pytest.raises(ValueError):
        task.params(CONFIGS["gpt-oss-20b"])


def test_cache(task):
    assert task.cache_bytes(CONFIGS["mistral-7b"], 1) == 2 * 32 * 8 * 128 * 2, "k и v, 32 слоя, 8 голов по 128 чисел"
    assert task.cache_bytes(CONFIGS["qwen3-0.6b"], 10) == 10 * 2 * 28 * 8 * 128 * 2, "head_dim записан в конфиге, это не C / H"
    assert task.cache_bytes(CONFIGS["qwen3.5-2b"], 1000, size=1) == 1000 * 2 * 6 * 2 * 256, "Токены хранят 6 слоёв из 24"
