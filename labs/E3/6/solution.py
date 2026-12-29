import hashlib
from dataclasses import dataclass
from pathlib import Path
from string import Template


@dataclass
class Prompt:
    name: str
    text: str
    version: str

    def render(self, **values) -> dict:
        template = Template(self.text)
        if unknown := values.keys() - set(template.get_identifiers()):
            raise ValueError(f"{self.name}: unknown variables {sorted(unknown)}")
        return {"text": template.substitute(values), "prompt": f"{self.name}@{self.version}"}


def load(path: Path) -> Prompt:
    text = Path(path).read_bytes().decode("utf-8").replace("\r\n", "\n")
    return Prompt(Path(path).stem, text, hashlib.sha256(text.encode()).hexdigest()[:8])
