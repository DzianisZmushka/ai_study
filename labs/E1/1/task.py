"""AI wrote this estimate from a popular rule: "one token is about four characters".

The rule was made for ordinary prose. The service works with invoices and bank details,
and requests there turn out several times longer than estimated.
Improve the estimate. You may not call a tokenizer: the function runs where none is available.
"""


def estimate_tokens(text: str) -> int:
    return max(1, round(len(text) / 4))
