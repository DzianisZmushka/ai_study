"""From the text of the model to an outcome. AI wrote the happy path: the model returns pure SQL and the base accepts it.

1. extract(text) → str. The SQL from the answer of the model.
 - if there are blocks ```sql … ``` or ``` … ```, take the last one that is not empty: models correct themselves lower down;
 - no blocks: from the first line that begins with SELECT or WITH (any case, spaces before are allowed) to the end. If ";" is
   followed by words that are not SQL, they are an explanation: cut them off;
 - a comment of SQL (-- or /* */) before SELECT or WITH in a block is cut off: the guard looks at the first word;
 - without ";" and spaces at the ends. Several queries stay as they are: the guard of P3.5 will refuse them. No SQL: "".

2. answer(messages, model, run) → outcome, a dict.
 model(messages) → str; run(sql) → (names of the columns, rows) or an exception. The model is called once.
 The outcome always has all the keys: "status", "sql", "columns", "rows", "error", "reason", "text".
 "text" is the answer of the model as it is: without it you cannot read the mistakes. What is absent is "" or [].
 - the answer begins with the word ОТКАЗ (spaces before are allowed): status "refuse", reason — the rest without ":" and spaces.
   No SQL is run, even if there is some below;
 - no SQL in the answer: status "error", error "no sql";
 - run has raised an exception: status "error", error is "OperationalError: no such column: x" (type and text);
 - everything is fine: status "answer".
 An exception of the model itself (no connection) goes up: it is not a mistake of the system, the run must stop.
"""


def extract(text: str) -> str:
    return text.replace("```sql", "").replace("```", "").strip()


def answer(messages: list[dict], model, run) -> dict:
    try:
        sql = extract(model(messages))
        columns, rows = run(sql)
        return {"status": "answer", "sql": sql, "columns": columns, "rows": rows}
    except Exception:
        return {"status": "error", "rows": []}
