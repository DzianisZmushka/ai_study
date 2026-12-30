import csv
from collections.abc import Callable
from pathlib import Path


def _text(path: Path, readers: dict[str, Callable[[Path], str]]) -> tuple[str, str]:
    """(text, problem)"""
    try:
        if path.suffix not in readers:
            raise ValueError(f"тип {path.suffix}")
        text = readers[path.suffix](path).strip()
    except Exception as error:  # one broken file must not stop the rest
        return "", f"не прочитан: {error}"
    return (text, "") if sum(c.isalnum() for c in text) >= 20 else ("", "нет текста")


def load_corpus(folder: Path, readers: dict[str, Callable[[Path], str]]) -> dict:
    with (folder / "register.csv").open(encoding="utf-8", newline="") as file:
        register = {row["file"]: row for row in csv.DictReader(file)}
    names = {path.name for path in folder.iterdir() if path.is_file()} - {"register.csv"}
    problems = [(name, "файла нет") for name in register.keys() - names]
    docs, seen = [], {}
    for name in sorted(names, key=lambda n: (n not in register, n)):  # a registered file wins over its copy
        text, problem = _text(folder / name, readers)
        if not problem and (same := seen.setdefault(" ".join(text.split()), name)) != name:
            problem = f"копия {same}"
        if problem:
            problems.append((name, problem))
            continue
        row = register.get(name)
        if row is None:
            problems.append((name, "нет в реестре"))
            row = {"title": Path(name).stem, "access": "", "date": "", "replaced_by": ""}
        elif not row["access"]:
            problems.append((name, "доступ не указан"))
        if row["replaced_by"] and row["replaced_by"] not in names:
            problems.append((name, f"замены нет: {row['replaced_by']}"))
        docs.append({"name": name, "title": row["title"], "access": row["access"], "date": row["date"],
                     "replaced_by": row["replaced_by"] or None, "text": text})
    for doc in docs:
        newer = [d for d in docs if d["title"] == doc["title"] and not d["replaced_by"] and d["date"] > doc["date"]]
        if newer and not doc["replaced_by"]:
            problems.append((doc["name"], f"возможно, устарел: {max(newer, key=lambda d: d['date'])['name']}"))
    return {"docs": sorted(docs, key=lambda d: d["name"]), "problems": sorted(problems)}
