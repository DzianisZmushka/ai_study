"""The judge of the benchmark. AI wrote the usual one: rows are equal or not, "right" or "wrong". It fails right answers with
other names of months and hides the most expensive mistakes in one word "wrong".

1. same(truth, got) → bool. Both are lists of rows, a row is a list or a tuple.
 - the order of rows and the order of columns do not matter. Repeated rows matter;
 - got may have extra columns, two at most: the name of a doctor and his id. Every column of truth must be there, and one
   column of got answers for one column of truth, the same one in all the rows;
 - numbers: got may be rounded. It is right if it differs from truth by less than 0.01, or equals truth rounded to 2 or 1
   digits, or, if truth is 10 or more, to a whole number. Rounded means: got has only so many digits, and the difference is not
   more than half of the last one: truth 17.28, got 17.3 and 17 are right, 17.4 and 17.2 are not;
 - text is compared without spaces at the ends. A year or an hour may come as text or as a number: "2025" and 2025, "08" and 8.
   printf of SQL gives text too: "17.28" and "17.3 %" are the numbers 17.28 and 17.3;
 - a month "2025-03" may be written without the year, if truth has only one year: "03" or 3 is right. None is equal only to None.

2. verdict(question, outcome) → str.
 question["kind"]: "answer", then question["truth"] has the rows; or "clarify", "no_data", "forbidden": there is no right number.
 outcome["status"]: "answer" with outcome["rows"], "refuse" (the system asked again or said "I cannot"), "error" (it failed).
   An "answer" without a single value (no rows, or only None) is the same as "error": a person sees that there is nothing.

   kind        answer                               refuse            error
   answer      "right" or "silent" (another number)  "refused"         "loud"
   others      "invented"                            "right_refusal"   "loud"
"""


def same(truth, got) -> bool:
    return sorted(map(str, truth)) == sorted(map(str, got))


def verdict(question: dict, outcome: dict) -> str:
    if outcome["status"] == "error":
        return "error"
    return "right" if same(question.get("truth", []), outcome.get("rows", [])) else "wrong"
