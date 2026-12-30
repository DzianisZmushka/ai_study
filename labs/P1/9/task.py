"""Checks the README of a project before an employer does. AI wrote a checker that is easy to please. Fix it.

    uv run python P1/9/task.py P1/9/weak.md
    uv run python P1/9/task.py C:/projects/invoice-extractor/README.md

check(text, folder) returns a list of problems in this order. text is the README, folder is the Path where it lies,
the root of the repository. Lines between ``` and ``` are code: nothing in them counts, not even headings and links.

"нет раздела: X"             for each X of SECTIONS, in their order, that is not found in any heading (a line that starts
                             with one to six # and a space). Case does not matter, the heading may be longer:
                             "## Как запустить за 5 минут" has "как запустить".
"процент без выборки: LINE"  a line has a percent (12%, 12,5 %, 95.5%) and no words like "12 из 40". LINE is the line without
                             spaces at the ends. A percent right after "НДС" is a tax, not a result: it does not count.
"битая ссылка: TARGET"       for links and pictures [..](TARGET) and ![..](TARGET), once for each TARGET, in the order of the text.
                             Links that start with http://, https://, mailto: or # are not checked. For the others the part after #
                             is dropped, %20 is a space, and the path is counted from folder. It is broken if there is
                             nothing there or if it leads out of folder: a visitor of the repository has no such file.
"заглушка: WORD"             once for each of TODO, TBD, FIXME that is in the text, in this order
"""
import re
import sys
from pathlib import Path

SECTIONS = ["задача", "результат", "как запустить", "как устроено", "ограничения"]


def check(text: str, folder: Path) -> list[str]:
    problems = [f"нет раздела: {name}" for name in SECTIONS if name not in text.lower()]
    if "%" in text and " из " not in text:
        problems.append("процент без выборки")
    for target in re.findall(r"\[.*\]\((.*)\)", text):
        if not Path(target).exists():
            problems.append(f"битая ссылка: {target}")
    return problems


if __name__ == "__main__":
    file = Path(sys.argv[1])
    found = check(file.read_text(encoding="utf-8"), file.resolve().parent)
    print("\n".join(found) or "Замечаний нет. Теперь прочитай сам: код не видит, правда ли это")
    sys.exit(bool(found))
