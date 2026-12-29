"""AI wrote a prompt builder for the shift log. It fails on real notes and mixes orders with data. Fix it.

build must return two messages:
- system: ROLE, RULES, TASK, FORMAT in this order, separated by an empty line; nothing from the note;
- user: only the note, between the lines <note> and </note>.
The text of the note must arrive unchanged, whatever characters it has. The one exception: if the note itself
contains <note> or </note>, remove these marks, otherwise the author could "close" the data and add own orders.
"""
ROLE = "Ты диспетчер ремонтной службы завода."
RULES = """Правила, проверяй по порядку:
1. Есть опасность для людей (газ, дым, искры, снята защита, плохие тормоза, не работает аварийная кнопка) или линия сейчас стоит → СТОП
2. Оборудование неисправно, но работает → РЕМОНТ
3. Всё остальное: расходники, просьбы, уборка, уже починили → ЗАМЕТКА"""
TASK = "Определи срочность записи из журнала смены: СТОП, РЕМОНТ или ЗАМЕТКА."
FORMAT = "Ответь одним словом из трёх, заглавными буквами, без точки и пояснений."

TEMPLATE = "{role}\n\nЗапись: NOTE\n\n{rules}\n\n{task}\n\n{format}"


def build(note: str) -> list[dict]:
    text = TEMPLATE.replace("NOTE", note.strip().lower())
    text = text.format(role=ROLE, rules=RULES, task=TASK, format=FORMAT)
    return [{"role": "user", "content": text}]
