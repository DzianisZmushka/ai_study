import subprocess
import sys

import torch

torch.set_num_threads(1)
NEW_PROCESS = """
import importlib.util, sys, torch
torch.set_num_threads(1)
spec = importlib.util.spec_from_file_location("t", sys.argv[1]); t = importlib.util.module_from_spec(spec); spec.loader.exec_module(t)
state = t.load(sys.argv[2], seed=123)
t.train(state, t.STEPS)
torch.save(state["model"].state_dict(), sys.argv[3])
"""


def straight(task):
    state = task.build()
    task.train(state, task.STEPS)
    return state["model"].state_dict()


def with_break(task, tmp_path, at):
    state = task.build()
    task.train(state, at)
    task.save(state, tmp_path / "run.pt")
    del state
    torch.manual_seed(999)  # someone used the random numbers before the crash
    subprocess.run([sys.executable, "-c", NEW_PROCESS, task.__file__, tmp_path / "run.pt", tmp_path / "end.pt"], check=True)
    return torch.load(tmp_path / "end.pt")


def test_break_in_warmup(task, tmp_path):
    want, got = straight(task), with_break(task, tmp_path, 5)
    bad = [name for name in want if not torch.equal(want[name], got[name])]
    assert not bad, f"Перерыв на шаге 5 изменил веса: {bad}"


def test_break_later(task, tmp_path):
    want, got = straight(task), with_break(task, tmp_path, 23)
    largest = max((want[n] - got[n]).abs().max().item() for n in want)
    assert largest == 0, f"Перерыв на шаге 23: веса разошлись до {largest:.2e}"


def test_the_step_is_kept(task, tmp_path):
    state = task.build()
    task.train(state, 7)
    task.save(state, tmp_path / "run.pt")
    assert task.load(tmp_path / "run.pt")["step"] == 7
