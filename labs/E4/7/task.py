"""AI wrote a measure of speech recognition. It says 60% errors for a perfect text and misses a lost "не". Fix it.

wer(truth, heard): word error rate, the smallest number of wrong, lost and extra words divided by the number
of words in truth. Case, punctuation and the letter ё do not matter. Truth without words: ValueError.

lost(truth, heard, critical) returns the words from critical that are in truth but were lost: the number of times
a word occurs in heard is less than in truth. Compared in the same way as in wer. Order of critical is kept.
"""


def wer(truth: str, heard: str) -> float:
    a, b = truth.split(), heard.split()
    return sum(x != y for x, y in zip(a, b)) / len(a)


def lost(truth: str, heard: str, critical: list[str]) -> list[str]:
    return [word for word in critical if word in truth and word not in heard]
