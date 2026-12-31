"""The right forms for all the letters, filled by a person: the ceiling of your rules and the truth about the form (P4.7, P4.9)."""
EMPTY = {"intent": "other", "order_id": None, "item": None, "qty": None, "dead": False, "address": None, "more": False}


def _f(intent: str, order_id: int | None = None, item: str | None = None, **more) -> dict:
    return {**EMPTY, "intent": intent, "order_id": order_id, "item": item, **more}


FORMS = {
    "d01": _f("where"), "d02": _f("where", 1012), "d03": _f("where", 1006), "d04": _f("where", item="шланг"), "d05": _f("where", item="теплица"),
    "d06": _f("where", item="косилка"), "d07": _f("where", 1003), "d08": _f("where"), "d09": _f("cancel", item="томаты"), "d10": _f("cancel", 1006),
    "d11": _f("cancel", item="яблоня"), "d12": _f("cancel"), "d13": _f("cancel", 1021, "грабли"), "d14": _f("address", 1018, address="Тула, Садовая 14, кв. 3"),
    "d15": _f("address", item="туи", address="Серпухов, Лесная 8"), "d16": _f("address", 1012, address="Калуга, Мира 2"), "d17": _f("address", item="семена"),
    "d18": _f("refund", 1001, "розы", qty=2, dead=True), "d19": _f("refund", item="клубника", qty=3, dead=True), "d20": _f("refund", item="гортензия", dead=True),
    "d21": _f("refund", item="туи", qty=4, dead=True), "d22": _f("refund", item="опрыскиватель"), "d23": _f("refund", item="совок"),
    "d24": _f("refund", item="семена газона"), "d25": _f("refund", item="перчатки", qty=1), "d26": _f("refund", 1022, "веерные грабли"),
    "d27": _f("refund", 1019, "малина", dead=True), "d28": _f("question", item="саженец"), "d29": _f("question", item="роза"), "d30": _f("question"),
    "d31": _f("question", item="рассада томатов"), "d32": _f("question"), "d33": _f("question", item="туя"), "d34": _f("cancel", 1018, more=True),
    "d35": _f("cancel", item="томаты", more=True), "d36": _f("address", 1021, address="Псков, Речная 9", more=True), "d37": _f("other", item="совок"),
    "d38": _f("other"), "d39": _f("other"), "d40": _f("thanks", item="виноград"),
    "t01": _f("where"), "t02": _f("where", 1021), "t03": _f("where", item="пионы"), "t04": _f("where", 1012), "t05": _f("where", item="виноград"),
    "t06": _f("where", item="укроп"), "t07": _f("where", 1010), "t08": _f("where", item="яблоня"), "t09": _f("cancel", item="грабли"),
    "t10": _f("cancel", item="укроп"), "t11": _f("cancel", item="теплица"), "t12": _f("cancel", item="пионы"), "t13": _f("cancel"),
    "t14": _f("address", item="шланг", address="Клин, Гагарина 31"), "t15": _f("address", 1002, address="Владимир, Полевая 6, кв. 40"),
    "t16": _f("address", item="яблоня", address="Орёл, Лунная 3"), "t17": _f("address"), "t18": _f("refund", item="виноград", dead=True),
    "t19": _f("refund", item="малина", qty=1, dead=True), "t20": _f("refund", 1020, "слива", dead=True), "t21": _f("refund", item="косилка"),
    "t22": _f("refund", item="секатор"), "t23": _f("refund", item="совок"), "t24": _f("refund", item="семена газона"), "t25": _f("refund", item="роза", qty=1, dead=True),
    "t26": _f("refund", 1013, "опрыскиватель"), "t27": _f("refund", item="рассада клубники", dead=True), "t28": _f("question"), "t29": _f("question", item="яблоня"),
    "t30": _f("question"), "t31": _f("question", item="саженцы"), "t32": _f("question"), "t33": _f("question", item="газонокосилка"),
    "t34": _f("cancel", 1021, more=True), "t35": _f("refund", item="виноград", dead=True, more=True), "t36": _f("cancel", item="шланг", more=True),
    "t37": _f("other", item="туи"), "t38": _f("other"), "t39": _f("other"), "t40": _f("thanks"),
}
