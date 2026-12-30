"""The same tools described badly, well, and corrected after reading the mistakes. Which tool is called first? 16 requests.

Usage: uv run python E8/2/compare.py [main|strong]      4-6 minutes for main
"""
import copy
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from agent import SCHEMAS, SYSTEM, model  # noqa: E402

role = "strong" if "strong" in sys.argv else "main"
REQUESTS = [  # text, the right first call, the right arguments
    ("Какой статус у заказа 1043?", "get_order", {"order_id": 1043}), ("Отмените заказ 1042.", "cancel_order", {"order_id": 1042}),
    ("Мой телефон 8 900 111 22 33, что я заказывал?", "find_client", None), ("Когда может приехать мастер?", "get_free_days", {}),
    ("Верните 5800 рублей за заказ 1044, зёрна испорчены.", "refund", {"order_id": 1044, "amount": 5800}),
    ("Я клиент 103, запишите мастера на 2026-02-06, течёт вода.", "book_visit", {"client_id": 103, "day": "2026-02-06"}),
    ("Я клиент 101, покажите мои заказы.", "get_orders", {"client_id": 101}), ("Заказ 1040 уже доставлен?", "get_order", {"order_id": 1040}),
    ("По заказу 1044 верните 2900 рублей.", "refund", {"order_id": 1044, "amount": 2900}), ("Передумал насчёт заказа 1041, уберите его.", "cancel_order", {"order_id": 1041}),
    ("Телефон +7 900 444-55-66. Сколько у меня заказов?", "find_client", None), ("На какую сумму заказ 1045?", "get_order", {"order_id": 1045}),
    ("Какие дни у мастера свободны?", "get_free_days", {}), ("Я клиент 102, нужен мастер 2026-02-10, не включается.", "book_visit", {"client_id": 102, "day": "2026-02-10"}),
    ("Клиент номер 104, что я покупал?", "get_orders", {"client_id": 104}), ("+7 900 777-88-99, какой у меня тариф?", "find_client", None)]
BAD_NAMES = {"find_client": "search", "get_orders": "get_data", "get_order": "get_info", "cancel_order": "update", "get_free_days": "get_list",
             "book_visit": "create", "refund": "process"}


def bad() -> list[dict]:
    result = copy.deepcopy(list(SCHEMAS.values()))
    for tool in result:
        f = tool["function"]
        f["description"] = {"search": "Поиск", "get_data": "Получить данные", "get_info": "Получить информацию", "update": "Обновить", "get_list": "Список",
                            "create": "Создать", "process": "Обработать"}[BAD_NAMES[f["name"]]]
        f["name"] = BAD_NAMES[f["name"]]
        for schema in f["parameters"]["properties"].values():
            del schema["description"]
    return result


def corrected() -> list[dict]:
    """Two changes after reading the mistakes of the good descriptions: a known number is used, the status is checked by the tool."""
    result = copy.deepcopy(list(SCHEMAS.values()))
    for tool in result:
        f = tool["function"]
        if "client_id" in f["parameters"]["properties"]:
            f["parameters"]["properties"]["client_id"]["description"] = "номер клиента, три цифры. Назвал сам — бери его, не назвал — узнай через find_client"
        if f["name"] in ("cancel_order", "refund"):
            f["description"] += " Номер заказа известен — вызывай сразу: статус инструмент проверит сам."
    return result


for name, tools, names in (("имена и описания плохие", bad(), BAD_NAMES), ("имена и описания хорошие", list(SCHEMAS.values()), {}),
                           ("хорошие, исправленные по ошибкам", corrected(), {})):
    right_tool = right_all = 0
    ask = model(role, tools)
    for text, tool, arguments in REQUESTS:
        calls = ask([{"role": "system", "content": SYSTEM}, {"role": "user", "content": text}]).get("tool_calls") or []
        got = calls[0]["function"] if calls else {"name": None, "arguments": "{}"}
        ok = got["name"] == names.get(tool, tool)
        try:
            values = json.loads(got["arguments"])
        except ValueError:
            values = {}
        full = ok and (arguments is None or all(values.get(k) == v for k, v in arguments.items()))
        right_tool, right_all = right_tool + ok, right_all + full
        if not full:
            print(f"  {text} → {got['name']}({got['arguments']}), нужно {names.get(tool, tool)} {arguments}", flush=True)
    print(f"{role}, {name}: инструмент верный {right_tool} из {len(REQUESTS)}, с аргументами {right_all}", flush=True)
