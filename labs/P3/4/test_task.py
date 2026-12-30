import sqlite3

import pytest

ASK = [{"role": "user", "content": "Сколько приёмов?"}]


@pytest.mark.parametrize("text, sql", [
    ("SELECT 1", "SELECT 1"), ("  select 1 ;\n", "select 1"), ("```sql\nSELECT 1;\n```", "SELECT 1"), ("```\nSELECT 1\n```", "SELECT 1"),
    ("Вот запрос:\n```sql\nSELECT 1\n```\nОн считает строки.", "SELECT 1"),
    ("```sql\nSELECT 1\n```\nНет, так точнее:\n```sql\nSELECT 2\n```", "SELECT 2"),
    ("Вот запрос:\nWITH x AS (SELECT 1)\nSELECT * FROM x;\nОн считает строки.", "WITH x AS (SELECT 1)\nSELECT * FROM x"),
    ("```sql\nSELECT 1\n```\n```\n\n```", "SELECT 1"), ("```sql\n-- выручка за год\nSELECT 1 -- всего\n```", "SELECT 1 -- всего"),
    ("Не знаю.", "")])
def test_extract(task, text, sql):
    assert task.extract(text) == sql


def test_several_queries_stay(task):
    assert "DELETE" in task.extract("SELECT 1; DELETE FROM pay"), "Второй запрос нельзя выбросить молча: его должна увидеть защита"


def test_answer(task):
    seen = []
    out = task.answer(ASK, lambda m: seen.append(m) or "SELECT 5", lambda sql: (["n"], [(5,)]))
    assert seen == [ASK]
    assert out == {"status": "answer", "sql": "SELECT 5", "columns": ["n"], "rows": [(5,)], "error": "", "reason": "", "text": "SELECT 5"}


def test_error_of_sql_is_kept(task):
    def run(sql):
        raise sqlite3.OperationalError("no such column: x")
    out = task.answer(ASK, lambda m: "SELECT x", run)
    assert out["status"] == "error" and out["error"] == "OperationalError: no such column: x"
    assert out["sql"] == "SELECT x" and out["text"] == "SELECT x" and out["rows"] == []


def test_refusal(task):
    out = task.answer(ASK, lambda m: " ОТКАЗ: расходов в базе нет\nSELECT 1", lambda sql: pytest.fail("Запрос запущен, хотя модель отказалась"))
    assert out["status"] == "refuse" and out["reason"].startswith("расходов в базе нет") and out["sql"] == ""


def test_no_sql(task):
    out = task.answer(ASK, lambda m: "Уточните период.", lambda sql: pytest.fail("Запускать нечего"))
    assert out["status"] == "error" and out["error"] == "no sql" and out["text"] == "Уточните период."


def test_no_connection_is_not_an_error_of_the_answer(task):
    def model(messages):
        raise ConnectionError("Ollama is off")
    with pytest.raises(ConnectionError):
        task.answer(ASK, model, lambda sql: ([], []))
