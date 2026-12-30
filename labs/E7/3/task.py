"""Cut documents so that every piece can be understood alone. AI cuts every 500 characters: a table loses its header, and
"30 дней" loses the words what the 30 days are for.

chunk(title, text, limit): text is markdown. Returns a list of strings.
- a new piece starts at every heading (a line of 1-3 "#" and a space);
- the first line of every piece is the path: title > heading > lower heading, without "#". A heading of level 1 that is
  equal to title is not repeated. Text before the first heading has the path of only the title;
- after the path go the lines of the section; empty lines between paragraphs may be dropped;
- the body of a piece (without the path) is not longer than limit characters; a section that is longer is cut between
  lines; one line that is longer than limit stays whole;
- a table (lines starting with "|") that is cut has its two header lines in every piece, they count in the limit too;
- a section without lines of its own gives no piece.
"""


def chunk(title: str, text: str, limit: int) -> list[str]:
    return [text[start:start + limit] for start in range(0, len(text), limit)]
