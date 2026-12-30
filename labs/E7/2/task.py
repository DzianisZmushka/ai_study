"""Clean the text of a PDF before search. AI joins the pages as they are: the footer is found by every question, words are
cut by hyphens, and the numbers of the table have lost their columns.

clean(pages): pages is a list of texts, one per page. Returns one text:
- a line is a header or a footer if the same line, compared without digits and extra spaces, is among the first two or the
  last two lines with text on more than half of the pages, and there are at least 3 pages. Such lines are removed at those
  places only: the same words in the middle of a page stay;
- a word cut by a hyphen at the end of a line is joined: "обслу-\\nживание" → "обслуживание". Only if a small letter
  follows; "Nero-\\n400" stays two lines;
- pages are joined by one line break, lines without text are removed.

rows_to_text(table, context=""): table is a list of rows, the first one is the header; a cell may be None. Every row becomes
one line that can be read alone: "context: Модель = Nero 200; Цена = 63 000". Empty cells are skipped. A cell that is empty
in the FIRST column takes the value from the row above (a merged cell). Line breaks inside a cell become spaces.
Rows without a single value are dropped. Without context there is no "context: ".
"""


def clean(pages: list[str]) -> str:
    return " ".join(pages).replace("-\n", "")


def rows_to_text(table: list[list[str | None]], context: str = "") -> list[str]:
    return [" ".join(str(cell) for cell in row) for row in table]
