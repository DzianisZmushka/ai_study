import random

TRAPS = ["без номера", "без ндс", "покупатель выше", "две даты", "спор", "опечатка"]
LABELS = ["Поставщик", "Продавец", "Исполнитель", "Покупатель", "Плательщик", "Основание",
          "Сумма без НДС", "Стоимость без налога", "НДС 20%", "Итого", "Всего к оплате", "К оплате"]
SUPPLIERS = ["ООО «Вектор»", "ИП Ковалёв А.П.", "АО «СтройСнаб»", "ООО «Молочный край»", "ИП Громова Е.С.", "ООО «ТеплоДом»",
             "АО «Мебель-Сити»", "ООО «Кабельный завод Луч»", "ИП Шевчук И.И.", "ООО «Агро-Юг»", "Baltic Tools SIA", "ООО «7 небо»"]
BUYERS = ["ООО «Наша фирма»", "АО «Северный порт»", "ООО «Кафе Уют»"]
MONTHS = "января февраля марта апреля мая июня июля августа сентября октября ноября декабря".split()
GOODS = ["труба ПНД 32", "молоко 2,5%", "кабель ВВГ 3х2,5", "бумага А4", "доставка", "монтаж", "краска белая", "болт М8", "стол офисный"]
UNITS = ["шт", "кг", "м", "уп"]


def money(value: float) -> str:
    return f"{value:,.2f}".replace(",", " ").replace(".", ",")


def _date(rng: random.Random) -> tuple[str, str]:
    y, m, d = 2025, rng.randint(1, 12), rng.randint(1, 28)
    text = rng.choice([f"{d:02}.{m:02}.{y}", f"{d} {MONTHS[m - 1]} {y} г.", f"{d:02}.{m:02}.{y % 100}", f"{y}-{m:02}-{d:02}"])
    return f"{y}-{m:02}-{d:02}", text


def _damage(label: str, rng: random.Random) -> str:
    result = label
    while result == label:  # "Сумма" with its two "м" swapped is the same word
        i = rng.randrange(1, len(label) - 1)
        result = rng.choice([label[:i] + label[i + 1:], label[:i] + label[i] + label[i:], label[:i] + label[i + 1] + label[i] + label[i + 2:]])
    return result


def make(seed: int) -> dict:
    rng = random.Random(f"invoice-{seed}")
    traps = sorted(rng.sample(TRAPS, rng.choice([0, 1, 1, 2, 2, 3])))
    kind = rng.choice(["счёт", "счёт", "накладная"])
    supplier, buyer = rng.choice(SUPPLIERS), rng.choice(BUYERS)
    number = rng.choice([str(rng.randint(1, 9999)), f"{rng.randint(1, 400)}/{rng.choice('АБВК')}", f"СФ-{rng.randint(10, 999):04}"])
    iso, shown = _date(rng)

    # Whole kopecks, so that the sums match exactly
    lines, net = [], 0
    for position in range(1, rng.randint(2, 5)):
        price, count = rng.randint(1_000, 900_000), rng.randint(1, 20)
        net += price * count
        lines.append(f"{position}. {rng.choice(GOODS)}  {count} {rng.choice(UNITS)} x {money(price / 100)} = {money(price * count / 100)}")
    vat = 0 if "без ндс" in traps else net * 20 // 100
    total = net + vat
    if "спор" in traps:
        total += rng.choice([-1, 1]) * rng.choice([100, 900, 10_000, 90_000])
        total = max(total, 100)

    label = {"supplier": rng.choice(["Поставщик", "Продавец", "Исполнитель"]), "buyer": rng.choice(["Покупатель", "Плательщик"]),
             "net": rng.choice(["Сумма без НДС", "Стоимость без налога"]), "total": rng.choice(["Итого", "Всего к оплате", "К оплате"])}
    if "опечатка" in traps:
        name = rng.choice(list(label))
        label[name] = _damage(label[name], rng)
    title = {"счёт": rng.choice(["Счёт", "СЧЕТ НА ОПЛАТУ"]), "накладная": rng.choice(["Накладная", "ТОВАРНАЯ НАКЛАДНАЯ"])}[kind]
    head = f"{title} от {shown}" if "без номера" in traps else f"{title} № {number} от {shown}"
    sides = [f"{label['supplier']}: {supplier}", f"{label['buyer']}: {buyer}"]
    if "покупатель выше" in traps:
        sides.reverse()
    basis = [f"Основание: договор № {rng.randint(1, 99)} от {_date(rng)[1]}"] if "две даты" in traps else []
    taxes = [f"{label['net']}: {money(net / 100)}", "Без НДС" if "без ндс" in traps else f"НДС 20%: {money(vat / 100)}"]
    space = rng.choice(["", "", "   "])
    text = "\n".join(space + line for line in [head, *sides, *basis, *lines, *taxes, f"{label['total']}: {money(total / 100)} руб."])
    return {"id": f"doc-{seed:04}", "kind": kind, "text": text, "traps": traps, "truth": {
        "supplier": supplier, "number": None if "без номера" in traps else number, "date": iso,
        "net": net / 100, "vat": None if "без ндс" in traps else vat / 100, "total": total / 100}}
