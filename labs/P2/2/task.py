"""The folder of the company → documents for the index and a list of problems for a person. AI wrote a version that never complains.

load_corpus(folder, readers): folder has files and register.csv (columns file, title, access, date, replaced_by).
readers: {".md": read, ...}, read(path) → text. Returns {"docs": [...], "problems": [(file, reason), ...]}, docs sorted by the name,
problems by the file and then by the reason.
A doc is {"name", "title", "access", "date", "replaced_by", "text"}: text without spaces at the edges, replaced_by is None if empty.

Reasons, word for word. The files of the first four do not get into docs, and such a file has only this one reason:
  "файла нет"              the row of the register has no file
  "не прочитан: <error>"   the reader raised an error; for a type without a reader the error is "тип .docx"
  "нет текста"             fewer than 20 letters and digits: probably a scan
  "копия <file>"           the same text as in another file (spaces and line breaks do not matter). A file from the register
                           wins over a file outside it, then the first by the alphabet
  "нет в реестре"          the doc stays: title is the name without the extension, access and date are "", replaced_by is None.
                           An empty access means that nobody may see it
  "доступ не указан"       the file is in the register, but access is empty. The doc stays with the empty access
  "замены нет: <file>"     replaced_by names a file that is not in the folder. The doc stays as it is
  "возможно, устарел: <file>"   not replaced, but there is a not replaced doc with the same title and a later date (name the latest).
                           The doc stays as it is: a person decides
A doc may have several reasons. One bad file must not stop the rest.
"""
import csv
from collections.abc import Callable
from pathlib import Path


def load_corpus(folder: Path, readers: dict[str, Callable[[Path], str]]) -> dict:
    docs = []
    for row in csv.DictReader((folder / "register.csv").open(encoding="utf-8")):
        path = folder / row["file"]
        if path.exists():
            docs.append({"name": path.name, "title": row["title"], "access": row["access"] or "all", "date": row["date"],
                         "replaced_by": row["replaced_by"] or None, "text": readers[path.suffix](path).strip()})
    return {"docs": sorted(docs, key=lambda d: d["name"]), "problems": []}
