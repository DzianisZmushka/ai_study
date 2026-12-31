"""The model picks words, the code writes SQL. AI wrote this builder for one metric and one filter.

build(request, layer) → (sql, params). layer is layer.json. A request:
  {"metric": "выручка", "by": ["филиал"], "filters": {"город": ["Санкт-Петербург"]}, "from": "2025-01", "to": "2025-03",
   "top": 3, "order": "desc"}
Only "metric" is required. by, filters, from, to, top, order may be absent, None or empty. A filter with an empty list is no filter.

The query:
 - "views" of a metric: several views can count it. Take the first one that has all the dimensions of by and filters;
 - columns: the dimensions from by in the same order, named with AS "филиал", then the metric, AS "выручка";
 - the conditions "where" of the metric are always there; from and to are months, both included;
 - one end of the period is absent, or both → it is taken from layer["period"]. There are payments of January 2026 in the base: without
   this end they get into the sum, though the person is told "2024-01 — 2025-12";
 - values of filters and months go to params, with "?" in sql;
 - order of rows: top is given → by the metric, the largest first, or the smallest first if order is "asc", and LIMIT top;
   no top, and the first of by is год, месяц or час → by this dimension, from early to late; otherwise by the metric, as with top;
   equal values of the metric → by the names in by, so the result is the same every time.

What the model may confuse. The error is a sentence for a person, with the wrong word in it:
 - unknown metric, unknown dimension, no view has all these dimensions → ValueError;
 - a value that is not in the list "values" of the dimension: LookupError. If "values" is a string, anything is accepted;
 - from, to or a filter by год or месяц outside layer["period"] → LookupError. An empty result would look like "zero revenue".
"""


def build(request: dict, layer: dict) -> tuple[str, list]:
    metric = layer["metrics"][request["metric"]]
    view, formula = next(iter(metric["views"].items()))
    by = [layer["dimensions"][name]["sql"] for name in request.get("by") or []]
    where, params = [], []
    for name, values in (request.get("filters") or {}).items():
        where.append(f"{layer['dimensions'][name]['sql']} = ?")
        params.append(values[0])
    if request.get("from"):
        where.append("month >= ?")
        params.append(request["from"])
    if request.get("to"):
        where.append("month < ?")
        params.append(request["to"])
    sql = f"SELECT {', '.join([*by, formula])} FROM {view}"
    if where:
        sql += f" WHERE {' AND '.join(where)}"
    if by:
        sql += f" GROUP BY {', '.join(by)}"
    return f"{sql} ORDER BY {len(by) + 1} DESC LIMIT {request.get('top') or 10}", params
