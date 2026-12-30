"""May this judge be trusted? AI compared the judge with a person and got "80%, trust it". Fix it.

Labels are True (the answer is right) and False.

agreement(person, judge) returns a dictionary:
- "agree": the share of equal labels;
- "kappa": Cohen's kappa, (agree - chance) / (1 - chance), where chance is the agreement of two random judges with
  the same shares of True: p*q + (1-p)*(1-q). If chance is 1, kappa is 0.0;
- "caught": of the answers a person called wrong, the share the judge called wrong too. None if there are none;
- "false_alarm": of the answers a person called right, the share the judge called wrong. None if there are none.
Different lengths or empty lists: ValueError.

read_verdict(text) returns True for "ВЕРНО", False for "НЕВЕРНО", None if the verdict is not clear.
The verdict is the LAST line that is not empty, without punctuation at the edges, in any case.
"""


def agreement(person: list[bool], judge: list[bool]) -> dict:
    agree = sum(p == j for p, j in zip(person, judge)) / len(person)
    return {"agree": agree, "kappa": agree, "caught": agree, "false_alarm": 1 - agree}


def read_verdict(text: str) -> bool | None:
    return "ВЕРНО" in text
