"""Makes price.pdf: three pages with a header, a footer, a table and a word cut by a hyphen."""
from pathlib import Path

from fpdf import FPDF

FONT = next(f for f in ("C:/Windows/Fonts/arial.ttf", "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf") if Path(f).exists())
PAGES = [
    ("Цены действуют с 1 января 2026 года. Договоры, заключённые рань-\nше, обслуживаются по старой цене до конца оплаченного пери-\nода.",
     [["Модель", "Цена, руб.", "Чашек\nв день"], ["Nero 200", "63 000", "40"], ["Nero 400", "136 000", "120"], ["Verde Pro", "415 000", "300"]]),
    ("Договор обслуживания заключают на год. Второй тариф вклю-\nчает все расходники.",
     [["Тариф", "Что входит", "Цена\nв месяц"], ["Базовый", "профилактика раз в квартал", "3 300"], ["", "выезд за один день", ""],
      ["Полный", "профилактика каждый месяц", "7 800"], ["", "запчасти и расходники", ""]]),
    ("Запасные части отправляем в день заказа.",
     [["Артикул", "Что это", "К чему", "Цена"], ["PR-31", "прокладка группы", "Nero 200", "350"], ["PR-34", "прокладка группы", "Nero 400", "390"],
      ["FW-300", "проточный фильтр", "Verde Pro", "5 900"]]),
]


class Doc(FPDF):
    def header(self):
        self.set_font("main", size=9)
        self.cell(0, 6, "ООО «Бариста» · прайс-лист 2026", new_x="LMARGIN", new_y="NEXT")

    def footer(self):
        self.set_y(-15)
        self.cell(0, 6, f"стр. {self.page_no()} из 3 · тел. 8 800 000-00-00")


pdf = Doc()
pdf.add_font("main", fname=FONT)
for text, table in PAGES:
    pdf.add_page()
    pdf.set_font("main", size=11)
    for line in text.splitlines():
        pdf.cell(0, 7, line, new_x="LMARGIN", new_y="NEXT")
    pdf.ln(3)
    with pdf.table(first_row_as_headings=False) as t:
        for cells in table:
            row = t.row()
            for cell in cells:
                row.cell(cell)
pdf.output(str(Path(__file__).with_name("price.pdf")))
