from collections import Counter

DOCS = {"fuel.md": {"text": "Недолив: 110 ₽\nза литр.", "access": "all", "replaced_by": None},
        "margin.md": {"text": "Маржа Э-18 41%", "access": "boss", "replaced_by": None},
        "old.md": {"text": "Недолив: 90 ₽", "access": "all", "replaced_by": "fuel.md"},
        "notes.md": {"text": "Цена 9 900", "access": "", "replaced_by": None}}
USERS = {"dima": {"groups": ["all"]}, "viktor": {"groups": ["all", "boss"]}}


def fact(number=1, **changes):
    return {"id": number, "kind": "факт", "user": "dima", "doc": "fuel.md", "evidence": "110 ₽ за литр", "must": [["110"]],
            "ask": [f"вопрос {number}-{n}" for n in range(4)]} | changes


def check(task, *facts):
    return task.problems(list(facts), DOCS, USERS)


def test_good_facts(task):
    assert check(task, fact(), fact(2, kind="права", doc="margin.md", evidence="41%", must=[]),
                 fact(3, kind="нет ответа", doc=None, evidence=None, must=[]), fact(4, kind="права", doc="notes.md", evidence="9 900", must=[])) == []


def test_phrasings(task):
    assert check(task, fact(ask=["Цена?", "цена?", "сколько", " сколько "])) == [(1, "формулировок 2, нужно 4")]
    assert check(task, fact(), fact(2, ask=["Вопрос 1-0", "б", "в", "г"])) == [(2, "вопрос уже есть у 1")]


def test_evidence(task):
    assert check(task, fact(evidence="110 рублей"), fact(2, evidence=None)) == [(1, "опоры нет в документе"), (2, "опоры нет в документе")]
    assert check(task, fact(doc="x.md")) == [(1, "нет документа x.md")]


def test_rights(task):
    assert check(task, fact(doc="margin.md", evidence="41%")) == [(1, "у пользователя нет доступа")]
    assert check(task, fact(doc="notes.md", evidence="9 900", user="viktor")) == [(1, "у пользователя нет доступа")], "доступ пустой: не видит никто"
    assert check(task, fact(kind="права", user="viktor", doc="margin.md", evidence="41%", must=[])) == [(1, "у пользователя есть доступ")]


def test_old_document(task):
    assert check(task, fact(doc="old.md", evidence="90 ₽")) == [(1, "документ заменён: fuel.md")]


def test_answer_where_there_is_none(task):
    assert check(task, fact(kind="нет ответа", doc=None, evidence=None)) == [(1, "для вопроса без ответа указан ответ")]


FACTS = [fact(n, kind=kind) for n, kind in enumerate(["факт"] * 9 + ["код"] * 5 + ["права"] * 7 + ["нет ответа"] * 4 + ["скан"])]


def test_halves_by_kind(task):
    r = task.halves(FACTS)
    assert r.keys() == {f["id"] for f in FACTS}
    for kind in {f["kind"] for f in FACTS}:
        n = Counter(r[f["id"]] for f in FACTS if f["kind"] == kind)
        assert abs(n["dev"] - n["test"]) <= 1, f"вид «{kind}» поделён неровно: {n}"
    n = Counter(r.values())
    assert abs(n["dev"] - n["test"]) <= 1, f"половины неравны: {n}"


def test_halves_repeat(task):
    assert task.halves(FACTS) == task.halves(FACTS[::-1])
    assert task.halves(FACTS) != task.halves(FACTS, seed=1)


def test_balance(task):
    r = task.balance([fact(1, half="dev"), fact(2, half="dev"), fact(3, half="test"), fact(4, half="test", kind="скан")])
    assert r == {"dev": {"факт": 2, "скан": 0}, "test": {"факт": 1, "скан": 1}}
