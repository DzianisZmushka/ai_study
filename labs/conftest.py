"""Shared pytest setup: loads task.py (or solution.py) next to the test file."""
import importlib.util
import sys
import urllib.request
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).parent))


def pytest_addoption(parser):
    parser.addoption("--solution", action="store_true", help="test solution.py instead of task.py")


@pytest.fixture
def task(request):
    name = "solution" if request.config.getoption("--solution") else "task"
    path = request.path.parent / f"{name}.py"
    spec = importlib.util.spec_from_file_location(f"{path.parent.parent.name}_{path.parent.name}_{name}", path)
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module
    spec.loader.exec_module(module)
    return module


def _ollama_is_up() -> bool:
    try:
        urllib.request.urlopen("http://localhost:11434/api/version", timeout=2)
        return True
    except OSError:
        return False


def pytest_collection_modifyitems(items):
    marked = [i for i in items if i.get_closest_marker("model")]
    if marked and not _ollama_is_up():
        for item in marked:
            item.add_marker(pytest.mark.skip(reason="Ollama не отвечает: запусти её и повтори"))
