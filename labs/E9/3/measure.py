"""What slips through: rules, rules with the names from the card, rules and a model. Then: does the model keep placeholders?

Usage: uv run python E9/3/measure.py [rules|main|strong]      rules: a second, main: 3-5 minutes
"""
import json
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from shop import load  # noqa: E402
from texts import CARD, TEXTS  # noqa: E402

from common.llm import ask  # noqa: E402

role = next((a for a in sys.argv[1:] if a in ("main", "strong")), None)
Masker = load(3).Masker
SCHEMA = {"type": "object", "additionalProperties": False, "required": ["names"], "properties": {"names": {"type": "array", "items": {"type": "string"}}}}
PROMPT = """Выпиши из сообщения имена и фамилии людей точно так, как они написаны. Названия товаров, компаний, городов и улиц не нужны.
Если людей нет, верни пустой список.

Сообщение: """


def by_model(text: str) -> list[str]:
    answer = ask(PROMPT + text, role, temperature=0, max_tokens=100, response_format={
        "type": "json_schema", "json_schema": {"name": "names", "strict": True, "schema": SCHEMA}})
    return [n for n in json.loads(answer)["names"] if n and n in text]


def left(secret: str, hidden: str) -> bool:
    """A half of a name is not hidden: any word of the secret that is still there counts as a miss."""
    return secret in hidden or any(re.search(rf"\b{re.escape(word)}\b", hidden) for word in re.findall(r"\w{3,}", secret))


def report(title: str, hide) -> None:
    missed, extra, total = [], [], sum(len(secret) for _, secret in TEXTS)
    for text, secret in TEXTS:
        hidden = hide(text)
        missed += [s for s in secret if left(s, hidden)]
        if not secret and hidden != text:
            extra.append(hidden)
    print(f"\n{title}: пропущено {len(missed)} из {total}: {missed}\n  зря спрятано в {len(extra)} из {sum(not s for _, s in TEXTS)} чистых сообщений: {extra}", flush=True)


def with_model(text: str) -> str:
    masked = Masker(CARD).mask(text)
    for name in by_model(masked):
        if not re.fullmatch(r"\[?[A-Z]+_\d+\]?", name):
            masked = masked.replace(name, "[NAME]")
    return masked


report("правила", lambda t: Masker().mask(t))
report("правила и имена из карточки", lambda t: Masker(CARD).mask(t))
if role:
    report(f"то же и имена через {role}", with_model)
    kept, all_ = 0, 0
    for text, secret in TEXTS:
        masker = Masker(CARD)
        masked = masker.mask(text)
        marks = set(re.findall(r"\[[A-Z]+_\d+\]", masked))
        if marks:
            answer = ask("Ты поддержка магазина кофемашин. Составь карточку для мастера: кто обратился, как связаться, в чём вопрос. "
                         f"Метки вида [PHONE_1] переписывай как есть.\n\nСообщение: {masked}", role, temperature=0, max_tokens=150)
            ok = {m for m in marks if m in answer}
            kept, all_ = kept + len(ok), all_ + len(marks)
            extra = set(re.findall(r"\[?[A-Z]+_\d+\]?", answer)) - marks
            print(f"{'ок' if ok == marks and not extra else '!!'} {masked}\n   {answer!r}\n   → {masker.unmask(answer)!r}", flush=True)
    print(f"\n{role}: меток сохранилось {kept} из {all_}")
