import pytest

# The first call after a restart: loading takes 12 s.
COLD = {"load_duration": 12_000_000_000, "prompt_eval_count": 100, "prompt_eval_duration": 1_000_000_000,
        "eval_count": 60, "eval_duration": 4_000_000_000, "total_duration": 17_000_000_000}
# The same request right after it: the model is already in memory.
WARM = {**COLD, "load_duration": 0, "total_duration": 5_000_000_000}


def test_write_speed_uses_only_writing_time(task):
    assert task.summary(COLD)["write_tps"] == 15.0


def test_read_speed_uses_only_reading_time(task):
    assert task.summary(COLD)["read_tps"] == 100.0


def test_speed_does_not_depend_on_loading(task):
    assert task.summary(COLD)["write_tps"] == task.summary(WARM)["write_tps"]


def test_total_includes_loading(task):
    assert task.summary(COLD)["total_s"] == pytest.approx(17.0)
