"""The task of project P6: a free line from a warehouse becomes a card `kind | standard | size | strength | coating`.

The company is invented. Its rules (the same rules are in LONG below, a person gets them on paper):
  kind:     болт, винт, гайка, шайба, шпилька
  standard: as written but without the year, "DIN 933" or "ГОСТ 7798"; not written, but the line has a word from SLANG: take it from the table
  size:     Latin M, the thread, a pitch if there is one, the length in mm: M8x40, M12x1.25x60; nuts and washers: M8
  strength: 8.8, 10.9 for bolts, 8 for nuts, A2 or A4 for stainless steel
  coating:  цинк, горячий цинк, оксид (black), нет (stainless steel or "без покрытия")
  ?         the line does not say it, or says something out of these lists, or gives a length without a thread. Never guess: a buyer will ask
"""
import json
import re
from pathlib import Path
from urllib.request import urlopen

DATA = Path(__file__).parent / "data"
OUT = Path(__file__).parent / "out"  # adapters, GGUF, your own runs: not for git
FIELDS = ("kind", "standard", "size", "strength", "coating")
KINDS = ["болт", "винт", "гайка", "шайба", "шпилька"]
COATINGS = ["цинк", "горячий цинк", "оксид", "нет", "?"]
STRENGTHS = ["4.8", "5.8", "8.8", "10.9", "12.9", "6", "8", "10", "A2", "A4", "?"]
STANDARDS = {
    "болт": ["DIN 933", "DIN 931", "DIN 603", "ГОСТ 7798", "ГОСТ 7805"],
    "винт": ["DIN 912", "DIN 7991", "ГОСТ 11738"],
    "гайка": ["DIN 934", "DIN 985", "DIN 1587", "DIN 315", "DIN 6923", "ГОСТ 5915"],
    "шайба": ["DIN 125", "DIN 127", "DIN 9021", "ГОСТ 11371", "ГОСТ 6402"],
    "шпилька": ["DIN 975"],
}

RULES = """Ты переводишь строку со склада крепежа в карточку справочника. Ответь одной строкой: вид | стандарт | размер | прочность | покрытие.
Вид: болт, винт, гайка, шайба или шпилька.
Стандарт: как в строке, но без года, например DIN 933 или ГОСТ 7798. Если номера нет, но есть слово, ставь по таблице: \
болт с полной резьбой DIN 933, болт с неполной резьбой DIN 931, болт мебельный DIN 603, винт с внутренним шестигранником (имбус) DIN 912, \
винт потайной с внутренним шестигранником DIN 7991, гайка самоконтрящаяся DIN 985, колпачковая DIN 1587, барашковая DIN 315, \
с фланцем DIN 6923, шайба пружинная (гровер) DIN 127, увеличенная (кузовная) DIN 9021. Слов «плоская», «обычная», «шестигранная» мало: ставь ?.
Размер: латинская M, диаметр, шаг если указан, длина в миллиметрах: M8x40, M12x1.25x60. У гайки и шайбы только резьба: M8. Метр это 1000. Диаметр не назван: ставь ?.
Прочность: 4.8, 5.8, 8.8, 10.9, 12.9, у гаек 6, 8, 10. У нержавейки марка: A2 или A4.
Покрытие: цинк, горячий цинк, оксид (чёрный), нет (нержавейка или без покрытия).
Чего нет в строке или в этих списках, там ставь ?. Не угадывай. Количество, цену, артикул и фирму пропускай."""
EXAMPLES = [  # no card of dev or test here: an example in a prompt is training material too
    ("Болт с полн. резьбой М12*35 кл.пр. 8.8 оцинк. 100шт", "болт | DIN 933 | M12x35 | 8.8 | цинк"),
    ("гайка М10 нерж а2", "гайка | ? | M10 | A2 | нет"),
    ("16х2000 шпилька резьб. DIN975 5.8", "шпилька | DIN 975 | M16x2000 | 5.8 | ?"),
    ("винт имбус 5 на 25 чёрный 12,9", "винт | DIN 912 | M5x25 | 12.9 | оксид"),
    ("Шайба увелич. м6 гор.цинк", "шайба | DIN 9021 | M6 | ? | горячий цинк"),
]
SHORT = "Карточка крепежа: вид | стандарт | размер | прочность | покрытие."


def messages(text: str, how: str = "short") -> list[dict]:
    """short: for a trained model. long: all the rules. few: the rules and five examples."""
    chat = [{"role": "system", "content": SHORT if how == "short" else RULES}]
    for question, answer in EXAMPLES if how == "few" else []:
        chat += [{"role": "user", "content": question}, {"role": "assistant", "content": answer}]
    return [*chat, {"role": "user", "content": text}]


def load(name: str, folder: Path = DATA) -> list[dict]:
    """A file from data/, for example load("dev")."""
    return [json.loads(line) for line in (folder / f"{name}.jsonl").read_text(encoding="utf-8").splitlines()]


def save(rows: list[dict], file: Path) -> None:
    file.parent.mkdir(parents=True, exist_ok=True)
    file.write_text("".join(json.dumps(r, ensure_ascii=False) + "\n" for r in rows), encoding="utf-8")


def build_of(model: str) -> str:
    """The first 8 signs of the digest of a model in Ollama. A model made again under the same name gets another one. "" if there is nobody to ask."""
    from common.llm import load_profile, resolve_model
    try:
        with urlopen(load_profile().base_url.removesuffix("/v1") + "/api/tags", timeout=5) as page:
            digests = {m["name"]: m["digest"][:8] for m in json.load(page)["models"]}
    except (OSError, ValueError, KeyError):
        return ""
    tag = resolve_model(model)
    return digests.get(tag if ":" in tag else f"{tag}:latest", "")


def fields(answer: str) -> list[str]:
    """The first line of an answer as a list. Spaces around the parts do not matter, everything else does."""
    first = (answer.strip().splitlines() or [""])[0]
    return [re.sub(r"\s+", " ", part).strip() for part in first.split("|")]


def right(row: dict, answer: str) -> bool:
    return fields(answer) == fields(row["card"])


def score(rows: list[dict], answers: list[str]) -> dict:
    """Counts: whole cards, every field, answers of five parts."""
    result = dict.fromkeys(("card", *FIELDS, "form"), 0)
    for row, answer in zip(rows, answers, strict=True):
        good, got = fields(row["card"]), fields(answer)
        result["card"] += good == got
        result["form"] += len(got) == len(FIELDS)
        for name, a, b in zip(FIELDS, good, got):
            result[name] += a == b
    return result


# Helpers for the rules and the checks. Look at them once: they know how people write and say numbers here.
SMALL = dict(zip("ноль один два три четыре пять шесть семь восемь девять десять одиннадцать двенадцать тринадцать четырнадцать пятнадцать шестнадцать "
                 "семнадцать восемнадцать девятнадцать".split(), range(20)))
WORDS = SMALL | dict(zip("двадцать тридцать сорок пятьдесят шестьдесят семьдесят восемьдесят девяносто".split(), range(20, 100, 10))) | dict(
    zip("сто двести триста четыреста пятьсот шестьсот семьсот восемьсот девятьсот".split(), range(100, 1000, 100))) | {
    "тысяча": 1000, "тысячу": 1000, "метр": 1000, "полтора": 1.5, "две": 2,
    "четвёрка": 4, "пятёрка": 5, "шестёрка": 6, "восьмёрка": 8, "десятка": 10} | {  # "гайка восьмая", "болты шестнадцатые"
    stem + end: value for stem, value in {"четвёрт": 4, "пят": 5, "шест": 6, "восьм": 8, "десят": 10, "двенадцат": 12, "четырнадцат": 14,
                                          "шестнадцат": 16, "двадцат": 20, "метров": 1000}.items() for end in ("ый", "ой", "ая", "ые", "ую")}
WORDS |= {word.replace("ё", "е"): value for word, value in WORDS.items()}
COATING_STEMS = {"цинк": "цин|оц|zn|zinc", "горячий цинк": "гор", "оксид": "ч[её]рн|оксид", "нет": r"нерж|без|б/п|\b[aа]\s?(2|4|два|четыре)\b"}
TWINS = str.maketrans("авекмнорстухё", "abekmhopctyxe")  # Cyrillic letters that look like Latin ones
STEMS = {"DIN 933": r"(?<!не)(?<!не )полно?[а-я.]*\s*рез|п/р|полнорез", "DIN 931": "неполн|н/р", "DIN 603": "меб", "DIN 7991": "пота[йи].*(шестигр|имбус)|имбус.*пота",
         "DIN 912": "имбус|внутр", "DIN 985": "самоконтр|самостоп|стопор", "DIN 1587": "к[ао]лпа", "DIN 315": "бараш", "DIN 6923": "флан",
         "DIN 127": "гров|пруж", "DIN 9021": "увел|кузов"}


def joins(a: float, b: float) -> bool:
    """Can b be the next word of the same number? сто → двадцать → пять: yes, восемь → восемь: no."""
    return a == 1000 and b < 1000 or a >= 100 and a % 100 == 0 and b < 100 or 20 <= a % 100 and a % 10 == 0 and 0 < b < 10


def digits(text: str) -> str:
    """Numbers in words become digits, the longest number wins: "дин девятьсот тридцать три" → "дин 933"."""
    out, number = [], None
    for word in re.findall(r"[а-яё]+|\S+", re.sub(r"\b(2|два|две)\s*(м|метра)\b(?!\s*\d)", "2000", re.sub(r"\b1\s*(м|метр)\b(?!\s*\d)", "1000", text.lower()))):
        value = WORDS.get(word)
        if value is not None and number is not None and joins(number, value):
            number += value
            out[-1] = f"{number:g}"
        else:
            out.append(word if value is None else f"{value:g}")
            number = value
    return " ".join(out)


def numbers(text: str) -> set[str]:
    """Every number that the line may contain, for checks. "сорок восемь восемь" may be 40 and 8.8, or 48 and 8."""
    low = digits(text)
    found = {n.replace(",", ".") for n in re.findall(r"\d+(?:[.,]\d+)?", low)}
    found |= {f"{a}.{b}" for a, b in re.findall(r"\b(\d+)(?=\s*(?:и|-)?\s*([89])\b)", low)} | {f"{n[:-1]}.{n[-1]}" for n in found if n in ("48", "58", "88", "109", "129")}
    said = [(word, WORDS[word]) for word in re.findall(r"[а-яё]+", text.lower()) if word in WORDS]
    found |= {f"{value:g}" for _, value in said}
    values = [value for _, value in said]
    for i in range(len(values)):  # neighbours said one by one: 9 3 3, 77 98, 11 371
        number, line = None, ""
        for value in values[i : i + 5]:
            if number is not None and joins(number, value):
                number += value
            else:
                line, number = line + ("" if number is None else f"{number:g}"), value
            found.add(line + f"{number:g}")
            found.add(f"{number:g}")
    return found | {f"{a}.{b}" for a in ("4", "5", "8", "10", "12") for b in "89" if a in found and b in found and said}


def named(text: str) -> list[str]:
    """Standards that the words of a line stand for: "гровер 10" → ["DIN 127"]."""
    return [standard for standard, stem in STEMS.items() if re.search(stem, text.lower())]
