"""AI wrote a store of prompts. After an edit nobody could say which prompt had given yesterday's answers,
and one day clients got a letter that began with "Здравствуйте, $name". Fix it.

Prompt is a text file. Variables look like $name (string.Template).

load(path) returns Prompt(name, text, version):
- name: file name without extension;
- version: the first 8 characters of sha256 of the text. Same text, same version, on any computer:
  line endings \\r\\n (Windows) and \\n must give the same version.

Prompt.render(**values):
- returns {"text": ..., "prompt": "name@version"} so that the log always knows the origin;
- raises KeyError if a variable has no value;
- raises ValueError if an unknown value was passed: probably a typo;
- JSON braces in the text must survive.
"""
from dataclasses import dataclass
from pathlib import Path
from string import Template


@dataclass
class Prompt:
    name: str
    text: str
    version: str

    def render(self, **values) -> dict:
        text = Template(self.text).safe_substitute(values)
        return {"text": text, "prompt": self.name}


def load(path: Path) -> Prompt:
    text = Path(path).read_text(encoding="utf-8")
    return Prompt(Path(path).stem, text, version="v1")
