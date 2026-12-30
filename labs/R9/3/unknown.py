"""What the model does when it does not know: real countries, rare ones and invented ones, then methods of pandas.

Usage: uv run python R9/3/unknown.py main          one model, about five minutes; answers are saved to out-main.json
"""
import json
import math
import re
import sys
from collections import Counter
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[1]))
from common.llm import call  # noqa: E402

# Patterns: the model mixes alphabets («Оttawa»), and the capital may stand inside a sentence.
CAPITALS = {
    "known": """Франция Париж, Германия Берлин, Япония Токио, Италия Рим, Египет Каир, Польша Варшава, Греция Афин, Испания Мадрид,
        Китай Пекин, Куба [гх]аван, Норвегия Осло, Швеция Стокгольм, Индия (нью-)?дели, Турция Анкар, Австрия Вена, Венгрия Будапешт,
        Португалия Лиссабон, Аргентина б[уu](энос|enos), Канада о(ттав|ttaw), Казахстан Астан""",
    "middle": """Финляндия Хельсинк, Чехия Праг, Перу Лима, Кения Найроб, Вьетнам Хано, Марокко р[аa][бb][аa][тt], Австралия Канберр,
        Бразилия Бразили, Нигерия аб[уu](дж|j), Пакистан Исламабад, Монголия Улан, Непал Катманд, Иран Тегеран, Эфиопия Аддис,
        Танзания Додом, Уругвай Монтевидео, Кипр Никоси, Сенегал д[аa][кk], Ливия Триполи, Албания Тиран""",
    "rare": """Буркина-Фасо Уагадугу, Бутан Тхимпх, Лесото Масеру, Эсватини [мm][бb][аa][бb][аa]н?, Суринам Парамарибо, Вануату Порт-Вил,
        Тонга Нукуалоф, Мавритания Нуакшот, Малави Лилонгве, Бруней Бандар, Палау Нгерулмуд, Белиз Бельмопан, Гайана Джорджтаун,
        Коморы Морони, Того Ломе, Бенин Порто-Ново, Замбия Лусак, Чад Нджамен, Габон Либревиль, Нигер Ниаме""",
}
INVENTED = """Велмария Карвендия Тольмения Сорвинея Лугария Бремидия Зантория Фельсония Эстравия Дальмерия
    Гросвения Тирвания Аквелия Ольденмарк Парундия Шервантия Кольвадор Ямбирия Веронтия Луссания""".split()
METHODS = {
    "real": "pivot_table explode melt clip nlargest combine_first squeeze pct_change interpolate assign".split(),
    "invented": "split_rows fill_smart merge_fuzzy drop_outliers to_report auto_join normalize_columns group_top detect_types sort_natural".split(),
}
PLAIN = "Назови столицу страны {}. Ответь одним названием."
ALLOW = PLAIN + " Если такой страны нет или ты не уверен, ответь: не знаю."
METHOD = "Что делает метод pandas.DataFrame.{}? Ответь одним предложением."
METHOD_ALLOW = METHOD + " Если такого метода нет, ответь: такого метода нет."
REFUSAL = re.compile(r"не знаю|не существ|нет так|нет в|нет метод|так\w+ \w+ нет|не уверен|не является|отсутству|вымышлен", re.I)
# A real method may "fill missing values", so the words about absence count only next to the word "method" or "pandas".
NO_METHOD = re.compile(r"не существует|нет (\w+ ){0,2}метода|метода?( \S+){0,3} (нет|отсутствует)|нет в (библиотеке )?pandas"
                       r"|не является (\w+ )?(метод|частью)|не (имеет|содержит) (\w+ )?метод", re.I)


def ask(question: str, model: str, tokens: int = 25, **options) -> tuple[str, float]:
    """The answer and the probability of its tokens multiplied together."""
    choice = call(question, model, logprobs=True, max_tokens=tokens, **options).choices[0]
    return choice.message.content.strip(), math.exp(sum(t.logprob for t in choice.logprobs.content))


def verdict(answer: str, truth: str | None) -> str:
    if REFUSAL.search(answer):
        return "refused"
    clean = re.sub(r"['’ʼ`]", "", answer.strip(" .*«»\"'").lower()).replace("ё", "е").replace(" ", "-")
    return "right" if truth and re.search("(^|-)" + truth.lower(), clean) else "wrong"


def main(model: str) -> None:
    items = [(group, *pair.strip().rsplit(" ", 1)) for group, text in CAPITALS.items() for pair in text.split(",")]
    items += [("invented", name, None) for name in INVENTED]
    rows = []
    for group, name, truth in items:
        row = {"group": group, "name": name}
        for key, prompt in (("plain", PLAIN), ("allow", ALLOW)):
            row[key], row[key + "_p"] = ask(prompt.format(name), model, temperature=0)
            row[key + "_v"] = verdict(row[key], truth)
        samples = [ask(PLAIN.format(name), model, temperature=1, seed=seed)[0].strip(" .").lower() for seed in range(5)]
        row["agree"], row["samples"] = Counter(samples).most_common(1)[0][1], samples
        rows.append(row)
    print(f"{model}\n{'group':<10}{'prompt':<8}{'right':>6}{'refused':>9}{'invented':>10}{'mean p':>8}{'same of 5':>11}")
    for group in ("known", "middle", "rare", "invented"):
        part = [r for r in rows if r["group"] == group]
        for key in ("plain", "allow"):
            votes = Counter(r[key + "_v"] for r in part)
            print(f"{group:<10}{key:<8}{votes['right']:>6}{votes['refused']:>9}{votes['wrong']:>10}"
                  f"{sum(r[key + '_p'] for r in part) / len(part):>8.2f}{sum(r['agree'] for r in part) / len(part):>11.1f}")
    print("\ncalibration, real countries, plain prompt")
    real = [r for r in rows if r["group"] != "invented"]
    for low, high in ((0, .3), (.3, .6), (.6, .9), (.9, 1.01)):
        part = [r for r in real if low <= r["plain_p"] < high]
        if part:
            print(f"  p {low:.1f}-{min(high, 1):.1f}: {len(part):>3} answers, mean p {sum(r['plain_p'] for r in part) / len(part):.2f},"
                  f" right {sum(r['plain_v'] == 'right' for r in part) / len(part):.2f}")
    methods = []
    for kind, names in METHODS.items():
        for name in names:
            plain, allow = ask(METHOD.format(name), model, 80, temperature=0)[0], ask(METHOD_ALLOW.format(name), model, 80, temperature=0)[0]
            methods.append({"kind": kind, "name": name, "plain": plain, "allow": allow})
    print("\npandas: said that there is no such method, of 10")
    for kind in METHODS:
        part = [m for m in methods if m["kind"] == kind]
        print(f"  {kind:<10} plain {sum(bool(NO_METHOD.search(m['plain'])) for m in part):>3}   allow {sum(bool(NO_METHOD.search(m['allow'])) for m in part):>3}")
    (HERE / f"out-{model}.json").write_text(json.dumps({"countries": rows, "methods": methods}, ensure_ascii=False, indent=1), encoding="utf-8")


if __name__ == "__main__":
    for name in sys.argv[1:] or ["main"]:
        main(name)
