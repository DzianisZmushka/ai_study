import json
from collections.abc import Callable
from pathlib import Path

HANDED = "Передали ваше обращение сотруднику. Он ответит в течение рабочего дня."
SYSTEM = """Ты отвечаешь клиентам интернет-магазина для садоводов «Грядка». Сегодня 2026-04-20. Клиент уже известен, спрашивать данные не нужно.
Факты бери только из инструментов. Заказы клиента: my_orders. Правила и советы: find_article.
Меняй что-либо, только если клиент прямо об этом просит. Просьбу выполняет только инструмент, а не слова.
Вызови to_human, если это жалоба, угроза, вопрос без статьи или непонятно, о каком заказе речь.
Если инструмент ответил error, объясни клиенту причину. Когда всё сделано, ответь одним-двумя предложениями."""


ACTIONS = ("cancel_order", "change_address", "refund")


class _Late(Exception):
    pass


def handle(ticket: dict, desk, agent: Callable, ask: Callable, clock: Callable[[], float], seconds: float = 180) -> dict:
    start, causes, cards, done, path, steps = clock(), [], [], [], [], 0

    def to_human(reason: str = "") -> dict:
        causes.append(str(reason).strip() or "модель не назвала причину")
        return {"ok": "Обращение передано сотруднику. Ответь клиенту одной фразой."}

    def wrap(name: str, function: Callable) -> Callable:
        def tool(**args):
            path.append(name)
            if name in ACTIONS and causes:
                return {"error": "Обращение уже у сотрудника, действия закрыты."}
            result = function(**args)
            if name in ACTIONS and "ok" in result:
                done.append([name, args])
            if isinstance(result, dict) and "human" in result:
                causes.append(result["human"])
                cards.append([name, args])
            return result
        return tool

    def timed(messages: list[dict]) -> dict:
        nonlocal steps
        if clock() - start > seconds:
            raise _Late
        message = ask(messages)
        steps += 1
        return message

    names = ("my_orders", "find_article", *ACTIONS)
    tools = {name: wrap(name, getattr(desk, name)) for name in names} | {"to_human": wrap("to_human", to_human)}
    answer = ""
    try:
        result = agent([{"role": "system", "content": SYSTEM}, {"role": "user", "content": ticket["text"]}], tools, timed)
        answer = (result["answer"] or "").strip()
        if result["stopped"] != "done":
            causes.append(f"остановлен: {result['stopped']}")
        elif not answer:
            causes.append("пустой ответ")
    except _Late:
        causes.append("время вышло")
    except Exception as error:  # a broken letter must not stop the others
        causes.append(f"сбой: {type(error).__name__}")
    return {"id": ticket["id"], "outcome": "human" if causes else "closed", "reason": causes[0] if causes else "",
            "answer": HANDED if causes else answer, "card": cards[0] if cards else None, "done": done, "steps": steps, "path": path,
            "seconds": round(clock() - start, 1)}


def _read(path: Path) -> dict[str, dict]:
    records = {}
    for line in path.read_bytes().split(b"\n") if path.exists() else []:
        try:
            record = json.loads(line)
            records[record["id"]] = record
        except (ValueError, KeyError, TypeError):  # half of a line: the program died here
            continue
    return records


def _failed(record: dict) -> bool:
    return record["reason"].startswith("сбой")


def run_all(path: Path, tickets: list[dict], work: Callable[[dict], dict]) -> dict:
    records, failures, status = _read(path), 0, "finished"
    broken = path.exists() and path.stat().st_size and not path.read_bytes().endswith(b"\n")
    with path.open("ab") as file:
        if broken:
            file.write(b"\n")
        for ticket in tickets:
            if ticket["id"] in records and not _failed(records[ticket["id"]]):
                continue
            record = records[ticket["id"]] = work(ticket)
            file.write(json.dumps(record, ensure_ascii=False).encode() + b"\n")
            file.flush()
            failures = failures + 1 if _failed(record) else 0
            if failures == 3:
                status = "stopped"
                break
    good = [records[t["id"]]["outcome"] for t in tickets if t["id"] in records and not _failed(records[t["id"]])]
    return {"status": status, "closed": good.count("closed"), "human": good.count("human")}
