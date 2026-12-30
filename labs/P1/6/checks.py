"""Two more checks, written after reading the errors of the baseline. No model is needed."""
import re

LINE = re.compile(r"^\s*\d+\. .* = ([\d ]+,\d\d)\s*$", re.M)
BUYER = re.compile(r"^\s*(?:Пок\w*|Плат\w*)\s*:\s*(.+?)\s*$", re.M | re.I)


def more_checks(text: str, fields: dict) -> list[str]:
    problems = []
    lines = [float(value.replace(" ", "").replace(",", ".")) for value in LINE.findall(text)]
    net, supplier = fields.get("net"), fields.get("supplier")
    if lines and net is not None and abs(sum(lines) - net) > 0.01:
        problems.append(f"строки дают {sum(lines):.2f}, а не {net:.2f}")
    if supplier and any(supplier.lower() in buyer.lower() for buyer in BUYER.findall(text)):
        problems.append("supplier: это покупатель")
    if fields.get("number") and re.search(r"№|\s", fields["number"]):
        problems.append("number: лишнее вокруг номера")
    if fields.get("date") and not re.fullmatch(r"\d{4}-\d\d-\d\d", fields["date"]):
        problems.append("date: не ГГГГ-ММ-ДД")
    return problems
