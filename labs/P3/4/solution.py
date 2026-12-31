import re


def extract(text: str) -> str:
    blocks = [b.strip() for b in re.findall(r"```(?:(?:sqlite|sql)\b|\w+[ \t]*\n)?(.*?)```", text, re.S | re.I)]
    blocks = [b for b in blocks if b]
    if blocks:
        sql = re.sub(r"^(?:\s*(?:--[^\n]*(?:\n|$)|/\*.*?\*/))+", "", blocks[-1], flags=re.S)
    else:
        found = re.search(r"^\s*(select|with)\b.*", text, re.I | re.S | re.M)
        # "SELECT 1; DELETE …" is kept whole, an explanation after ";" is not
        sql = re.split(r";\s*(?!\s*(?:select|with|insert|update|delete|drop|alter|create|pragma|attach)\b)", found[0], maxsplit=1, flags=re.I)[0] if found else ""
    return sql.strip().rstrip(";").strip()


def answer(messages: list[dict], model, run) -> dict:
    text = model(messages)
    outcome = {"status": "error", "sql": "", "columns": [], "rows": [], "error": "", "reason": "", "text": text}
    if text.strip().startswith("ОТКАЗ"):
        return outcome | {"status": "refuse", "reason": text.strip().removeprefix("ОТКАЗ").lstrip(": ").strip()}
    sql = extract(text)
    if not sql:
        return outcome | {"error": "no sql"}
    try:
        columns, rows = run(sql)
    except Exception as error:
        return outcome | {"sql": sql, "error": f"{type(error).__name__}: {error}"}
    return outcome | {"status": "answer", "sql": sql, "columns": list(columns), "rows": list(rows)}
