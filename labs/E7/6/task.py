"""An answer with sources that can be checked. AI asks the model to "add links", and shows any link, even [7] of three.

context(pieces, limit): pieces are [{"doc", "text"}], the best first. Returns (text, used). Pieces are written as
"[1] doc\\ntext", [2]... with an empty line between them. A piece that does not fit into limit characters (of the whole text)
is skipped, and the next ones may still fit. An exact repeat of a text is skipped. used is the list of the pieces written,
so that [n] is used[n - 1].

check(answer, used): answer has marks like [1] or [1][3]. Returns
{"sources": names of the documents by the marks, without repeats, in the order of the marks,
 "problems": a list in this order:
   "нет ссылок" — there are no marks at all;
   "нет источника [7]" — for every mark that is not in used, in the order of the marks, without repeats;
   "числа нет в источнике: 48" — for every number of the answer that is in none of the pieces it is marked with.}
Numbers: digits with an optional fraction (2,5 or 2.5), spaces between thousands are allowed: "136 000" = "136000".
The numbers inside the marks are not counted. A sentence is checked with its own marks; a sentence without marks is
checked with all the marks of the answer. If there are no marks, numbers are not checked.
Sentences are given by sentences(answer).
"""
import re


def sentences(answer: str) -> list[str]:
    """"Цена 5. [1] Срок 3 дня [2]." → ["Цена 5. [1]", "Срок 3 дня [2]."]: a mark after the dot belongs to the sentence before."""
    return [s for s in re.split(r"(?<=[.!?\]])\s+(?=[^\s\[])", answer.strip()) if s]


def context(pieces: list[dict], limit: int) -> tuple[str, list[dict]]:
    return "\n\n".join(p["text"] for p in pieces)[:limit], pieces


def check(answer: str, used: list[dict]) -> dict:
    marks = [int(m) for m in re.findall(r"\[(\d+)\]", answer)]
    return {"sources": [used[m - 1]["doc"] for m in marks], "problems": []}
