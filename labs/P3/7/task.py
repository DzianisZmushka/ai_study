"""What a person sees next to the number. AI asked the model to "explain the result": the text is smooth, and the numbers in it are
sometimes invented. Here the code explains, by the same request that made the SQL.

A request is as in P3.6: {"metric", "by", "filters", "from", "to", "top", "order"}, only "metric" is required, the rest may be
absent, None or empty. layer is layer.json.

1. explain(request, layer, incomplete="") → str. Two or three sentences:
 - "Посчитано: выручка — стоимость оказанных услуг, даже если за них ещё не заплатили, ₽." The name, "what" and "unit" of the metric.
   For "%" the unit is also there. "шт." already has a point, there is no second one;
 - "Период: 2025-01 — 2025-03." One month: "Период: 2025-03." Only one end is given, or none: the other one is taken from layer["period"];
 - after the period, in the same sentence, the filters, if any: "Период: 2025-03; филиал: Невский, Озерки; врач: Гусев.";
 - with "top", the end of it: "; показаны первые 3." If order is "asc", "; показаны последние 3.";
 - incomplete is a month, for example "2025-12". The metric is "оплаты" and the period includes this month or a later one:
   one more sentence "Внимание: за приёмы 2025-12 страховые заплатили ещё не всё."
 The sentences are joined with spaces.

2. form(columns, rows) → "number", "line", "bars" or "table": how to show the answer.
 - one row and one column → "number";
 - two columns, the second one has only numbers (no None, and True is not a number), 2 rows or more:
   the first column is called год, месяц or час → "line", otherwise → "bars" if there are not more than 20 rows;
 - everything else → "table".

3. bars(rows, unit, width=640) → str, SVG. rows is [(name, value)], in the order in which they must be shown.
 - one <rect class="bar"> for a row, of the same height. Bars begin at one zero line: the width is proportional to |value|, so a bar for
   0 has the width 0. The longest one is 200 or longer, and every bar is inside the viewBox. A negative bar ends at the zero line;
 - near every bar there is its name and its value: thousands with spaces, "3 891 360 ₽". Not more than one digit after the point,
   and a comma instead of the point: "17,3 %"; an integer without the digit: "250 шт.";
 - names come from the base: < & " must not break the SVG;
 - the SVG has viewBox, role="img" and <title>. Colours: any, text is dark. Nothing is loaded from the internet.
"""


def explain(request: dict, layer: dict, incomplete: str = "") -> str:
    return f"По запросу посчитан показатель «{request['metric']}» с {request['from']} по {request['to']}."


def form(columns: list[str], rows: list) -> str:
    return "number" if len(rows) == 1 else "bars"


def bars(rows: list, unit: str, width: int = 640) -> str:
    low, high = min(v for _, v in rows), max(v for _, v in rows)
    lines = []
    for i, (name, value) in enumerate(rows):
        size = 30 + (value - low) / (high - low) * 400
        lines.append(f'<text x="0" y="{i * 28 + 18}">{name}</text><rect class="bar" x="150" y="{i * 28}" width="{size}" height="20"/><text x="{160 + size}" y="{i * 28 + 18}">{value}</text>')
    return f'<svg xmlns="http://www.w3.org/2000/svg" width="{width}">{"".join(lines)}</svg>'
