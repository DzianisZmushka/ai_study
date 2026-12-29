import hashlib
from pathlib import Path

import pytest

TRIAGE = Path(__file__).parent / "prompts" / "triage.txt"


def write(folder, text, name="letter.txt"):
    path = folder / name
    path.write_bytes(text.encode("utf-8"))
    return path


def test_version_follows_the_text(task, tmp_path):
    first = task.load(write(tmp_path, "Ответь кратко."))
    second = task.load(write(tmp_path, "Ответь кратко!"))
    again = task.load(write(tmp_path, "Ответь кратко."))
    assert first.version != second.version, "Промпт изменился, а версия нет"
    assert first.version == again.version == hashlib.sha256("Ответь кратко.".encode()).hexdigest()[:8]


def test_windows_line_endings(task, tmp_path):
    unix = task.load(write(tmp_path, "Раз\nДва\n"))
    windows = task.load(write(tmp_path, "Раз\r\nДва\r\n"))
    assert unix.version == windows.version, "Один промпт получил две версии на Windows и Linux"


def test_answer_knows_its_prompt(task):
    prompt = task.load(TRIAGE)
    assert prompt.render(plant="Север")["prompt"] == f"triage@{prompt.version}"


def test_json_braces_survive(task):
    text = task.load(TRIAGE).render(plant="Север")["text"]
    assert "завода Север" in text and '{"level": "СТОП"}' in text


def test_missing_variable(task, tmp_path):
    with pytest.raises(KeyError):
        task.load(write(tmp_path, "Здравствуйте, $name")).render()


def test_typo_in_variable(task, tmp_path):
    with pytest.raises(ValueError):
        task.load(write(tmp_path, "Здравствуйте, $name")).render(name="Анна", nmae="Анна")
