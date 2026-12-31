import re

PHONE = re.compile(r"(?<![\d+])(?:\+7|8)(?:[ \-()]*\d){10}(?!\d)")
EMAIL = re.compile(r"[\w.+-]+@[\w-]+(?:\.[\w-]+)+")
PASSPORT = re.compile(r"(паспорт[^\d]{0,20})(\d{2} ?\d{2} ?(?:№ ?)?\d{6})(?!\d)", re.I)
PLACEHOLDER = re.compile(r"\[?\b(PHONE|EMAIL|PASSPORT|NAME)_(\d+)\b\]?", re.I)


def _digits(text: str) -> str:
    return "".join(filter(str.isdigit, text))


def _word(word: str) -> str:
    stem = word
    while stem and stem[-1] in "аяйь":
        stem = stem[:-1]
    return rf"{re.escape(stem)}[а-яёa-z]{{0,3}}(?!\w)"


class Masker:
    def __init__(self, names=()):
        self.names = list(names)
        self.numbers: dict[tuple[str, str], int] = {}   # (kind, normal form) → n
        self.values: dict[tuple[str, int], str] = {}    # (kind, n) → what to put back

    def _put(self, kind: str, key: str, value: str) -> str:
        if (kind, key) not in self.numbers:
            number = sum(k == kind for k, _ in self.numbers) + 1
            self.numbers[kind, key], self.values[kind, number] = number, value
        return f"[{kind}_{self.numbers[kind, key]}]"

    def mask(self, text: str) -> str:
        text = EMAIL.sub(lambda m: self._put("EMAIL", m[0].lower(), m[0]), text)
        text = PASSPORT.sub(lambda m: m[1] + self._put("PASSPORT", _digits(m[2]), m[2]), text)
        text = PHONE.sub(lambda m: self._put("PHONE", _digits(m[0])[-10:], m[0]), text)
        if not self.names:
            return text
        words = [f"(?:{'|'.join(map(_word, name.split()))})" for name in self.names]
        people = "|".join([f"(?P<m{i}>{w}(?:\\s+{w})+)" for i, w in enumerate(words)] + [f"(?P<s{i}>{w})" for i, w in enumerate(words)])
        found = lambda m: self.names[int(m.lastgroup[1:])]  # noqa: E731
        return re.sub(rf"(?<!\w)(?:{people})", lambda m: self._put("NAME", found(m), found(m)), text)

    def unmask(self, text: str) -> str:
        return PLACEHOLDER.sub(lambda m: self.values.get((m[1].upper(), int(m[2])), m[0]), text)
