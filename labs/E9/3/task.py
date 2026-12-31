"""Hide personal data before the text goes to a model, a log or an index, and put it back into the answer. AI's version
hides order numbers, loses half of the phones and mixes up [PHONE_1] with [PHONE_10]. Fix it.

class Masker(names=()): one conversation. names: full names of the clients that are known from the card, "Игорь Лапин".

mask(text) → the text with placeholders [KIND_n]. n starts from 1 for every kind, in the order of appearance; the same
value gets the same placeholder, also in the next calls of mask.
- PHONE: +7 or 8, then 10 digits, with spaces, hyphens and brackets between them or without: "+7 (900) 111-22-33", "89001112233".
  Not a part of a longer number. The same phone written in another way (compare the last 10 digits) is the same value.
- EMAIL: compared without case. The dot that ends a sentence is not a part of it.
- PASSPORT: 4 + 6 digits ("45 08 123456", "4508 № 123456", "4508123456") only if the word "паспорт" in any form stands
  before it, not farther than 20 characters without digits. The word itself stays.
- NAME: a person from names. Every word of the name also in other cases: "Лапину", "Мирной". The rule: cut the last letter
  of the word if it is one of "аяйь" (cut again while it is), then up to 3 other letters may follow; whole word, the first
  letter is a capital. Neighbour words of one person ("Игорю Лапину", "Лапин Игорь") are one placeholder.
  All the forms are one value. Several words of one person win over one word: "Игорь Лаптев" is Лаптев even if Игорь Лапин
  stands before him in names. If a single word fits two persons, the first one in names is taken.
- Everything else stays: order 1042, 136 000 ₽, the date 2026-02-04, an INN of 10 digits.

unmask(text) → puts the values back: a phone, an e-mail and a passport as they were written the first time, a name as in names.
A model may lose the brackets or the capitals: "PHONE_1" and "[phone_1]" are restored too. An unknown placeholder stays as it is.
"""
import re


class Masker:
    def __init__(self, names=()):
        self.names, self.values = list(names), {}

    def mask(self, text: str) -> str:
        for kind, pattern in (("EMAIL", r"\S+@\S+"), ("PASSPORT", r"\d{4}\s?\d{6}"), ("PHONE", r"\+?\d[\d\- ()]{2,}\d")):
            for value in re.findall(pattern, text):
                key = f"[{kind}_{len(self.values) + 1}]"
                self.values[key] = value
                text = text.replace(value, key)
        for name in self.names:
            key = f"[NAME_{len(self.values) + 1}]"
            self.values[key] = name
            text = text.replace(name, key)
        return text

    def unmask(self, text: str) -> str:
        for key, value in self.values.items():
            text = text.replace(key.strip("[]"), value).replace(f"[{value}]", value)
        return text
