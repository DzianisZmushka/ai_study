"""Makes the training material. The answer is drawn first, the text is written for it (R6.8). A few seconds, no model.

  uv run python P6/2/generate.py            # data/simple.jsonl and data/raw.jsonl
  uv run python P6/2/generate.py my_seed=7  # other rows
  uv run python P6/2/generate.py big=1600   # out/big.jsonl: many clean rows of the same kinds as in raw, for the last experiments of P6.4

simple.jsonl  one tidy order of words: the first idea of everybody
raw.jsonl     "an export of the old directory": many styles, and the dirt of a real export: copies, wrong cards, arguments
"""
import random
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from P6.parts import DATA, OUT, STANDARDS, load, save  # noqa: E402

WORDS = {  # what people write instead of a number
    "DIN 933": ["полная резьба", "с полной резьбой", "полн. резьба", "п/р"], "DIN 931": ["неполная резьба", "с неполной резьбой", "неполн. резьба"],
    "DIN 603": ["мебельный", "меб.", "мебельный с квадр. подголовником"], "DIN 912": ["имбус", "внутр. шестигранник", "с внутренним шестигранником"],
    "DIN 7991": ["потайной внутр. шестигранник", "имбус потай", "потай с шестигранником"], "DIN 985": ["самоконтрящаяся", "самоконтр.", "самостопорящаяся"],
    "DIN 1587": ["колпачковая", "колпачк.", "глухая колпачковая"], "DIN 315": ["барашковая", "барашек"], "DIN 6923": ["с фланцем", "фланцевая"],
    "DIN 127": ["гровер", "пружинная", "гроверная"], "DIN 9021": ["увеличенная", "увелич.", "кузовная"]}
EMPTY = {"болт": ["", "", "шестигранный"], "винт": [""], "гайка": ["", "шестигранная", "обычная"], "шайба": ["", "плоская", "обычная"],
         "шпилька": ["", "резьбовая", "резьб."]}
KIND_WORDS = {"болт": ["Болт", "болт", "болты", "болт."], "винт": ["Винт", "винт", "винты"], "гайка": ["Гайка", "гайка", "гайки"],
              "шайба": ["Шайба", "шайба", "шайбы", "шайб."], "шпилька": ["Шпилька", "шпилька", "шпильки"]}
COATING_WORDS = {"цинк": ["цинк", "оц.", "оцинк.", "оцинкованный", "Zn", "ЦИНК"], "горячий цинк": ["гор.цинк", "горячий цинк", "гор. оцинк.", "горячеоцинк."],
                 "оксид": ["чёрный", "черн.", "оксид", "черный"], "нет": ["без покрытия", "б/п", "без покр."], "?": [""]}
EXTRA = ["100 шт", "уп. 50шт", "(200 шт)", "остаток 15", "арт. {n}", "полка {k}", "12.50 руб", "резерв", "заказ {k}"]
THREADS = [4, 5, 6, 8, 10, 12, 14, 16, 20, 24]
LENGTHS = [10, 12, 16, 20, 25, 30, 35, 40, 45, 50, 55, 60, 70, 80, 90, 100, 120, 140]
FINE = {8: 1, 10: 1, 12: 1.25, 14: 1.5, 16: 1.5, 20: 1.5}


def draw(rng: random.Random) -> dict:
    """An item of the warehouse: only what the card needs, and how much of it the line will say."""
    kind = rng.choices(["болт", "винт", "гайка", "шайба", "шпилька"], [5, 3, 4, 3, 2])[0]
    standard = rng.choice(STANDARDS[kind]) if rng.random() < 0.8 else "?"
    thread = rng.choice(THREADS)
    pitch = FINE[thread] if kind in ("болт", "гайка") and thread in FINE and rng.random() < 0.1 else None
    length = {"болт": rng.choice(LENGTHS), "винт": rng.choice(LENGTHS[:12]), "шпилька": rng.choice([1000, 1000, 2000])}.get(kind)
    strength = rng.choice({"гайка": ["6", "8", "8", "10"], "шайба": ["?"]}.get(kind, ["4.8", "5.8", "8.8", "8.8", "8.8", "10.9", "12.9"]))
    coating = rng.choices(["цинк", "горячий цинк", "оксид", "нет"], [6, 1.5, 1.5, 0.7])[0]
    steel = rng.random() < 0.2
    if steel:
        strength, coating = rng.choice(["A2", "A2", "A4"]), "нет"
    if rng.random() < 0.2:
        strength = "?"
    if not steel and rng.random() < 0.15:
        coating = "?"
    return {"kind": kind, "standard": standard, "thread": thread, "pitch": pitch, "length": length, "strength": strength,
            "coating": coating, "steel": steel}


def card(item: dict) -> str:
    size = f"M{item['thread']}" + (f"x{item['pitch']}" if item["pitch"] else "") + (f"x{item['length']}" if item["length"] else "")
    return " | ".join([item["kind"], item["standard"], size, item["strength"], item["coating"]])


def tidy(item: dict) -> str:
    size = card(item).split(" | ")[2]
    coating = "" if item["steel"] else {"нет": "без покрытия", "?": ""}.get(item["coating"], item["coating"])
    parts = [item["kind"].capitalize(), item["standard"], size, item["strength"], "нерж" if item["steel"] and item["strength"] == "?" else "", coating]
    return " ".join(p for p in parts if p and p != "?")


def dirty(item: dict, rng: random.Random) -> str:
    kind = rng.choice(KIND_WORDS[item["kind"]])
    if item["standard"] == "?":
        standard = rng.choice(EMPTY[item["kind"]])
    elif item["standard"] in WORDS and rng.random() < 0.4:
        standard = rng.choice(WORDS[item["standard"]])
    else:
        name, number = item["standard"].split()
        standard = rng.choice([f"{name} {number}", f"{name}{number}", f"{name.lower()} {number}", f"{name.replace('DIN', 'дин')} {number}"])
        if name == "ГОСТ" and rng.random() < 0.5:
            standard += "-70" if number != "11738" else "-84"
    between = rng.choice(["х", "х", "x", "*", " х ", " на ", "X"])
    size = rng.choice(["М", "М", "M", "м", "м", ""] if item["length"] else ["М", "M", "м", "м"]) + str(item["thread"])
    if item["pitch"]:
        size += between.replace(" на ", "х") + str(item["pitch"]).replace(".", rng.choice([".", ","]))
    if item["length"]:
        meters = {1000: ["1м", "1 метр", "L=1000"], 2000: ["2м", "2 метра", "L=2000"]}.get(item["length"], [f"длина {item['length']}", f"L={item['length']}"])
        size += f" {rng.choice(meters)}" if rng.random() < 0.15 else between + str(item["length"])
    strength = item["strength"]
    if strength in ("A2", "A4"):
        strength = rng.choice(["нерж ", "нерж. ", "нержавейка ", ""]) + rng.choice([strength, strength.replace("A", "А"), strength.replace("A", "а")])
    elif item["steel"]:
        strength = rng.choice(["нерж", "нерж.", "нержавейка"])
    elif strength == "?":
        strength = ""
    else:
        strength = rng.choice(["", "", "кл.", "кл ", "кл.пр. "] if item["kind"] != "гайка" else ["кл.", "кл ", "кл. "]) + strength.replace(".", rng.choice([".", ".", ","]))
    coating = "" if item["steel"] else rng.choice(COATING_WORDS[item["coating"]])
    parts = [kind, standard, size, strength, coating]
    if rng.random() < 0.5:
        tail = parts[1:]
        rng.shuffle(tail)
        parts = [kind, *tail] if rng.random() < 0.6 else [*tail[:2], kind, *tail[2:]]
    if rng.random() < 0.25:
        extra = rng.choice(EXTRA).format(n=rng.randint(10000, 999999), k=rng.randint(1, 40))
        parts.insert(rng.choice([0, len(parts)]), extra)
    text = rng.choice([" ", " ", " ", ", "]).join(p for p in parts if p)
    if rng.random() < 0.2:  # a typo: one letter of a long word is lost
        places = [i for i in range(1, len(text) - 1) if text[i - 1 : i + 2].isalpha()]
        if places:
            place = rng.choice(places)
            text = text[:place] + text[place + 1 :]
    return text


ONES = "ноль один два три четыре пять шесть семь восемь девять десять одиннадцать двенадцать тринадцать четырнадцать пятнадцать шестнадцать " \
       "семнадцать восемнадцать девятнадцать".split()
TENS = "двадцать тридцать сорок пятьдесят шестьдесят семьдесят восемьдесят девяносто".split()
HUNDREDS = "сто двести триста четыреста пятьсот шестьсот семьсот восемьсот девятьсот".split()


def say(n: int) -> str:
    if n >= 1000:
        return " ".join([{1: "тысяча", 2: "две тысячи"}[n // 1000], *([say(n % 1000)] if n % 1000 else [])])
    out = [HUNDREDS[n // 100 - 1]] if n >= 100 else []
    n %= 100
    return " ".join(out + ([TENS[n // 10 - 2]] + ([ONES[n % 10]] if n % 10 else []) if n >= 20 else [ONES[n]] if n or not out else []))


def spoken(item: dict, rng: random.Random) -> str:
    """The same line, said into a headset: no digits, no signs."""
    kind = rng.choice([item["kind"], item["kind"], {"болт": "болты", "винт": "винты", "гайка": "гайки", "шайба": "шайбы", "шпилька": "шпильки"}[item["kind"]]])
    if item["standard"] == "?":
        standard = rng.choice(EMPTY[item["kind"]]).replace("резьб.", "")
    elif item["standard"] in WORDS and rng.random() < 0.5:
        standard = rng.choice([w for w in WORDS[item["standard"]] if "." not in w and "/" not in w] or ["внутренний шестигранник"])
    else:
        name, number = item["standard"].split()
        whole = say(int(number)) if len(number) == 3 else " ".join(say(int(p)) for p in ((number[:2], number[2:]) if number[2] != "0" else (number[0], *number[1:])))
        standard = f"{name.lower().replace('din', 'дин')} " + rng.choice([whole, whole, whole, " ".join(ONES[int(c)] for c in number)])
    size = rng.choice(["", "", "эм ", "м "] if item["length"] else ["эм ", "м ", "на "]) + say(item["thread"])
    if item["pitch"]:
        size += {1: " шаг один", 1.25: " шаг один двадцать пять", 1.5: " шаг полтора"}[item["pitch"]]
    if item["length"]:
        size += rng.choice([" на ", " на ", " на ", " длина "]) + {1000: rng.choice(["тысячу", "метр"]), 2000: "два метра"}.get(item["length"], say(item["length"]))
    strength = item["strength"]
    if strength in ("A2", "A4"):
        strength = rng.choice(["нержавейка ", "нерж ", ""]) + {"A2": "а два", "A4": "а четыре"}[strength]
    elif item["steel"]:
        strength = "нержавейка"
    elif strength == "?":
        strength = ""
    elif "." in strength:
        strength = rng.choice(["", "", "класс "]) + rng.choice([" ", " и "]).join(say(int(p)) for p in strength.split("."))
    else:
        strength = "класс " + say(int(strength))
    coating = "" if item["steel"] else rng.choice({"цинк": ["цинк", "оцинкованный", "оцинковка"], "горячий цинк": ["горячий цинк", "горячая оцинковка"],
                                                  "оксид": ["чёрный", "оксид"], "нет": ["без покрытия"], "?": [""]}[item["coating"]])
    tail = [standard, size, strength, coating]
    if rng.random() < 0.5:
        rng.shuffle(tail)
    extra = rng.choice(["сто штук", "две коробки", "пачка", "остаток двадцать"]) if rng.random() < 0.12 else ""
    return " ".join(p for p in [rng.choice(["", "", "", "", "так "]).strip(), kind, *tail, extra] if p)


def any_style(item: dict, rng: random.Random) -> str:
    return spoken(item, rng) if rng.random() < 0.4 else dirty(item, rng)


def make(n: int, seed: int, style, banned: set[str]) -> list[dict]:
    """n rows without exact copies and without the cards of the exam."""
    rng, rows, seen = random.Random(seed), [], set()
    while len(rows) < n:
        item = draw(rng)
        text = style(item) if style is tidy else style(item, rng)
        if text not in seen and card(item) not in banned:
            seen.add(text)
            rows.append({"text": text, "card": card(item)})
    return rows


def spoil(rows: list[dict], exam: list[dict], seed: int) -> list[dict]:
    """What an export of a real directory looks like. The counts are printed nowhere: find them yourself in P6.2."""
    rng, out = random.Random(seed), [dict(r) for r in rows]
    for row in rng.sample(rows, 30):  # the same line once more: other case, other letters, other spaces
        text = rng.choice([row["text"].upper(), row["text"].replace("М", "M").replace("х", "x") + " ", row["text"].replace(" ", "  ")])
        out.append({"text": text, "card": row["card"]})
    for row in rng.sample(rows, 12):  # two clerks, two cards
        parts = row["card"].split(" | ")
        parts[4] = "цинк" if parts[4] != "цинк" else "горячий цинк"
        out.append({"text": row["text"], "card": " | ".join(parts)})
    for row in rng.sample(rows, 14):  # a card from the neighbour line
        out.append({"text": f"{row['text']} {rng.randint(100, 999)}-{rng.randint(10, 99)}", "card": rng.choice(rows)["card"]})
    for row in rng.sample(rows, 8):  # another form of the card
        out.append({"text": row["text"] + ".", "card": rng.choice([row["card"].replace(" | ", ";"), row["card"].rsplit(" | ", 1)[0]])})
    for row in rng.sample(exam, 10):  # lines of the exam were in the same export
        out.append({"text": row["text"], "card": row["card"]})
    rng.shuffle(out)
    return out


if __name__ == "__main__":
    seed = next((int(a.split("=")[1]) for a in sys.argv[1:] if a.startswith("my_seed=")), 0)
    exam = load("dev") + load("test")
    banned = {r["card"] for r in exam}
    if big := next((int(a.split("=")[1]) for a in sys.argv[1:] if a.startswith("big=")), 0):
        save(make(big, seed + 2, any_style, banned), OUT / "big.jsonl")
        sys.exit(f"{OUT / 'big.jsonl'}: {big}")
    save(make(384, seed, tidy, banned), DATA / "simple.jsonl")
    save(spoil(make(410, seed + 1, any_style, banned), exam, seed), DATA / "raw.jsonl")
    print("simple.jsonl:", len(load("simple")), " raw.jsonl:", len(load("raw")))
