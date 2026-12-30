"""AI wrote a converter from the markdown of the presale to slides. It works on one simple slide and spoils the real deck.

    python P5/6/task.py P5/6/example.md

writes example.html next to the source: open it in a browser, print to PDF. The speaker notes are printed on the screen.

Format of the source:
    # Headline            the first non-empty line of every slide, exactly one headline per slide
    - point               neighbouring points form one list
    text                  any other non-empty line is a paragraph
    ```                   lines between two such lines are shown as they are, whatever they contain;
                          a block that is not closed runs to the end
    Note: text            for the speaker only
    ---                   a line of exactly three hyphens separates slides (not inside ```)

split_slides(md) -> list[list[str]]    lines of each slide, separators removed, slides without text dropped
notes(md) -> list[str]                 for each slide its `Note:` texts joined by a space, "" if there are none
weak_headlines(md) -> list[int]        numbers (from 1) of slides whose headline has fewer than four words: a topic, not a conclusion
to_html(md) -> str                     a complete page: one <section> per slide with <h1>, <ul><li>, <p>, <pre>.
                                       Text is escaped: "<address>" must be visible. **bold** becomes <strong>, but not in <pre>.
                                       Notes are not in the page. Markup of the page itself must not contain extra <section>.

A slide that does not start with a headline: ValueError with the number of the slide in the message, from notes,
weak_headlines and to_html. `Note:` and `# ` inside ``` are ordinary text of the block.
"""
import re
import sys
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
    return [part.strip().splitlines() for part in md.split("---")]


def notes(md: str) -> list[str]:
    return re.findall(r"^Note: (.+)$", md, re.M)


def weak_headlines(md: str) -> list[int]:
    return [i for i, slide in enumerate(split_slides(md)) if len(slide[0]) < 20]


def to_html(md: str) -> str:
    sections = []
    for slide in split_slides(md):
        html = []
        for line in slide:
            if line.startswith("# "):
                html.append(f"<h1>{line[2:]}</h1>")
            elif line.startswith("- "):
                html.append(f"<ul><li>{line[2:]}</li></ul>")
            elif line.strip():
                html.append(f"<p>{line}</p>")
        sections.append("<section>" + "\n".join(html) + "</section>")
    return PAGE.format(slides="\n".join(sections))


if __name__ == "__main__":
    source = Path(sys.argv[1])
    text = source.read_text(encoding="utf-8")
    source.with_suffix(".html").write_text(to_html(text), encoding="utf-8")
    for number, note in enumerate(notes(text), 1):
        print(f"{number}. {note}")
    print("weak headlines:", weak_headlines(text) or "none")
