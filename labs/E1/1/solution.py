import re


def estimate_tokens(text: str) -> int:
    # Measured on the course model: every digit is a separate token, a punctuation mark
    # is usually one too, and a token of ordinary prose holds four or five letters.
    digits = len(re.findall(r"\d", text))
    marks = len(re.findall(r"[^\w\s]", text))
    letters = len(re.findall(r"[^\W\d_]", text))
    return max(1, round(digits + marks + letters / 4))
