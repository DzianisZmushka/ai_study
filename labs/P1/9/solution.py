import re
import sys
from pathlib import Path
from urllib.parse import unquote

SECTIONS = ["задача", "результат", "как запустить", "как устроено", "ограничения"]


def _without_code(text: str) -> list[str]:
    lines, code = [], False
    for line in text.splitlines():
        if line.lstrip().startswith("```"):
            code = not code
        elif not code:
            lines.append(line)
    return lines


def _broken(target: str, folder: Path) -> bool:
    root = folder.resolve()
    path = (root / unquote(target.split("#")[0])).resolve()
    return not path.exists() or not path.is_relative_to(root)


def check(text: str, folder: Path) -> list[str]:
    lines = _without_code(text)
    headings = [line.lower() for line in lines if re.match(r"#{1,6} ", line)]
    problems = [f"нет раздела: {name}" for name in SECTIONS if not any(name in h for h in headings)]
    for line in lines:
        results = re.sub(r"НДС\s*\d+(?:[.,]\d+)?\s*%", "", line)
        if re.search(r"\d\s*%", results) and not re.search(r"\d+ из \d+", line):
            problems.append(f"процент без выборки: {line.strip()}")
    plain = "\n".join(lines)
    for target in dict.fromkeys(re.findall(r"\[[^\]]*\]\(([^)\s]+)\)", plain)):
        if not re.match(r"https?://|mailto:|#", target) and _broken(target, folder):
            problems.append(f"битая ссылка: {target}")
    return problems + [f"заглушка: {word}" for word in ("TODO", "TBD", "FIXME") if re.search(rf"\b{word}\b", plain)]


if __name__ == "__main__":
    file = Path(sys.argv[1])
    found = check(file.read_text(encoding="utf-8"), file.resolve().parent)
    print("\n".join(found) or "Замечаний нет. Теперь прочитай сам: код не видит, правда ли это")
    sys.exit(bool(found))
