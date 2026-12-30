import re
import sys
from html import escape
from itertools import groupby
from pathlib import Path

PAGE = """<!doctype html>
<html lang="ru"><meta charset="utf-8"><title>Slides</title>
<style>
body {{ margin: 0; font: 28px/1.4 system-ui, sans-serif; color: #1c2430; }}
section {{ box-sizing: border-box; min-height: 100vh; padding: 8vh 9vw; break-after: page; }}
h1 {{ font-size: 46px; line-height: 1.2; }}
pre {{ font-size: 20px; background: #f1f3f6; padding: 1em; }}
@page {{ size: 13.333in 7.5in; margin: 0; }}
</style>
{slides}
</html>
"""


def split_slides(md: str) -> list[list[str]]:
    slides, fenced = [[]], False
    for line in md.splitlines():
        if line.strip() == "```":
            fenced = not fenced
        if line.strip() == "---" and not fenced:
            slides.append([])
        else:
            slides[-1].append(line)
    return [slide for slide in slides if any(line.strip() for line in slide)]


def blocks(md: str) -> list[tuple[str, list[tuple[str, str]]]]:
    """(headline, [(kind, text)]) for each slide; kind is "li", "p", "pre" or "note"."""
    result = []
    for number, slide in enumerate(split_slides(md), 1):
        lines = "\n".join(slide).strip("\n").split("\n")
        if not lines[0].startswith("# "):
            raise ValueError(f"slide {number}: the first line must be a headline")
        body, code = [], None
        for line in lines[1:]:
            if line.strip() == "```":
                if code is not None:
                    body.append(("pre", "\n".join(code)))
                code = [] if code is None else None
            elif code is not None:
                code.append(line)
            elif line.startswith("Note:"):
                body.append(("note", line[5:].strip()))
            elif line.startswith("- "):
                body.append(("li", line[2:]))
            elif line.strip():
                body.append(("p", line.strip()))
        if code is not None:
            body.append(("pre", "\n".join(code)))
        result.append((lines[0][2:].strip(), body))
    return result


def notes(md: str) -> list[str]:
    return [" ".join(text for kind, text in body if kind == "note") for _, body in blocks(md)]


def weak_headlines(md: str) -> list[int]:
    return [number for number, (headline, _) in enumerate(blocks(md), 1) if len(headline.split()) < 4]


def inline(text: str) -> str:
    return re.sub(r"\*\*(.+?)\*\*", r"<strong>\1</strong>", escape(text))


def to_html(md: str) -> str:
    sections = []
    for headline, body in blocks(md):
        html = [f"<h1>{inline(headline)}</h1>"]
        for kind, group in groupby((b for b in body if b[0] != "note"), key=lambda b: b[0]):
            texts = [text for _, text in group]
            if kind == "li":
                html.append("<ul>" + "".join(f"<li>{inline(t)}</li>" for t in texts) + "</ul>")
            elif kind == "p":
                html += [f"<p>{inline(t)}</p>" for t in texts]
            else:
                html += [f"<pre>{escape(t)}</pre>" for t in texts]
        sections.append("<section>" + "\n".join(html) + "</section>")
    return PAGE.format(slides="\n".join(sections))


if __name__ == "__main__":
    source = Path(sys.argv[1])
    text = source.read_text(encoding="utf-8")
    source.with_suffix(".html").write_text(to_html(text), encoding="utf-8")
    for number, note in enumerate(notes(text), 1):
        print(f"{number}. {note}")
    print("weak headlines:", weak_headlines(text) or "none")
