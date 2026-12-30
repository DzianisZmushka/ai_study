"""What the employee sees: the answer and the sources that can be checked at a glance. AI shows everything that was in the
prompt, so four documents stand under an answer that was taken from one.

normalize(answer): small models write marks in many ways. Make them all look like [1][2]: "[1, 2]", "[1; 2]", "[1 и 2]",
"[источник 2]", "[Источники 1, 2]", "[№2]", also with spaces inside the brackets. The rest of the text does not change.

quote(sentence, text): text is a piece, its first line is the path of headings. Returns the line of the piece after the first that
shares the most different words with the sentence, without spaces at the edges; equal: the earlier one. Words are re.findall(r"\\w+"),
small letters, marks like [1] are not words. A line longer than 150 characters is cut
to 150, spaces at the end of the cut are removed, then "…". There are no other lines: use the text itself.

render(answer, used): the answer has only marks like [1]; used is [{"doc": what to show, "file", "text"}], [n] is used[n - 1]. Returns
    <answer>

    Источники:
    [1] <doc>: «<quote>»
- only the documents with a mark in the answer, numbered again from 1 in the order of their first mark;
- pieces of one file are one source; the quote is for the sentence and the piece of the first mark;
- marks standing side by side with the same new number become one: "[1][3]" of one file → "[1]";
- a mark without a source is removed; if a group has no sources at all, the spaces before it go too. No sources left: only the answer.
Sentences are given by sentences(answer).
"""
import re


def sentences(answer: str) -> list[str]:
    """"Цена 5. [1] Срок 3 дня [2]." → ["Цена 5. [1]", "Срок 3 дня [2]."]: a mark after the dot belongs to the sentence before."""
    return [s for s in re.split(r"(?<=[.!?\]])\s+(?=[^\s\[])", answer.strip()) if s]


def normalize(answer: str) -> str:
    return re.sub(r"\[(\d+), (\d+)\]", r"[\1][\2]", answer)


def quote(sentence: str, text: str) -> str:
    return text[:150]


def render(answer: str, used: list[dict]) -> str:
    lines = [f"[{n}] {piece['doc']}: «{quote(answer, piece['text'])}»" for n, piece in enumerate(used, 1)]
    return f"{answer}\n\nИсточники:\n" + "\n".join(lines)
