"""The same PDF price list read in two ways. Usage: uv run python E7/2/look.py"""
import importlib.util
from pathlib import Path

import pdfplumber
from pypdf import PdfReader

HERE = Path(__file__).resolve().parent
spec = importlib.util.spec_from_file_location("task", HERE / "task.py")
task = importlib.util.module_from_spec(spec)
spec.loader.exec_module(task)
file = HERE / "price.pdf"
pages = [page.extract_text() for page in PdfReader(file).pages]
print("=== pypdf, страница 1 ===\n" + pages[0])
print("\n=== после clean ===\n" + task.clean(pages))
print("\n=== pdfplumber: таблицы ===")
with pdfplumber.open(file) as pdf:
    for page in pdf.pages:
        for table in page.extract_tables():
            print(*task.rows_to_text(table, "Прайс 2026"), sep="\n")
