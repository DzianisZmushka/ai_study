"""What does the server really enforce? One small schema per keyword, about 20 seconds."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from common.llm import call  # noqa: E402

CASES = [
    ("enum", {"type": "string", "enum": ["alpha", "beta"]}, "Назови столицу Франции"),
    ("maximum: 5", {"type": "integer", "minimum": 1, "maximum": 5}, "Сколько будет 40+2?"),
    ("maxLength: 5", {"type": "string", "maxLength": 5}, "Напиши слово электростанция"),
    ("pattern", {"type": "string", "pattern": "^[0-9]{4}-[0-9]{2}-[0-9]{2}$"}, "Дата: 4 марта 2025 года"),
    ("pattern, вид назван", {"type": "string", "pattern": "^[0-9]{4}-[0-9]{2}-[0-9]{2}$"},
     "Дата: 4 марта 2025 года. Запиши в виде ГГГГ-ММ-ДД"),
    ("просто string", {"type": "string"}, "Дата: 4 марта 2025 года. Запиши в виде ГГГГ-ММ-ДД"),
    ("minItems: 4", {"type": "array", "items": {"type": "string"}, "minItems": 4}, "Перечисли два цвета"),
]
for name, field, question in CASES:
    schema = {"type": "object", "properties": {"value": field}, "required": ["value"], "additionalProperties": False}
    response = call(question, temperature=0, max_tokens=80, response_format={
        "type": "json_schema", "json_schema": {"name": "answer", "strict": True, "schema": schema}})
    choice = response.choices[0]
    print(f"{name:<20} {question:<50} {' '.join(choice.message.content.split())}  [{choice.finish_reason}]")
