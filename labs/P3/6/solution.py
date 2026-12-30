def build(request: dict, layer: dict) -> tuple[str, list]:
    if request.get("metric") not in layer["metrics"]:
        raise ValueError(f"нет показателя «{request.get('metric')}»")
    metric, dimensions = layer["metrics"][request["metric"]], layer["dimensions"]
    by, filters = request.get("by") or [], {name: values for name, values in (request.get("filters") or {}).items() if values}
    first, last = layer["period"]
    for name in [*by, *filters]:
        if name not in dimensions:
            raise ValueError(f"нет разреза «{name}»")
    view = next((v for v in metric["views"] if all(v in dimensions[name]["views"] for name in [*by, *filters])), None)
    if view is None:
        raise ValueError(f"показатель «{request['metric']}» нельзя разложить так: {', '.join([*by, *filters])}")

    where, params = list(metric["where"]), []
    for name, values in filters.items():
        for value in values:
            allowed = dimensions[name]["values"]
            if isinstance(allowed, list) and str(value) not in allowed or name == "месяц" and not first <= str(value) <= last:
                raise LookupError(f"в данных нет значения «{value}» ({name})")
        where.append(f"{dimensions[name]['sql']} IN ({', '.join('?' * len(values))})")
        params += values
    for month, sign in ((request.get("from") or first, ">="), (request.get("to") or last, "<=")):
        if not first <= month <= last:
            raise LookupError(f"данные есть с {first} по {last}, а спрошено {month}")
        where.append(f"month {sign} ?")
        params.append(month)

    columns = [f'{dimensions[name]["sql"]} AS "{name}"' for name in by] + [f'{metric["views"][view]} AS "{request["metric"]}"']
    sql = f"SELECT {', '.join(columns)} FROM {view} WHERE {' AND '.join(where)}"
    if not by:
        return sql, params
    names = ", ".join(str(i) for i in range(1, len(by) + 1))
    if by[0] in ("год", "месяц", "час") and not request.get("top"):
        order = names
    else:
        order = f"{len(by) + 1} {'ASC' if request.get('order') == 'asc' else 'DESC'}, {names}"
    sql += f" GROUP BY {names} ORDER BY {order}"
    if request.get("top"):
        sql += f" LIMIT {int(request['top'])}"
    return sql, params
