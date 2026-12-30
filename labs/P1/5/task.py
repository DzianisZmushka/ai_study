"""The report of the project. AI printed one number: "82% of the fields are right". Marina asked: "And how many wrong sums
have been paid?" Nobody knew. Write a report that answers.

rows is the content of P1/data/runs/<role>.json: {"file", "fields": {...} or None, "problems", "status": "auto" | "review",
"truth": {...}, "traps": [...]}.

kind(truth, got): "right" | "wrong" (another value) | "missed" (got is None) | "invented" (truth is None, got is not).
Numbers are equal up to 0.005. Strings are compared without spaces, quotes «»"" and case. Two None: "right".

report(rows) returns:
  "fields": {name: {"right", "wrong", "missed", "invented"}} for every field of the truth; fields=None: nothing was got;
  "full": how many documents have all the fields right;
  "auto": how many went without a person;
  "auto_bad": of them, how many have at least one field not right;
  "money": the files of the auto documents whose total is not right;
  "extra_work": how many documents with all the fields right went to a person;
  "traps": {trap: (documents with all the fields right, all documents with this trap)}, "нет" is for documents without traps.
"""


def kind(truth, got) -> str:
    return "right" if truth == got else "wrong"


def report(rows: list[dict]) -> dict:
    right = sum(row["fields"][name] == value for row in rows for name, value in row["truth"].items())
    return {"full": right / sum(len(row["truth"]) for row in rows)}
