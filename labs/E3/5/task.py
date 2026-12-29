"""Small models know the answer but wrap it: "**СТОП**", "Срочность: стоп.", "СТОП — есть опасность".
AI wrote a cleaner. It rescues some answers and silently invents others. Fix it.

normalize(answer, labels) returns a label from labels or None:
- upper and lower case, quotes, asterisks, dots around a label do not matter;
- a label counts only as a whole word: "СТОПОР" is not "СТОП";
- exactly one of the labels must be found in the answer; the same label twice is fine;
- none or several different labels: None. Never guess.
"""


def normalize(answer: str, labels: list[str]) -> str | None:
    for label in labels:
        if label.lower() in answer.lower():
            return label
    return labels[-1]
