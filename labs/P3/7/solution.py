from html import escape


def explain(request: dict, layer: dict, incomplete: str = "") -> str:
    metric = layer["metrics"][request["metric"]]
    start, end = (request.get("from") or layer["period"][0]), (request.get("to") or layer["period"][1])
    details = [f"Период: {start}" if start == end else f"Период: {start} — {end}"]
    details += [f"{name}: {', '.join(map(str, values))}" for name, values in (request.get("filters") or {}).items()]
    if request.get("top"):
        details.append(f"показаны {'последние' if request.get('order') == 'asc' else 'первые'} {request['top']}")
    text = f"Посчитано: {request['metric']} — {metric['what']}, {metric['unit'].rstrip('.')}. {'; '.join(details)}."
    if incomplete and request["metric"] == "оплаты" and end >= incomplete:
        text += f" Внимание: за приёмы {incomplete} страховые заплатили ещё не всё."
    return text


def is_number(x) -> bool:
    return isinstance(x, (int, float)) and not isinstance(x, bool)


def form(columns: list[str], rows: list) -> str:
    if len(rows) == 1 and len(rows[0]) == 1:
        return "number"
    if len(columns) == 2 and len(rows) >= 2 and all(is_number(row[1]) for row in rows):
        if columns[0] in ("год", "месяц", "час"):
            return "line"
        if len(rows) <= 20:
            return "bars"
    return "table"


def pretty(value: float, unit: str) -> str:
    text = f"{round(value, 1):,.1f}".replace(",", " ").replace(".", ",").removesuffix(",0")
    return f"{text} {unit}".strip()


def bars(rows: list, unit: str, width: int = 640) -> str:
    names = 8 * max((len(str(name)) for name, _ in rows), default=0) + 12   # about 8 pixels for a letter
    labels = 8 * max((len(pretty(value, unit)) for _, value in rows), default=0) + 12
    low, high = min([0, *(v for _, v in rows)]), max([0, *(v for _, v in rows)])
    room = max(200, width - names - labels * (2 if low < 0 else 1))
    width = max(width, names + labels * (2 if low < 0 else 1) + room)
    scale = room / ((high - low) or 1)
    zero = names + (labels if low < 0 else 0) - low * scale
    lines = []
    for i, (name, value) in enumerate(rows):
        y, size = 8 + i * 28, abs(value) * scale
        text = f'<text x="{zero + size + 6:.1f}" y="{y + 15}">' if value >= 0 else f'<text x="{zero - size - 6:.1f}" y="{y + 15}" text-anchor="end">'
        lines.append(f'<text x="0" y="{y + 15}">{escape(str(name))}</text>'
                     f'<rect class="bar" x="{zero if value >= 0 else zero - size:.2f}" y="{y}" width="{size:.2f}" height="20" rx="3" fill="#257de0"/>'
                     f"{text}{escape(pretty(value, unit))}</text>")
    height = 16 + 28 * len(rows)
    return (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {width} {height}" width="100%" style="max-width:{width}px" role="img" font-family="sans-serif" font-size="14" fill="#191919">'
            f'<title>Столбцы, {escape(unit)}</title><line x1="{zero:.2f}" x2="{zero:.2f}" y1="4" y2="{height - 4}" stroke="#cccccc"/>{"".join(lines)}</svg>')
