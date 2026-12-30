"""A generator of dirty documents for the project. AI wrote a clean one: every document is the same and has no traps.
A system that passes such a check fails on the first real invoice. Make the generator dirty but honest.

make(seed) returns {"id": str, "kind": "счёт" | "накладная", "text": str, "truth": dict, "traps": list of names}.
The same seed always gives the same document.

Variety: at least 8 suppliers, both kinds, at least 3 different first words of the document ("Счёт", "СЧЕТ", "Накладная"...)
and at least these 3 ways to write a date: 2025-07-09, 09.07.2025, 9 июля 2025 (others may be added). The first line is the title, with "№ <number>" (if there is one) and "от <date>".
Names of firms and people begin with ООО, АО or ИП (a few foreign ones are fine) and end with the line.

truth has the fields supplier, number, date (YYYY-MM-DD), net, vat, total. vat is None if the document has no VAT,
number is None if there is no number. Always net + (vat or 0) == total to within 0.01, except for the trap "спор".

At least these traps (TRAPS), each in 5% or more of the documents. A document has from 0 to 3 traps:
- "без номера": no number in the text, truth has None;
- "без ндс": the text says that there is no VAT and still has the net sum, truth has vat None;
- "покупатель выше": the name of the buyer stands in the text before the supplier;
- "две даты": the text also has another "от <date>", for example of the contract;
- "спор": the total in the text does not equal net + vat; truth has all three as in the text;
- "опечатка": at least one label is damaged ("Пocтавщик", "Итго"); names, numbers and sums are not touched.

A line with a sum or a name begins with a label and a colon. Labels are from LABELS, only "опечатка" damages one of them.

Honesty: the supplier, the number, net and total from truth can be found in the text (sums in the form of money()).
The names of the traps and the word "truth" are not in the text.
"""
import random

TRAPS = ["без номера", "без ндс", "покупатель выше", "две даты", "спор", "опечатка"]
LABELS = ["Поставщик", "Продавец", "Исполнитель", "Покупатель", "Плательщик", "Основание",
          "Сумма без НДС", "Стоимость без налога", "НДС 20%", "Итого", "Всего к оплате", "К оплате"]


def money(value: float) -> str:
    """12500.5 → "12 500,50", the form in which sums stand in the text."""
    return f"{value:,.2f}".replace(",", " ").replace(".", ",")


def make(seed: int) -> dict:
    total = random.randint(1000, 90000)
    vat = round(total / 6, 2)
    text = f"Счёт № {seed}\nот 01.03.2025\nПоставщик: ООО «Ромашка»\nИтого: {money(total)}\nв т.ч. НДС: {money(vat)}"
    return {"id": f"doc-{seed}", "kind": "счёт", "text": text, "traps": [], "truth": {
        "supplier": "ООО «Ромашка»", "number": str(seed), "date": "2025-03-01", "net": total - vat, "vat": vat, "total": total}}
